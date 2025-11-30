#!/usr/bin/env python3
"""Quick test of the NOC agent webhook system."""

import requests
import json
import time

def test_noc_system():
    """Test the NOC system with various webhook formats."""
    
    base_url = "http://localhost:8000"
    
    print("🚀 NOC Agent System - Quick Test")
    print("=" * 40)
    
    # Health check
    try:
        response = requests.get(f"{base_url}/health", timeout=5)
        if response.status_code == 200:
            print("✅ Server is healthy")
        else:
            print("❌ Server not healthy")
            return
    except Exception as e:
        print(f"❌ Cannot connect to server: {e}")
        return
    
    # Test different webhook formats
    test_cases = [
        {
            "name": "Grafana-style Alert",
            "headers": {"User-Agent": "Grafana/8.0.0"},
            "data": {
                "alerts": [{
                    "status": "firing",
                    "labels": {"alertname": "HighCPU", "instance": "server-01", "severity": "warning"},
                    "annotations": {"description": "CPU usage above 80%", "title": "High CPU Usage"}
                }]
            }
        },
        {
            "name": "Custom Monitoring Alert", 
            "headers": {"User-Agent": "MonitorBot/2.0"},
            "data": {
                "alert_type": "performance_degradation",
                "title": "API Response Time Spike",
                "message": "API response time increased to 3 seconds",
                "severity": "high",
                "service": "payment-api",
                "environment": "production"
            }
        },
        {
            "name": "Simple Alert Format",
            "headers": {"User-Agent": "SimpleBot/1.0"},
            "data": {
                "title": "Disk Space Warning",
                "message": "Disk usage at 90% on log server",
                "level": "warning",
                "server": "log-01"
            }
        }
    ]
    
    results = []
    
    for i, test_case in enumerate(test_cases, 1):
        print(f"\n{i}. Testing: {test_case['name']}")
        print("-" * 30)
        
        try:
            response = requests.post(
                f"{base_url}/webhooks",
                json=test_case["data"],
                headers=test_case["headers"],
                timeout=10
            )
            
            if response.status_code == 200:
                result = response.json()
                print(f"✅ Success: {result['message']}")
                print(f"   Detected source: {result.get('source', 'unknown')}")
                print(f"   Alerts created: {result.get('alerts_created', 0)}")
                
                if result.get('alert_ids'):
                    alert_id = result['alert_ids'][0]
                    print(f"   Alert ID: {alert_id[:8]}...")
                    
                    # Quick status check
                    time.sleep(2)  # Give it a moment to process
                    status_response = requests.get(f"{base_url}/alerts/{alert_id}/status", timeout=5)
                    if status_response.status_code == 200:
                        status = status_response.json()
                        print(f"   Status: {status.get('status')} | Agent: {status.get('current_agent')}")
                
                results.append({"name": test_case["name"], "success": True, "alerts": result.get('alerts_created', 0)})
            else:
                print(f"❌ Failed: HTTP {response.status_code}")
                print(f"   Response: {response.text[:100]}...")
                results.append({"name": test_case["name"], "success": False, "alerts": 0})
        
        except Exception as e:
            print(f"❌ Error: {e}")
            results.append({"name": test_case["name"], "success": False, "alerts": 0})
    
    # Summary
    print(f"\n📊 Test Summary")
    print("=" * 40)
    successful = sum(1 for r in results if r["success"])
    total_alerts = sum(r["alerts"] for r in results)
    
    print(f"Tests passed: {successful}/{len(results)}")
    print(f"Total alerts created: {total_alerts}")
    
    if successful == len(results):
        print("🎉 All tests passed! NOC Agent system is working perfectly!")
    else:
        print("⚠️  Some tests failed. Check the output above.")
        
    return results

if __name__ == "__main__":
    test_noc_system()