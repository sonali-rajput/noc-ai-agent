"""Alert data models."""

from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional
from uuid import UUID, uuid4

from pydantic import BaseModel, Field


class AlertSeverity(str, Enum):
    """Alert severity levels."""
    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"
    INFO = "info"


class AlertStatus(str, Enum):
    """Alert processing status."""
    RECEIVED = "received"
    FILTERING = "filtering"
    EVALUATING = "evaluating"
    ANALYZING = "analyzing"
    TRIAGING = "triaging"
    NOTIFYING = "notifying"
    RESOLVED = "resolved"
    CLOSED = "closed"
    SUPPRESSED = "suppressed"


class AlertSource(BaseModel):
    """Alert source information."""
    system: str
    component: str
    instance: Optional[str] = None
    region: Optional[str] = None
    environment: str = "production"


class Alert(BaseModel):
    """Core alert model."""
    id: UUID = Field(default_factory=uuid4)
    title: str
    description: str
    severity: AlertSeverity
    status: AlertStatus = AlertStatus.RECEIVED
    source: AlertSource
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    labels: Dict[str, str] = Field(default_factory=dict)
    annotations: Dict[str, str] = Field(default_factory=dict)
    raw_data: Dict[str, Any] = Field(default_factory=dict)
    
    # Processing metadata
    agent_processing_log: List[Dict[str, Any]] = Field(default_factory=list)
    enrichment_data: Dict[str, Any] = Field(default_factory=dict)
    root_cause_analysis: Optional[Dict[str, Any]] = None
    triage_result: Optional[Dict[str, Any]] = None
    
    # Timing
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
    resolved_at: Optional[datetime] = None


class AlertFilter(BaseModel):
    """Alert filtering criteria."""
    severity_threshold: AlertSeverity = AlertSeverity.LOW
    source_filters: List[str] = Field(default_factory=list)
    keyword_filters: List[str] = Field(default_factory=list)
    time_window_minutes: int = 5
    dedupe_enabled: bool = True


class ProcessingResult(BaseModel):
    """Result of agent processing."""
    agent_name: str
    success: bool
    data: Dict[str, Any] = Field(default_factory=dict)
    error: Optional[str] = None
    processing_time: float
    timestamp: datetime = Field(default_factory=datetime.utcnow)


class AgentHandoff(BaseModel):
    """Agent handoff information."""
    from_agent: str
    to_agent: str
    context: Dict[str, Any] = Field(default_factory=dict)
    reason: str
    timestamp: datetime = Field(default_factory=datetime.utcnow)