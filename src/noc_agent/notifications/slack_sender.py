"""Slack notification sender."""

import asyncio
import json
from datetime import datetime
from typing import Any, Dict, List, Optional

import httpx
from pydantic import BaseModel

from ..core.config import settings
from ..core.logging import LoggerMixin
from ..models.alert import Alert, AlertSeverity


class SlackMessage(BaseModel):
    """Slack message model."""
    channel: str
    text: str
    blocks: Optional[List[Dict[str, Any]]] = None
    username: str = "NOC Agent"
    icon_emoji: str = ":warning:"


class SlackNotificationSender(LoggerMixin):
    """Slack notification sender using webhooks."""
    
    def __init__(self):
        """Initialize the Slack sender."""
        self.webhook_url = getattr(settings, 'slack_webhook_url', None)
        self.default_channel = getattr(settings, 'slack_default_channel', '#alerts')
        
        # If no webhook URL, use environment variable or settings
        if not self.webhook_url:
            import os
            self.webhook_url = os.getenv('SLACK_WEBHOOK_URL')
    
    async def send_alert_notification(
        self, 
        alert: Alert, 
        channel: Optional[str] = None,
        additional_context: Optional[Dict[str, Any]] = None
    ) -> bool:
        """Send alert notification to Slack."""
        
        if not self.webhook_url:
            self.logger.warning("No Slack webhook URL configured")
            return False
        
        try:
            # Build message
            message = self._build_alert_message(alert, additional_context)
            message.channel = channel or self.default_channel
            
            # Send to Slack
            success = await self._send_slack_message(message)
            
            if success:
                self.logger.info(
                    "Slack notification sent",
                    alert_id=str(alert.id),
                    channel=message.channel,
                    severity=alert.severity
                )
            else:
                self.logger.error(
                    "Failed to send Slack notification",
                    alert_id=str(alert.id),
                    channel=message.channel
                )
            
            return success
            
        except Exception as e:
            self.logger.error(
                "Error sending Slack notification",
                alert_id=str(alert.id),
                error=str(e)
            )
            return False
    
    async def send_processing_complete_notification(
        self,
        alert: Alert,
        processing_summary: Dict[str, Any],
        channel: Optional[str] = None
    ) -> bool:
        """Send processing completion notification to Slack."""
        
        if not self.webhook_url:
            self.logger.warning("No Slack webhook URL configured")
            return False
        
        try:
            message = self._build_completion_message(alert, processing_summary)
            message.channel = channel or self.default_channel
            
            success = await self._send_slack_message(message)
            
            if success:
                self.logger.info(
                    "Processing completion notification sent",
                    alert_id=str(alert.id),
                    channel=message.channel
                )
            
            return success
            
        except Exception as e:
            self.logger.error(
                "Error sending completion notification",
                alert_id=str(alert.id),
                error=str(e)
            )
            return False
    
    def _build_alert_message(
        self, 
        alert: Alert, 
        additional_context: Optional[Dict[str, Any]] = None
    ) -> SlackMessage:
        """Build Slack message for alert."""
        
        # Extract rich webhook data if available
        enriched_info = self._extract_rich_webhook_data(alert)
        
        # Use enriched title and description if available
        display_title = enriched_info.get('title', alert.title) 
        display_description = enriched_info.get('description', alert.description)
        
        # Set emoji based on severity
        severity_emojis = {
            AlertSeverity.CRITICAL: ":rotating_light:",
            AlertSeverity.HIGH: ":warning:",
            AlertSeverity.MEDIUM: ":yellow_circle:",
            AlertSeverity.LOW: ":large_blue_circle:",
            AlertSeverity.INFO: ":information_source:"
        }
        
        emoji = severity_emojis.get(alert.severity, ":warning:")
        
        # Build main text with enriched title
        text = f"{emoji} *{alert.severity.upper()} Alert*: {display_title}"
        
        # Build rich blocks for better formatting
        blocks = [
            {
                "type": "header",
                "text": {
                    "type": "plain_text",
                    "text": f"{alert.severity.upper()} Alert"
                }
            },
            {
                "type": "section",
                "fields": [
                    {
                        "type": "mrkdwn",
                        "text": f"*Title:*\n{display_title}"
                    },
                    {
                        "type": "mrkdwn",
                        "text": f"*Severity:*\n{alert.severity.upper()}"
                    }
                ]
            },
            {
                "type": "section",
                "fields": [
                    {
                        "type": "mrkdwn", 
                        "text": f"*Source:*\n{enriched_info.get('source_system', alert.source.system)}/{enriched_info.get('source_component', alert.source.component)}"
                    },
                    {
                        "type": "mrkdwn",
                        "text": f"*Environment:*\n{alert.source.environment}"
                    }
                ]
            },
            {
                "type": "section",
                "text": {
                    "type": "mrkdwn",
                    "text": f"*Description:*\n{display_description}"
                }
            }
        ]
        
        # Add processing info if available
        if additional_context:
            context_text = []
            
            if additional_context.get("assigned_to"):
                context_text.append(f"*Assigned to:* {additional_context['assigned_to']}")
            
            if additional_context.get("escalation_level"):
                context_text.append(f"*Escalation Level:* {additional_context['escalation_level']}")
            
            if additional_context.get("root_cause"):
                context_text.append(f"*Root Cause:* {additional_context['root_cause']}")
            
            if context_text:
                blocks.append({
                    "type": "section",
                    "text": {
                        "type": "mrkdwn",
                        "text": "\n".join(context_text)
                    }
                })
        
        # Add timestamp
        blocks.append({
            "type": "context",
            "elements": [
                {
                    "type": "mrkdwn",
                    "text": f"Alert ID: {alert.id} | Created: {alert.created_at.strftime('%Y-%m-%d %H:%M:%S UTC')}"
                }
            ]
        })
        
        return SlackMessage(
            channel=self.default_channel,
            text=text,
            blocks=blocks,
            icon_emoji=emoji
        )
    
    def _build_completion_message(
        self,
        alert: Alert,
        processing_summary: Dict[str, Any]
    ) -> SlackMessage:
        """Build rich completion message for processed alert."""
        
        # Log the incoming data for debugging
        self.logger.info(
            "Building Slack completion message",
            alert_id=str(alert.id),
            alert_title=alert.title,
            alert_severity=alert.severity,
            processing_summary_keys=list(processing_summary.keys()),
            has_alert_triage_result=bool(alert.triage_result),
            has_alert_rca=bool(alert.root_cause_analysis),
            has_alert_enrichment=bool(alert.enrichment_data)
        )
        
        # Get triage and RCA data from both sources
        triage = processing_summary.get("triage_result", {}) or alert.triage_result or {}
        rca = processing_summary.get("root_cause_analysis", {}) or alert.root_cause_analysis or {}
        processing_time = processing_summary.get("total_processing_time_seconds", 0)
        
        # Log the extracted data
        self.logger.info(
            "Extracted notification data",
            alert_id=str(alert.id),
            triage_keys=list(triage.keys()) if triage else [],
            rca_keys=list(rca.keys()) if rca else [],
            processing_time=processing_time,
            triage_has_primary_dev=bool(triage.get('primary_developer')) if triage else False,
            rca_has_root_cause=bool(rca.get('root_cause')) if rca else False
        )
        
        # Determine severity emoji and priority
        severity_info = self._get_severity_info(alert.severity, triage)
        
        # Extract real team information from triage routing decision
        primary_dev = "Unassigned"
        team_name = "No Team"
        
        if triage and triage.get("routing_decision"):
            routing = triage["routing_decision"]
            primary_dev = routing.get("primary_developer_name", "Unassigned")
            team_name = routing.get("team_name", "No Team")
        
        # Build main notification text
        text = f"{severity_info['emoji']} {severity_info['priority']} Alert - {severity_info['category']}"
        
        blocks = [
            # Main alert header
            {
                "type": "section",
                "text": {
                    "type": "mrkdwn",
                    "text": f"{severity_info['emoji']} *{severity_info['priority']} Alert - {severity_info['category']}*"
                }
            },
            
            # Alert details and owner info
            {
                "type": "section",
                "fields": [
                    {
                        "type": "mrkdwn",
                        "text": f"*Owner:* {primary_dev} ({team_name})"
                    },
                    {
                        "type": "mrkdwn", 
                        "text": f"*Alert ID*\n{str(alert.id)[:12]}"
                    },
                    {
                        "type": "mrkdwn",
                        "text": f"*Priority*\n{severity_info['priority_level']}"
                    },
                    {
                        "type": "mrkdwn",
                        "text": f"*Service Type*\n{triage.get('service_type', 'application')}"
                    },
                    {
                        "type": "mrkdwn",
                        "text": f"*Estimated Impact*\n{rca.get('impact_assessment', {}).get('severity', 'Medium')}"
                    },
                    {
                        "type": "mrkdwn",
                        "text": f"*Primary Owner*\n{primary_dev}"
                    },
                    {
                        "type": "mrkdwn",
                        "text": f"*Team*\n{team_name}"
                    },
                    {
                        "type": "mrkdwn", 
                        "text": f"*SLA Target*\n{triage.get('response_time_minutes', 60)} minutes"
                    }
                ]
            }
        ]
        
        # Add footer with NOC Agent branding
        blocks.append({
            "type": "context",
            "elements": [
                {
                    "type": "mrkdwn",
                    "text": f"NOC Agent | Intelligent Triage System | {alert.created_at.strftime('%b %dth, %Y')}"
                }
            ]
        })
        
        # Add Root Cause Analysis section if available
        if rca and rca.get("root_cause"):
            rca_text = f":mag: *Root Cause Analysis*\n"
            
            # Add root cause details
            if rca.get("contributing_factors"):
                factors = rca["contributing_factors"][:3]  # Top 3 factors
                rca_text += "\n".join([f"• {factor}" for factor in factors])
            else:
                rca_text += f"• {rca['root_cause']}"
            
            # Add confidence and model info
            confidence = rca.get("confidence", "medium")
            confidence_pct = {"high": "85%", "medium": "75%", "low": "60%"}.get(confidence, "75%")
            
            blocks.extend([
                {"type": "divider"},
                {
                    "type": "section",
                    "text": {
                        "type": "mrkdwn", 
                        "text": rca_text
                    }
                },
                {
                    "type": "section",
                    "fields": [
                        {
                            "type": "mrkdwn",
                            "text": f"*Confidence Score*\n{confidence_pct}"
                        },
                        {
                            "type": "mrkdwn",
                            "text": "*Analysis Model*\ngpt-3.5-turbo"
                        }
                    ]
                }
            ])
        
        # Add Recommended Actions section with rich data integration
        actions_text = ":hammer_and_wrench: *Recommended Actions*\n"
        
        # ALWAYS extract rich webhook data for specific recommendations
        rich_data = self._extract_rich_webhook_data(alert)
        
        # Extract specific rich data from the raw webhook payload
        webhook_payload = {}
        if hasattr(alert, 'raw_data') and alert.raw_data and alert.raw_data.get('original_webhook', {}).get('payload'):
            webhook_payload = alert.raw_data['original_webhook']['payload']
        
        affected_instances = webhook_payload.get('affected_instances', [])
        runbook_url = webhook_payload.get('runbook')
        metrics = webhook_payload.get('metrics', {})
        
        # Build highly specific actions using the rich webhook data
        specific_actions = []
        
        # Add instance-specific actions if we have affected instances
        if affected_instances:
            specific_actions.append(f"Check performance on: {', '.join(affected_instances[:3])}")
        else:
            specific_actions.append(f"Check {alert.source.component} performance metrics")
        
        # Add metric-specific actions with actual values
        if metrics:
            critical_metrics = ['cpu_usage', 'memory_usage', 'disk_io_wait', 'connection_count', 'query_response_time']
            for metric_name in critical_metrics[:2]:
                if metric_name in metrics:
                    metric_value = metrics[metric_name]
                    specific_actions.append(f"Investigate {metric_name.replace('_', ' ')}: currently {metric_value}")
        
        # Add runbook reference if available (highest priority)
        if runbook_url:
            specific_actions.append(f"Follow runbook: {runbook_url}")
        
        # Include RCA next steps if they exist and are useful
        if rca and rca.get("next_steps"):
            rca_actions = [action for action in rca["next_steps"][:2] if "escalation" not in action.lower()]
            specific_actions.extend(rca_actions)
        else:
            # Add generic fallback
            specific_actions.append(f"Review recent changes to {alert.source.component}")
        
        # Take the top 4 most specific actions
        actions_text += "\n".join([f"• {action}" for action in specific_actions[:4]])
        
        # Log what actions we're using
        self.logger.info(
            f"Slack actions generated for alert {alert.id}",
            affected_instances=len(affected_instances),
            metrics_available=list(metrics.keys()),
            has_runbook=bool(runbook_url),
            actions_count=len(specific_actions)
        )
        
        blocks.extend([
            {"type": "divider"},
            {
                "type": "section",
                "text": {
                    "type": "mrkdwn",
                    "text": actions_text
                }
            }
        ])
        
        # Add Escalation Path section
        escalation_text = ":telephone_receiver: *Escalation Path*\n"
        
        if triage and triage.get("escalation_path"):
            escalation_steps = []
            for step in triage["escalation_path"][:3]:  # Top 3 escalation levels
                if step.get("target_name"):
                    escalation_steps.append(step["target_name"])
            
            if escalation_steps:
                escalation_text += " → ".join(escalation_steps)
            else:
                escalation_text += f"{primary_dev} → {team_name} Manager"
        else:
            escalation_text += f"{primary_dev} → {team_name} Manager"
        
        blocks.extend([
            {"type": "divider"},
            {
                "type": "section",
                "text": {
                    "type": "mrkdwn",
                    "text": escalation_text
                }
            }
        ])
        
        # Log the final message structure before sending
        self.logger.info(
            "Final Slack message prepared",
            alert_id=str(alert.id),
            text=text,
            blocks_count=len(blocks),
            has_rca_section=any("Root Cause Analysis" in str(block) for block in blocks),
            has_actions_section=any("Recommended Actions" in str(block) for block in blocks),
            has_escalation_section=any("Escalation Path" in str(block) for block in blocks),
            owner_info=triage.get('primary_developer', 'Unassigned') if triage else 'No triage data'
        )
        
        # Log complete Slack message payload for debugging
        print(f"SLACK_DEBUG: Complete message payload for alert {alert.id}:")
        print(f"SLACK_DEBUG: Text: {text}")
        print(f"SLACK_DEBUG: Blocks ({len(blocks)} total):")
        for i, block in enumerate(blocks):
            print(f"SLACK_DEBUG: Block {i}: {json.dumps(block, indent=2)}")
        print(f"SLACK_DEBUG: Alert raw data: {json.dumps(alert.raw_data if hasattr(alert, 'raw_data') and alert.raw_data else {}, indent=2)}")
        print(f"SLACK_DEBUG: RCA data: {json.dumps(rca, indent=2)}")
        print(f"SLACK_DEBUG: Triage data: {json.dumps(triage, indent=2)}")
        
        return SlackMessage(
            channel=self.default_channel,
            text=text,
            blocks=blocks,
            icon_emoji=severity_info['emoji']
        )
    
    def _get_severity_info(self, severity: str, triage: Dict[str, Any]) -> Dict[str, str]:
        """Get severity-based formatting information."""
        
        severity_map = {
            "critical": {
                "emoji": ":rotating_light:",
                "priority": "CRITICAL", 
                "priority_level": "P1",
                "category": "System Outage"
            },
            "high": {
                "emoji": ":rotating_light:",
                "priority": "HIGH",
                "priority_level": "P2", 
                "category": "Application Issue"
            },
            "medium": {
                "emoji": ":warning:",
                "priority": "MEDIUM",
                "priority_level": "P3",
                "category": "Performance Issue"
            },
            "low": {
                "emoji": ":yellow_circle:",
                "priority": "LOW", 
                "priority_level": "P4",
                "category": "Minor Issue"
            },
            "info": {
                "emoji": ":information_source:",
                "priority": "INFO",
                "priority_level": "P5",
                "category": "Information"
            }
        }
        
        return severity_map.get(severity, severity_map["medium"])
    
    async def _send_slack_message(self, message: SlackMessage) -> bool:
        """Send message to Slack via webhook."""
        
        payload = {
            "text": message.text,
            "username": message.username,
            "icon_emoji": message.icon_emoji
        }
        
        if message.channel:
            payload["channel"] = message.channel
        
        if message.blocks:
            payload["blocks"] = message.blocks
        
        try:
            async with httpx.AsyncClient() as client:
                response = await client.post(
                    self.webhook_url,
                    json=payload,
                    timeout=10.0
                )
                
                if response.status_code == 200:
                    return True
                else:
                    self.logger.error(
                        "Slack webhook returned error",
                        status_code=response.status_code,
                        response=response.text
                    )
                    return False
                    
        except Exception as e:
            self.logger.error("Error sending to Slack webhook", error=str(e))
            return False
    
    async def send_test_message(self, channel: Optional[str] = None) -> bool:
        """Send a test message to Slack."""
        
        test_message = SlackMessage(
            channel=channel or self.default_channel,
            text=":test_tube: NOC Agent Test Message",
            blocks=[
                {
                    "type": "header",
                    "text": {
                        "type": "plain_text",
                        "text": "NOC Agent Test"
                    }
                },
                {
                    "type": "section",
                    "text": {
                        "type": "mrkdwn",
                        "text": "This is a test message from NOC Agent. If you can see this, the Slack integration is working correctly!"
                    }
                },
                {
                    "type": "context",
                    "elements": [
                        {
                            "type": "mrkdwn",
                            "text": f"Sent at: {datetime.utcnow().strftime('%Y-%m-%d %H:%M:%S UTC')}"
                        }
                    ]
                }
            ],
            icon_emoji=":test_tube:"
        )
        
        return await self._send_slack_message(test_message)
    
    def _extract_rich_webhook_data(self, alert: Alert) -> Dict[str, Any]:
        """Extract rich data from webhook raw_data if available."""
        enriched_info = {}
        
        # Check if alert has raw_data from webhook
        if hasattr(alert, 'raw_data') and alert.raw_data:
            raw_data = alert.raw_data
            
            # Check for webhook payload
            if 'payload' in raw_data and isinstance(raw_data['payload'], dict):
                payload = raw_data['payload']
                
                # Extract nested alert data
                if 'alert' in payload and isinstance(payload['alert'], dict):
                    original_alert = payload['alert']
                    enriched_info['original_alert'] = original_alert
                    
                    # Extract rich fields
                    enriched_info['title'] = original_alert.get('title', alert.title)
                    enriched_info['description'] = original_alert.get('description', alert.description)
                    enriched_info['source_system'] = original_alert.get('source_system', 'unknown')
                    enriched_info['source_component'] = original_alert.get('source_component', 'unknown')
                    enriched_info['labels'] = original_alert.get('labels', {})
                    enriched_info['annotations'] = original_alert.get('annotations', {})
                    enriched_info['metrics'] = original_alert.get('metrics', {})
                    enriched_info['affected_instances'] = original_alert.get('affected_instances', [])
                    enriched_info['runbook'] = original_alert.get('runbook')
                    
                    self.logger.info(
                        f"Slack: Extracted rich webhook data for alert {alert.id} - title='{enriched_info['title']}', source_system='{enriched_info['source_system']}', metrics={list(enriched_info['metrics'].keys())}, affected_instances={len(enriched_info['affected_instances'])}"
                    )
                elif isinstance(payload, dict):
                    # Try to extract from top-level payload
                    enriched_info['title'] = payload.get('title', alert.title)
                    enriched_info['description'] = payload.get('description', alert.description)
                    enriched_info['labels'] = payload.get('labels', {})
                    enriched_info['annotations'] = payload.get('annotations', {})
                    enriched_info['metrics'] = payload.get('metrics', {})
                    enriched_info['affected_instances'] = payload.get('affected_instances', [])
                    enriched_info['runbook'] = payload.get('runbook')
        
        return enriched_info


# Global Slack sender instance
slack_sender = SlackNotificationSender()