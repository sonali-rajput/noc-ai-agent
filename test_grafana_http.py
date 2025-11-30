#!/usr/bin/env python3
"""Test Grafana HTTP API integration directly."""

import asyncio
import os
import sys
sys.path.append('src')

from noc_agent.mcp_servers.grafana_http_client import GrafanaHTTPClient

async def test_grafana_http():
    """Test direct Grafana HTTP API connection."""
    
    print("🚀 Testing Direct Grafana HTTP API Integration")
    print("=" * 70)
    
    # Set environment variables
    if not os.environ.get("GRAFANA_URL"):
        os.environ["GRAFANA_URL"] = "https://grafana.internal.cococloudm2.com"
    
    if not os.environ.get("GRAFANA_API_KEY"):
        print("⚠️  GRAFANA_API_KEY environment variable not set")
        return
    
    try:
        client = GrafanaHTTPClient()
        
        print(f"🔗 Grafana URL: {client.grafana_url}")
        print(f"🔑 API Key: {client.grafana_api_key[:20]}...")
        print()
        
        print("🔍 Testing dashboard search...")
        search_result = await client.search_dashboards("monitoring", limit=5)
        
        print("📊 DASHBOARD SEARCH RESULTS:")
        if "error" in search_result:
            print(f"❌ Error: {search_result['error']}")
        else:
            dashboards = search_result.get('dashboards', [])
            print(f"✅ Found {len(dashboards)} dashboards")
            for i, dashboard in enumerate(dashboards[:3], 1):
                print(f"   {i}. {dashboard.get('title', 'Unknown')} (UID: {dashboard.get('uid', 'N/A')})")
        print()
        
        print("🎯 Testing alerts query...")
        alerts_result = await client.get_alerts()
        
        print("🚨 ALERTS RESULTS:")
        if "error" in alerts_result:
            print(f"❌ Error: {alerts_result['error']}")
        else:
            alerts = alerts_result.get('alerts', [])
            print(f"✅ Found {len(alerts)} alerts")
            for i, alert in enumerate(alerts[:2], 1):
                print(f"   {i}. {alert.get('labels', {}).get('alertname', 'Unknown alert')}")
        print()
        
        print("📈 Testing metrics query...")
        metrics_result = await client.query_metrics(
            time_range="1h",
            targets=["cpu", "memory", "disk"],
            filters={"service": "monitoring", "environment": "production"}
        )
        
        print("📊 METRICS RESULTS:")
        if "error" in metrics_result:
            print(f"❌ Error: {metrics_result['error']}")
        else:
            print(f"✅ Metrics query successful!")
            print(f"   Dashboard: {metrics_result.get('dashboard_title', 'N/A')}")
            print(f"   Metrics: {list(metrics_result.get('metrics', {}).keys())}")
            
            # Show sample metric data
            metrics = metrics_result.get('metrics', {})
            for metric_name, metric_data in list(metrics.items())[:2]:
                if isinstance(metric_data, list) and metric_data:
                    sample_point = metric_data[0] if metric_data else {}
                    print(f"   {metric_name}: {sample_point.get('value', 'N/A')} at {sample_point.get('time', 'N/A')}")
        print()
        
        print("🎉 HTTP API Integration Test Complete!")
        print("This approach bypasses Docker/stdio MCP entirely!")
            
    except Exception as e:
        print(f"💥 Exception: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(test_grafana_http())