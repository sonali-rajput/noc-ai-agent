#!/usr/bin/env python3
"""Test Grafana MCP integration directly."""

import asyncio
import os
import sys
sys.path.append('src')

from noc_agent.mcp_servers.grafana_client import GrafanaMCPClient

async def test_grafana_mcp():
    """Test direct Grafana MCP connection."""
    
    print("🔍 Testing Direct Grafana MCP Connection")
    print("=" * 60)
    
    # Set environment variables
    if not os.environ.get("GRAFANA_URL"):
        os.environ["GRAFANA_URL"] = "https://grafana.internal.cococloudm2.com"
    
    if not os.environ.get("GRAFANA_API_KEY"):
        print("⚠️  GRAFANA_API_KEY environment variable not set")
        return
    
    try:
        client = GrafanaMCPClient()
        
        print(f"📊 Grafana URL: {client.grafana_url}")
        print(f"🔑 API Key: {client.grafana_api_key[:20]}...")
        print()
        
        print("🚀 Testing metrics query...")
        result = await client.query_metrics(
            time_range="1h",
            targets=["cpu_usage", "memory_usage"],
            filters={"service": "payment-service"}
        )
        
        print("📈 RESULTS:")
        if "error" in result:
            print(f"❌ Error: {result['error']}")
        else:
            print(f"✅ Success: {result}")
        
        print()
        print("🔍 Testing dashboard search...")
        search_result = await client.search_dashboards("monitoring")
        
        print("📊 SEARCH RESULTS:")
        if "error" in search_result:
            print(f"❌ Error: {search_result['error']}")
        else:
            print(f"✅ Success: {search_result}")
            
    except Exception as e:
        print(f"💥 Exception: {e}")

if __name__ == "__main__":
    asyncio.run(test_grafana_mcp())