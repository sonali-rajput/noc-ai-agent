"""Slack webhook adapter."""

from typing import Any, Dict, List

from ..models.alert import Alert
from .base import WebhookAdapter


class SlackWebhookAdapter(WebhookAdapter):
    """Adapter for Slack webhooks."""
    
    @property
    def source_name(self) -> str:
        return "slack"
    
    def can_handle(self, headers: Dict[str, str], payload: Dict[str, Any]) -> bool:
        """Check if this is a Slack webhook."""
        
        # Check User-Agent header
        user_agent = headers.get('user-agent', '').lower()
        if 'slack' in user_agent:
            return True
        
        # Check for Slack-specific payload structure
        if isinstance(payload, dict):
            # Slack webhooks typically have these fields
            slack_fields = ['token', 'team_id', 'channel_id', 'user_id', 'event']
            if any(field in payload for field in slack_fields):
                return True
            
            # Check for Slack event API
            if 'event' in payload and 'type' in payload:
                return True
            
            # Check for Slack slash command
            if 'command' in payload and 'response_url' in payload:
                return True
            
            # Check for Slack interactive components
            if 'payload' in payload and 'type' in payload:
                return True
        
        return False
    
    def parse_webhook(self, headers: Dict[str, str], payload: Dict[str, Any]) -> List[Alert]:
        """Parse Slack webhook into Alert objects."""
        
        alerts = []
        
        try:
            # Handle different Slack webhook types
            if 'event' in payload:
                # Event API webhook
                alert = self._parse_slack_event(payload)
                if alert:
                    alerts.append(alert)
            
            elif 'command' in payload:
                # Slash command webhook
                alert = self._parse_slack_slash_command(payload)
                if alert:
                    alerts.append(alert)
            
            elif 'payload' in payload:
                # Interactive component webhook
                alert = self._parse_slack_interactive(payload)
                if alert:
                    alerts.append(alert)
            
            else:
                # Generic Slack webhook
                alert = self._parse_generic_slack(payload)
                if alert:
                    alerts.append(alert)
        
        except Exception as e:
            self.logger.error("Error parsing Slack webhook", error=str(e))
            # Create a fallback alert
            alerts.append(self._create_fallback_alert(payload))
        
        return alerts
    
    def _parse_slack_event(self, payload: Dict[str, Any]) -> Alert:
        """Parse Slack Event API webhook."""
        
        event = payload.get('event', {})
        event_type = event.get('type', 'unknown')
        
        # Extract message content
        text = event.get('text', '')
        user = event.get('user', 'unknown')
        channel = event.get('channel', 'unknown')
        
        # Determine if this is an alert-worthy event
        alert_keywords = ['alert', 'error', 'down', 'failure', 'critical', 'urgent', 'help']
        is_alert = any(keyword in text.lower() for keyword in alert_keywords)
        
        # Determine severity based on content
        if any(word in text.lower() for word in ['critical', 'down', 'failure']):
            severity = self._extract_severity('critical')
        elif any(word in text.lower() for word in ['error', 'urgent', 'alert']):
            severity = self._extract_severity('high')
        else:
            severity = self._extract_severity('medium')
        
        title = f"Slack {event_type}: {text[:50]}..." if len(text) > 50 else f"Slack {event_type}: {text}"
        description = f"Message from user {user} in channel {channel}: {text}"
        
        source = self._create_alert_source(
            system="slack",
            component=f"channel-{channel}",
            instance=f"user-{user}"
        )
        
        labels = {
            'event_type': event_type,
            'channel': channel,
            'user': user,
            'is_alert': str(is_alert)
        }
        
        annotations = {
            'team_id': payload.get('team_id', ''),
            'event_id': event.get('event_ts', ''),
            'channel_type': event.get('channel_type', 'unknown')
        }
        
        return Alert(
            title=title,
            description=description,
            severity=severity,
            source=source,
            labels=labels,
            annotations=annotations,
            raw_data={'slack_event': payload}
        )
    
    def _parse_slack_slash_command(self, payload: Dict[str, Any]) -> Alert:
        """Parse Slack slash command webhook."""
        
        command = payload.get('command', '/unknown')
        text = payload.get('text', '')
        user_name = payload.get('user_name', 'unknown')
        channel_name = payload.get('channel_name', 'unknown')
        
        # Determine severity based on command and text
        if 'critical' in command.lower() or 'critical' in text.lower():
            severity = self._extract_severity('critical')
        elif 'alert' in command.lower() or 'urgent' in text.lower():
            severity = self._extract_severity('high')
        else:
            severity = self._extract_severity('medium')
        
        title = f"Slack Command {command}: {text[:30]}..." if len(text) > 30 else f"Slack Command {command}: {text}"
        description = f"User {user_name} executed {command} in #{channel_name}: {text}"
        
        source = self._create_alert_source(
            system="slack",
            component=f"command-{command.replace('/', '')}",
            instance=f"channel-{channel_name}"
        )
        
        labels = {
            'command': command,
            'user_name': user_name,
            'channel_name': channel_name
        }
        
        annotations = {
            'team_id': payload.get('team_id', ''),
            'channel_id': payload.get('channel_id', ''),
            'user_id': payload.get('user_id', ''),
            'response_url': payload.get('response_url', '')
        }
        
        return Alert(
            title=title,
            description=description,
            severity=severity,
            source=source,
            labels=labels,
            annotations=annotations,
            raw_data={'slack_command': payload}
        )
    
    def _parse_slack_interactive(self, payload: Dict[str, Any]) -> Alert:
        """Parse Slack interactive component webhook."""
        
        # Slack sends interactive payloads as JSON strings sometimes
        if isinstance(payload.get('payload'), str):
            import json
            try:
                interactive_payload = json.loads(payload['payload'])
            except json.JSONDecodeError:
                interactive_payload = payload
        else:
            interactive_payload = payload.get('payload', payload)
        
        action_type = interactive_payload.get('type', 'unknown')
        user = interactive_payload.get('user', {})
        user_name = user.get('name', 'unknown') if isinstance(user, dict) else str(user)
        
        # Extract action details
        actions = interactive_payload.get('actions', [])
        action_summary = ', '.join([action.get('value', 'unknown') for action in actions if isinstance(action, dict)])
        
        title = f"Slack Interactive {action_type}: {action_summary[:40]}..."
        description = f"User {user_name} interacted with Slack component: {action_summary}"
        
        source = self._create_alert_source(
            system="slack",
            component=f"interactive-{action_type}",
            instance=f"user-{user_name}"
        )
        
        labels = {
            'action_type': action_type,
            'user_name': user_name,
            'actions_count': str(len(actions))
        }
        
        annotations = {
            'callback_id': interactive_payload.get('callback_id', ''),
            'action_ts': interactive_payload.get('action_ts', ''),
            'message_ts': interactive_payload.get('message_ts', '')
        }
        
        return Alert(
            title=title,
            description=description,
            severity=self._extract_severity('info'),
            source=source,
            labels=labels,
            annotations=annotations,
            raw_data={'slack_interactive': payload}
        )
    
    def _parse_generic_slack(self, payload: Dict[str, Any]) -> Alert:
        """Parse generic Slack webhook."""
        
        # Try to extract useful information
        text = payload.get('text', str(payload))
        user = payload.get('user', payload.get('user_name', 'unknown'))
        
        title = f"Slack Notification: {text[:50]}..." if len(text) > 50 else f"Slack Notification: {text}"
        description = f"Slack webhook from user {user}: {text}"
        
        source = self._create_alert_source(
            system="slack",
            component="generic-webhook",
            instance=f"user-{user}"
        )
        
        labels = {
            'webhook_type': 'generic',
            'user': str(user)
        }
        
        annotations = {}
        for key in ['team_id', 'channel_id', 'timestamp']:
            if key in payload:
                annotations[key] = str(payload[key])
        
        return Alert(
            title=title,
            description=description,
            severity=self._extract_severity('info'),
            source=source,
            labels=labels,
            annotations=annotations,
            raw_data={'slack_generic': payload}
        )
    
    def _create_fallback_alert(self, payload: Dict[str, Any]) -> Alert:
        """Create a fallback alert when parsing fails."""
        
        return Alert(
            title="Slack Webhook - Parse Error",
            description=f"Failed to parse Slack webhook. Raw payload keys: {list(payload.keys())}",
            severity=self._extract_severity('warning'),
            source=self._create_alert_source(
                system="slack",
                component="webhook-parser",
                instance="parse-error"
            ),
            labels={'parse_error': 'true'},
            annotations={'error_type': 'webhook_parse_failure'},
            raw_data={'failed_payload': payload}
        )