"""Base webhook adapter interface."""

from abc import ABC, abstractmethod
from typing import Any, Dict, List, Optional, Tuple

from ..core.logging import LoggerMixin
from ..models.alert import Alert, AlertSeverity, AlertSource


class WebhookAdapter(ABC, LoggerMixin):
    """Base class for webhook adapters."""
    
    @property
    @abstractmethod
    def source_name(self) -> str:
        """Name of the webhook source (e.g., 'grafana', 'slack')."""
        pass
    
    @abstractmethod
    def can_handle(self, headers: Dict[str, str], payload: Dict[str, Any]) -> bool:
        """Check if this adapter can handle the given webhook."""
        pass
    
    @abstractmethod
    def parse_webhook(self, headers: Dict[str, str], payload: Dict[str, Any]) -> List[Alert]:
        """Parse webhook data into Alert objects."""
        pass
    
    def _extract_severity(self, raw_severity: str) -> AlertSeverity:
        """Extract and normalize severity from raw webhook data."""
        if not raw_severity:
            return AlertSeverity.MEDIUM
        
        severity_lower = raw_severity.lower()
        
        # Map common severity terms to our enum
        severity_mapping = {
            # Critical variants
            'critical': AlertSeverity.CRITICAL,
            'crit': AlertSeverity.CRITICAL,
            'emergency': AlertSeverity.CRITICAL,
            'fatal': AlertSeverity.CRITICAL,
            'p1': AlertSeverity.CRITICAL,
            'sev1': AlertSeverity.CRITICAL,
            
            # High variants
            'high': AlertSeverity.HIGH,
            'error': AlertSeverity.HIGH,
            'err': AlertSeverity.HIGH,
            'major': AlertSeverity.HIGH,
            'p2': AlertSeverity.HIGH,
            'sev2': AlertSeverity.HIGH,
            
            # Medium variants
            'medium': AlertSeverity.MEDIUM,
            'warning': AlertSeverity.MEDIUM,
            'warn': AlertSeverity.MEDIUM,
            'minor': AlertSeverity.MEDIUM,
            'p3': AlertSeverity.MEDIUM,
            'sev3': AlertSeverity.MEDIUM,
            
            # Low variants
            'low': AlertSeverity.LOW,
            'info': AlertSeverity.LOW,
            'informational': AlertSeverity.LOW,
            'notice': AlertSeverity.LOW,
            'p4': AlertSeverity.LOW,
            'sev4': AlertSeverity.LOW,
            
            # OK/resolved
            'ok': AlertSeverity.INFO,
            'resolved': AlertSeverity.INFO,
            'cleared': AlertSeverity.INFO,
        }
        
        return severity_mapping.get(severity_lower, AlertSeverity.MEDIUM)
    
    def _safe_get(self, data: Dict[str, Any], path: str, default: Any = None) -> Any:
        """Safely get nested dictionary values using dot notation."""
        try:
            keys = path.split('.')
            result = data
            for key in keys:
                if isinstance(result, dict):
                    result = result.get(key)
                else:
                    return default
            return result if result is not None else default
        except (KeyError, TypeError, AttributeError):
            return default
    
    def _create_alert_source(
        self, 
        system: str = None, 
        component: str = None, 
        instance: str = None,
        region: str = None,
        environment: str = "production"
    ) -> AlertSource:
        """Create an AlertSource with sensible defaults."""
        return AlertSource(
            system=system or self.source_name,
            component=component or "unknown",
            instance=instance,
            region=region,
            environment=environment
        )


class WebhookDetector(LoggerMixin):
    """Detects webhook source and routes to appropriate adapter."""
    
    def __init__(self):
        """Initialize with all available adapters."""
        self.adapters: List[WebhookAdapter] = []
        self._register_adapters()
    
    def _register_adapters(self):
        """Register all webhook adapters."""
        # Import and register adapters
        from .ai_generic import AIGenericWebhookAdapter
        from .generic import GenericWebhookAdapter
        
        self.adapters = [
            AIGenericWebhookAdapter(),  # AI-powered adapter handles everything (high priority)
            GenericWebhookAdapter(),    # Simple heuristic parser (fallback only)
        ]
        
        self.logger.info(
            "Registered webhook adapters",
            adapters=[adapter.source_name for adapter in self.adapters]
        )
    
    def detect_and_parse(
        self, 
        headers: Dict[str, str], 
        payload: Dict[str, Any]
    ) -> Tuple[str, List[Alert]]:
        """Detect webhook source and parse into alerts."""
        
        # Normalize headers (case-insensitive)
        normalized_headers = {k.lower(): v for k, v in headers.items()}
        
        self.logger.info(
            "Processing webhook",
            user_agent=normalized_headers.get('user-agent', 'unknown'),
            content_type=normalized_headers.get('content-type', 'unknown'),
            payload_keys=list(payload.keys()) if isinstance(payload, dict) else []
        )
        
        # Try each adapter
        for adapter in self.adapters:
            try:
                if adapter.can_handle(normalized_headers, payload):
                    self.logger.info(
                        "Webhook matched adapter",
                        adapter=adapter.source_name
                    )
                    
                    alerts = adapter.parse_webhook(normalized_headers, payload)
                    
                    self.logger.info(
                        "Webhook parsed successfully",
                        adapter=adapter.source_name,
                        alerts_created=len(alerts)
                    )
                    
                    return adapter.source_name, alerts
                    
            except Exception as e:
                self.logger.error(
                    "Error in webhook adapter",
                    adapter=adapter.source_name,
                    error=str(e)
                )
                continue
        
        # Should never reach here since GenericAdapter is always last and accepts everything
        self.logger.error("No webhook adapter could handle the request")
        return "unknown", []