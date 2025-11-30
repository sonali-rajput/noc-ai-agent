"""Mock PagerDuty/OpsGenie caller system."""

import asyncio
from datetime import datetime
from enum import Enum
from typing import Dict, List, Optional, Any
from uuid import UUID, uuid4

from pydantic import BaseModel, Field

from ..core.logging import LoggerMixin
from ..roster.models import Developer, Team, ContactMethod
from ..roster.roster_manager import RosterManager


class CallStatus(str, Enum):
    """Status of a call attempt."""
    PENDING = "pending"
    CALLING = "calling"
    ANSWERED = "answered"
    NO_ANSWER = "no_answer"
    BUSY = "busy"
    FAILED = "failed"
    ACKNOWLEDGED = "acknowledged"


class NotificationType(str, Enum):
    """Type of notification."""
    PHONE_CALL = "phone_call"
    SMS = "sms"
    EMAIL = "email"
    SLACK = "slack"
    TEAMS = "teams"
    WEBHOOK = "webhook"


class CallAttempt(BaseModel):
    """Record of a call attempt."""
    id: UUID = Field(default_factory=uuid4)
    developer_id: UUID
    developer_name: str
    contact_method: ContactMethod
    contact_value: str
    
    status: CallStatus = CallStatus.PENDING
    notification_type: NotificationType
    
    # Timing
    initiated_at: datetime = Field(default_factory=datetime.utcnow)
    answered_at: Optional[datetime] = None
    acknowledged_at: Optional[datetime] = None
    
    # Details
    alert_id: str
    alert_title: str
    alert_severity: str
    
    # Response
    response_time_seconds: Optional[float] = None
    acknowledgment_message: Optional[str] = None
    
    # Retry info
    attempt_number: int = 1
    max_attempts: int = 3
    
    created_at: datetime = Field(default_factory=datetime.utcnow)


class EscalationRecord(BaseModel):
    """Record of escalation process."""
    id: UUID = Field(default_factory=uuid4)
    alert_id: str
    alert_title: str
    
    escalation_level: int = 1
    max_escalation_level: int = 3
    
    current_assignee_id: UUID
    current_assignee_name: str
    escalation_reason: str
    
    call_attempts: List[CallAttempt] = Field(default_factory=list)
    
    started_at: datetime = Field(default_factory=datetime.utcnow)
    completed_at: Optional[datetime] = None
    acknowledged_at: Optional[datetime] = None
    
    is_resolved: bool = False


