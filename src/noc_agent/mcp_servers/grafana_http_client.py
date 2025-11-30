"""Direct HTTP-based Grafana client (alternative to MCP stdio)."""

import aiohttp
import asyncio
from typing import Any, Dict, List, Optional
from datetime import datetime, timedelta

from ..core.config import settings
from ..core.logging import LoggerMixin


class GrafanaHTTPClient(LoggerMixin):
    """Direct HTTP client for Grafana API (MCP alternative)."""
    
    def __init__(self):
        """Initialize the Grafana HTTP client."""
        self.grafana_url = settings.grafana_url.rstrip('/')
        self.grafana_api_key = settings.grafana_api_key
        self.base_headers = {
            'Authorization': f'Bearer {self.grafana_api_key}',
            'Content-Type': 'application/json'
        }
    
    async def query_metrics(
        self,
        dashboard_uid: Optional[str] = None,
        time_range: str = "1h",
        targets: Optional[List[str]] = None,
        filters: Optional[Dict[str, str]] = None
    ) -> Dict[str, Any]:
        """Query metrics from Grafana via HTTP API."""
        
        try:
            # If specific dashboard provided, query it
            if dashboard_uid:
                return await self._query_dashboard_metrics(dashboard_uid, time_range, targets, filters)
            
            # Otherwise, search for relevant dashboards and query them
            dashboards = await self._search_relevant_dashboards(filters)
            
            if not dashboards:
                return {"error": "No relevant dashboards found"}
            
            # Query metrics from the first relevant dashboard
            first_dashboard = dashboards[0]
            return await self._query_dashboard_metrics(first_dashboard['uid'], time_range, targets, filters)
            
        except Exception as e:
            self.logger.error(f"Grafana HTTP metrics query failed: {e}")
            return {"error": str(e)}
    
    async def _search_relevant_dashboards(self, filters: Optional[Dict[str, str]]) -> List[Dict[str, Any]]:
        """Search for dashboards relevant to the service/component."""
        
        try:
            # Build search terms from filters
            search_terms = []
            if filters:
                if filters.get('service'):
                    search_terms.append(filters['service'])
                if filters.get('environment'):
                    search_terms.append(filters['environment'])
            
            # Search dashboards
            search_url = f"{self.grafana_url}/api/search"
            params = {
                'type': 'dash-db',
                'limit': 10
            }
            
            if search_terms:
                params['query'] = ' '.join(search_terms)
            
            async with aiohttp.ClientSession(headers=self.base_headers) as session:
                async with session.get(search_url, params=params) as response:
                    if response.status == 200:
                        dashboards = await response.json()
                        self.logger.info(f"Found {len(dashboards)} relevant dashboards")
                        return dashboards
                    else:
                        self.logger.warning(f"Dashboard search failed: {response.status}")
                        return []
                        
        except Exception as e:
            self.logger.error(f"Dashboard search error: {e}")
            return []
    
    async def _query_dashboard_metrics(
        self, 
        dashboard_uid: str, 
        time_range: str, 
        targets: Optional[List[str]], 
        filters: Optional[Dict[str, str]]
    ) -> Dict[str, Any]:
        """Query metrics from a specific dashboard."""
        
        try:
            # Get dashboard definition
            dashboard_url = f"{self.grafana_url}/api/dashboards/uid/{dashboard_uid}"
            
            async with aiohttp.ClientSession(headers=self.base_headers) as session:
                async with session.get(dashboard_url) as response:
                    if response.status != 200:
                        return {"error": f"Dashboard not found: {dashboard_uid}"}
                    
                    dashboard_data = await response.json()
                    dashboard = dashboard_data.get('dashboard', {})
                    
                    # Extract panels and their queries
                    metrics_data = await self._extract_panel_metrics(
                        session, dashboard, time_range, targets, filters
                    )
                    
                    return {
                        "dashboard_title": dashboard.get('title', 'Unknown'),
                        "dashboard_uid": dashboard_uid,
                        "metrics": metrics_data,
                        "query_time": datetime.now().isoformat(),
                        "time_range": time_range
                    }
                    
        except Exception as e:
            self.logger.error(f"Dashboard metrics query error: {e}")
            return {"error": str(e)}
    
    async def _extract_panel_metrics(
        self, 
        session: aiohttp.ClientSession,
        dashboard: Dict[str, Any], 
        time_range: str, 
        targets: Optional[List[str]], 
        filters: Optional[Dict[str, str]]
    ) -> Dict[str, Any]:
        """Extract metrics from dashboard panels."""
        
        metrics_data = {}
        panels = dashboard.get('panels', [])
        
        # Calculate time range
        now = datetime.now()
        if time_range == "1h":
            from_time = now - timedelta(hours=1)
        elif time_range == "30m":
            from_time = now - timedelta(minutes=30)
        elif time_range == "6h":
            from_time = now - timedelta(hours=6)
        else:
            from_time = now - timedelta(hours=1)  # Default
        
        # Convert to milliseconds since epoch
        from_ms = int(from_time.timestamp() * 1000)
        to_ms = int(now.timestamp() * 1000)
        
        for panel in panels[:5]:  # Limit to first 5 panels to avoid too many requests
            if panel.get('type') in ['graph', 'stat', 'singlestat', 'timeseries']:
                panel_title = panel.get('title', 'Unknown Panel')
                
                # Skip if targets specified and panel title doesn't match
                if targets and not any(target.lower() in panel_title.lower() for target in targets):
                    continue
                
                try:
                    # Query panel data
                    panel_data = await self._query_panel_data(
                        session, panel, from_ms, to_ms, filters
                    )
                    
                    if panel_data:
                        metrics_data[panel_title.lower().replace(' ', '_')] = panel_data
                        
                except Exception as e:
                    self.logger.warning(f"Failed to query panel '{panel_title}': {e}")
                    continue
        
        return metrics_data
    
    async def _query_panel_data(
        self, 
        session: aiohttp.ClientSession,
        panel: Dict[str, Any], 
        from_ms: int, 
        to_ms: int,
        filters: Optional[Dict[str, str]]
    ) -> Optional[List[Dict[str, Any]]]:
        """Query data for a specific panel."""
        
        try:
            targets = panel.get('targets', [])
            if not targets:
                return None
            
            # Use the first target's datasource
            first_target = targets[0]
            datasource_uid = first_target.get('datasource', {}).get('uid')
            
            if not datasource_uid:
                return None
            
            # Build query URL
            query_url = f"{self.grafana_url}/api/ds/query"
            
            # Prepare query payload
            query_payload = {
                "queries": [
                    {
                        "refId": "A",
                        "expr": first_target.get('expr', ''),
                        "datasource": {
                            "type": first_target.get('datasource', {}).get('type', 'prometheus'),
                            "uid": datasource_uid
                        },
                        "format": "time_series",
                        "intervalMs": 60000,
                        "maxDataPoints": 100
                    }
                ],
                "range": {
                    "from": str(from_ms),
                    "to": str(to_ms)
                }
            }
            
            async with session.post(query_url, json=query_payload) as response:
                if response.status == 200:
                    data = await response.json()
                    return self._process_query_response(data)
                else:
                    self.logger.warning(f"Panel query failed: {response.status}")
                    return None
                    
        except Exception as e:
            self.logger.warning(f"Panel query error: {e}")
            return None
    
    def _process_query_response(self, response_data: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Process Grafana query response into normalized format."""
        
        results = []
        
        try:
            results_list = response_data.get('results', {})
            
            for result_key, result_data in results_list.items():
                frames = result_data.get('frames', [])
                
                for frame in frames:
                    schema = frame.get('schema', {})
                    fields = schema.get('fields', [])
                    data = frame.get('data', {})
                    values = data.get('values', [])
                    
                    if len(values) >= 2:  # Should have time and value arrays
                        time_values = values[0] if values else []
                        metric_values = values[1] if len(values) > 1 else []
                        
                        # Convert to time series format
                        for i, (timestamp, value) in enumerate(zip(time_values, metric_values)):
                            if i < 10:  # Limit data points
                                results.append({
                                    "time": datetime.fromtimestamp(timestamp / 1000).isoformat(),
                                    "value": value
                                })
        
        except Exception as e:
            self.logger.warning(f"Response processing error: {e}")
        
        return results
    
    async def get_dashboard_info(self, dashboard_uid: str) -> Dict[str, Any]:
        """Get dashboard information."""
        
        try:
            dashboard_url = f"{self.grafana_url}/api/dashboards/uid/{dashboard_uid}"
            
            async with aiohttp.ClientSession(headers=self.base_headers) as session:
                async with session.get(dashboard_url) as response:
                    if response.status == 200:
                        data = await response.json()
                        dashboard = data.get('dashboard', {})
                        
                        return {
                            "title": dashboard.get('title'),
                            "uid": dashboard.get('uid'),
                            "tags": dashboard.get('tags', []),
                            "panels_count": len(dashboard.get('panels', [])),
                            "url": f"{self.grafana_url}/d/{dashboard_uid}"
                        }
                    else:
                        return {"error": f"Dashboard not found: {response.status}"}
                        
        except Exception as e:
            return {"error": str(e)}
    
    async def search_dashboards(
        self,
        query: str,
        tags: Optional[List[str]] = None,
        limit: int = 10
    ) -> Dict[str, Any]:
        """Search for dashboards."""
        
        try:
            search_url = f"{self.grafana_url}/api/search"
            params = {
                'type': 'dash-db',
                'query': query,
                'limit': limit
            }
            
            if tags:
                params['tag'] = tags
            
            async with aiohttp.ClientSession(headers=self.base_headers) as session:
                async with session.get(search_url, params=params) as response:
                    if response.status == 200:
                        dashboards = await response.json()
                        return {
                            "dashboards": dashboards,
                            "count": len(dashboards)
                        }
                    else:
                        return {"error": f"Search failed: {response.status}"}
                        
        except Exception as e:
            return {"error": str(e)}
    
    async def get_alerts(
        self,
        state: Optional[str] = None,
        dashboard_uid: Optional[str] = None
    ) -> Dict[str, Any]:
        """Get alerts from Grafana."""
        
        try:
            alerts_url = f"{self.grafana_url}/api/alertmanager/grafana/api/v2/alerts"
            params = {}
            
            if state:
                params['filter'] = f'state="{state}"'
            
            async with aiohttp.ClientSession(headers=self.base_headers) as session:
                async with session.get(alerts_url, params=params) as response:
                    if response.status == 200:
                        alerts = await response.json()
                        return {
                            "alerts": alerts,
                            "count": len(alerts)
                        }
                    else:
                        return {"error": f"Alerts query failed: {response.status}"}
                        
        except Exception as e:
            return {"error": str(e)}

    def get_summary_report(self) -> str:
        """Return a single-line summary report."""
        return "🔗 Direct HTTP client for Grafana API queries (MCP alternative)"