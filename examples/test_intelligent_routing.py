#!/usr/bin/env python3
"""Test intelligent developer routing with different alert scenarios."""

import asyncio
import httpx
import json
import time
from typing import Dict, Any, List


# Test scenarios demonstrating intelligent routing
TEST_SCENARIOS = {
    "infrastructure_alert": {
        "description": "Infrastructure alert should route to Alice Chen (Infrastructure team)",
        "webhook": {
            "headers": {"User-Agent": "Prometheus/2.0"},
            "data": {
                "alert_type": "infrastructure_issue",
                "title": "High Memory Usage on Kubernetes Node",
                "message": "Memory usage on k8s-node-03 has exceeded 85% for 10 minutes",
                "severity": "critical",
                "affected_systems": ["kubernetes", "node-03", "infrastructure"],
                "metrics": {
                    "memory_usage_percent": 87,
                    "available_memory_gb": 2.1,
                    "running_pods": 45
                },
                "labels": {
                    "node": "k8s-node-03",
                    "cluster": "production",
                    "alertname": "NodeMemoryHigh"
                },
                "annotations": {
                    "runbook": "https://runbooks.company.com/node-memory",
                    "dashboard": "https://grafana.company.com/d/kubernetes-nodes"
                }
            }
        },
        "expected_routing": {
            "team": "Infrastructure",
            "developer": "Alice Chen",
            "reasoning": "Kubernetes/infrastructure keywords should route to infrastructure team"
        }
    },
    
    "payment_service_alert": {
        "description": "Payment service error should route to Bob Rodriguez (Backend team)",
        "webhook": {
            "headers": {"User-Agent": "ApplicationMonitor/1.0"},
            "data": {
                "alert_type": "application_error",
                "title": "Payment Service Transaction Failures",
                "message": "PaymentException: Credit card processing failed with 500 errors",
                "severity": "high",
                "service": "payment-service",
                "environment": "production",
                "error_details": {
                    "exception": "PaymentException",
                    "stack_trace": "java.lang.Exception: PaymentException at com.company.payment.PaymentProcessor.process(PaymentProcessor.java:45)",
                    "error_count": 127,
                    "error_rate_percent": 15.3
                },
                "labels": {
                    "service": "payment-service",
                    "environment": "production",
                    "alertname": "PaymentServiceErrors"
                },
                "annotations": {
                    "repository": "payment-service",
                    "team": "backend"
                }
            }
        },
        "expected_routing": {
            "team": "Backend", 
            "developer": "Bob Rodriguez",
            "reasoning": "payment-service keywords and Java stack trace should route to Bob"
        }
    },
    
    "frontend_ui_alert": {
        "description": "Frontend error should route to Carol Kim (Frontend team)",
        "webhook": {
            "headers": {"User-Agent": "BrowserMonitoring/2.0"},
            "data": {
                "alert_type": "frontend_error",
                "title": "High JavaScript Error Rate on Web Frontend",
                "message": "TypeError: Cannot read property 'userId' of undefined in user dashboard",
                "severity": "medium",
                "service": "web-frontend",
                "environment": "production",
                "error_details": {
                    "error_type": "TypeError",
                    "error_message": "Cannot read property 'userId' of undefined",
                    "file": "UserDashboard.tsx",
                    "line": 142,
                    "browser": "Chrome 90.0",
                    "user_sessions_affected": 234
                },
                "labels": {
                    "service": "web-frontend",
                    "component": "user-dashboard",
                    "alertname": "FrontendJSErrors"
                },
                "annotations": {
                    "repository": "web-frontend",
                    "file": "src/components/UserDashboard.tsx"
                }
            }
        },
        "expected_routing": {
            "team": "Frontend",
            "developer": "Carol Kim", 
            "reasoning": "web-frontend service and TypeScript error should route to Carol"
        }
    },
    
    "monitoring_infrastructure_alert": {
        "description": "Monitoring stack issue should route to David Park (Infrastructure team - monitoring specialist)",
        "webhook": {
            "headers": {"User-Agent": "AlertManager/0.21"},
            "data": {
                "alert_type": "monitoring_failure",
                "title": "Prometheus Metrics Collection Failing",
                "message": "MetricCollectionFailed: Unable to scrape metrics from 12 targets",
                "severity": "high",
                "service": "monitoring-stack",
                "environment": "production",
                "affected_components": ["prometheus", "grafana", "alertmanager"],
                "error_details": {
                    "failed_targets": 12,
                    "total_targets": 45,
                    "failure_rate_percent": 26.7,
                    "error_pattern": "MetricCollectionFailed"
                },
                "labels": {
                    "service": "monitoring-stack",
                    "component": "prometheus",
                    "alertname": "PrometheusScrapeFailed"
                },
                "annotations": {
                    "playbook": "https://runbooks.company.com/prometheus-scraping"
                }
            }
        },
        "expected_routing": {
            "team": "Infrastructure",
            "developer": "David Park",
            "reasoning": "monitoring-stack service should route to David who owns monitoring"
        }
    },
    
    "security_alert": {
        "description": "Security incident should route to Emma Thompson (Security team)",
        "webhook": {
            "headers": {"User-Agent": "SecurityScanner/3.0"},
            "data": {
                "alert_type": "security_incident",
                "title": "Security Vulnerability Detected in Auth Gateway",
                "message": "SecurityException: Unauthorized access attempt detected with suspicious payload",
                "severity": "critical",
                "service": "auth-gateway",
                "environment": "production",
                "security_details": {
                    "vulnerability_type": "injection_attempt",
                    "source_ip": "192.168.1.100",
                    "payload": "malicious_script_detected",
                    "affected_endpoints": ["/login", "/auth/token"],
                    "risk_level": "high"
                },
                "labels": {
                    "service": "security-scanner",
                    "component": "auth-gateway",
                    "alertname": "SecurityVulnerabilityDetected"
                },
                "annotations": {
                    "incident_id": "SEC-2025-001",
                    "compliance_impact": "high"
                }
            }
        },
        "expected_routing": {
            "team": "Security",
            "developer": "Emma Thompson",
            "reasoning": "Security keywords and auth-gateway service should route to Emma"
        }
    },
    
    "unknown_microservice_alert": {
        "description": "Unknown microservice error should use pattern matching to route appropriately",
        "webhook": {
            "headers": {"User-Agent": "CustomMonitor/1.0"},
            "data": {
                "alert_type": "application_error",
                "title": "Unknown Service Error in Analytics Pipeline",
                "message": "PythonException: Failed to process user analytics data with database timeout",
                "severity": "medium",
                "service": "analytics-pipeline-service",
                "environment": "production",
                "error_details": {
                    "exception_type": "DatabaseTimeoutException",
                    "stack_trace": "python traceback... at analytics/processor.py line 89",
                    "affected_jobs": 45,
                    "error_pattern": "database timeout"
                },
                "labels": {
                    "service": "analytics-pipeline-service",
                    "environment": "production",
                    "language": "python"
                },
                "annotations": {
                    "description": "Analytics pipeline failed to process user data"
                }
            }
        },
        "expected_routing": {
            "team": "Infrastructure or Backend",
            "developer": "Alice Chen or Bob Rodriguez",
            "reasoning": "Python + database timeout should route based on technology stack analysis"
        }
    }
}


