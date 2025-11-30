"""FastAPI application for NOC agent system."""

import asyncio
from contextlib import asynccontextmanager
from typing import Any, Dict, List, Optional

from fastapi import FastAPI, HTTPException, BackgroundTasks, Request
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from ..core.config import settings
from ..core.logging import configure_logging, get_logger
from ..core.workflow import NOCWorkflow
from ..core.background_processor import background_processor
from ..models.alert import Alert, AlertSeverity, AlertSource, AlertStatus
from ..webhooks.base import WebhookDetector


# Configure logging
configure_logging()
logger = get_logger("api")

# Debug marker to verify image deployment
logger.info("DEBUG_IMAGE_MARKER: Debug webhook image loaded successfully")

# Global instances
workflow: Optional[NOCWorkflow] = None
webhook_detector: Optional[WebhookDetector] = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan manager."""
    global workflow, webhook_detector
    
    logger.info("Starting NOC Agent API")
    
    # Initialize background processor
    await background_processor.initialize()
    await background_processor.start_workers()
    logger.info("Background processor started")
    
    # Initialize workflow
    workflow = NOCWorkflow()
    logger.info("Workflow initialized")
    
    # Initialize webhook detector
    webhook_detector = WebhookDetector()
    logger.info("Webhook detector initialized")
    
    yield
    
    logger.info("Shutting down NOC Agent API")
    # Shutdown background processor
    await background_processor.shutdown()


# Create FastAPI app
app = FastAPI(
    title="NOC Agent API",
    description="Multi-LLM NOC Agent System for Alert Processing",
    version="0.1.0",
    lifespan=lifespan
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Request/Response models
class AlertCreateRequest(BaseModel):
    """Request model for creating alerts."""
    title: str
    description: str
    severity: AlertSeverity
    source_system: str
    source_component: str
    source_instance: Optional[str] = None
    source_region: Optional[str] = None
    source_environment: str = "production"
    labels: Dict[str, str] = {}
    annotations: Dict[str, str] = {}
    raw_data: Dict[str, Any] = {}


class AlertResponse(BaseModel):
    """Response model for alerts."""
    id: str
    title: str
    description: str
    severity: AlertSeverity
    status: AlertStatus
    source: AlertSource
    created_at: str
    updated_at: str
    job_id: Optional[str] = None
    processing_summary: Optional[Dict[str, Any]] = None


class ProcessingStatusResponse(BaseModel):
    """Response model for processing status."""
    alert_id: str
    status: AlertStatus
    current_agent: Optional[str] = None
    processing_complete: bool
    error: Optional[str] = None
    processing_steps: List[Dict[str, Any]] = []


@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {
        "status": "healthy",
        "version": "0.1.0",
        "environment": settings.environment
    }


@app.post("/alerts", response_model=AlertResponse)
async def create_alert(alert_request: AlertCreateRequest):
    """Create and queue alert for background processing."""
    
    try:
        # Create alert object
        alert = Alert(
            title=alert_request.title,
            description=alert_request.description,
            severity=alert_request.severity,
            source=AlertSource(
                system=alert_request.source_system,
                component=alert_request.source_component,
                instance=alert_request.source_instance,
                region=alert_request.source_region,
                environment=alert_request.source_environment
            ),
            labels=alert_request.labels,
            annotations=alert_request.annotations,
            raw_data=alert_request.raw_data
        )
        
        logger.info(
            "Alert created",
            alert_id=str(alert.id),
            severity=alert.severity,
            source=f"{alert.source.system}/{alert.source.component}"
        )
        
        # Queue for background processing
        job_id = await background_processor.enqueue_alert_processing(alert)
        
        # Return immediate response with job ID
        return AlertResponse(
            id=str(alert.id),
            title=alert.title,
            description=alert.description,
            severity=alert.severity,
            status=alert.status,
            source=alert.source,
            created_at=alert.created_at.isoformat(),
            updated_at=alert.updated_at.isoformat(),
            job_id=job_id
        )
        
    except Exception as e:
        logger.error(f"Error creating alert: error={str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/alerts/{alert_id}/status", response_model=ProcessingStatusResponse)
async def get_alert_status(alert_id: str):
    """Get alert processing status."""
    
    try:
        if not workflow:
            raise HTTPException(status_code=503, detail="Workflow not initialized")
        
        # Get workflow state
        state = await workflow.get_workflow_state(alert_id)
        
        if not state:
            raise HTTPException(status_code=404, detail="Alert not found")
        
        alert = state["alert"]
        
        return ProcessingStatusResponse(
            alert_id=alert_id,
            status=alert.status,
            current_agent=state.get("current_agent"),
            processing_complete=state.get("processing_complete", False),
            error=state.get("error"),
            processing_steps=alert.agent_processing_log
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting alert status: alert_id={alert_id}, error={str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/alerts/{alert_id}", response_model=AlertResponse)
async def get_alert(alert_id: str):
    """Get alert details."""
    
    try:
        if not workflow:
            raise HTTPException(status_code=503, detail="Workflow not initialized")
        
        # Get workflow state
        state = await workflow.get_workflow_state(alert_id)
        
        if not state:
            raise HTTPException(status_code=404, detail="Alert not found")
        
        alert = state["alert"]
        
        # Build processing summary
        processing_summary = {
            "enrichment_data": bool(alert.enrichment_data),
            "root_cause_analysis": bool(alert.root_cause_analysis),
            "triage_result": bool(alert.triage_result),
            "processing_steps": len(alert.agent_processing_log),
            "current_status": alert.status
        }
        
        return AlertResponse(
            id=str(alert.id),
            title=alert.title,
            description=alert.description,
            severity=alert.severity,
            status=alert.status,
            source=alert.source,
            created_at=alert.created_at.isoformat(),
            updated_at=alert.updated_at.isoformat(),
            processing_summary=processing_summary
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting alert: alert_id={alert_id}, error={str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/alerts/{alert_id}/reprocess")
async def reprocess_alert(alert_id: str):
    """Reprocess an existing alert."""
    
    try:
        if not workflow:
            raise HTTPException(status_code=503, detail="Workflow not initialized")
        
        # Get current state
        state = await workflow.get_workflow_state(alert_id)
        
        if not state:
            raise HTTPException(status_code=404, detail="Alert not found")
        
        alert = state["alert"]
        
        # Reset processing state
        alert.status = AlertStatus.RECEIVED
        alert.agent_processing_log = []
        alert.enrichment_data = {}
        alert.root_cause_analysis = None
        alert.triage_result = None
        
        logger.info(f"Reprocessing alert: alert_id={alert_id}")
        
        # Queue for background processing
        job_id = await background_processor.enqueue_alert_processing(alert)
        
        return {
            "message": "Alert reprocessing started", 
            "alert_id": alert_id,
            "job_id": job_id
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error reprocessing alert: alert_id={alert_id}, error={str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/jobs/{job_id}/status")
async def get_job_status(job_id: str):
    """Get background job status."""
    
    try:
        job = await background_processor.get_job_status(job_id)
        
        if not job:
            raise HTTPException(status_code=404, detail="Job not found")
        
        return {
            "job_id": job.id,
            "job_type": job.job_type,
            "status": job.status,
            "created_at": job.created_at.isoformat(),
            "started_at": job.started_at.isoformat() if job.started_at else None,
            "completed_at": job.completed_at.isoformat() if job.completed_at else None,
            "error": job.error,
            "retry_count": job.retry_count,
            "max_retries": job.max_retries
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting job status: job_id={job_id}, error={str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/queue/status")
async def get_queue_status():
    """Get queue status and statistics."""
    
    try:
        stats = await background_processor.get_queue_stats()
        return stats
        
    except Exception as e:
        logger.error(f"Error getting queue status: error={str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/metrics")
async def get_metrics():
    """Get system metrics."""
    
    try:
        # Get queue stats
        queue_stats = await background_processor.get_queue_stats()
        
        return {
            "queue_length": queue_stats.get("queue_length", 0),
            "workers_running": queue_stats.get("workers_running", 0),
            "jobs_completed": queue_stats.get("status_counts", {}).get("completed", 0),
            "jobs_failed": queue_stats.get("status_counts", {}).get("failed", 0),
            "jobs_processing": queue_stats.get("status_counts", {}).get("processing", 0),
            "is_healthy": queue_stats.get("is_running", False)
        }
        
    except Exception as e:
        logger.error(f"Error getting metrics: error={str(e)}")
        return {
            "queue_length": 0,
            "workers_running": 0,
            "jobs_completed": 0,
            "jobs_failed": 0,
            "jobs_processing": 0,
            "is_healthy": False,
            "error": str(e)
        }


@app.post("/webhooks/debug")
async def debug_webhook(request: Request):
    """Debug webhook endpoint to test logging."""
    logger.info("DEBUG: Webhook debug endpoint called - ROUTE REACHED")
    return {"status": "debug webhook working", "logging": "functional"}

@app.post("/webhooks")
async def receive_webhook(request: Request):
    """Generic webhook endpoint that can handle any webhook format."""
    
    # Add debug logging at the very start
    logger.info("DEBUG: Webhook endpoint called")
    
    try:
        logger.info("DEBUG: Checking webhook detector")
        if not webhook_detector:
            logger.error("DEBUG: Webhook detector not initialized")
            raise HTTPException(status_code=503, detail="Webhook detector not initialized")
        
        # Extract headers
        logger.info("DEBUG: Extracting headers")
        headers = dict(request.headers)
        
        # Get raw body and try to parse as JSON
        logger.info("DEBUG: Getting request body")
        body = await request.body()
        logger.info(f"DEBUG: Got body: body_size={len(body)}")
        
        try:
            logger.info("DEBUG: Parsing JSON payload")
            if body:
                payload = await request.json()
                logger.info("DEBUG: JSON parsed successfully")
            else:
                payload = {}
                logger.info("DEBUG: Empty body, using empty payload")
        except Exception as e:
            # Handle non-JSON payloads
            logger.info(f"DEBUG: JSON parse failed, using raw body: error={str(e)}")
            payload = {"raw_body": body.decode('utf-8', errors='ignore')}
        
        logger.info(
            "Webhook received",
            user_agent=headers.get('user-agent', 'unknown'),
            content_type=headers.get('content-type', 'unknown'),
            body_size=len(body),
            payload_keys=list(payload.keys()) if isinstance(payload, dict) else []
        )
        
        # Detect webhook source and parse
        source, alerts = webhook_detector.detect_and_parse(headers, payload)
        
        if not alerts:
            logger.info(f"No alerts created from webhook: source={source}")
            return {
                "message": "Webhook received but no alerts created",
                "source": source,
                "alerts_created": 0
            }
        
        # Queue alerts for background processing
        alert_ids = []
        job_ids = []
        for alert in alerts:
            alert_ids.append(str(alert.id))
            job_id = await background_processor.enqueue_alert_processing(alert)
            job_ids.append(job_id)
        
        logger.info(
            "Webhook processed successfully",
            source=source,
            alerts_created=len(alerts),
            alert_ids=alert_ids,
            job_ids=job_ids
        )
        
        return {
            "message": "Webhook processed successfully",
            "source": source,
            "alerts_created": len(alerts),
            "alert_ids": alert_ids,
            "job_ids": job_ids
        }
    
    except Exception as e:
        logger.error(f"Error processing webhook: error={str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/webhooks/{source}")
async def receive_webhook_with_source(source: str, request: Request):
    """Webhook endpoint with explicit source hint."""
    
    try:
        if not webhook_detector:
            raise HTTPException(status_code=503, detail="Webhook detector not initialized")
        
        # Extract headers and add source hint
        headers = dict(request.headers)
        headers['x-webhook-source'] = source
        
        # Get payload
        try:
            payload = await request.json()
        except Exception:
            body = await request.body()
            payload = {"raw_body": body.decode('utf-8', errors='ignore')}
        
        logger.info(
            "🎯 WEBHOOK PROCESSING STARTED",
            source_hint=source,
            user_agent=headers.get('user-agent', 'unknown'),
            payload_keys=list(payload.keys()) if isinstance(payload, dict) else "raw_body"
        )
        print(f"🎯 WEBHOOK DEBUG: Processing {source} webhook with {len(str(payload))} bytes payload")
        
        # Detect and parse
        detected_source, alerts = webhook_detector.detect_and_parse(headers, payload)
        
        if not alerts:
            return {
                "message": f"Webhook received for {source} but no alerts created",
                "detected_source": detected_source,
                "alerts_created": 0
            }
        
        # Queue alerts for background processing
        alert_ids = []
        job_ids = []
        for alert in alerts:
            alert_ids.append(str(alert.id))
            job_id = await background_processor.enqueue_alert_processing(alert)
            job_ids.append(job_id)
            print(f"🚀 JOB DEBUG: Alert {alert.id} queued as job {job_id}")
            logger.info("Alert queued for processing", alert_id=str(alert.id), job_id=job_id)
        
        return {
            "message": f"Webhook from {source} processed successfully",
            "detected_source": detected_source,
            "alerts_created": len(alerts),
            "alert_ids": alert_ids,
            "job_ids": job_ids
        }
    
    except Exception as e:
        logger.error(f"Error processing webhook: source={source}, error={str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/webhooks/test/{source}")
async def test_webhook_source(source: str):
    """Test endpoint to see what webhook format is expected for a source."""
    
    examples = {
        "grafana": {
            "description": "Grafana webhook format",
            "example": {
                "alerts": [{
                    "labels": {
                        "alertname": "High Memory Usage",
                        "instance": "web-server-01",
                        "severity": "warning"
                    },
                    "annotations": {
                        "description": "Memory usage exceeded 85%",
                        "title": "High Memory Usage Alert"
                    },
                    "status": "firing"
                }]
            }
        },
        "slack": {
            "description": "Slack webhook format",
            "example": {
                "token": "verification_token",
                "team_id": "T1234567890",
                "event": {
                    "type": "message",
                    "text": "Alert: High CPU usage on server",
                    "user": "U1234567890",
                    "channel": "C1234567890"
                }
            }
        },
        "generic": {
            "description": "Generic webhook - AI will parse any format",
            "example": {
                "title": "Your alert title",
                "message": "Alert description",
                "severity": "high",
                "source": "your-system"
            }
        }
    }
    
    return examples.get(source, {
        "description": f"Unknown source '{source}' - AI will attempt to parse any format",
        "example": {
            "message": "Send any JSON payload, AI will extract alert information"
        }
    })


# Test endpoint for Slack integration
@app.post("/test/slack")
async def test_slack_notification():
    """Test Slack notification integration."""
    try:
        from ..notifications.slack_sender import slack_sender
        
        success = await slack_sender.send_test_message()
        
        return {
            "message": "Slack test notification sent" if success else "Failed to send Slack notification",
            "success": success
        }
    except Exception as e:
        logger.error(f"Error testing Slack notification: error={str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


if __name__ == "__main__":
    import uvicorn
    
    uvicorn.run(
        "noc_agent.api.main:app",
        host=settings.mcp_server_host,
        port=settings.mcp_server_port,
        reload=settings.debug,
        log_level=settings.log_level.lower()
    )