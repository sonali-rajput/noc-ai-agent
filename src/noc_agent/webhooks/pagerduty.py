"""PagerDuty webhook adapter."""

from typing import Any, Dict, List

from ..models.alert import Alert
from .base import WebhookAdapter


class PagerDutyWebhookAdapter(WebhookAdapter):
    """Adapter for PagerDuty webhooks."""
    
    @property
    def source_name(self) -> str:
        return "pagerduty"
    
    def can_handle(self, headers: Dict[str, str], payload: Dict[str, Any]) -> bool:
        """Check if this is a PagerDuty webhook."""
        
        # Check User-Agent header
        user_agent = headers.get('user-agent', '').lower()
        if 'pagerduty' in user_agent:
            return True
        
        # Check for PagerDuty-specific payload structure
        if isinstance(payload, dict):
            # PagerDuty webhooks typically have these fields
            pd_fields = ['messages', 'incident', 'service', 'event_type']
            if any(field in payload for field in pd_fields):
                return True
            
            # Check for PagerDuty v2 webhook format
            if 'event' in payload and 'incident' in payload.get('event', {}):
                return True
            
            # Check for PagerDuty v3 webhook format
            if 'messages' in payload and isinstance(payload['messages'], list):
                for message in payload['messages']:
                    if isinstance(message, dict) and 'incident' in message:
                        return True
        
        return False
    
    def parse_webhook(self, headers: Dict[str, str], payload: Dict[str, Any]) -> List[Alert]:
        """Parse PagerDuty webhook into Alert objects."""
        
        alerts = []
        
        try:
            # Handle PagerDuty v3 format (multiple messages)
            if 'messages' in payload and isinstance(payload['messages'], list):
                for message in payload['messages']:
                    if isinstance(message, dict):
                        alert = self._parse_pagerduty_message(message)
                        if alert:
                            alerts.append(alert)
            
            # Handle PagerDuty v2 format (single event)
            elif 'event' in payload:
                alert = self._parse_pagerduty_event(payload)
                if alert:
                    alerts.append(alert)
            
            # Handle direct incident format
            elif 'incident' in payload:
                alert = self._parse_pagerduty_incident(payload)
                if alert:
                    alerts.append(alert)
            
            else:
                # Generic PagerDuty webhook
                alert = self._parse_generic_pagerduty(payload)
                if alert:
                    alerts.append(alert)
        
        except Exception as e:
            self.logger.error("Error parsing PagerDuty webhook", error=str(e))
            # Create a fallback alert
            alerts.append(self._create_fallback_alert(payload))
        
        return alerts
    
    def _parse_pagerduty_message(self, message: Dict[str, Any]) -> Alert:
        """Parse individual PagerDuty message."""
        
        incident = message.get('incident', {})
        event_type = message.get('event', 'unknown')
        
        # Extract incident details
        title = incident.get('title') or incident.get('summary', 'PagerDuty Incident')
        description = incident.get('description') or f"PagerDuty {event_type} event"
        
        # Map PagerDuty urgency/priority to severity
        urgency = incident.get('urgency', 'low')
        priority = incident.get('priority', {})
        priority_name = priority.get('name', 'P3') if isinstance(priority, dict) else str(priority)
        
        # Determine severity
        if urgency == 'high' or priority_name in ['P1', 'P2']:
            severity = self._extract_severity('critical')
        elif urgency == 'medium' or priority_name == 'P3':
            severity = self._extract_severity('high')
        else:
            severity = self._extract_severity('medium')
        
        # Extract service information
        service = incident.get('service', {})
        service_name = service.get('name', 'unknown') if isinstance(service, dict) else str(service)
        
        # Extract assignment information
        assignments = incident.get('assignments', [])
        assigned_to = []
        if assignments:
            for assignment in assignments:
                if isinstance(assignment, dict):
                    assignee = assignment.get('assignee', {})
                    if isinstance(assignee, dict):
                        assigned_to.append(assignee.get('name', 'unknown'))
        
        source = self._create_alert_source(
            system="pagerduty",
            component=service_name,
            instance=incident.get('incident_number', incident.get('id', 'unknown'))
        )
        
        labels = {
            'event_type': event_type,
            'urgency': urgency,
            'priority': priority_name,
            'service': service_name,
            'status': incident.get('status', 'unknown')
        }
        
        if assigned_to:
            labels['assigned_to'] = ', '.join(assigned_to)
        
        annotations = {
            'incident_id': incident.get('id', ''),
            'incident_number': str(incident.get('incident_number', '')),
            'html_url': incident.get('html_url', ''),
            'created_at': incident.get('created_at', ''),
            'updated_at': incident.get('updated_at', '')
        }
        
        # Add escalation policy info
        escalation_policy = incident.get('escalation_policy', {})
        if isinstance(escalation_policy, dict):
            annotations['escalation_policy'] = escalation_policy.get('name', '')
        
        return Alert(
            title=title,
            description=description,
            severity=severity,
            source=source,
            labels=labels,
            annotations=annotations,
            raw_data={'pagerduty_message': message}
        )
    
    def _parse_pagerduty_event(self, payload: Dict[str, Any]) -> Alert:
        """Parse PagerDuty v2 event format."""
        
        event = payload.get('event', {})
        incident = event.get('incident', {})
        
        event_type = event.get('event_type', 'unknown')
        title = incident.get('title', 'PagerDuty Event')
        description = f"PagerDuty {event_type}: {incident.get('description', 'No description')}"
        
        # Extract service
        service = incident.get('service', {})
        service_name = service.get('summary', 'unknown') if isinstance(service, dict) else str(service)
        
        source = self._create_alert_source(
            system="pagerduty",
            component=service_name,
            instance=incident.get('incident_number', 'unknown')
        )
        
        # Determine severity based on event type and incident details
        if event_type in ['incident.triggered', 'incident.acknowledge']:
            severity = self._extract_severity('high')
        elif event_type == 'incident.resolved':
            severity = self._extract_severity('info')
        else:
            severity = self._extract_severity('medium')
        
        labels = {
            'event_type': event_type,
            'service': service_name,
            'status': incident.get('status', 'unknown')
        }
        
        annotations = {
            'incident_id': incident.get('id', ''),
            'html_url': incident.get('html_url', ''),
            'webhook_id': payload.get('id', ''),
            'created_on': payload.get('created_on', '')
        }
        
        return Alert(
            title=title,
            description=description,
            severity=severity,
            source=source,
            labels=labels,
            annotations=annotations,
            raw_data={'pagerduty_event': payload}
        )
    
    def _parse_pagerduty_incident(self, payload: Dict[str, Any]) -> Alert:
        """Parse direct PagerDuty incident format."""
        
        incident = payload.get('incident', payload)
        
        title = incident.get('title', 'PagerDuty Incident')
        description = incident.get('description', 'PagerDuty incident notification')
        
        # Extract service
        service = incident.get('service', {})
        service_name = service.get('name', 'unknown') if isinstance(service, dict) else str(service)
        
        source = self._create_alert_source(
            system="pagerduty",
            component=service_name,
            instance=incident.get('incident_number', 'unknown')
        )
        
        severity = self._extract_severity(incident.get('urgency', 'medium'))
        
        labels = {
            'service': service_name,
            'status': incident.get('status', 'unknown'),
            'urgency': incident.get('urgency', 'unknown')
        }
        
        annotations = {
            'incident_id': incident.get('id', ''),
            'incident_number': str(incident.get('incident_number', '')),
            'html_url': incident.get('html_url', '')
        }
        
        return Alert(
            title=title,
            description=description,
            severity=severity,
            source=source,
            labels=labels,
            annotations=annotations,
            raw_data={'pagerduty_incident': payload}
        )
    
    def _parse_generic_pagerduty(self, payload: Dict[str, Any]) -> Alert:
        """Parse generic PagerDuty webhook."""
        
        title = "PagerDuty Notification"
        description = f"Generic PagerDuty webhook: {str(payload)[:100]}..."
        
        source = self._create_alert_source(
            system="pagerduty",
            component="generic-webhook",
            instance="unknown"
        )
        
        labels = {
            'webhook_type': 'generic'
        }
        
        annotations = {}
        for key in ['id', 'created_on', 'type']:
            if key in payload:
                annotations[key] = str(payload[key])
        
        return Alert(
            title=title,
            description=description,
            severity=self._extract_severity('info'),
            source=source,
            labels=labels,
            annotations=annotations,
            raw_data={'pagerduty_generic': payload}
        )
    
    def _create_fallback_alert(self, payload: Dict[str, Any]) -> Alert:
        """Create a fallback alert when parsing fails."""
        
        return Alert(
            title="PagerDuty Webhook - Parse Error",
            description=f"Failed to parse PagerDuty webhook. Raw payload keys: {list(payload.keys())}",
            severity=self._extract_severity('warning'),
            source=self._create_alert_source(
                system="pagerduty",
                component="webhook-parser",
                instance="parse-error"
            ),
            labels={'parse_error': 'true'},
            annotations={'error_type': 'webhook_parse_failure'},
            raw_data={'failed_payload': payload}
        )