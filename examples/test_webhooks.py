"""Test different webhook formats with the AI-powered adapter."""

import asyncio
import httpx
import json
from typing import Dict, Any, List


# Sample webhook payloads from different sources
WEBHOOK_SAMPLES = {
    "grafana": {
        "description": "Grafana Alert Manager webhook",
        "headers": {
            "user-agent": "Grafana/8.0.0",
            "content-type": "application/json"
        },
        "payload": {
            "receiver": "web.hook",
            "status": "firing",
            "alerts": [
                {
                    "status": "firing",
                    "labels": {
                        "alertname": "HighMemoryUsage",
                        "instance": "web-server-01:9100",
                        "job": "node",
                        "severity": "warning"
                    },
                    "annotations": {
                        "description": "Memory usage is above 85% for more than 5 minutes",
                        "title": "High Memory Usage on web-server-01"
                    },
                    "startsAt": "2025-01-19T15:30:00Z",
                    "endsAt": "0001-01-01T00:00:00Z",
                    "generatorURL": "http://grafana:3000/graph?g0.expr=..."
                }
            ],
            "groupLabels": {
                "alertname": "HighMemoryUsage"
            },
            "commonLabels": {
                "alertname": "HighMemoryUsage",
                "severity": "warning"
            }
        }
    },
    
    "slack": {
        "description": "Slack event webhook",
        "headers": {
            "user-agent": "Slackbot 1.0 (+https://api.slack.com/robots)",
            "content-type": "application/json"
        },
        "payload": {
            "token": "verification_token",
            "team_id": "T12345678",
            "api_app_id": "A12345678",
            "event": {
                "type": "message",
                "channel": "C12345678",
                "user": "U12345678",
                "text": "URGENT: Database server is down! All services affected.",
                "ts": "1642599300.000100"
            },
            "type": "event_callback",
            "event_id": "Ev12345678",
            "event_time": 1642599300
        }
    },
    
    "pagerduty": {
        "description": "PagerDuty incident webhook",
        "headers": {
            "user-agent": "PagerDuty-Webhook/2.0",
            "content-type": "application/json"
        },
        "payload": {
            "messages": [
                {
                    "event": "incident.trigger",
                    "log_entries": [
                        {
                            "id": "R12345678901234567890123456789012",
                            "type": "trigger_log_entry",
                            "summary": "Triggered through the website",
                            "created_at": "2025-01-19T15:30:00Z"
                        }
                    ],
                    "incident": {
                        "id": "PINCIDENT123",
                        "incident_number": 12345,
                        "title": "Critical: API Gateway Timeout",
                        "description": "API Gateway responding with 504 errors",
                        "created_at": "2025-01-19T15:30:00Z",
                        "status": "triggered",
                        "urgency": "high",
                        "priority": {
                            "id": "P123456",
                            "name": "P1"
                        },
                        "service": {
                            "id": "SERVICE123",
                            "name": "API Gateway",
                            "summary": "API Gateway Service"
                        },
                        "html_url": "https://myaccount.pagerduty.com/incidents/PINCIDENT123"
                    }
                }
            ]
        }
    },
    
    "github": {
        "description": "GitHub webhook - deployment failure",
        "headers": {
            "user-agent": "GitHub-Hookshot/abc123",
            "content-type": "application/json",
            "x-github-event": "deployment_status"
        },
        "payload": {
            "action": "created",
            "deployment_status": {
                "id": 123456789,
                "state": "failure",
                "description": "Deployment failed: Tests did not pass",
                "target_url": "https://github.com/org/repo/runs/123456789",
                "created_at": "2025-01-19T15:30:00Z",
                "updated_at": "2025-01-19T15:30:00Z"
            },
            "deployment": {
                "id": 987654321,
                "ref": "main",
                "environment": "production",
                "description": "Deploy to production"
            },
            "repository": {
                "id": 12345,
                "name": "myapp",
                "full_name": "myorg/myapp"
            }
        }
    },
    
    "custom_monitoring": {
        "description": "Custom monitoring system webhook",
        "headers": {
            "user-agent": "MonitoringBot/1.0",
            "content-type": "application/json"
        },
        "payload": {
            "alert_id": "ALT-2025-001",
            "timestamp": "2025-01-19T15:30:00Z",
            "service_name": "payment-processor",
            "alert_type": "performance_degradation",
            "severity_level": "critical",
            "message": "Payment processing latency has increased by 400%",
            "metrics": {
                "current_latency_ms": 2500,
                "normal_latency_ms": 500,
                "error_rate_percent": 8.5,
                "affected_transactions": 1250
            },
            "environment": "production",
            "region": "us-east-1",
            "tags": ["payment", "latency", "critical"],
            "dashboard_url": "https://monitoring.company.com/dashboards/payments"
        }
    },
    
    "simple_notification": {
        "description": "Simple notification format",
        "headers": {
            "user-agent": "NotificationService/2.1",
            "content-type": "application/json"
        },
        "payload": {
            "title": "Disk Space Warning",
            "message": "Disk space on /var/log is at 88% capacity",
            "level": "warning",
            "server": "log-server-03",
            "time": "2025-01-19T15:30:00Z"
        }
    },
    
    "weird_format": {
        "description": "Unusual webhook format to test AI parsing",
        "headers": {
            "user-agent": "WeirdSystem/1.0",
            "content-type": "application/json"
        },
        "payload": {
            "event_data": {
                "notification": {
                    "subject": "PRODUCTION ISSUE - Immediate attention required",
                    "body": "Our load balancer has detected that 3 out of 5 web servers are unresponsive. This is causing 503 errors for users.",
                    "urgency": "HIGH",
                    "affected_systems": ["web-01", "web-02", "web-03"],
                    "impact": "User traffic being dropped",
                    "detected_at": "2025-01-19T15:30:00.000Z"
                },
                "meta": {
                    "source_system": "load_balancer_monitor",
                    "monitoring_region": "us-west-2",
                    "escalation_policy": "web_team_primary"
                }
            }
        }
    }
}


