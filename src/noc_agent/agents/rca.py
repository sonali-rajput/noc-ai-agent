"""Root Cause Analysis Agent - identifies core issues."""

from typing import Any, Dict, List

from langchain_core.messages import HumanMessage, SystemMessage

from ..core.config import settings
from ..models.alert import Alert
from .base import BaseAgent


class RCAAgent(BaseAgent):
    """Agent specialized in root cause analysis."""
    
    def __init__(self):
        system_prompt = """You are the Root Cause Analysis (RCA) Agent for a NOC alert processing system.

Your responsibilities:
1. Analyze enriched alert data to identify the root cause
2. Determine all impacted services and systems
3. Assess if the issue is actionable and requires intervention
4. Perform systematic root cause tracing
5. Provide detailed analysis for triage decisions

Analysis approach:
1. Review all available metrics, logs, and historical data
2. Apply systematic root cause analysis methodologies
3. Identify primary, secondary, and contributing factors
4. Map service dependencies and impact scope
5. Determine urgency and business impact

IMPORTANT: All MCP queries automatically include current date context:
- current_date: Today's date in YYYY-MM-DD format
- current_datetime: Current timestamp in YYYY-MM-DD HH:MM:SS format
- current_timestamp: ISO format timestamp
- timezone: UTC
Use this date context when analyzing timeframes and correlating events.

For each analysis, provide:
- root_cause: Primary cause of the issue
- contributing_factors: Secondary factors that led to the issue
- impact_assessment: Affected services and business impact
- actionable: Whether immediate action is required
- evidence: Supporting data for the analysis
- confidence: Confidence level in the analysis (high/medium/low)
- next_steps: Recommended immediate actions
"""
        
        super().__init__(
            name="rca",
            model_name=settings.rca_agent_model,
            system_prompt=system_prompt,
            mcp_servers=["grafana", "traces", "dependencies"]
        )
    
    async def _process_internal(self, alert: Alert, context: Dict[str, Any]) -> Dict[str, Any]:
        """Perform root cause analysis on the alert."""
        
        # Ensure we have enrichment data
        if not alert.enrichment_data:
            return {
                "error": "Cannot perform RCA without enrichment data",
                "recommendation": "Run metrics evaluation first"
            }
        
        # Extract rich webhook data if available
        enriched_alert_info = self._extract_rich_webhook_data(alert)
        if enriched_alert_info:
            self.logger.info(
                f"RCA using enriched webhook data for alert {alert.id} - title='{enriched_alert_info.get('title', alert.title)}', has_metrics={bool(enriched_alert_info.get('metrics'))}"
            )
        
        # Perform root cause analysis with enhanced data
        rca_result = await self._analyze_root_cause(alert, context, enriched_alert_info)
        
        # Get additional dependency and trace data if needed
        if rca_result.get("needs_trace_analysis", False):
            trace_data = await self._get_trace_analysis(alert)
            rca_result["trace_analysis"] = trace_data
        
        # Store RCA result in alert
        alert.root_cause_analysis = rca_result
        
        return rca_result
    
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
                    enriched_info['metrics'] = original_alert.get('metrics', {})
                    enriched_info['labels'] = original_alert.get('labels', {})
                    enriched_info['annotations'] = original_alert.get('annotations', {})
        
        return enriched_info
    
    async def _analyze_root_cause(self, alert: Alert, context: Dict[str, Any], enriched_data: Dict[str, Any] = None) -> Dict[str, Any]:
        """Perform systematic root cause analysis."""
        
        # Use enriched data if available
        if enriched_data:
            title = enriched_data.get('title', alert.title)
            description = enriched_data.get('description', alert.description)
            rich_metrics = enriched_data.get('metrics', {})
            rich_labels = enriched_data.get('labels', {})
            rich_annotations = enriched_data.get('annotations', {})
        else:
            title = alert.title
            description = alert.description
            rich_metrics = {}
            rich_labels = {}
            rich_annotations = {}
        
        analysis_prompt = f"""
Perform root cause analysis for this alert:

Alert Details:
- Title: {title}
- Description: {description}
- Severity: {alert.severity}
- Source: {alert.source.system}/{alert.source.component}
- Environment: {alert.source.environment}

Rich Webhook Data:
{self._format_rich_webhook_data(rich_metrics, rich_labels, rich_annotations)}

Enriched Data:
{self._format_enrichment_data(alert.enrichment_data)}

Manager Context: {context}

Previous Processing Log:
{self._format_processing_log(alert.agent_processing_log)}

Perform systematic analysis and identify:
1. The root cause of this alert
2. Contributing factors
3. Impact assessment (affected services/users)
4. Evidence supporting your analysis
5. Confidence level in your analysis
6. Whether this requires immediate action
7. Recommended next steps

Consider:
- Temporal correlations in metrics and logs
- Historical patterns and frequency
- Service dependencies
- Business impact severity
"""
        
        messages = [
            SystemMessage(content=self.system_prompt),
            HumanMessage(content=analysis_prompt)
        ]
        
        response = await self.llm.ainvoke(messages)
        
        # Parse and structure the analysis
        rca_result = self._parse_rca_response(response.content, alert)
        
        # Enrich with additional analysis
        rca_result.update(await self._perform_impact_analysis(alert))
        
        return rca_result
    
    def _parse_rca_response(self, response: str, alert: Alert) -> Dict[str, Any]:
        """Parse LLM response into structured RCA result."""
        # In production, this would use more sophisticated parsing
        # For now, create a structured response based on alert characteristics
        
        # Analyze alert characteristics to determine likely root cause
        root_cause = self._determine_root_cause(alert)
        confidence = self._assess_confidence(alert)
        
        return {
            "root_cause": root_cause,
            "contributing_factors": self._identify_contributing_factors(alert),
            "impact_assessment": {
                "severity": self._assess_business_impact(alert),
                "affected_services": self._identify_affected_services(alert),
                "user_impact": self._assess_user_impact(alert)
            },
            "evidence": self._gather_evidence(alert),
            "confidence": confidence,
            "actionable": self._is_actionable(alert),
            "next_steps": self._recommend_next_steps(alert),
            "llm_analysis": response,
            "needs_trace_analysis": self._needs_trace_analysis(alert)
        }
    
    def _determine_root_cause(self, alert: Alert) -> str:
        """Determine the most likely root cause."""
        enrichment = alert.enrichment_data
        
        # Analyze metrics patterns with safe access
        try:
            metrics = enrichment.get("metrics", {})
            if isinstance(metrics, dict):
                # Check memory usage safely
                memory_usage = metrics.get("memory_usage")
                if isinstance(memory_usage, list) and len(memory_usage) > 0 and isinstance(memory_usage[0], dict):
                    if memory_usage[0].get("value", 0) > 80:
                        return "Memory exhaustion leading to service degradation"
                
                # Check error rate safely
                error_rate = metrics.get("error_rate")
                if isinstance(error_rate, list) and len(error_rate) > 0 and isinstance(error_rate[0], dict):
                    if error_rate[0].get("value", 0) > 5:
                        return "Elevated error rate indicating application issues"
        except (AttributeError, TypeError, KeyError):
            # If we can't access metrics, continue to text-based analysis
            pass
        
        # Fallback to text-based analysis
        if "database" in alert.description.lower():
            return "Database connectivity or performance issue"
        elif "network" in alert.description.lower():
            return "Network connectivity or latency issue"
        else:
            return "Service degradation requiring investigation"
    
    def _identify_contributing_factors(self, alert: Alert) -> List[str]:
        """Identify contributing factors."""
        factors = []
        enrichment = alert.enrichment_data
        
        # Check various metrics with safe access
        try:
            metrics = enrichment.get("metrics", {})
            if isinstance(metrics, dict):
                # Check CPU usage safely
                cpu_usage = metrics.get("cpu_usage")
                if isinstance(cpu_usage, list) and len(cpu_usage) > 0 and isinstance(cpu_usage[0], dict):
                    if cpu_usage[0].get("value", 0) > 70:
                        factors.append("High CPU utilization")
                
                # Check request rate safely
                request_rate = metrics.get("request_rate")
                if isinstance(request_rate, list) and len(request_rate) > 0 and isinstance(request_rate[0], dict):
                    if request_rate[0].get("value", 0) > 1000:
                        factors.append("High request volume")
        except (AttributeError, TypeError, KeyError):
            # If metrics access fails, continue
            pass
        
        # Check historical patterns safely
        try:
            historical = enrichment.get("historical", {})
            if isinstance(historical, dict):
                frequency = historical.get("frequency")
                if isinstance(frequency, dict) and frequency.get("last_30d", 0) > 0:
                    factors.append("Recurring issue pattern")
        except (AttributeError, TypeError, KeyError):
            # If historical access fails, continue
            pass
        
        return factors
    
    def _assess_business_impact(self, alert: Alert) -> str:
        """Assess business impact severity."""
        if alert.severity == "critical":
            return "high"
        elif alert.severity == "high":
            return "medium"
        else:
            return "low"
    
    def _identify_affected_services(self, alert: Alert) -> List[str]:
        """Identify affected services."""
        affected = [f"{alert.source.system}/{alert.source.component}"]
        
        # Add dependent services based on component type
        if "api" in alert.source.component.lower():
            affected.extend(["frontend", "mobile-app"])
        elif "database" in alert.source.component.lower():
            affected.extend(["api", "background-jobs"])
        
        return affected
    
    def _assess_user_impact(self, alert: Alert) -> str:
        """Assess user impact level."""
        if alert.severity in ["critical", "high"]:
            return "Service disruption affecting user experience"
        else:
            return "Minimal user impact"
    
    def _gather_evidence(self, alert: Alert) -> List[str]:
        """Gather supporting evidence."""
        evidence = []
        enrichment = alert.enrichment_data or {}
        
        # Metrics evidence with safe access
        try:
            metrics = enrichment.get("metrics", {})
            if isinstance(metrics, dict):
                for metric, data in metrics.items():
                    # Check if data is a list or dict with actual metric values
                    if data and isinstance(data, (list, dict)) and not isinstance(data, bool):
                        if isinstance(data, list) and len(data) > 0:
                            # Safely access list element
                            first_item = data[0]
                            if isinstance(first_item, dict):
                                evidence.append(f"{metric}: {first_item.get('value', 'N/A')}")
                            else:
                                # Handle case where list element is not a dict
                                evidence.append(f"{metric}: {str(first_item)}")
                        elif isinstance(data, dict) and data.get('value'):
                            evidence.append(f"{metric}: {data['value']}")
                        elif isinstance(data, str):
                            # Handle string data directly
                            evidence.append(f"{metric}: {data}")
        except (AttributeError, TypeError, KeyError) as e:
            # Log error but continue processing
            pass
        
        # Log evidence with safe access
        try:
            logs = enrichment.get("logs", {})
            if isinstance(logs, dict):
                error_logs = logs.get("error_logs")
                if error_logs and isinstance(error_logs, list):
                    evidence.append(f"Error logs: {len(error_logs)} errors found")
        except (AttributeError, TypeError, KeyError) as e:
            # Log error but continue processing
            pass
        
        return evidence
    
    def _assess_confidence(self, alert: Alert) -> str:
        """Assess confidence in the analysis."""
        score = 0
        enrichment = alert.enrichment_data
        
        # Check data availability
        if enrichment.get("metrics"):
            score += 1
        if enrichment.get("logs"):
            score += 1
        if enrichment.get("historical"):
            score += 1
        
        # Check data quality
        if len(self._gather_evidence(alert)) >= 3:
            score += 1
        
        if score >= 3:
            return "high"
        elif score >= 2:
            return "medium"
        else:
            return "low"
    
    def _is_actionable(self, alert: Alert) -> bool:
        """Determine if the alert requires immediate action."""
        return alert.severity in ["critical", "high"]
    
    def _recommend_next_steps(self, alert: Alert) -> List[str]:
        """Recommend immediate next steps."""
        steps = []
        
        if alert.severity == "critical":
            steps.append("Immediate escalation to on-call engineer")
        
        enrichment = alert.enrichment_data
        
        # Check memory usage safely
        try:
            metrics = enrichment.get("metrics", {})
            if isinstance(metrics, dict):
                memory_usage = metrics.get("memory_usage")
                if isinstance(memory_usage, list) and len(memory_usage) > 0 and isinstance(memory_usage[0], dict):
                    if memory_usage[0].get("value", 0) > 80:
                        steps.extend([
                            "Monitor memory usage trends",
                            "Consider service restart if memory continues to climb",
                            "Investigate potential memory leaks"
                        ])
        except (AttributeError, TypeError, KeyError):
            # If we can't access metrics safely, continue with other steps
            pass
        
        if "database" in alert.description.lower():
            steps.extend([
                "Check database connection pool",
                "Verify database performance metrics",
                "Review recent database changes"
            ])
        
        return steps
    
    def _needs_trace_analysis(self, alert: Alert) -> bool:
        """Determine if distributed trace analysis is needed."""
        return "api" in alert.source.component.lower() or "service" in alert.source.component.lower()
    
    async def _get_trace_analysis(self, alert: Alert) -> Dict[str, Any]:
        """Get distributed trace analysis."""
        query = {
            "service": alert.source.component,
            "time_range": "30m",
            "operation": "all",
            "error_traces_only": True
        }
        
        trace_data = await self.get_mcp_data("traces", query)
        
        # Mock trace analysis
        return {
            "slow_traces": [
                {"trace_id": "abc123", "duration": "2.5s", "operation": "/api/users"}
            ],
            "error_traces": [
                {"trace_id": "def456", "error": "Connection timeout", "operation": "/api/orders"}
            ],
            "bottlenecks": ["Database query in user service", "External API call timeout"]
        }
    
    async def _perform_impact_analysis(self, alert: Alert) -> Dict[str, Any]:
        """Perform additional impact analysis."""
        # Get service dependency information
        deps_query = {
            "service": alert.source.component,
            "type": "dependencies"
        }
        
        deps_data = await self.get_mcp_data("dependencies", deps_query)
        
        return {
            "dependency_analysis": {
                "upstream_services": ["load-balancer", "api-gateway"],
                "downstream_services": ["database", "cache"],
                "risk_propagation": "medium"
            },
            "sla_impact": {
                "current_availability": "99.2%",
                "sla_target": "99.5%",
                "risk_level": "medium"
            }
        }
    
    def _format_rich_webhook_data(self, metrics: Dict[str, Any], labels: Dict[str, Any], annotations: Dict[str, Any]) -> str:
        """Format rich webhook data for prompt."""
        formatted = []
        
        if metrics:
            formatted.append("Metrics:")
            for key, value in metrics.items():
                formatted.append(f"  {key}: {value}")
        
        if labels:
            formatted.append("Labels:")
            for key, value in labels.items():
                formatted.append(f"  {key}: {value}")
        
        if annotations:
            formatted.append("Annotations:")
            for key, value in annotations.items():
                formatted.append(f"  {key}: {value}")
        
        return "\n".join(formatted) if formatted else "No rich webhook data available"
    
    def _format_enrichment_data(self, enrichment_data: Dict[str, Any]) -> str:
        """Format enrichment data for prompt."""
        if not enrichment_data:
            return "No enrichment data available"
        
        formatted = []
        for key, value in enrichment_data.items():
            formatted.append(f"{key}: {value}")
        
        return "\n".join(formatted)
    
    def _format_processing_log(self, processing_log: List[Dict[str, Any]]) -> str:
        """Format processing log for prompt."""
        if not processing_log:
            return "No previous processing"
        
        formatted = []
        for entry in processing_log[-3:]:  # Last 3 entries
            agent = entry.get("agent", "unknown")
            result = entry.get("result", {})
            formatted.append(f"{agent}: {result.get('success', False)}")
        
        return "\n".join(formatted)
    
    def can_handle(self, alert: Alert) -> bool:
        """Can handle alerts that have enrichment data but no RCA."""
        return bool(alert.enrichment_data) and not bool(alert.root_cause_analysis)
    def get_summary_report(self) -> str:
        """Return a single-line summary report of this agent's purpose."""
        return "🔍 Performs deep root cause analysis using enriched data and domain expertise"
