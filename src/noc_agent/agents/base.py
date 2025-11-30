"""Base agent class."""

import time
from datetime import datetime
from abc import ABC, abstractmethod
from typing import Any, Dict, List, Optional

from langchain_core.language_models import BaseChatModel
from langchain_openai import ChatOpenAI
from langchain_google_genai import ChatGoogleGenerativeAI

from ..core.config import settings
from ..core.logging import LoggerMixin
from ..models.alert import Alert, ProcessingResult


class BaseAgent(ABC, LoggerMixin):
    """Base class for all agents."""
    
    def __init__(
        self,
        name: str,
        model_name: str,
        system_prompt: str,
        mcp_servers: Optional[List[str]] = None
    ):
        self.name = name
        self.model_name = model_name
        self.system_prompt = system_prompt
        self.mcp_servers = mcp_servers or []
        self.llm = self._create_llm()
        self.called_by = None  # Track which agent called this one
        
    def _create_llm(self) -> BaseChatModel:
        """Create LLM instance based on model name."""
        if self.model_name.startswith("gpt"):
            return ChatOpenAI(
                model=self.model_name,
                api_key=settings.openai_api_key,
                temperature=0.1
            )
        elif self.model_name.startswith("gemini"):
            return ChatGoogleGenerativeAI(
                model=self.model_name,
                api_key=settings.gemini_api_key,
                temperature=0.1
            )
        else:
            raise ValueError(f"Unsupported model: {self.model_name}")
    
    async def process(self, alert: Alert, context: Optional[Dict[str, Any]] = None) -> ProcessingResult:
        """Process an alert and return results."""
        start_time = time.time()
        context = context or {}
        
        try:
            self.logger.info(
                "Starting alert processing",
                agent=self.name,
                alert_id=str(alert.id),
                severity=alert.severity
            )
            
            result_data = await self._process_internal(alert, context)
            
            processing_time = time.time() - start_time
            
            result = ProcessingResult(
                agent_name=self.name,
                success=True,
                data=result_data,
                processing_time=processing_time
            )
            
            # Log the processing step with caller information
            alert.agent_processing_log.append({
                "agent": self.name,
                "called_by": self.called_by,
                "summary_report": self.get_summary_report(),
                "result": result.model_dump(),
                "timestamp": result.timestamp.isoformat()
            })
            
            self.logger.info(
                "Completed alert processing",
                agent=self.name,
                alert_id=str(alert.id),
                processing_time=processing_time,
                success=True
            )
            
            return result
            
        except Exception as e:
            processing_time = time.time() - start_time
            
            self.logger.error(
                f"Error processing alert for agent {self.name}: alert_id={str(alert.id)}, error={str(e)}, processing_time={processing_time}"
            )
            
            return ProcessingResult(
                agent_name=self.name,
                success=False,
                error=str(e),
                processing_time=processing_time
            )
    
    @abstractmethod
    async def _process_internal(self, alert: Alert, context: Dict[str, Any]) -> Dict[str, Any]:
        """Internal processing logic to be implemented by subclasses."""
        pass
    
    def can_handle(self, alert: Alert) -> bool:
        """Check if this agent can handle the given alert."""
        return True  # Base implementation accepts all alerts
    
    def set_caller(self, caller_agent_name: str):
        """Set which agent called this one for tracking purposes."""
        self.called_by = caller_agent_name
    
    @abstractmethod
    def get_summary_report(self) -> str:
        """Return a single-line summary report of this agent's purpose and key findings."""
        pass
    
    async def get_mcp_data(self, server_name: str, query: Dict[str, Any]) -> Dict[str, Any]:
        """Get data from MCP server with current date context."""
        # Add current date context to all MCP queries
        current_date = datetime.now()
        query_with_date = {
            **query,
            "current_date": current_date.strftime("%Y-%m-%d"),
            "current_datetime": current_date.strftime("%Y-%m-%d %H:%M:%S"),
            "current_timestamp": current_date.isoformat(),
            "timezone": "UTC"
        }
        
        self.logger.info(
            "Requesting MCP data with date context",
            server=server_name,
            query=query_with_date,
            current_date=current_date.strftime("%Y-%m-%d")
        )
        
        # Route to appropriate MCP server
        if server_name == "grafana" or server_name == "metrics":
            return await self._get_grafana_data(query_with_date)
        elif server_name == "logs":
            return await self._get_logs_data(query_with_date)
        elif server_name == "historical":
            return await self._get_historical_data(query_with_date)
        else:
            self.logger.warning(f"Unknown MCP server: {server_name}")
            return {"error": f"Unknown MCP server: {server_name}"}
    
    async def _get_grafana_data(self, query: Dict[str, Any]) -> Dict[str, Any]:
        """Get data from Grafana via HTTP API (direct alternative to MCP)."""
        from ..mcp_servers.grafana_http_client import GrafanaHTTPClient
        
        try:
            grafana_client = GrafanaHTTPClient()
            
            # Map query types to Grafana HTTP API methods
            query_type = query.get("type", "metrics")
            
            if query_type == "metrics":
                return await grafana_client.query_metrics(
                    dashboard_uid=query.get("dashboard_uid"),
                    time_range=query.get("time_range", "1h"),
                    targets=query.get("targets"),
                    filters=query.get("filters")
                )
            elif query_type == "alerts":
                return await grafana_client.get_alerts(
                    state=query.get("state"),
                    dashboard_uid=query.get("dashboard_uid")
                )
            elif query_type == "dashboard":
                return await grafana_client.get_dashboard_info(
                    query.get("dashboard_uid")
                )
            elif query_type == "logs":
                # For logs, we can search for log-related dashboards
                search_result = await grafana_client.search_dashboards(
                    query="logs loki",
                    limit=5
                )
                return {
                    "logs_dashboards": search_result.get("dashboards", []),
                    "note": "Log data available through Grafana dashboards"
                }
            elif query_type == "historical":
                # For historical data, search for relevant dashboards
                search_terms = []
                if query.get("similarity_search"):
                    search_terms.append(query["similarity_search"].get("component", ""))
                
                search_result = await grafana_client.search_dashboards(
                    query=" ".join(search_terms) if search_terms else "alerts",
                    limit=5
                )
                return {
                    "historical_dashboards": search_result.get("dashboards", []),
                    "note": "Historical data available through Grafana dashboards"
                }
            else:
                # Default to metrics query
                return await grafana_client.query_metrics()
                
        except Exception as e:
            self.logger.error(f"Grafana HTTP API error: {e}")
            return {"error": str(e)}
    
    async def _get_logs_data(self, query: Dict[str, Any]) -> Dict[str, Any]:
        """Get logs data (could be from Grafana Loki or other log systems)."""
        # For now, try to get logs from Grafana if it has Loki integration
        grafana_query = {
            "type": "logs",
            "time_range": query.get("time_range", "30m"),
            "service": query.get("service"),
            "level": query.get("level", ["ERROR", "WARN"]),
            "limit": query.get("limit", 100)
        }
        
        return await self._get_grafana_data(grafana_query)
    
    async def _get_historical_data(self, query: Dict[str, Any]) -> Dict[str, Any]:
        """Get historical data (could be from Grafana or other systems)."""
        # Try to get historical data from Grafana dashboards
        grafana_query = {
            "type": "historical",
            "time_range": query.get("time_range", "30d"),
            "similarity_search": query.get("similarity_search"),
            "limit": query.get("limit", 5)
        }
        
        return await self._get_grafana_data(grafana_query)
    
    def __repr__(self) -> str:
        return f"{self.__class__.__name__}(name='{self.name}', model='{self.model_name}')"