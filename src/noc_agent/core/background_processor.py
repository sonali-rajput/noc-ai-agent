"""Background job processor using Redis queues."""

import asyncio
import json
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional
from uuid import uuid4

import redis.asyncio as redis
from pydantic import BaseModel

from .config import settings
from .logging import LoggerMixin
from ..models.alert import Alert


class JobStatus:
    """Job status constants."""
    QUEUED = "queued"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"
    RETRYING = "retrying"


class BackgroundJob(BaseModel):
    """Background job model."""
    id: str
    job_type: str
    payload: Dict[str, Any]
    status: str = JobStatus.QUEUED
    created_at: datetime
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    error: Optional[str] = None
    retry_count: int = 0
    max_retries: int = 3


class BackgroundProcessor(LoggerMixin):
    """Redis-based background job processor."""
    
    def __init__(self):
        """Initialize the background processor."""
        self.redis_client: Optional[redis.Redis] = None
        self.queue_name = "noc_alert_processing"
        self.status_key_prefix = "noc_job_status"
        self.is_running = False
        self.worker_tasks: List[asyncio.Task] = []
        self.num_workers = 3
    
    async def initialize(self):
        """Initialize Redis connection."""
        try:
            # Parse Redis URL or use default
            redis_url = settings.redis_url or "redis://localhost:6379/0"
            self.redis_client = redis.from_url(redis_url, decode_responses=True)
            
            # Test connection
            await self.redis_client.ping()
            self.logger.info(f"Background processor initialized with redis_url={redis_url}")
            
        except Exception as e:
            self.logger.error(f"Failed to initialize background processor: {str(e)}")
            raise
    
    async def shutdown(self):
        """Shutdown the background processor."""
        self.is_running = False
        
        # Cancel worker tasks
        for task in self.worker_tasks:
            task.cancel()
        
        if self.worker_tasks:
            await asyncio.gather(*self.worker_tasks, return_exceptions=True)
        
        # Close Redis connection
        if self.redis_client:
            await self.redis_client.close()
            
        self.logger.info("Background processor shut down")
    
    async def start_workers(self):
        """Start background worker tasks."""
        if self.is_running:
            return
            
        self.is_running = True
        
        # Start worker tasks
        for i in range(self.num_workers):
            task = asyncio.create_task(self._worker_loop(f"worker-{i}"))
            self.worker_tasks.append(task)
        
        self.logger.info(f"Background workers started with num_workers={self.num_workers}")
    
    async def enqueue_alert_processing(self, alert: Alert) -> str:
        """Enqueue an alert for background processing."""
        if not self.redis_client:
            raise RuntimeError("Background processor not initialized")
        
        job_id = str(uuid4())
        
        job = BackgroundJob(
            id=job_id,
            job_type="process_alert",
            payload={
                "alert_data": alert.model_dump_json(),
                "alert_id": str(alert.id)
            },
            created_at=datetime.utcnow()
        )
        
        # Store job status
        await self.redis_client.setex(
            f"{self.status_key_prefix}:{job_id}",
            timedelta(hours=24),  # Keep job status for 24 hours
            job.model_dump_json()
        )
        
        # Add to queue
        await self.redis_client.lpush(self.queue_name, job.model_dump_json())
        
        self.logger.info(
            f"Alert processing job enqueued: job_id={job_id}, alert_id={str(alert.id)}"
        )
        
        return job_id
    
    async def get_job_status(self, job_id: str) -> Optional[BackgroundJob]:
        """Get job status by ID."""
        if not self.redis_client:
            return None
        
        try:
            job_data = await self.redis_client.get(f"{self.status_key_prefix}:{job_id}")
            if job_data:
                return BackgroundJob.model_validate_json(job_data)
        except Exception as e:
            self.logger.error(f"Error getting job status for {job_id}: {str(e)}")
        
        return None
    
    async def _update_job_status(self, job: BackgroundJob):
        """Update job status in Redis."""
        if not self.redis_client:
            return
        
        try:
            await self.redis_client.setex(
                f"{self.status_key_prefix}:{job.id}",
                timedelta(hours=24),
                job.model_dump_json()
            )
        except Exception as e:
            self.logger.error(f"Error updating job status for {job.id}: {str(e)}")
    
    async def _worker_loop(self, worker_id: str):
        """Main worker loop."""
        self.logger.info(f"Background worker started: {worker_id}")
        
        while self.is_running:
            try:
                # Get job from queue (blocking with timeout)
                job_data = await self.redis_client.brpop(self.queue_name, timeout=5)
                
                if not job_data:
                    continue  # Timeout, continue loop
                
                # Parse job
                _, job_json = job_data
                job = BackgroundJob.model_validate_json(job_json)
                
                self.logger.info(
                    f"Processing background job: worker_id={worker_id}, job_id={job.id}, job_type={job.job_type}"
                )
                
                # Update job status to processing
                job.status = JobStatus.PROCESSING
                job.started_at = datetime.utcnow()
                await self._update_job_status(job)
                
                # Process the job
                await self._process_job(job)
                
            except asyncio.CancelledError:
                break
            except Exception as e:
                self.logger.error(
                    f"Worker error in {worker_id}: {str(e)}"
                )
                await asyncio.sleep(1)  # Brief pause before retrying
        
        self.logger.info(f"Background worker stopped: {worker_id}")
    
    async def _process_job(self, job: BackgroundJob):
        """Process a background job."""
        try:
            if job.job_type == "process_alert":
                await self._process_alert_job(job)
            else:
                raise ValueError(f"Unknown job type: {job.job_type}")
            
            # Mark job as completed
            job.status = JobStatus.COMPLETED
            job.completed_at = datetime.utcnow()
            await self._update_job_status(job)
            
        except Exception as e:
            self.logger.error(
                f"Job processing failed for {job.id} ({job.job_type}): {str(e)}"
            )
            
            # Handle retry logic
            job.error = str(e)
            job.retry_count += 1
            
            if job.retry_count <= job.max_retries:
                job.status = JobStatus.RETRYING
                await self._update_job_status(job)
                
                # Re-queue with delay
                await asyncio.sleep(min(job.retry_count * 2, 30))  # Exponential backoff, max 30s
                await self.redis_client.lpush(self.queue_name, job.model_dump_json())
                
                self.logger.info(
                    f"Job re-queued for retry: {job.id} - retry_count={job.retry_count}, max_retries={job.max_retries}"
                )
            else:
                job.status = JobStatus.FAILED
                job.completed_at = datetime.utcnow()
                await self._update_job_status(job)
                
                self.logger.error(
                    f"Job failed after max retries: {job.id} - retry_count={job.retry_count}, max_retries={job.max_retries}"
                )
    
    async def _process_alert_job(self, job: BackgroundJob):
        """Process an alert processing job."""
        # Import here to avoid circular imports
        from ..core.workflow import NOCWorkflow
        
        alert_data = job.payload.get("alert_data")
        if not alert_data:
            raise ValueError("No alert data in job payload")
        
        # Reconstruct alert object
        alert = Alert.model_validate_json(alert_data)
        
        self.logger.info(
            f"Starting alert processing: job_id={job.id}, alert_id={str(alert.id)}"
        )
        
        # Process through workflow
        workflow = NOCWorkflow()
        final_state = await workflow.process_alert(alert)
        
        if final_state.get("error"):
            raise Exception(f"Workflow processing failed: {final_state['error']}")
        
        self.logger.info(
            f"Alert processing completed: job_id={job.id}, alert_id={str(alert.id)}, final_status={final_state['alert'].status}"
        )
    
    async def get_queue_stats(self) -> Dict[str, Any]:
        """Get queue statistics."""
        if not self.redis_client:
            return {"error": "Redis not initialized"}
        
        try:
            queue_length = await self.redis_client.llen(self.queue_name)
            
            # Get job status counts
            pattern = f"{self.status_key_prefix}:*"
            keys = await self.redis_client.keys(pattern)
            
            status_counts = {
                JobStatus.QUEUED: 0,
                JobStatus.PROCESSING: 0,
                JobStatus.COMPLETED: 0,
                JobStatus.FAILED: 0,
                JobStatus.RETRYING: 0
            }
            
            for key in keys:
                try:
                    job_data = await self.redis_client.get(key)
                    if job_data:
                        job = BackgroundJob.model_validate_json(job_data)
                        status_counts[job.status] = status_counts.get(job.status, 0) + 1
                except Exception:
                    continue  # Skip invalid job data
            
            return {
                "queue_length": queue_length,
                "workers_running": len(self.worker_tasks),
                "is_running": self.is_running,
                "status_counts": status_counts
            }
            
        except Exception as e:
            return {"error": str(e)}


# Global background processor instance
background_processor = BackgroundProcessor()