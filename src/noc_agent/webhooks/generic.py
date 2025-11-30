"""Simple generic webhook adapter as ultimate fallback."""

from typing import Any, Dict, List

from ..models.alert import Alert, AlertSeverity, AlertSource
from .base import WebhookAdapter


class GenericWebhookAdapter(WebhookAdapter):
    """Simple generic adapter for unknown webhook formats (ultimate fallback)."""
    
    @property
    def source_name(self) -> str:
        return "generic"
    
    def can_handle(self, headers: Dict[str, str], payload: Dict[str, Any]) -> bool:
        """This adapter can always handle any webhook as the ultimate fallback."""
        return True
    
    def parse_webhook(self, headers: Dict[str, str], payload: Dict[str, Any]) -> List[Alert]:
        """Parse unknown webhook format with basic heuristics."""
        
        try:
            # Basic parsing with simple heuristics
            title, description = self._extract_basic_info(payload)
            severity = self._guess_severity(payload)
            source_system = self._guess_source_system(headers)
            
            source = AlertSource(
                system=source_system,
                component="webhook",
                instance="generic-parser",
                environment="production"
            )
            
            labels = {
                'webhook_type': 'generic',
                'parser': 'heuristic'
            }
            
            annotations = {
                'user_agent': headers.get('user-agent', 'unknown'),
                'content_type': headers.get('content-type', 'unknown'),
                'payload_size': str(len(str(payload)))
            }
            
            alert = Alert(
                title=title,
                description=description,
                severity=severity,
                source=source,
                labels=labels,
                annotations=annotations,
                raw_data={
                    'headers': headers,
                    'payload': payload
                }
            )
            
            return [alert]
        
        except Exception as e:
            self.logger.error("Generic webhook parsing failed", error=str(e))
            
            # Create minimal fallback alert
            return [Alert(
                title="Webhook Received",
                description="Unknown webhook format received",
                severity=AlertSeverity.INFO,
                source=AlertSource(
                    system="unknown",
                    component="webhook",
                    instance="parser-error",
                    environment="production"
                ),
                labels={'parse_error': 'true'},
                annotations={'error': str(e)},
                raw_data={'headers': headers, 'payload': payload}
            )]
    
    def _extract_basic_info(self, payload: Dict[str, Any]) -> tuple[str, str]:
        """Extract basic title and description using heuristics."""
        
        title = "Generic Webhook Alert"
        description = "Webhook notification received"
        
        if not isinstance(payload, dict):
            return title, f"Non-dict payload: {str(payload)[:100]}"
        
        # Common title fields
        title_fields = ['title', 'name', 'summary', 'subject', 'alert', 'message']
        for field in title_fields:
            if field in payload and payload[field]:
                title = f"Webhook: {str(payload[field])[:50]}"
                break
        
        # Common description fields
        desc_fields = ['description', 'message', 'body', 'text', 'details', 'content']
        for field in desc_fields:
            if field in payload and payload[field]:
                description = str(payload[field])[:200]
                break
        
        # If no description found, summarize payload
        if description == "Webhook notification received":
            keys = list(payload.keys())[:5]  # First 5 keys
            description = f"Webhook with fields: {', '.join(keys)}"
        
        return title, description
    
    def _guess_severity(self, payload: Dict[str, Any]) -> AlertSeverity:
        """Guess severity based on payload content."""
        
        if not isinstance(payload, dict):
            return AlertSeverity.INFO
        
        payload_str = str(payload).lower()
        
        # Critical indicators
        critical_words = ['critical', 'emergency', 'fatal', 'down', 'outage', 'failure']
        if any(word in payload_str for word in critical_words):
            return AlertSeverity.CRITICAL
        
        # High severity indicators
        high_words = ['error', 'alert', 'warning', 'problem', 'issue', 'urgent']
        if any(word in payload_str for word in high_words):
            return AlertSeverity.HIGH
        
        # Medium severity indicators
        medium_words = ['warn', 'caution', 'notice', 'anomaly']
        if any(word in payload_str for word in medium_words):
            return AlertSeverity.MEDIUM
        
        # Default to info for unknown webhooks
        return AlertSeverity.INFO
    
    def _guess_source_system(self, headers: Dict[str, str]) -> str:
        """Guess source system from headers."""
        
        user_agent = headers.get('user-agent', '').lower()
        
        # Common systems
        if 'grafana' in user_agent:
            return 'grafana'
        elif 'slack' in user_agent:
            return 'slack'
        elif 'pagerduty' in user_agent:
            return 'pagerduty'
        elif 'github' in user_agent:
            return 'github'
        elif 'gitlab' in user_agent:
            return 'gitlab'
        elif 'jenkins' in user_agent:
            return 'jenkins'
        elif 'prometheus' in user_agent:
            return 'prometheus'
        
        return 'unknown'