async def send_webhook(
    name: str, 
    webhook_data: Dict[str, Any], 
    api_url: str = "http://localhost:8000"
) -> Dict[str, Any]:
    """Send a webhook to the NOC agent API."""
    
    headers = webhook_data.get("headers", {})
    payload = webhook_data.get("payload", {})
    
    async with httpx.AsyncClient() as client:
        try:
            response = await client.post(
                f"{api_url}/webhooks",
                json=payload,
                headers=headers,
                timeout=30.0
            )
            response.raise_for_status()
            return {
                "success": True,
                "response": response.json(),
                "status_code": response.status_code
            }
        
        except httpx.HTTPError as e:
            return {
                "success": False,
                "error": str(e),
                "status_code": getattr(e.response, 'status_code', None) if hasattr(e, 'response') else None
            }
        except Exception as e:
            return {
                "success": False,
                "error": str(e)
            }


async def test_all_webhooks(api_url: str = "http://localhost:8000"):
    """Test all webhook samples."""
    
    print("🧪 Testing AI-Powered Webhook Adapter")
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
    
    print()
    
    # Test each webhook sample
    results = {}
    for name, webhook_data in WEBHOOK_SAMPLES.items():
        print(f"🔄 Testing {name}: {webhook_data['description']}")
        
        result = await send_webhook(name, webhook_data, api_url)
        results[name] = result
        
        if result["success"]:
            response_data = result["response"]
            print(f"  ✅ Success: {response_data['message']}")
            print(f"     Detected source: {response_data.get('source', 'unknown')}")
            print(f"     Alerts created: {response_data.get('alerts_created', 0)}")
            
            if response_data.get('alert_ids'):
                alert_ids = response_data['alert_ids']
                print(f"     Alert IDs: {', '.join(alert_ids[:2])}{'...' if len(alert_ids) > 2 else ''}")
        else:
            print(f"  ❌ Failed: {result['error']}")
        
        print()
        await asyncio.sleep(1)  # Avoid overwhelming the API
    
    # Summary
    print("📊 Test Summary")
    print("=" * 60)
    
    successful = sum(1 for r in results.values() if r["success"])
    failed = len(results) - successful
    
    print(f"Total webhooks tested: {len(results)}")
    print(f"Successfully processed: {successful}")
    print(f"Failed: {failed}")
    
    if failed > 0:
        print("\nFailed webhooks:")
        for name, result in results.items():
            if not result["success"]:
                print(f"  - {name}: {result['error']}")
    
    return results


