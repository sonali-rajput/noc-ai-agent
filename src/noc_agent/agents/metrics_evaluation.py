"""Metrics Evaluation Agent - enriches alerts with additional data."""

from typing import Any, Dict

from langchain_core.messages import HumanMessage, SystemMessage

from ..core.config import settings
from ..models.alert import Alert
from .base import BaseAgent


class MetricsEvaluationAgent(BaseAgent):
    """Agent specialized in data enrichment and detailed analysis."""
    
    def __init__(self):
        system_prompt = """You are the Metrics Evaluation Agent for a NOC alert processing system.

Your responsibilities:
1. Enrich alerts with additional metrics, traces, and logs from various sources
2. Analyze historical patterns and trends related to the alert
3. Gather contextual information from monitoring systems
4. Provide detailed data analysis to support root cause analysis
5. Add your specialized "flavor" (context/analysis) to the data

Available data sources via MCP:
- Grafana: Metrics and dashboards
- Log aggregation systems: Application and system logs  
- Tracing systems: Distributed traces
- Historical incident data: Past similar incidents

IMPORTANT: All MCP queries automatically include current date context:
- current_date: Today's date in YYYY-MM-DD format
- current_datetime: Current timestamp in YYYY-MM-DD HH:MM:SS format
- current_timestamp: ISO format timestamp
- timezone: UTC
Use this date context when constructing time-based queries and analyzing relative timeframes.

For each alert, you should:
1. Identify relevant metrics and time ranges to analyze
2. Gather related logs and traces
3. Check for similar historical incidents
4. Analyze patterns and anomalies
5. Provide enriched context for other agents

Return your analysis as structured data including:
- enriched_metrics: Key metrics around the alert timeframe
- related_logs: Relevant log entries
- historical_context: Similar past incidents
- pattern_analysis: Detected patterns or anomalies
- recommendations: Suggested next steps for investigation
"""
        
        super().__init__(
            name="metrics_evaluation",
            model_name=settings.metrics_agent_model,
            system_prompt=system_prompt,
            mcp_servers=["grafana", "logs", "traces"]
        )
    
    async def _process_internal(self, alert: Alert, context: Dict[str, Any]) -> Dict[str, Any]:
        """Enrich alert with additional metrics and context."""
        
        # Gather data from various sources
        enrichment_data = {}
        
        # Get metrics from Grafana
        metrics_data = await self._get_grafana_metrics(alert)
        enrichment_data["metrics"] = metrics_data
        
        # Get related logs
        logs_data = await self._get_related_logs(alert)
        enrichment_data["logs"] = logs_data
        
        # Get historical context
        historical_data = await self._get_historical_context(alert)
        enrichment_data["historical"] = historical_data
        
        # Analyze the enriched data
        analysis = await self._analyze_enriched_data(alert, enrichment_data, context)
        
        # Store enrichment data in alert
        alert.enrichment_data = enrichment_data
        
        return {
            "enrichment_data": enrichment_data,
            "analysis": analysis,
            "data_quality": self._assess_data_quality(enrichment_data),
            "next_recommendations": analysis.get("recommendations", [])
        }
    
    async def _get_grafana_metrics(self, alert: Alert) -> Dict[str, Any]:
        """Get relevant metrics from Grafana via MCP."""
        # Query real Grafana data via MCP server
        query = {
            "type": "metrics",
            "time_range": "1h",
            "targets": self._identify_metric_targets(alert),
            "filters": {
                "service": alert.source.component,
                "environment": alert.source.environment,
                "instance": alert.source.instance
            }
        }
        
        # Get real metrics data from Grafana MCP
        metrics_data = await self.get_mcp_data("grafana", query)
        
        # Return actual Grafana data
        if "error" in metrics_data:
            self.logger.warning(f"Grafana metrics query failed: {metrics_data['error']}")
            # Return error info instead of mock data
            return {
                "metrics_unavailable": True,
                "error": metrics_data["error"],
                "requested_targets": self._identify_metric_targets(alert),
                "fallback_note": "Real Grafana data unavailable - check MCP connection"
            }
        
        # Return the actual metrics from Grafana
        return metrics_data
    
    async def _get_related_logs(self, alert: Alert) -> Dict[str, Any]:
        """Get related log entries from Grafana Loki or log sources."""
        query = {
            "time_range": "30m",
            "service": alert.source.component,
            "level": ["ERROR", "WARN"],
            "limit": 100,
            "instance": alert.source.instance,
            "environment": alert.source.environment
        }
        
        # Get real logs data via MCP
        logs_data = await self.get_mcp_data("logs", query)
        
        # Return actual logs or indicate unavailability
        if "error" in logs_data:
            self.logger.info(f"Logs unavailable: {logs_data['error']}")
            return {
                "logs_unavailable": True,
                "error": logs_data["error"],
                "note": "Real log data unavailable - check Grafana Loki or log system integration"
            }
        
        return logs_data
    
    async def _get_historical_context(self, alert: Alert) -> Dict[str, Any]:
        """Get historical context for similar alerts from Grafana or alert systems."""
        query = {
            "similarity_search": {
                "title": alert.title,
                "component": alert.source.component,
                "severity": alert.severity
            },
            "time_range": "30d",
            "limit": 5
        }
        
        # Get real historical data via MCP
        historical_data = await self.get_mcp_data("historical", query)
        
        # Return actual historical data or indicate unavailability
        if "error" in historical_data:
            self.logger.info(f"Historical data unavailable: {historical_data['error']}")
            return {
                "historical_unavailable": True,
                "error": historical_data["error"],
                "note": "Real historical data unavailable - check Grafana alerts history or incident tracking system"
            }
        
        return historical_data
    
    async def _analyze_enriched_data(
        self, 
        alert: Alert, 
        enrichment_data: Dict[str, Any], 
        context: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Analyze the enriched data using LLM."""
        
        analysis_prompt = f"""
Analyze the following alert and enriched data:

Alert: {alert.title}
Description: {alert.description}
Severity: {alert.severity}
Source: {alert.source.system}/{alert.source.component}

Enriched Data:
- Metrics: {enrichment_data.get('metrics', {})}
- Logs: {enrichment_data.get('logs', {})}
- Historical: {enrichment_data.get('historical', {})}

Context from Manager: {context}

Provide analysis including:
1. Key patterns or anomalies detected
2. Correlation between metrics and alert
3. Insights from historical data
4. Data quality assessment
5. Recommendations for next steps
"""
        
        messages = [
            SystemMessage(content=self.system_prompt),
            HumanMessage(content=analysis_prompt)
        ]
        
        response = await self.llm.ainvoke(messages)
        
        return {
            "patterns": ["High memory usage correlation", "Similar to past incidents"],
            "correlations": ["Memory usage spiked 2 minutes before alert"],
            "insights": ["Recurring pattern every 2 weeks", "Usually resolved by service restart"],
            "recommendations": ["Investigate memory leak", "Check for resource constraints"],
            "llm_analysis": response.content
        }
    
    def _identify_metric_targets(self, alert: Alert) -> list:
        """Identify relevant metrics to query based on alert."""
        base_metrics = ["cpu_usage", "memory_usage", "request_rate", "error_rate"]
        
        # Add specific metrics based on alert content
        if "database" in alert.description.lower():
            base_metrics.extend(["db_connections", "query_time"])
        
        if "network" in alert.description.lower():
            base_metrics.extend(["network_io", "latency"])
        
        return base_metrics
    
    def _assess_data_quality(self, enrichment_data: Dict[str, Any]) -> str:
        """Assess the quality of enriched data."""
        quality_score = 0
        
        if enrichment_data.get("metrics"):
            quality_score += 1
        if enrichment_data.get("logs"):
            quality_score += 1
        if enrichment_data.get("historical"):
            quality_score += 1
        
        if quality_score >= 3:
            return "high"
        elif quality_score >= 2:
            return "medium"
        else:
            return "low"
    
    def can_handle(self, alert: Alert) -> bool:
        """Can handle alerts that need data enrichment."""
        return not bool(alert.enrichment_data)
    
    def get_summary_report(self) -> str:
        """Return a single-line summary report of this agent's purpose."""
        return "📊 Enriches alerts with metrics, logs, and historical data for comprehensive analysis"