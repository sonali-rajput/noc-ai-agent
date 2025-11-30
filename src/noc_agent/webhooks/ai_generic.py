"""AI-powered generic webhook adapter that can parse any webhook format."""

import json
from typing import Any, Dict, List

from langchain_core.messages import HumanMessage, SystemMessage

from ..core.config import settings
from ..models.alert import Alert, AlertSeverity, AlertSource
from .base import WebhookAdapter


class AIGenericWebhookAdapter(WebhookAdapter):
    """AI-powered adapter that can parse any webhook format automatically."""
    
    def __init__(self):
        """Initialize the AI adapter."""
        super().__init__()
        # Use a fast model for webhook parsing
        from langchain_openai import ChatOpenAI
        self.llm = ChatOpenAI(
            model="gpt-3.5-turbo",
            api_key=settings.openai_api_key,
            temperature=0.1
        )
    
    @property
    def source_name(self) -> str:
        return "ai-generic"
    
    def can_handle(self, headers: Dict[str, str], payload: Dict[str, Any]) -> bool:
        """This adapter can handle any webhook as a fallback."""
        return True  # Always can handle as fallback
    
    def parse_webhook(self, headers: Dict[str, str], payload: Dict[str, Any]) -> List[Alert]:
        """Use AI to intelligently parse any webhook format."""
        
        try:
            # Prepare data for AI analysis
            webhook_data = {
                "headers": headers,
                "payload": payload
            }
            
            # Use AI to extract alert information
            parsed_alerts = self._ai_parse_webhook(webhook_data)
            
            # Convert AI response to Alert objects
            alerts = []
            for alert_data in parsed_alerts:
                alert = self._create_alert_from_ai_data(alert_data, webhook_data)
                alerts.append(alert)
            
            return alerts
        
        except Exception as e:
            self.logger.error("Error in AI webhook parsing", error=str(e))
            # Create a fallback alert
            return [self._create_fallback_alert(headers, payload)]
    
    def _ai_parse_webhook(self, webhook_data: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Use AI to parse webhook data and extract alert information."""
        
        system_prompt = """You are an expert webhook parser that can understand any webhook format and extract alert information.

Your task is to analyze webhook data and extract structured alert information.

For each potential alert in the webhook, extract:
1. title: A clear, concise alert title
2. description: Detailed description of what happened
3. severity: One of [critical, high, medium, low, info]
4. source_system: The system that sent the webhook (infer from headers/payload)
5. source_component: The specific component/service affected
6. source_instance: Specific instance if available
7. source_environment: Environment (production, staging, etc.) - default to "production"
8. labels: Key-value pairs of relevant metadata
9. annotations: Additional contextual information
10. is_alert_worthy: Boolean - whether this actually represents an alertable condition

Be intelligent about:
- Detecting the webhook source (Grafana, Slack, PagerDuty, custom systems, etc.)
- Understanding different alert severities and states
- Extracting meaningful component and service names
- Identifying what constitutes an actual alert vs informational data
- Handling both single alerts and batch alerts

Return a JSON array of alert objects. If no alertable conditions are found, return an empty array.
Only create alerts for genuinely alertable conditions, not routine status updates."""

        # Prepare the webhook data for analysis (truncate if too large)
        webhook_json = json.dumps(webhook_data, indent=2)
        if len(webhook_json) > 8000:  # Truncate very large payloads
            webhook_json = webhook_json[:8000] + "\n... [truncated]"
        
        human_prompt = f"""Analyze this webhook and extract alert information:

```json
{webhook_json}
```

Extract structured alert data as JSON array. Example format:
```json
[
  {{
    "title": "High Memory Usage Alert",
    "description": "Memory usage exceeded 85% on web-server-01",
    "severity": "high",
    "source_system": "grafana",
    "source_component": "web-server-01",
    "source_instance": "instance-123",
    "source_environment": "production",
    "labels": {{
      "service": "web",
      "team": "platform"
    }},
    "annotations": {{
      "dashboard": "https://grafana.com/d/web",
      "runbook": "https://runbooks.com/memory"
    }},
    "is_alert_worthy": true
  }}
]
```"""

        messages = [
            SystemMessage(content=system_prompt),
            HumanMessage(content=human_prompt)
        ]
        
        try:
            response = self.llm.invoke(messages)
            
            # Parse AI response as JSON
            response_text = response.content.strip()
            
            # Extract JSON from response (handle code blocks)
            if "```json" in response_text:
                json_start = response_text.find("```json") + 7
                json_end = response_text.find("```", json_start)
                response_text = response_text[json_start:json_end].strip()
            elif "```" in response_text:
                json_start = response_text.find("```") + 3
                json_end = response_text.find("```", json_start)
                response_text = response_text[json_start:json_end].strip()
            
            # Parse JSON response
            parsed_data = json.loads(response_text)
            
            # Filter out non-alertable items
            alerts = [alert for alert in parsed_data if alert.get('is_alert_worthy', True)]
            
            self.logger.info(
                "AI webhook parsing completed",
                total_parsed=len(parsed_data),
                alertable=len(alerts)
            )
            
            return alerts
        
        except json.JSONDecodeError as e:
            self.logger.error("Failed to parse AI response as JSON", error=str(e), response=response.content[:500])
            # Fallback: create a generic alert
            return [self._create_generic_ai_alert(webhook_data)]
        
        except Exception as e:
            self.logger.error("AI parsing failed", error=str(e))
            return [self._create_generic_ai_alert(webhook_data)]
    
    def _create_alert_from_ai_data(
        self, 
        ai_data: Dict[str, Any], 
        webhook_data: Dict[str, Any]
    ) -> Alert:
        """Create an Alert object from AI-parsed data."""
        
        # Extract and validate data from AI response
        title = ai_data.get('title', 'AI-Parsed Alert')
        description = ai_data.get('description', 'Alert parsed by AI from webhook')
        
        # Parse severity
        severity_raw = ai_data.get('severity', 'medium')
        severity = self._extract_severity(severity_raw)
        
        # Create source
        source = AlertSource(
            system=ai_data.get('source_system', 'unknown'),
            component=ai_data.get('source_component', 'unknown'),
            instance=ai_data.get('source_instance'),
            region=ai_data.get('source_region'),
            environment=ai_data.get('source_environment', 'production')
        )
        
        # Extract labels and annotations
        labels = ai_data.get('labels', {})
        annotations = ai_data.get('annotations', {})
        
        # Add AI parsing metadata
        labels['parsed_by'] = 'ai'
        labels['ai_confidence'] = ai_data.get('confidence', 'medium')
        annotations['ai_parser_version'] = '1.0'
        annotations['original_source'] = source.system
        
        return Alert(
            title=title,
            description=description,
            severity=severity,
            source=source,
            labels=labels,
            annotations=annotations,
            raw_data={
                'ai_parsed': ai_data,
                'original_webhook': webhook_data
            }
        )
    
    def _create_generic_ai_alert(self, webhook_data: Dict[str, Any]) -> Dict[str, Any]:
        """Create a generic alert when AI parsing fails."""
        
        headers = webhook_data.get('headers', {})
        payload = webhook_data.get('payload', {})
        
        # Try to infer source from headers
        user_agent = headers.get('user-agent', '').lower()
        source_system = 'unknown'
        
        if 'grafana' in user_agent:
            source_system = 'grafana'
        elif 'slack' in user_agent:
            source_system = 'slack'
        elif 'pagerduty' in user_agent:
            source_system = 'pagerduty'
        elif 'github' in user_agent:
            source_system = 'github'
        elif 'gitlab' in user_agent:
            source_system = 'gitlab'
        
        # Try to extract meaningful data from payload
        title = "Unknown Webhook Alert"
        description = "Webhook received but could not be parsed by AI"
        
        if isinstance(payload, dict):
            # Look for common title fields
            for title_field in ['title', 'name', 'summary', 'subject', 'message']:
                if title_field in payload and payload[title_field]:
                    title = f"{source_system.title()} Alert: {str(payload[title_field])[:50]}"
                    break
            
            # Look for common description fields
            for desc_field in ['description', 'message', 'body', 'text', 'details']:
                if desc_field in payload and payload[desc_field]:
                    description = str(payload[desc_field])[:200]
                    break
        
        return {
            'title': title,
            'description': description,
            'severity': 'medium',
            'source_system': source_system,
            'source_component': 'webhook-parser',
            'source_instance': 'ai-fallback',
            'source_environment': 'production',
            'labels': {
                'ai_parse_failed': 'true',
                'webhook_type': 'unknown'
            },
            'annotations': {
                'parse_error': 'AI parsing failed, using fallback',
                'payload_keys': json.dumps(list(payload.keys()) if isinstance(payload, dict) else [])
            },
            'is_alert_worthy': True
        }
    
    def _create_fallback_alert(
        self, 
        headers: Dict[str, str], 
        payload: Dict[str, Any]
    ) -> Alert:
        """Create a fallback alert when everything fails."""
        
        return Alert(
            title="Webhook Processing Error",
            description="Failed to process webhook with AI parser",
            severity=AlertSeverity.MEDIUM,
            source=AlertSource(
                system="webhook-parser",
                component="ai-generic",
                instance="error",
                environment="production"
            ),
            labels={
                'parse_error': 'true',
                'parser_type': 'ai-generic'
            },
            annotations={
                'error_type': 'complete_parse_failure',
                'user_agent': headers.get('user-agent', 'unknown'),
                'content_type': headers.get('content-type', 'unknown')
            },
            raw_data={
                'headers': headers,
                'payload': payload
            }
        )