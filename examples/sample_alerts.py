"""Sample alerts for testing the NOC agent system."""

import asyncio
import httpx
from datetime import datetime
from typing import List, Dict, Any

# Sample alert configurations
SAMPLE_ALERTS = [
    {
        "title": "High Memory Usage on Web Server",
        "description": "Memory usage has exceeded 85% threshold on web-server-01 for the past 5 minutes",
        "severity": "high",
        "source_system": "monitoring",
        "source_component": "web-server-01",
        "source_environment": "production",
        "labels": {
            "service": "web",
            "tier": "frontend",
            "team": "platform"
        },
        "annotations": {
            "runbook": "https://runbooks.company.com/memory-alerts",
            "dashboard": "https://grafana.company.com/d/web-servers"
        }
    },
    {
        "title": "Database Connection Pool Exhausted",
        "description": "Database connection pool has reached maximum capacity. New connections are being rejected.",
        "severity": "critical",
        "source_system": "application",
        "source_component": "postgres-primary",
        "source_environment": "production",
        "labels": {
            "service": "database",
            "tier": "data",
            "team": "dba"
        },
        "annotations": {
            "runbook": "https://runbooks.company.com/db-connection-pool",
            "impact": "User authentication and data access affected"
        }
    },
    {
        "title": "API Response Time Degradation",
        "description": "Average API response time has increased from 200ms to 1.2s over the last 10 minutes",
        "severity": "medium",
        "source_system": "apm",
        "source_component": "user-api",
        "source_environment": "production",
        "labels": {
            "service": "api",
            "tier": "backend",
            "team": "backend"
        },
        "annotations": {
            "runbook": "https://runbooks.company.com/api-performance",
            "dashboard": "https://grafana.company.com/d/api-metrics"
        }
    },
    {
        "title": "Disk Space Warning",
        "description": "Disk usage on /var/log partition has reached 75% capacity",
        "severity": "low",
        "source_system": "infrastructure",
        "source_component": "log-server-03",
        "source_environment": "production",
        "labels": {
            "service": "infrastructure",
            "tier": "platform",
            "team": "infrastructure"
        },
        "annotations": {
            "runbook": "https://runbooks.company.com/disk-space",
            "auto_remediation": "log-rotation-enabled"
        }
    },
    {
        "title": "SSL Certificate Expiring Soon",
        "description": "SSL certificate for api.company.com will expire in 7 days",
        "severity": "medium",
        "source_system": "security-scanner",
        "source_component": "certificate-monitor",
        "source_environment": "production",
        "labels": {
            "service": "security",
            "tier": "platform",
            "team": "security"
        },
        "annotations": {
            "runbook": "https://runbooks.company.com/ssl-renewal",
            "certificate_cn": "api.company.com",
            "expiry_date": "2025-01-26T23:59:59Z"
        }
    }
]


async def send_alert(alert_data: Dict[str, Any], api_url: str = "http://localhost:8000") -> Dict[str, Any]:
    """Send a single alert to the NOC agent API."""
    
    async with httpx.AsyncClient() as client:
        try:
            response = await client.post(
                f"{api_url}/alerts",
                json=alert_data,
                timeout=30.0
            )
            response.raise_for_status()
            return response.json()
        
        except httpx.HTTPError as e:
            print(f"HTTP error sending alert: {e}")
            return {"error": str(e)}
        except Exception as e:
            print(f"Error sending alert: {e}")
            return {"error": str(e)}


async def get_alert_status(alert_id: str, api_url: str = "http://localhost:8000") -> Dict[str, Any]:
    """Get the processing status of an alert."""
    
    async with httpx.AsyncClient() as client:
        try:
            response = await client.get(
                f"{api_url}/alerts/{alert_id}/status",
                timeout=30.0
            )
            response.raise_for_status()
            return response.json()
        
        except httpx.HTTPError as e:
            print(f"HTTP error getting status: {e}")
            return {"error": str(e)}
        except Exception as e:
            print(f"Error getting status: {e}")
            return {"error": str(e)}


