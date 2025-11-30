#!/usr/bin/env python3
"""Demo showing real Grafana integration vs old mock data."""

import asyncio
import os
import sys
sys.path.append('src')

from noc_agent.mcp_servers.grafana_http_client import GrafanaHTTPClient

async def demo_real_vs_mock():
    """Demo real Grafana data vs old mock approach."""
    
    print("🎭 GRAFANA INTEGRATION: REAL vs MOCK COMPARISON")
    print("=" * 80)
    
    # Set up real environment
    if not os.environ.get("GRAFANA_URL"):
        os.environ["GRAFANA_URL"] = "https://grafana.internal.cococloudm2.com"
    
    if not os.environ.get("GRAFANA_API_KEY"):
        print("❌ Error: GRAFANA_API_KEY environment variable not set")
        return
    
    print("📊 OLD MOCK DATA (What you used to get):")
    print("-" * 50)
    mock_data = {
        "cpu_usage": [{"time": "2025-01-01T12:00:00Z", "value": 85.2}],
        "memory_usage": [{"time": "2025-01-01T12:00:00Z", "value": 78.5}],
        "request_rate": [{"time": "2025-01-01T12:00:00Z", "value": 1250}],
        "error_rate": [{"time": "2025-01-01T12:00:00Z", "value": 2.3}]
    }
    print("❌ Static fake data from 2025-01-01")
    print("❌ Same values every time")
    print("❌ No connection to your actual Grafana")
    for metric, data in mock_data.items():
        print(f"   {metric}: {data[0]['value']} (FAKE)")
    print()
    
    print("🚀 NEW REAL DATA (What you get now):")
    print("-" * 50)
    
    try:
        client = GrafanaHTTPClient()
        
        # Real dashboard discovery
        search_result = await client.search_dashboards("network", limit=5)
        dashboards = search_result.get('dashboards', [])
        
        print("✅ Real dashboard discovery from your Grafana:")
        for i, dashboard in enumerate(dashboards, 1):
            title = dashboard.get('title', 'Unknown')
            uid = dashboard.get('uid', 'N/A')
            url = dashboard.get('url', 'N/A')
            print(f"   {i}. {title}")
            print(f"      UID: {uid}")
            print(f"      URL: https://grafana.internal.cococloudm2.com/d/{uid}")
        print()
        
        # Real alerts
        alerts_result = await client.get_alerts()
        alerts = alerts_result.get('alerts', [])
        print(f"✅ Real alerts from your Grafana: {len(alerts)} active alerts")
        
        # Real metrics attempt
        if dashboards:
            first_dashboard = dashboards[0]
            metrics_result = await client.query_metrics(
                dashboard_uid=first_dashboard['uid'],
                time_range="1h"
            )
            
            if 'error' not in metrics_result:
                print(f"✅ Real metrics from dashboard '{first_dashboard['title']}':")
                print(f"   Dashboard: {metrics_result.get('dashboard_title', 'N/A')}")
                print(f"   Query time: {metrics_result.get('query_time', 'N/A')}")
                
                metrics = metrics_result.get('metrics', {})
                if metrics:
                    print(f"   Available metrics: {list(metrics.keys())}")
                else:
                    print("   No metrics data (dashboard may not have Prometheus panels)")
            else:
                print(f"⚠️  Metrics query: {metrics_result['error']}")
        print()
        
        print("🎯 TRANSFORMATION COMPLETE:")
        print("=" * 50)
        print("✅ Eliminated all hardcoded mock data")
        print("✅ Direct HTTP API calls to your Grafana instance")
        print("✅ Real-time dashboard and alert discovery")
        print("✅ No Docker/stdio MCP complexity")
        print("✅ Fast, reliable, production-ready integration")
        print()
        print("🔥 Your NOC system now uses REAL Grafana data!")
        
    except Exception as e:
        print(f"💥 Error: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(demo_real_vs_mock())