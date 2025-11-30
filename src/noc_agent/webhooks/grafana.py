"""Grafana webhook adapter."""

from typing import Any, Dict, List

from ..models.alert import Alert
from .base import WebhookAdapter


class GrafanaWebhookAdapter(WebhookAdapter):
    """Adapter for Grafana webhooks."""
    
    @property
    def source_name(self) -> str:
        return "grafana"
    
    def can_handle(self, headers: Dict[str, str], payload: Dict[str, Any]) -> bool:
        """Check if this is a Grafana webhook."""
        
        # Check User-Agent header
        user_agent = headers.get('user-agent', '').lower()
        if 'grafana' in user_agent:
            return True
        
        # Check for Grafana-specific payload structure
        if isinstance(payload, dict):
            # Grafana webhooks typically have these fields
            grafana_fields = ['alerts', 'status', 'groupLabels', 'commonLabels', 'commonAnnotations']
            if any(field in payload for field in grafana_fields):
                return True
            
            # Check for Grafana alert manager format
            if 'receiver' in payload and 'alerts' in payload:
                return True
            
            # Check for individual alert format
            if all(field in payload for field in ['dashboardId', 'panelId', 'alertId']):
                return True
        
        return False
    
    def parse_webhook(self, headers: Dict[str, str], payload: Dict[str, Any]) -> List[Alert]:
        """Parse Grafana webhook into Alert objects."""
        
        alerts = []
        
        try:
            # Handle Grafana Alert Manager format (multiple alerts)
            if 'alerts' in payload and isinstance(payload['alerts'], list):
                for alert_data in payload['alerts']:
                    alert = self._parse_grafana_alert(alert_data, payload)
                    if alert:
                        alerts.append(alert)
            
            # Handle single alert format
            elif self._is_single_alert_format(payload):
                alert = self._parse_single_grafana_alert(payload)
                if alert:
                    alerts.append(alert)
            
            # Handle legacy Grafana format
            else:
                alert = self._parse_legacy_grafana_alert(payload)
                if alert:
                    alerts.append(alert)
        
        except Exception as e:
            self.logger.error("Error parsing Grafana webhook", error=str(e))
            # Create a fallback alert
            alerts.append(self._create_fallback_alert(payload))
        
        return alerts
    
    def _parse_grafana_alert(self, alert_data: Dict[str, Any], global_data: Dict[str, Any]) -> Alert:
        """Parse individual Grafana alert from alert manager format."""
        
        # Extract basic information
        labels = alert_data.get('labels', {})
        annotations = alert_data.get('annotations', {})
        
        # Determine alert title
        title = (
            annotations.get('title') or
            annotations.get('summary') or
            labels.get('alertname') or
            'Grafana Alert'
        )
        
        # Determine description
        description = (
            annotations.get('description') or
            annotations.get('message') or
            f"Alert from {labels.get('instance', 'unknown instance')}"
        )
        
        # Determine severity
        severity_raw = (
            labels.get('severity') or
            annotations.get('severity') or
            alert_data.get('status', 'warning')
        )
        severity = self._extract_severity(severity_raw)
        
        # Create alert source
        source = self._create_alert_source(
            system="grafana",
            component=labels.get('job') or labels.get('service') or 'unknown',
            instance=labels.get('instance'),
            environment=labels.get('env') or labels.get('environment', 'production')
        )
        
        # Extract additional labels and annotations
        alert_labels = {k: v for k, v in labels.items() if k not in ['alertname', 'job', 'instance', 'severity']}
        alert_annotations = {k: v for k, v in annotations.items() if k not in ['title', 'description', 'summary', 'message']}
        
        # Add dashboard/panel info if available
        if 'dashboardUID' in annotations:
            alert_annotations['dashboard_uid'] = annotations['dashboardUID']
        if 'panelID' in annotations:
            alert_annotations['panel_id'] = annotations['panelID']
        
        return Alert(
            title=title,
            description=description,
            severity=severity,
            source=source,
            labels=alert_labels,
            annotations=alert_annotations,
            raw_data={
                'grafana_alert': alert_data,
                'grafana_global': global_data
            }
        )
    
    def _parse_single_grafana_alert(self, payload: Dict[str, Any]) -> Alert:
        """Parse single Grafana alert format."""
        
        title = payload.get('title') or payload.get('ruleName') or 'Grafana Alert'
        description = payload.get('message') or payload.get('description') or 'Alert triggered'
        
        # Extract severity
        severity_raw = payload.get('state') or payload.get('newState') or 'warning'
        severity = self._extract_severity(severity_raw)
        
        # Create source
        source = self._create_alert_source(
            system="grafana",
            component=payload.get('orgId', 'unknown'),
            instance=f"dashboard-{payload.get('dashboardId', 'unknown')}"
        )
        
        # Build labels
        labels = {}
        if 'tags' in payload:
            labels.update({f"tag_{i}": tag for i, tag in enumerate(payload['tags'])})
        
        # Build annotations
        annotations = {}
        for key in ['dashboardId', 'panelId', 'alertId', 'panelName', 'ruleName']:
            if key in payload:
                annotations[key] = str(payload[key])
        
        return Alert(
            title=title,
            description=description,
            severity=severity,
            source=source,
            labels=labels,
            annotations=annotations,
            raw_data={'grafana_single': payload}
        )
    
    def _parse_legacy_grafana_alert(self, payload: Dict[str, Any]) -> Alert:
        """Parse legacy Grafana webhook format."""
        
        title = payload.get('title', 'Grafana Legacy Alert')
        description = payload.get('message', 'Legacy alert format')
        
        # Try to extract severity from various fields
        severity_raw = (
            payload.get('state') or
            payload.get('level') or
            'warning'
        )
        severity = self._extract_severity(severity_raw)
        
        source = self._create_alert_source(
            system="grafana",
            component="legacy",
            instance=payload.get('ruleId', 'unknown')
        )
        
        return Alert(
            title=title,
            description=description,
            severity=severity,
            source=source,
            labels={},
            annotations={},
            raw_data={'grafana_legacy': payload}
        )
    
    def _is_single_alert_format(self, payload: Dict[str, Any]) -> bool:
        """Check if payload is single alert format."""
        single_alert_indicators = ['dashboardId', 'panelId', 'alertId', 'ruleName', 'newState']
        return any(field in payload for field in single_alert_indicators)
    
    def _create_fallback_alert(self, payload: Dict[str, Any]) -> Alert:
        """Create a fallback alert when parsing fails."""
        
        return Alert(
            title="Grafana Webhook - Parse Error",
            description=f"Failed to parse Grafana webhook. Raw payload keys: {list(payload.keys())}",
            severity=self._extract_severity('warning'),
            source=self._create_alert_source(
                system="grafana",
                component="webhook-parser",
                instance="parse-error"
            ),
            labels={'parse_error': 'true'},
            annotations={'error_type': 'webhook_parse_failure'},
            raw_data={'failed_payload': payload}
        )