async def test_intelligent_routing():
    """Test the intelligent routing system with various alert scenarios."""
    
    base_url = "http://localhost:8000"
    
    print("🧠 Testing Intelligent Developer Routing System")
    print("=" * 60)
    
    # Check if API is running
    try:
        async with httpx.AsyncClient() as client:
            response = await client.get(f"{base_url}/health", timeout=5)
            if response.status_code != 200:
                print("❌ API is not healthy")
                return
            print("✅ API is healthy")
    except Exception as e:
        print(f"❌ Cannot connect to API: {e}")
        return
    
    print("\n🎯 Testing Alert Routing Scenarios")
    print("-" * 60)
    
    results = []
    
    for scenario_name, scenario in TEST_SCENARIOS.items():
        print(f"\n📋 Scenario: {scenario['description']}")
        print(f"Expected: {scenario['expected_routing']['developer']} ({scenario['expected_routing']['team']} team)")
        
        try:
            async with httpx.AsyncClient() as client:
                # Send webhook
                response = await client.post(
                    f"{base_url}/webhooks",
                    json=scenario["webhook"]["data"],
                    headers=scenario["webhook"]["headers"],
                    timeout=30
                )
                
                if response.status_code == 200:
                    webhook_result = response.json()
                    alert_id = webhook_result.get("alert_ids", [None])[0]
                    
                    if alert_id:
                        print(f"📤 Alert created: {alert_id[:8]}...")
                        
                        # Wait for processing
                        await asyncio.sleep(5)
                        
                        # Check alert details
                        alert_response = await client.get(
                            f"{base_url}/alerts/{alert_id}",
                            timeout=10
                        )
                        
                        if alert_response.status_code == 200:
                            alert_data = alert_response.json()
                            
                            # Extract routing information from processing summary
                            status_response = await client.get(
                                f"{base_url}/alerts/{alert_id}/status",
                                timeout=10
                            )
                            
                            if status_response.status_code == 200:
                                status_data = status_response.json()
                                processing_steps = status_data.get("processing_steps", [])
                                
                                # Look for triage results in processing steps
                                triage_step = None
                                for step in processing_steps:
                                    if step.get("agent") == "triage":
                                        triage_step = step.get("result", {}).get("data", {})
                                        break
                                
                                if triage_step:
                                    routed_team = triage_step.get("primary_team", "Unknown")
                                    routed_dev = triage_step.get("primary_owner", "Unknown")
                                    confidence = triage_step.get("confidence", 0)
                                    analysis_summary = triage_step.get("analysis_summary", "")
                                    
                                    print(f"✅ Routed to: {routed_dev} ({routed_team} team)")
                                    print(f"🎯 Confidence: {confidence:.1%}")
                                    
                                    if analysis_summary:
                                        print(f"📊 Analysis: {analysis_summary[:100]}...")
                                    
                                    # Check if routing matches expectation
                                    expected_dev = scenario["expected_routing"]["developer"]
                                    expected_team = scenario["expected_routing"]["team"]
                                    
                                    routing_correct = (
                                        expected_dev.lower() in routed_dev.lower() or
                                        expected_team.lower() in routed_team.lower()
                                    )
                                    
                                    if routing_correct:
                                        print("🎉 Routing matches expectation!")
                                    else:
                                        print(f"⚠️  Routing differs from expectation")
                                    
                                    results.append({
                                        "scenario": scenario_name,
                                        "success": True,
                                        "routed_dev": routed_dev,
                                        "routed_team": routed_team,
                                        "confidence": confidence,
                                        "routing_correct": routing_correct
                                    })
                                else:
                                    print("⏳ Triage not yet completed")
                                    results.append({
                                        "scenario": scenario_name,
                                        "success": False,
                                        "error": "Triage not completed"
                                    })
                            else:
                                print(f"❌ Failed to get status: {alert_response.status_code}")
                        else:
                            print(f"❌ Failed to get alert details: {alert_response.status_code}")
                    else:
                        print("❌ No alert ID returned")
                else:
                    print(f"❌ Webhook failed: {response.status_code}")
        
        except Exception as e:
            print(f"❌ Error: {e}")
            results.append({
                "scenario": scenario_name,
                "success": False,
                "error": str(e)
            })
    
    # Summary
    print(f"\n📊 Intelligent Routing Test Summary")
    print("=" * 60)
    
    successful = [r for r in results if r.get("success", False)]
    correct_routing = [r for r in successful if r.get("routing_correct", False)]
    
    print(f"Scenarios tested: {len(results)}")
    print(f"Successfully processed: {len(successful)}")
    print(f"Correctly routed: {len(correct_routing)}")
    
    if successful:
        avg_confidence = sum(r.get("confidence", 0) for r in successful) / len(successful)
        print(f"Average confidence: {avg_confidence:.1%}")
    
    print(f"\n🎯 Routing Results:")
    for result in successful:
        status = "✅" if result.get("routing_correct", False) else "⚠️"
        print(f"  {status} {result['scenario']}: {result['routed_dev']} ({result['routed_team']})")
    
    if len(correct_routing) == len(TEST_SCENARIOS):
        print("\n🎉 All routing tests passed! Intelligent routing is working perfectly!")
    else:
        print(f"\n📈 {len(correct_routing)}/{len(TEST_SCENARIOS)} routing tests passed")
    
    return results


if __name__ == "__main__":
    asyncio.run(test_intelligent_routing())