class MockCaller(LoggerMixin):
    """Mock calling system that simulates PagerDuty/OpsGenie functionality."""
    
    def __init__(self, roster_manager: RosterManager):
        """Initialize the mock caller."""
        self.roster_manager = roster_manager
        self.active_escalations: Dict[str, EscalationRecord] = {}
        self.call_history: List[CallAttempt] = []
        
        # Mock response probabilities (for simulation)
        self.response_probabilities = {
            "answered": 0.7,      # 70% chance of answering
            "no_answer": 0.2,     # 20% chance of no answer
            "busy": 0.1           # 10% chance of busy
        }
    
    async def initiate_incident_call(
        self, 
        alert_id: str,
        alert_title: str,
        alert_severity: str,
        routing_decision: Dict[str, Any]
    ) -> EscalationRecord:
        """Initiate incident calling and escalation process."""
        
        self.logger.info(
            "Initiating incident call",
            alert_id=alert_id,
            alert_title=alert_title,
            routing_decision=routing_decision
        )
        
        # Get primary developer
        primary_dev_id = routing_decision.get("primary_developer_id")
        primary_dev_name = routing_decision.get("primary_developer_name", "Unknown")
        
        if not primary_dev_id:
            raise ValueError("No primary developer specified in routing decision")
        
        # Create escalation record
        escalation = EscalationRecord(
            alert_id=alert_id,
            alert_title=alert_title,
            current_assignee_id=UUID(primary_dev_id),
            current_assignee_name=primary_dev_name,
            escalation_reason="Initial incident assignment"
        )
        
        self.active_escalations[alert_id] = escalation
        
        # Start calling process
        await self._attempt_contact(escalation, UUID(primary_dev_id), alert_severity)
        
        return escalation
    
    async def _attempt_contact(
        self, 
        escalation: EscalationRecord, 
        developer_id: UUID,
        alert_severity: str
    ) -> CallAttempt:
        """Attempt to contact a developer."""
        
        developer = self.roster_manager.get_developer(developer_id)
        if not developer:
            raise ValueError(f"Developer {developer_id} not found")
        
        # Determine contact method based on severity and preferences
        contact_method, contact_value = self._get_best_contact_method(developer, alert_severity)
        
        # Create call attempt
        call_attempt = CallAttempt(
            developer_id=developer_id,
            developer_name=developer.name,
            contact_method=contact_method,
            contact_value=contact_value,
            notification_type=self._contact_method_to_notification_type(contact_method),
            alert_id=escalation.alert_id,
            alert_title=escalation.alert_title,
            alert_severity=alert_severity
        )
        
        escalation.call_attempts.append(call_attempt)
        self.call_history.append(call_attempt)
        
        # Simulate the call
        await self._simulate_call_attempt(call_attempt)
        
        self.logger.info(
            "Contact attempt completed",
            developer=developer.name,
            method=contact_method,
            status=call_attempt.status,
            response_time=call_attempt.response_time_seconds
        )
        
        # Handle response
        if call_attempt.status == CallStatus.ACKNOWLEDGED:
            escalation.acknowledged_at = datetime.utcnow()
            escalation.is_resolved = True
            self.logger.info(
                "Incident acknowledged",
                alert_id=escalation.alert_id,
                developer=developer.name
            )
        elif call_attempt.status in [CallStatus.NO_ANSWER, CallStatus.BUSY, CallStatus.FAILED]:
            # Start escalation process
            await self._handle_escalation(escalation, alert_severity)
        
        return call_attempt
    
    def _get_best_contact_method(self, developer: Developer, alert_severity: str) -> tuple[ContactMethod, str]:
        """Get the best contact method for the developer based on severity."""
        
        if not developer.contact_methods:
            return ContactMethod.EMAIL, developer.email
        
        # For critical alerts, prefer phone calls
        if alert_severity.lower() == "critical":
            for contact in sorted(developer.contact_methods, key=lambda x: x.priority):
                if contact.method == ContactMethod.PHONE:
                    return contact.method, contact.value
        
        # Use primary contact method
        primary_contact = next(
            (c for c in developer.contact_methods if c.is_primary),
            developer.contact_methods[0]
        )
        
        return primary_contact.method, primary_contact.value
    
    def _contact_method_to_notification_type(self, contact_method: ContactMethod) -> NotificationType:
        """Convert contact method to notification type."""
        mapping = {
            ContactMethod.PHONE: NotificationType.PHONE_CALL,
            ContactMethod.SMS: NotificationType.SMS,
            ContactMethod.EMAIL: NotificationType.EMAIL,
            ContactMethod.SLACK: NotificationType.SLACK,
            ContactMethod.TEAMS: NotificationType.TEAMS,
            ContactMethod.PAGERDUTY: NotificationType.WEBHOOK
        }
        return mapping.get(contact_method, NotificationType.EMAIL)
    
    async def _simulate_call_attempt(self, call_attempt: CallAttempt):
        """Simulate a call attempt with realistic timing and responses."""
        
        call_attempt.status = CallStatus.CALLING
        
        # Simulate call duration
        if call_attempt.notification_type == NotificationType.PHONE_CALL:
            # Phone calls take 10-30 seconds
            call_duration = __import__('random').uniform(10, 30)
            await asyncio.sleep(0.1)  # Shortened for demo
        else:
            # Other notifications are faster
            call_duration = __import__('random').uniform(2, 8)
            await asyncio.sleep(0.05)  # Shortened for demo
        
        # Simulate response based on probabilities
        import random
        response_rand = random.random()
        
        if response_rand < self.response_probabilities["answered"]:
            call_attempt.status = CallStatus.ANSWERED
            call_attempt.answered_at = datetime.utcnow()
            
            # Simulate acknowledgment (80% chance if answered)
            if random.random() < 0.8:
                call_attempt.status = CallStatus.ACKNOWLEDGED
                call_attempt.acknowledged_at = datetime.utcnow()
                call_attempt.acknowledgment_message = self._generate_acknowledgment_message()
                
        elif response_rand < self.response_probabilities["answered"] + self.response_probabilities["no_answer"]:
            call_attempt.status = CallStatus.NO_ANSWER
        else:
            call_attempt.status = CallStatus.BUSY
        
        call_attempt.response_time_seconds = call_duration
    
    def _generate_acknowledgment_message(self) -> str:
        """Generate a realistic acknowledgment message."""
        messages = [
            "I'll look into this right away",
            "Investigating the issue now",
            "On it - checking the service status",
            "Acknowledged - starting investigation",
            "Got it - will update in 10 minutes",
            "Reviewing the logs now",
            "Checking the monitoring dashboard"
        ]
        return __import__('random').choice(messages)
    
    async def _handle_escalation(self, escalation: EscalationRecord, alert_severity: str):
        """Handle escalation to next level."""
        
        escalation.escalation_level += 1
        
        if escalation.escalation_level > escalation.max_escalation_level:
            self.logger.error(
                "Maximum escalation level reached",
                alert_id=escalation.alert_id,
                level=escalation.escalation_level
            )
            return
        
        # Get escalation path
        escalation_target = await self._get_escalation_target(escalation)
        
        if escalation_target:
            escalation.current_assignee_id = escalation_target["developer_id"]
            escalation.current_assignee_name = escalation_target["developer_name"]
            escalation.escalation_reason = f"Level {escalation.escalation_level - 1} no response"
            
            self.logger.info(
                "Escalating to next level",
                alert_id=escalation.alert_id,
                level=escalation.escalation_level,
                target=escalation_target["developer_name"]
            )
            
            # Wait a moment then try next contact
            await asyncio.sleep(0.1)  # Shortened for demo
            await self._attempt_contact(escalation, escalation_target["developer_id"], alert_severity)
    
    async def _get_escalation_target(self, escalation: EscalationRecord) -> Optional[Dict[str, Any]]:
        """Get next escalation target."""
        
        # Find team for current assignee
        current_dev = self.roster_manager.get_developer(escalation.current_assignee_id)
        if not current_dev:
            return None
        
        # Find team that contains this developer
        team = None
        for t in self.roster_manager.teams.values():
            if current_dev.id in t.members:
                team = t
                break
        
        if not team:
            return None
        
        # Escalation logic:
        # Level 2: Team lead
        # Level 3: Backup on-call
        # Level 4: All team members
        
        if escalation.escalation_level == 2:
            # Escalate to team lead
            if team.lead_id != current_dev.id:
                lead = self.roster_manager.get_developer(team.lead_id)
                if lead:
                    return {
                        "developer_id": lead.id,
                        "developer_name": lead.name,
                        "escalation_reason": "Team lead escalation"
                    }
        
        elif escalation.escalation_level == 3:
            # Escalate to backup on-call
            if team.backup_on_call and team.backup_on_call != current_dev.id:
                backup = self.roster_manager.get_developer(team.backup_on_call)
                if backup:
                    return {
                        "developer_id": backup.id,
                        "developer_name": backup.name,
                        "escalation_reason": "Backup on-call escalation"
                    }
        
        return None
    
    def get_escalation_status(self, alert_id: str) -> Optional[EscalationRecord]:
        """Get current escalation status for an alert."""
        return self.active_escalations.get(alert_id)
    
    def get_call_history(self, developer_id: Optional[UUID] = None) -> List[CallAttempt]:
        """Get call history, optionally filtered by developer."""
        if developer_id:
            return [call for call in self.call_history if call.developer_id == developer_id]
        return self.call_history
    
    def acknowledge_incident(self, alert_id: str, developer_id: UUID, message: str = "") -> bool:
        """Manually acknowledge an incident."""
        escalation = self.active_escalations.get(alert_id)
        if not escalation:
            return False
        
        escalation.acknowledged_at = datetime.utcnow()
        escalation.is_resolved = True
        
        # Update the latest call attempt
        if escalation.call_attempts:
            latest_call = escalation.call_attempts[-1]
            latest_call.status = CallStatus.ACKNOWLEDGED
            latest_call.acknowledged_at = datetime.utcnow()
            latest_call.acknowledgment_message = message or "Manually acknowledged"
        
        self.logger.info(
            "Incident manually acknowledged",
            alert_id=alert_id,
            developer_id=str(developer_id)
        )
        
        return True
    
    def get_statistics(self) -> Dict[str, Any]:
        """Get calling statistics."""
        total_calls = len(self.call_history)
        if total_calls == 0:
            return {"total_calls": 0}
        
        answered = len([c for c in self.call_history if c.status == CallStatus.ANSWERED])
        acknowledged = len([c for c in self.call_history if c.status == CallStatus.ACKNOWLEDGED])
        no_answer = len([c for c in self.call_history if c.status == CallStatus.NO_ANSWER])
        
        avg_response_time = sum(
            c.response_time_seconds for c in self.call_history 
            if c.response_time_seconds
        ) / total_calls if total_calls > 0 else 0
        
        return {
            "total_calls": total_calls,
            "answer_rate": answered / total_calls if total_calls > 0 else 0,
            "acknowledgment_rate": acknowledged / total_calls if total_calls > 0 else 0,
            "no_answer_rate": no_answer / total_calls if total_calls > 0 else 0,
            "average_response_time_seconds": avg_response_time,
            "active_escalations": len(self.active_escalations)
        }