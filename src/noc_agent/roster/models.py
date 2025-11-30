"""Models for developer roster and team management."""

from datetime import datetime, time
from enum import Enum
from typing import Any, Dict, List, Optional, Set
from uuid import UUID, uuid4

from pydantic import BaseModel, Field


class ContactMethod(str, Enum):
    """Contact methods for developers."""
    PHONE = "phone"
    SMS = "sms"
    EMAIL = "email"
    SLACK = "slack"
    TEAMS = "teams"
    PAGERDUTY = "pagerduty"


class DeveloperStatus(str, Enum):
    """Developer availability status."""
    AVAILABLE = "available"
    ON_CALL = "on_call"
    BUSY = "busy"
    OFF_DUTY = "off_duty"
    VACATION = "vacation"
    SICK_LEAVE = "sick_leave"


class AlertType(str, Enum):
    """Types of alerts for routing."""
    INFRASTRUCTURE = "infrastructure"
    APPLICATION = "application"
    DATABASE = "database"
    SECURITY = "security"
    NETWORK = "network"
    MONITORING = "monitoring"


class Skill(BaseModel):
    """Developer skill with proficiency level."""
    name: str
    proficiency: int = Field(ge=1, le=10)  # 1-10 scale
    years_experience: float = Field(ge=0)


class ContactInfo(BaseModel):
    """Contact information for a developer."""
    method: ContactMethod
    value: str  # phone number, email, slack handle, etc.
    priority: int = Field(ge=1, le=10)  # 1 = highest priority
    is_primary: bool = False


class Developer(BaseModel):
    """Developer/Engineer model."""
    id: UUID = Field(default_factory=uuid4)
    name: str
    email: str
    username: str
    employee_id: Optional[str] = None
    
    # Contact information
    contact_methods: List[ContactInfo] = Field(default_factory=list)
    
    # Skills and expertise
    skills: List[Skill] = Field(default_factory=list)
    primary_languages: List[str] = Field(default_factory=list)
    specializations: List[str] = Field(default_factory=list)
    
    # Availability
    status: DeveloperStatus = DeveloperStatus.AVAILABLE
    timezone: str = "UTC"
    working_hours_start: time = time(9, 0)  # 9 AM
    working_hours_end: time = time(17, 0)   # 5 PM
    
    # Service ownership
    owned_services: Set[str] = Field(default_factory=set)
    backup_services: Set[str] = Field(default_factory=set)
    
    # Experience
    seniority_level: str = "mid"  # junior, mid, senior, lead, principal
    years_at_company: float = Field(ge=0)
    
    # Escalation
    manager_id: Optional[UUID] = None
    escalation_priority: int = Field(ge=1, le=10)  # Lower number = higher priority
    
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)


class Team(BaseModel):
    """Team/Squad model."""
    id: UUID = Field(default_factory=uuid4)
    name: str
    description: str
    
    # Team members
    lead_id: UUID
    members: Set[UUID] = Field(default_factory=set)
    
    # Responsibilities
    owned_services: Set[str] = Field(default_factory=set)
    alert_types: Set[AlertType] = Field(default_factory=set)
    technologies: Set[str] = Field(default_factory=set)
    
    # On-call rotation
    on_call_rotation: List[UUID] = Field(default_factory=list)
    current_on_call: Optional[UUID] = None
    backup_on_call: Optional[UUID] = None
    
    # Escalation
    escalation_order: List[UUID] = Field(default_factory=list)
    
    # Contact
    team_slack_channel: Optional[str] = None
    team_email: Optional[str] = None
    
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)


class ServiceOwnership(BaseModel):
    """Service ownership mapping."""
    service_name: str
    service_type: str  # microservice, monolith, library, infrastructure
    
    # Ownership
    primary_team_id: UUID
    backup_team_id: Optional[UUID] = None
    primary_owner_id: UUID
    backup_owners: List[UUID] = Field(default_factory=list)
    
    # Technical details
    tech_stack: List[str] = Field(default_factory=list)
    repositories: List[str] = Field(default_factory=list)
    deployment_environments: List[str] = Field(default_factory=list)
    
    # Alert routing
    alert_keywords: List[str] = Field(default_factory=list)
    log_patterns: List[str] = Field(default_factory=list)
    error_patterns: List[str] = Field(default_factory=list)
    
    # SLA
    response_time_minutes: int = 15
    resolution_time_hours: int = 4
    
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)


class OnCallSchedule(BaseModel):
    """On-call schedule entry."""
    id: UUID = Field(default_factory=uuid4)
    team_id: UUID
    developer_id: UUID
    
    start_time: datetime
    end_time: datetime
    
    is_primary: bool = True
    schedule_type: str = "weekly"  # weekly, weekend, holiday
    
    created_at: datetime = Field(default_factory=datetime.utcnow)


class EscalationPolicy(BaseModel):
    """Escalation policy for teams."""
    id: UUID = Field(default_factory=uuid4)
    name: str
    team_id: UUID
    
    # Escalation levels
    levels: List[Dict[str, Any]] = Field(default_factory=list)
    
    # Timing
    initial_timeout_minutes: int = 5
    escalation_timeout_minutes: int = 15
    max_escalations: int = 3
    
    # Conditions
    applies_to_alert_types: Set[AlertType] = Field(default_factory=set)
    applies_to_severities: Set[str] = Field(default_factory=set)
    
    created_at: datetime = Field(default_factory=datetime.utcnow)