async def test_specific_webhook(name: str, api_url: str = "http://localhost:8000"):
    """Test a specific webhook by name."""
    
    if name not in WEBHOOK_SAMPLES:
        print(f"❌ Unknown webhook '{name}'. Available: {list(WEBHOOK_SAMPLES.keys())}")
        return
    
    webhook_data = WEBHOOK_SAMPLES[name]
    print(f"🧪 Testing {name}: {webhook_data['description']}")
    
    result = await send_webhook(name, webhook_data, api_url)
    
    if result["success"]:
        response_data = result["response"]
        print(f"✅ Success: {response_data['message']}")
        print(f"   Detected source: {response_data.get('source', 'unknown')}")
        print(f"   Alerts created: {response_data.get('alerts_created', 0)}")
        
        # If alerts were created, check their status
        if response_data.get('alert_ids'):
            print("\n📋 Checking alert processing status...")
            for alert_id in response_data['alert_ids']:
                await asyncio.sleep(2)  # Give processing time
                try:
                    async with httpx.AsyncClient() as client:
                        status_response = await client.get(
                            f"{api_url}/alerts/{alert_id}/status",
                            timeout=10.0
                        )
                        if status_response.status_code == 200:
                            status_data = status_response.json()
                            print(f"   Alert {alert_id}: {status_data['status']} (Agent: {status_data.get('current_agent', 'unknown')})")
                        else:
                            print(f"   Alert {alert_id}: Status check failed")
                except Exception as e:
                    print(f"   Alert {alert_id}: Error checking status - {e}")
    else:
        print(f"❌ Failed: {result['error']}")
    
    return result


async def monitor_alert_processing(alert_id: str, api_url: str = "http://localhost:8000", timeout: int = 60):
    """Monitor an alert's processing in real-time."""
    
    print(f"👀 Monitoring alert {alert_id} processing...")
    
    start_time = asyncio.get_event_loop().time()
    
    while (asyncio.get_event_loop().time() - start_time) < timeout:
        try:
            async with httpx.AsyncClient() as client:
                response = await client.get(
                    f"{api_url}/alerts/{alert_id}/status",
                    timeout=10.0
                )
                
                if response.status_code == 200:
                    status_data = response.json()
                    
                    print(f"   Status: {status_data['status']} | Agent: {status_data.get('current_agent', 'unknown')} | Steps: {len(status_data.get('processing_steps', []))}")
                    
                    if status_data.get('processing_complete'):
                        print(f"✅ Processing completed! Final status: {status_data['status']}")
                        break
                    
                    if status_data.get('error'):
                        print(f"❌ Processing failed: {status_data['error']}")
                        break
                
                else:
                    print(f"⚠️  Status check failed: {response.status_code}")
        
        except Exception as e:
            print(f"⚠️  Error checking status: {e}")
        
        await asyncio.sleep(3)
    
    else:
        print(f"⏰ Timeout after {timeout} seconds")


if __name__ == "__main__":
    import sys
    
    if len(sys.argv) > 1:
        webhook_name = sys.argv[1]
        api_url = sys.argv[2] if len(sys.argv) > 2 else "http://localhost:8000"
        
        if webhook_name == "all":
            asyncio.run(test_all_webhooks(api_url))
        else:
            asyncio.run(test_specific_webhook(webhook_name, api_url))
    else:
        print("Usage:")
        print("  python test_webhooks.py all                    # Test all webhooks")
        print("  python test_webhooks.py <webhook_name>         # Test specific webhook")
        print(f"\nAvailable webhooks: {', '.join(WEBHOOK_SAMPLES.keys())}")
        print("\nExample:")
        print("  python test_webhooks.py grafana")
        print("  python test_webhooks.py all")