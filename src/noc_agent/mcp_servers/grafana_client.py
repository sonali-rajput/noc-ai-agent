"""Grafana MCP client integration."""

import json
import subprocess
from typing import Any, Dict, List, Optional

from ..core.config import settings
from ..core.logging import LoggerMixin


class GrafanaMCPClient(LoggerMixin):
    """Client for interacting with Grafana MCP server."""
    
    def __init__(self):
        """Initialize the Grafana MCP client."""
        self.grafana_url = settings.grafana_url
        self.grafana_api_key = settings.grafana_api_key
    
    async def query_metrics(
        self,
        dashboard_uid: Optional[str] = None,
        time_range: str = "1h",
        targets: Optional[List[str]] = None,
        filters: Optional[Dict[str, str]] = None
    ) -> Dict[str, Any]:
        """Query metrics from Grafana via MCP server."""
        
        try:
            # Prepare the MCP command (matching your configuration)
            command = [
                "docker", "run", "-i", "--rm",
                "-e", "GRAFANA_URL",
                "-e", "GRAFANA_API_KEY", 
                "mcp/grafana:latest",
                "-t", "stdio"
            ]
            
            # Prepare the query
            query = {
                "method": "query_metrics",
                "params": {
                    "dashboard_uid": dashboard_uid,
                    "time_range": time_range,
                    "targets": targets or [],
                    "filters": filters or {}
                }
            }
            
            # Execute the MCP command
            result = await self._execute_mcp_command(command, query)
            
            self.logger.info(
                "Grafana metrics query completed",
                dashboard_uid=dashboard_uid,
                time_range=time_range,
                targets_count=len(targets or [])
            )
            
            return result
            
        except Exception as e:
            self.logger.error(
                "Error querying Grafana metrics",
                error=str(e),
                dashboard_uid=dashboard_uid
            )
            return {"error": str(e)}
    
    async def get_dashboard_info(self, dashboard_uid: str) -> Dict[str, Any]:
        """Get dashboard information from Grafana."""
        
        try:
            command = [
                "docker", "run", "-i", "--rm",
                "-e", "GRAFANA_URL",
                "-e", "GRAFANA_API_KEY", 
                "mcp/grafana:latest",
                "-t", "stdio"
            ]
            
            query = {
                "method": "get_dashboard",
                "params": {
                    "dashboard_uid": dashboard_uid
                }
            }
            
            result = await self._execute_mcp_command(command, query)
            
            self.logger.info(
                "Dashboard info retrieved",
                dashboard_uid=dashboard_uid
            )
            
            return result
            
        except Exception as e:
            self.logger.error(
                "Error getting dashboard info",
                error=str(e),
                dashboard_uid=dashboard_uid
            )
            return {"error": str(e)}
    
    async def search_dashboards(
        self,
        query: str,
        tags: Optional[List[str]] = None,
        limit: int = 10
    ) -> Dict[str, Any]:
        """Search for dashboards in Grafana."""
        
        try:
            command = [
                "docker", "run", "-i", "--rm",
                "-e", "GRAFANA_URL",
                "-e", "GRAFANA_API_KEY", 
                "mcp/grafana:latest",
                "-t", "stdio"
            ]
            
            search_query = {
                "method": "search_dashboards",
                "params": {
                    "query": query,
                    "tags": tags or [],
                    "limit": limit
                }
            }
            
            result = await self._execute_mcp_command(command, search_query)
            
            self.logger.info(
                "Dashboard search completed",
                query=query,
                results_count=len(result.get("dashboards", []))
            )
            
            return result
            
        except Exception as e:
            self.logger.error(
                "Error searching dashboards",
                error=str(e),
                query=query
            )
            return {"error": str(e)}
    
    async def get_alerts(
        self,
        state: Optional[str] = None,
        dashboard_uid: Optional[str] = None
    ) -> Dict[str, Any]:
        """Get alerts from Grafana."""
        
        try:
            command = [
                "docker", "run", "-i", "--rm",
                "-e", "GRAFANA_URL",
                "-e", "GRAFANA_API_KEY", 
                "mcp/grafana:latest",
                "-t", "stdio"
            ]
            
            query = {
                "method": "get_alerts",
                "params": {
                    "state": state,
                    "dashboard_uid": dashboard_uid
                }
            }
            
            result = await self._execute_mcp_command(command, query)
            
            self.logger.info(
                "Grafana alerts retrieved",
                state=state,
                dashboard_uid=dashboard_uid,
                alerts_count=len(result.get("alerts", []))
            )
            
            return result
            
        except Exception as e:
            self.logger.error(
                "Error getting Grafana alerts",
                error=str(e),
                state=state
            )
            return {"error": str(e)}
    
    async def _execute_mcp_command(
        self,
        command: List[str],
        query: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Execute MCP command and return parsed result."""
        
        try:
            # Convert query to JSON for stdin
            query_json = json.dumps(query)
            
            # Execute the command
            process = await self._run_subprocess(command, query_json)
            
            if process.returncode != 0:
                raise Exception(f"MCP command failed with code {process.returncode}: {process.stderr}")
            
            # Parse the result
            if process.stdout:
                result = json.loads(process.stdout)
                return result
            else:
                return {"error": "No output from MCP server"}
                
        except json.JSONDecodeError as e:
            self.logger.error("Failed to parse MCP response", error=str(e))
            return {"error": f"JSON decode error: {str(e)}"}
        except Exception as e:
            self.logger.error("MCP command execution failed", error=str(e))
            return {"error": str(e)}
    
    async def _run_subprocess(self, command: List[str], stdin_data: str):
        """Run subprocess asynchronously."""
        import asyncio
        import os
        
        # Set environment variables for the subprocess
        env = os.environ.copy()
        env["GRAFANA_URL"] = self.grafana_url
        env["GRAFANA_API_KEY"] = self.grafana_api_key
        
        process = await asyncio.create_subprocess_exec(
            *command,
            stdin=asyncio.subprocess.PIPE,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
            env=env
        )
        
        stdout, stderr = await process.communicate(stdin_data.encode())
        
        # Create a mock process object with the needed attributes
        class ProcessResult:
            def __init__(self, returncode, stdout, stderr):
                self.returncode = returncode
                self.stdout = stdout.decode() if stdout else None
                self.stderr = stderr.decode() if stderr else None
        
        return ProcessResult(process.returncode, stdout, stderr)