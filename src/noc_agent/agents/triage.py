"""Triage Agent - determines ownership and escalation."""

from typing import Any, Dict, List

from langchain_core.messages import HumanMessage, SystemMessage

from ..core.config import settings
from ..models.alert import Alert
from ..roster.roster_manager import RosterManager
from ..analysis.service_analyzer import ServiceAnalyzer
from ..notifications.caller import MockCaller
from .base import BaseAgent


class TriageAgent(BaseAgent):
    """Agent specialized in ownership identification and escalation."""
    
    def __init__(self):
        system_prompt = """You are the Triage Agent for a NOC alert processing system with intelligent developer routing.

Your responsibilities:
1. Analyze alert and service information to determine responsible team/developer
2. Route alerts to specific microservice owners or infrastructure teams
3. Initiate appropriate notification/calling procedures
4. Handle escalation based on response and severity
5. Track incident response and acknowledgment

You work with:
- Service Analyzer: Identifies specific services and error patterns
- Roster Manager: Knows developer skills, teams, and service ownership
- Mock Caller: Simulates PagerDuty/OpsGenie calling functionality

Your process:
1. Use service analysis to understand the alert (microservice, infrastructure, etc.)
2. Match alerts to specific service owners or appropriate teams
3. Determine urgency and escalation requirements
4. Initiate calling/notification process
5. Monitor for acknowledgment and escalate if needed

IMPORTANT: All MCP queries automatically include current date context:
- current_date: Today's date in YYYY-MM-DD format
- current_datetime: Current timestamp in YYYY-MM-DD HH:MM:SS format
- current_timestamp: ISO format timestamp
- timezone: UTC
Use this date context when determining on-call schedules and escalation timing.

For microservice alerts: Route to specific service owner
For infrastructure alerts: Route to infrastructure team
For security alerts: Route to security team
For unknown alerts: Route to on-call engineer

Always provide detailed reasoning for routing decisions.
"""
        
        super().__init__(
            name="triage",
            model_name=settings.triage_agent_model,
            system_prompt=system_prompt,
            mcp_servers=["oncall", "teams", "notification"]
        )
        
        # Initialize intelligent routing components
        self.roster_manager = RosterManager()
        self.service_analyzer = ServiceAnalyzer(self.roster_manager)
        self.caller = MockCaller(self.roster_manager)
    
    async def _process_internal(self, alert: Alert, context: Dict[str, Any]) -> Dict[str, Any]:
        """Perform intelligent triage and initiate developer calling."""
        
        # Check if we have RCA data, but don't require it
        has_rca = bool(alert.root_cause_analysis)
        if not has_rca:
            self.logger.warning(f"No RCA data available for {alert.id}, proceeding with basic triage")
        
        # Extract rich data from webhook raw_data if available
        enriched_alert_info = self._extract_rich_webhook_data(alert)
        
        self.logger.info(
            "Starting intelligent triage process",
            alert_id=str(alert.id),
            title=enriched_alert_info.get('title', alert.title),
            severity=alert.severity,
            has_rich_data=bool(enriched_alert_info.get('original_alert'))
        )
        
        # Step 1: Analyze alert for service routing (use enriched data)
        enhanced_alert = self._create_enhanced_alert_for_analysis(alert, enriched_alert_info)
        service_analysis = await self.service_analyzer.analyze_alert_for_routing(enhanced_alert)
        
        # Step 2: Create comprehensive triage result
        triage_result = {
            "service_analysis": service_analysis,
            "routing_decision": service_analysis["routing_decision"],
            "confidence": service_analysis["confidence"],
            "analysis_summary": service_analysis["analysis_summary"]
        }
        
        # Step 3: Initiate calling process if we have a valid routing decision
        if service_analysis["routing_decision"].get("primary_developer_id"):
            try:
                escalation_record = await self.caller.initiate_incident_call(
                    alert_id=str(alert.id),
                    alert_title=alert.title,
                    alert_severity=alert.severity.value,
                    routing_decision=service_analysis["routing_decision"]
                )
                
                triage_result["escalation_record"] = {
                    "id": str(escalation_record.id),
                    "current_assignee": escalation_record.current_assignee_name,
                    "escalation_level": escalation_record.escalation_level,
                    "call_attempts": len(escalation_record.call_attempts),
                    "is_acknowledged": escalation_record.is_resolved
                }
                
                self.logger.info(
                    "Developer calling initiated",
                    alert_id=str(alert.id),
                    assignee=escalation_record.current_assignee_name,
                    team=service_analysis["routing_decision"].get("team_name")
                )
                
            except Exception as e:
                self.logger.error(
                    "Failed to initiate calling process",
                    alert_id=str(alert.id),
                    error=str(e)
                )
                triage_result["calling_error"] = str(e)
        
        # Step 4: Add traditional triage information for compatibility
        triage_result.update({
            "primary_team": service_analysis["routing_decision"].get("team_name"),
            "primary_owner": service_analysis["routing_decision"].get("primary_developer_name"),
            "urgency_level": self._determine_urgency_from_analysis(alert, service_analysis),
            "response_timeline": self._calculate_response_timeline_from_analysis(alert, service_analysis),
            "assignment_confidence": service_analysis["confidence"],
            "escalation_needed": alert.severity.value in ["critical", "high"],
            "business_hours": self._is_business_hours()
        })
        
        # Store triage result in alert
        alert.triage_result = triage_result
        
        return triage_result
    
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
                    
                    self.logger.info(
                        f"Extracted rich webhook data for alert {alert.id} - title='{enriched_info['title']}', source_system='{enriched_info['source_system']}', source_component='{enriched_info['source_component']}', labels_count={len(enriched_info['labels'])}, annotations_count={len(enriched_info['annotations'])}, has_metrics={bool(enriched_info['metrics'])}"
                    )
                elif isinstance(payload, dict):
                    # Try to extract from top-level payload
                    enriched_info['title'] = payload.get('title', alert.title)
                    enriched_info['description'] = payload.get('description', alert.description)
                    enriched_info['source_system'] = payload.get('source_system', 'webhook')
                    enriched_info['source_component'] = payload.get('source_component', 'unknown')
                    enriched_info['labels'] = payload.get('labels', {})
                    enriched_info['annotations'] = payload.get('annotations', {})
        
        return enriched_info
    
    def _create_enhanced_alert_for_analysis(self, alert: Alert, enriched_info: Dict[str, Any]) -> Alert:
        """Create an enhanced alert object with rich data for analysis."""
        if not enriched_info:
            return alert
        
        # Create a copy of the alert with enhanced information
        enhanced_alert = Alert(
            title=enriched_info.get('title', alert.title),
            description=enriched_info.get('description', alert.description),
            severity=alert.severity,
            source=alert.source,
            labels={**alert.labels, **enriched_info.get('labels', {})},
            annotations={**alert.annotations, **enriched_info.get('annotations', {})},
            raw_data=alert.raw_data
        )
        
        # Update source information if we have better data
        if enriched_info.get('source_system') and enriched_info.get('source_component'):
            enhanced_alert.source.system = enriched_info['source_system']
            enhanced_alert.source.component = enriched_info['source_component']
        
        # Copy processing state
        enhanced_alert.id = alert.id
        enhanced_alert.status = alert.status
        enhanced_alert.enrichment_data = alert.enrichment_data
        enhanced_alert.root_cause_analysis = alert.root_cause_analysis
        enhanced_alert.triage_result = alert.triage_result
        enhanced_alert.agent_processing_log = alert.agent_processing_log
        
        return enhanced_alert
    
    def _determine_urgency_from_analysis(self, alert: Alert, service_analysis: Dict[str, Any]) -> str:
        """Determine urgency based on analysis."""
        if alert.severity.value == "critical":
            return "immediate"
        elif alert.severity.value == "high":
            return "urgent"
        elif alert.severity.value == "medium":
            return "normal"
        else:
            return "low"
    
    def _calculate_response_timeline_from_analysis(self, alert: Alert, service_analysis: Dict[str, Any]) -> Dict[str, str]:
        """Calculate response timeline based on analysis."""
        routing = service_analysis.get("routing_decision", {})
        response_time = routing.get("response_time_minutes", 15)
        
        if alert.severity.value == "critical":
            return {
                "acknowledgment": f"{response_time // 3} minutes",
                "initial_response": f"{response_time} minutes",
                "resolution_target": f"{response_time * 4} minutes"
            }
        elif alert.severity.value == "high":
            return {
                "acknowledgment": f"{response_time} minutes",
                "initial_response": f"{response_time * 2} minutes",
                "resolution_target": f"{response_time * 16} minutes"
            }
        else:
            return {
                "acknowledgment": f"{response_time * 2} minutes",
                "initial_response": f"{response_time * 4} minutes",
                "resolution_target": f"{response_time * 32} minutes"
            }
    
    async def _perform_triage_analysis(self, alert: Alert, context: Dict[str, Any]) -> Dict[str, Any]:
        """Perform triage analysis to determine ownership."""
        
        triage_prompt = f"""
Perform triage analysis for this alert:

Alert Details:
- Title: {alert.title}
- Description: {alert.description}
- Severity: {alert.severity}
- Source: {alert.source.system}/{alert.source.component}
- Environment: {alert.source.environment}

Root Cause Analysis:
{self._format_rca_data(alert.root_cause_analysis)}

Manager Context: {context}

Based on the alert characteristics and root cause analysis:
1. Identify the primary team responsible for this issue
2. Determine if escalation is needed based on severity
3. Assess the urgency level and response timeline
4. Identify the best notification channels
5. Provide confidence level in the assignment

Consider:
- Component ownership patterns
- Severity and business impact
- Time of day and on-call schedules
- Team expertise areas
- Current team workload if known
"""
        
        messages = [
            SystemMessage(content=self.system_prompt),
            HumanMessage(content=triage_prompt)
        ]
        
        response = await self.llm.ainvoke(messages)
        
        # Parse and structure the triage result
        triage_result = self._parse_triage_response(response.content, alert)
        
        return triage_result
    
    def _parse_triage_response(self, response: str, alert: Alert) -> Dict[str, Any]:
        """Parse LLM response into structured triage result."""
        
        # Determine team ownership based on component and RCA
        primary_team = self._determine_primary_team(alert)
        
        # Determine escalation needs
        escalation_needed = self._needs_escalation(alert)
        
        # Calculate response timeline
        response_timeline = self._calculate_response_timeline(alert)
        
        return {
            "primary_team": primary_team,
            "primary_owner": self._get_team_contact(primary_team),
            "escalation_path": self._build_escalation_path(alert, primary_team),
            "urgency_level": self._determine_urgency(alert),
            "response_timeline": response_timeline,
            "assignment_confidence": self._assess_assignment_confidence(alert),
            "escalation_needed": escalation_needed,
            "business_hours": self._is_business_hours(),
            "llm_analysis": response
        }
    
    def _determine_primary_team(self, alert: Alert) -> str:
        """Determine the primary responsible team."""
        component = alert.source.component.lower()
        rca = alert.root_cause_analysis or {}
        root_cause = rca.get("root_cause", "").lower()
        
        # Infrastructure issues
        if any(keyword in component for keyword in ["server", "vm", "network", "load-balancer"]):
            return "infrastructure"
        
        # Database issues
        if any(keyword in component for keyword in ["database", "db", "postgres", "mysql", "redis"]):
            return "database"
        
        # Based on root cause
        if "memory" in root_cause or "cpu" in root_cause:
            return "infrastructure"
        elif "database" in root_cause or "query" in root_cause:
            return "database"
        elif "api" in component or "service" in component:
            return "application"
        elif "security" in root_cause or "auth" in root_cause:
            return "security"
        
        # Default based on severity
        if alert.severity == "critical":
            return "oncall"
        else:
            return "application"
    
    def _get_team_contact(self, team: str) -> str:
        """Get primary contact for team."""
        team_contacts = {
            "infrastructure": "infra-team@company.com",
            "database": "dba-team@company.com",
            "application": "app-team@company.com",
            "security": "security-team@company.com",
            "devops": "devops-team@company.com",
            "oncall": "oncall-engineer@company.com"
        }
        return team_contacts.get(team, "alerts@company.com")
    
    def _build_escalation_path(self, alert: Alert, primary_team: str) -> List[Dict[str, Any]]:
        """Build escalation path based on severity and team."""
        escalation_path = []
        
        # Primary team
        escalation_path.append({
            "level": 1,
            "target": self._get_team_contact(primary_team),
            "timeout_minutes": self._get_escalation_timeout(alert.severity, 1)
        })
        
        # Team lead
        if alert.severity in ["critical", "high"]:
            escalation_path.append({
                "level": 2,
                "target": f"{primary_team}-lead@company.com",
                "timeout_minutes": self._get_escalation_timeout(alert.severity, 2)
            })
        
        # Manager/Director
        if alert.severity == "critical":
            escalation_path.append({
                "level": 3,
                "target": "engineering-manager@company.com",
                "timeout_minutes": self._get_escalation_timeout(alert.severity, 3)
            })
        
        return escalation_path
    
    def _get_escalation_timeout(self, severity: str, level: int) -> int:
        """Get escalation timeout in minutes."""
        timeouts = {
            "critical": [5, 10, 15],
            "high": [15, 30, 60],
            "medium": [60, 120, 240],
            "low": [240, 480, 960]
        }
        
        severity_timeouts = timeouts.get(severity, timeouts["medium"])
        return severity_timeouts[min(level - 1, len(severity_timeouts) - 1)]
    
    def _determine_urgency(self, alert: Alert) -> str:
        """Determine urgency level for response."""
        rca = alert.root_cause_analysis or {}
        impact = rca.get("impact_assessment", {})
        
        if alert.severity == "critical":
            return "immediate"
        elif alert.severity == "high" and impact.get("severity") == "high":
            return "urgent"
        elif alert.severity in ["high", "medium"]:
            return "normal"
        else:
            return "low"
    
    def _calculate_response_timeline(self, alert: Alert) -> Dict[str, str]:
        """Calculate expected response timelines."""
        if alert.severity == "critical":
            return {
                "acknowledgment": "5 minutes",
                "initial_response": "15 minutes",
                "resolution_target": "1 hour"
            }
        elif alert.severity == "high":
            return {
                "acknowledgment": "15 minutes",
                "initial_response": "30 minutes",
                "resolution_target": "4 hours"
            }
        elif alert.severity == "medium":
            return {
                "acknowledgment": "1 hour",
                "initial_response": "2 hours",
                "resolution_target": "1 day"
            }
        else:
            return {
                "acknowledgment": "4 hours",
                "initial_response": "1 day",
                "resolution_target": "3 days"
            }
    
    def _assess_assignment_confidence(self, alert: Alert) -> str:
        """Assess confidence in team assignment."""
        confidence_score = 0
        
        # Clear component ownership
        component = alert.source.component.lower()
        if any(keyword in component for keyword in ["database", "api", "server", "network"]):
            confidence_score += 2
        
        # Clear root cause
        rca = alert.root_cause_analysis or {}
        if rca.get("confidence") == "high":
            confidence_score += 2
        elif rca.get("confidence") == "medium":
            confidence_score += 1
        
        # Clear severity
        if alert.severity in ["critical", "high"]:
            confidence_score += 1
        
        if confidence_score >= 4:
            return "high"
        elif confidence_score >= 2:
            return "medium"
        else:
            return "low"
    
    def _needs_escalation(self, alert: Alert) -> bool:
        """Determine if immediate escalation is needed."""
        if alert.severity == "critical":
            return True
        
        rca = alert.root_cause_analysis or {}
        impact = rca.get("impact_assessment", {})
        
        return (
            alert.severity == "high" and 
            impact.get("severity") == "high" and
            not self._is_business_hours()
        )
    
    def _is_business_hours(self) -> bool:
        """Check if current time is within business hours."""
        from datetime import datetime
        now = datetime.utcnow()
        # Simplified: assume business hours are 9 AM - 5 PM UTC
        return 9 <= now.hour < 17
    
    async def _get_oncall_information(self, team: str) -> Dict[str, Any]:
        """Get current on-call information for team."""
        query = {
            "team": team,
            "current_time": "now"
        }
        
        oncall_data = await self.get_mcp_data("oncall", query)
        
        # Mock on-call data
        return {
            "primary_oncall": f"oncall-{team}@company.com",
            "secondary_oncall": f"backup-{team}@company.com",
            "schedule": "24/7 rotation",
            "next_rotation": "2025-01-08T00:00:00Z"
        }
    
    async def _create_notification_plan(self, alert: Alert, triage_result: Dict[str, Any]) -> Dict[str, Any]:
        """Create notification plan based on triage results."""
        
        notification_channels = []
        
        # Primary notification
        if alert.severity == "critical":
            notification_channels.extend([
                {"type": "page", "target": triage_result["primary_owner"]},
                {"type": "slack", "target": "#critical-alerts"},
                {"type": "email", "target": triage_result["primary_owner"]}
            ])
        elif alert.severity == "high":
            notification_channels.extend([
                {"type": "slack", "target": f"#{triage_result['primary_team']}-alerts"},
                {"type": "email", "target": triage_result["primary_owner"]}
            ])
        else:
            notification_channels.append({
                "type": "ticket", 
                "target": triage_result["primary_team"]
            })
        
        return {
            "channels": notification_channels,
            "escalation_enabled": triage_result["escalation_needed"],
            "escalation_path": triage_result["escalation_path"],
            "urgency": triage_result["urgency_level"]
        }
    
    def _format_rca_data(self, rca_data: Dict[str, Any]) -> str:
        """Format RCA data for prompt."""
        if not rca_data:
            return "No RCA data available"
        
        formatted = []
        for key, value in rca_data.items():
            if key != "llm_analysis":  # Skip the raw LLM response
                formatted.append(f"{key}: {value}")
        
        return "\n".join(formatted)
    
    def can_handle(self, alert: Alert) -> bool:
        """Can handle alerts that have RCA but no triage."""
        return bool(alert.root_cause_analysis) and not bool(alert.triage_result)
    def get_summary_report(self) -> str:
        """Return a single-line summary report of this agent's purpose."""
        return "🎯 Routes alerts to appropriate teams and initiates escalation with intelligent service analysis"