async def wait_for_processing(alert_id: str, api_url: str = "http://localhost:8000", timeout: int = 300):
    """Wait for alert processing to complete."""
    
    import time
    start_time = time.time()
    
    while time.time() - start_time < timeout:
        status = await get_alert_status(alert_id, api_url)
        
        if status.get("error"):
            print(f"Error checking status: {status['error']}")
            return status
        
        if status.get("processing_complete"):
            return status
        
        print(f"Processing... Current agent: {status.get('current_agent', 'unknown')}")
        await asyncio.sleep(5)
    
    return {"error": "Timeout waiting for processing to complete"}


async def send_sample_alerts(api_url: str = "http://localhost:8000"):
    """Send all sample alerts to the NOC agent API."""
    
    print(f"Sending {len(SAMPLE_ALERTS)} sample alerts to {api_url}")
    print("=" * 60)
    
    alert_ids = []
    
    for i, alert_data in enumerate(SAMPLE_ALERTS, 1):
        print(f"\n[{i}/{len(SAMPLE_ALERTS)}] Sending: {alert_data['title']}")
        print(f"  Severity: {alert_data['severity']}")
        print(f"  Component: {alert_data['source_component']}")
        
        result = await send_alert(alert_data, api_url)
        
        if result.get("error"):
            print(f"  ❌ Failed: {result['error']}")
        else:
            alert_id = result["id"]
            alert_ids.append(alert_id)
            print(f"  ✅ Created: {alert_id}")
            print(f"  Status: {result['status']}")
    
    return alert_ids


async def monitor_processing(alert_ids: List[str], api_url: str = "http://localhost:8000"):
    """Monitor the processing of multiple alerts."""
    
    print(f"\nMonitoring processing of {len(alert_ids)} alerts...")
    print("=" * 60)
    
    results = {}
    
    for alert_id in alert_ids:
        print(f"\nWaiting for {alert_id} to complete...")
        result = await wait_for_processing(alert_id, api_url)
        results[alert_id] = result
        
        if result.get("error"):
            print(f"❌ {alert_id}: {result['error']}")
        else:
            print(f"✅ {alert_id}: {result['status']} ({len(result.get('processing_steps', []))} steps)")
    
    return results


async def demo_workflow(api_url: str = "http://localhost:8000"):
    """Demonstrate the complete workflow with sample alerts."""
    
    print("🚀 NOC Agent Demo Workflow")
    print("=" * 60)
    
    # Check if API is running
    try:
        async with httpx.AsyncClient() as client:
            response = await client.get(f"{api_url}/health", timeout=5.0)
            response.raise_for_status()
            print(f"✅ API is running at {api_url}")
    except Exception as e:
        print(f"❌ API is not accessible at {api_url}: {e}")
        print("Please start the API server with: noc-agent serve")
        return
    
    # Send sample alerts
    alert_ids = await send_sample_alerts(api_url)
    
    if not alert_ids:
        print("❌ No alerts were successfully created")
        return
    
    # Monitor processing
    results = await monitor_processing(alert_ids, api_url)
    
    # Summary
    print("\n📊 Processing Summary")
    print("=" * 60)
    
    successful = sum(1 for r in results.values() if not r.get("error"))
    failed = len(results) - successful
    
    print(f"Total alerts: {len(alert_ids)}")
    print(f"Successfully processed: {successful}")
    print(f"Failed: {failed}")
    
    if successful > 0:
        avg_steps = sum(
            len(r.get("processing_steps", [])) 
            for r in results.values() 
            if not r.get("error")
        ) / successful
        print(f"Average processing steps: {avg_steps:.1f}")
    
    print("\n🎉 Demo completed!")


if __name__ == "__main__":
    import sys
    
    api_url = sys.argv[1] if len(sys.argv) > 1 else "http://localhost:8000"
    
    asyncio.run(demo_workflow(api_url))