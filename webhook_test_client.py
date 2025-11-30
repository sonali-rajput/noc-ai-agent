#!/usr/bin/env python3
"""
Webhook Test Client for NOC System

Simulates external monitoring systems sending webhooks to test:
- Webhook endpoint parsing and processing
- Different alert source format handling
- Error handling and edge cases
- Real-world webhook scenarios
"""

import asyncio
import json
import time
import logging
from datetime import datetime
from typing import Dict, List, Any, Optional, Tuple
import httpx
from dataclasses import dataclass

from mock_data_generator import MockDataGenerator, AlertCategory


@dataclass
class WebhookTestResult:
    """Result from webhook test"""
    source_type: str
    success: bool
    response_status: int
    response_data: Dict[str, Any]
    processing_time_ms: int
    alerts_created: int
    error_message: Optional[str] = None


class WebhookTestClient:
    """Client for testing NOC webhook endpoints"""
    
    def __init__(self, noc_base_url: str = "http://localhost:8000"):
        self.noc_base_url = noc_base_url
        self.mock_generator = MockDataGenerator()
        self.test_results = []
        
        # Set up logging
        logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
        self.logger = logging.getLogger(__name__)
    
    async def run_comprehensive_webhook_tests(self) -> List[WebhookTestResult]:
        """Run comprehensive webhook testing suite"""
        
        print("🌐 COMPREHENSIVE WEBHOOK ENDPOINT TESTING")
        print("=" * 80)
        print("🎯 Testing webhook endpoint with various alert source formats")
        print("🔍 Verifying parsing, processing, and error handling")
        print()
        
        self.test_results = []
        
        # Test different webhook formats
        await self._test_grafana_webhooks()
        await self._test_pagerduty_webhooks() 
        await self._test_generic_webhooks()
        await self._test_custom_monitoring_webhooks()
        await self._test_malformed_webhooks()
        await self._test_edge_cases()
        
        # Generate summary report
        self._generate_webhook_test_report()
        
        return self.test_results
    
    async def _test_grafana_webhooks(self):
        """Test Grafana-style webhook formats"""
        
        print("📊 Testing Grafana Webhook Formats")
        print("-" * 50)
        
        # Test different Grafana scenarios
        scenarios = [
            ("Critical Database Alert", AlertCategory.DATABASE, "critical"),
            ("High Infrastructure Alert", AlertCategory.INFRASTRUCTURE, "high"), 
            ("Medium Application Alert", AlertCategory.APPLICATION, "medium"),
            ("Security Alert", AlertCategory.SECURITY, "high")
        ]
        
        for scenario_name, category, severity_override in scenarios:
            alert = self.mock_generator.generate_realistic_alert(category)
            if severity_override:
                from src.noc_agent.models.alert import AlertSeverity
                alert.severity = AlertSeverity(severity_override)
            
            payload = self.mock_generator.generate_grafana_webhook_payload(alert)
            
            result = await self._send_webhook(
                url=f"{self.noc_base_url}/webhooks/grafana",
                payload=payload,
                headers={
                    "Content-Type": "application/json",
                    "User-Agent": "Alertmanager/0.24.0",
                    "X-Grafana-Org-Id": "1"
                },
                source_type=f"Grafana - {scenario_name}"
            )
            
            self.test_results.append(result)
            self._print_test_result(result)
    
    async def _test_pagerduty_webhooks(self):
        """Test PagerDuty-style webhook formats"""
        
        print("\n📟 Testing PagerDuty Webhook Formats")
        print("-" * 50)
        
        scenarios = [
            ("Incident Triggered", AlertCategory.INFRASTRUCTURE),
            ("Critical Security Event", AlertCategory.SECURITY),
            ("Database Performance Issue", AlertCategory.DATABASE)
        ]
        
        for scenario_name, category in scenarios:
            alert = self.mock_generator.generate_realistic_alert(category)
            payload = self.mock_generator.generate_pagerduty_webhook_payload(alert)
            
            result = await self._send_webhook(
                url=f"{self.noc_base_url}/webhooks/pagerduty", 
                payload=payload,
                headers={
                    "Content-Type": "application/json",
                    "User-Agent": "PagerDuty-Webhook/1.0",
                    "X-PagerDuty-Signature": "v1=mock_signature"
                },
                source_type=f"PagerDuty - {scenario_name}"
            )
            
            self.test_results.append(result)
            self._print_test_result(result)
    
    async def _test_generic_webhooks(self):
        """Test generic/unknown webhook formats"""
        
        print("\n🔧 Testing Generic Webhook Formats")  
        print("-" * 50)
        
        # Test various generic formats
        generic_payloads = [
            # Simple JSON format
            {
                "alert": "High CPU Usage",
                "message": "Server CPU usage above 90%",
                "severity": "high",
                "server": "web-01",
                "timestamp": datetime.now().isoformat()
            },
            
            # Nested object format
            {
                "event": {
                    "name": "Database Connection Failed",
                    "description": "Cannot connect to primary database",
                    "level": "critical",
                    "source": {
                        "system": "database",
                        "host": "db-primary"
                    }
                },
                "metadata": {
                    "team": "database",
                    "environment": "production"
                }
            },
            
            # Array format
            {
                "events": [
                    {
                        "title": "Memory Usage Warning",
                        "details": "Memory usage at 85%",
                        "priority": "medium",
                        "component": "web-server"
                    }
                ]
            },
            
            # Custom monitoring system format
            {
                "alarm_name": "API Gateway Error Rate",
                "alarm_description": "Error rate above threshold",
                "state": "ALARM",
                "region": "us-east-1",
                "metric": {
                    "name": "ErrorRate",
                    "value": 15.5,
                    "unit": "Percent"
                }
            }
        ]
        
        for i, payload in enumerate(generic_payloads):
            result = await self._send_webhook(
                url=f"{self.noc_base_url}/webhooks",  # Generic endpoint
                payload=payload,
                headers={
                    "Content-Type": "application/json",
                    "User-Agent": f"CustomMonitoring/1.{i}"
                },
                source_type=f"Generic Format {i+1}"
            )
            
            self.test_results.append(result)
            self._print_test_result(result)
    
    async def _test_custom_monitoring_webhooks(self):
        """Test custom monitoring system formats"""
        
        print("\n⚙️ Testing Custom Monitoring System Formats")
        print("-" * 50)
        
        # Simulate various custom monitoring systems
        custom_formats = [
            # Prometheus AlertManager style
            {
                "webhook_source": "prometheus",
                "payload": {
                    "version": "4",
                    "groupKey": "{}:{alertname=\"HighErrorRate\"}",
                    "status": "firing",
                    "receiver": "noc-webhook",
                    "alerts": [{
                        "status": "firing",
                        "labels": {
                            "alertname": "HighErrorRate",
                            "service": "api-gateway",
                            "severity": "critical"
                        },
                        "annotations": {
                            "description": "Error rate is above 5%",
                            "summary": "High error rate detected"
                        }
                    }]
                }
            },
            
            # Datadog style
            {
                "webhook_source": "datadog", 
                "payload": {
                    "body": "Memory usage is above threshold",
                    "last_updated": datetime.now().isoformat(),
                    "event_type": "error",
                    "title": "Memory Usage Alert",
                    "priority": "normal",
                    "tags": ["env:production", "service:web"],
                    "alert_type": "error"
                }
            },
            
            # New Relic style
            {
                "webhook_source": "newrelic",
                "payload": {
                    "account_id": 12345,
                    "account_name": "Company",
                    "condition_id": 98765,
                    "condition_name": "Database Response Time",
                    "current_state": "open",
                    "details": "Average response time is 2.5s",
                    "event_type": "INCIDENT",
                    "incident_acknowledge_url": "https://alerts.newrelic.com/incidents/123",
                    "policy_name": "Database Policy",
                    "policy_url": "https://alerts.newrelic.com/policies/456",
                    "runbook_url": "",
                    "severity": "critical",
                    "timestamp": int(time.time())
                }
            }
        ]
        
        for custom_format in custom_formats:
            source = custom_format["webhook_source"]
            payload = custom_format["payload"]
            
            result = await self._send_webhook(
                url=f"{self.noc_base_url}/webhooks/{source}",
                payload=payload,
                headers={
                    "Content-Type": "application/json",
                    "User-Agent": f"{source.title()}-Webhook/2.0"
                },
                source_type=f"Custom - {source.title()}"
            )
            
            self.test_results.append(result)
            self._print_test_result(result)
    
    async def _test_malformed_webhooks(self):
        """Test malformed and edge case webhooks"""
        
        print("\n⚠️ Testing Malformed Webhook Handling")
        print("-" * 50)
        
        # Test various malformed scenarios
        malformed_tests = [
            # Empty payload
            {
                "name": "Empty Payload",
                "payload": {},
                "expected_status": [200, 400]
            },
            
            # Invalid JSON
            {
                "name": "Invalid JSON",
                "payload": "invalid json content",
                "expected_status": [200, 400],
                "content_type": "text/plain"
            },
            
            # Missing required fields
            {
                "name": "Missing Fields",
                "payload": {"status": "firing"},
                "expected_status": [200, 400]
            },
            
            # Very large payload
            {
                "name": "Large Payload", 
                "payload": {"data": "x" * 10000, "alert": "Large payload test"},
                "expected_status": [200, 413]
            },
            
            # Nested null values
            {
                "name": "Null Values",
                "payload": {
                    "alert": None,
                    "data": {"nested": None, "value": "test"}
                },
                "expected_status": [200, 400]
            }
        ]
        
        for test_case in malformed_tests:
            result = await self._send_webhook(
                url=f"{self.noc_base_url}/webhooks",
                payload=test_case["payload"],
                headers={
                    "Content-Type": test_case.get("content_type", "application/json"),
                    "User-Agent": "MalformedTest/1.0"
                },
                source_type=f"Malformed - {test_case['name']}",
                expected_status_codes=test_case["expected_status"]
            )
            
            self.test_results.append(result)
            self._print_test_result(result)
    
    async def _test_edge_cases(self):
        """Test edge cases and boundary conditions"""
        
        print("\n🔬 Testing Edge Cases")
        print("-" * 50)
        
        edge_cases = [
            # Very long alert title
            {
                "name": "Long Title",
                "payload": {
                    "title": "A" * 1000,
                    "message": "Alert with very long title",
                    "severity": "medium"
                }
            },
            
            # Special characters
            {
                "name": "Special Characters",
                "payload": {
                    "title": "Alert with émojis 🚨 and speçial chars ñoño",
                    "message": "Testing unicode handling: 中文 русский عربي",
                    "severity": "low"
                }
            },
            
            # Concurrent webhook spam
            {
                "name": "High Frequency",
                "payload": {
                    "title": "Rapid Fire Alert",
                    "message": "Testing concurrent webhook handling", 
                    "severity": "high"
                },
                "concurrent_count": 5
            }
        ]
        
        for test_case in edge_cases:
            if test_case.get("concurrent_count"):
                # Send multiple concurrent requests
                tasks = []
                for i in range(test_case["concurrent_count"]):
                    modified_payload = test_case["payload"].copy()
                    modified_payload["title"] += f" #{i+1}"
                    
                    task = self._send_webhook(
                        url=f"{self.noc_base_url}/webhooks", 
                        payload=modified_payload,
                        headers={"Content-Type": "application/json"},
                        source_type=f"Edge Case - {test_case['name']} #{i+1}"
                    )
                    tasks.append(task)
                
                results = await asyncio.gather(*tasks, return_exceptions=True)
                for result in results:
                    if isinstance(result, WebhookTestResult):
                        self.test_results.append(result)
                        self._print_test_result(result)
                    else:
                        self.logger.error(f"Concurrent test error: {result}")
            else:
                result = await self._send_webhook(
                    url=f"{self.noc_base_url}/webhooks",
                    payload=test_case["payload"],
                    headers={"Content-Type": "application/json"},
                    source_type=f"Edge Case - {test_case['name']}"
                )
                
                self.test_results.append(result)
                self._print_test_result(result)
    
    async def _send_webhook(
        self,
        url: str,
        payload: Any,
        headers: Dict[str, str],
        source_type: str,
        expected_status_codes: List[int] = None
    ) -> WebhookTestResult:
        """Send webhook and measure response"""
        
        if expected_status_codes is None:
            expected_status_codes = [200]
        
        start_time = time.time()
        
        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                
                # Handle different payload types
                if isinstance(payload, str):
                    response = await client.post(
                        url,
                        content=payload,
                        headers=headers
                    )
                else:
                    response = await client.post(
                        url,
                        json=payload,
                        headers=headers
                    )
                
                processing_time = int((time.time() - start_time) * 1000)
                
                # Try to parse response
                try:
                    response_data = response.json()
                except:
                    response_data = {"raw_response": response.text}
                
                # Determine success
                success = response.status_code in expected_status_codes
                alerts_created = response_data.get("alerts_created", 0) if success else 0
                
                return WebhookTestResult(
                    source_type=source_type,
                    success=success,
                    response_status=response.status_code,
                    response_data=response_data,
                    processing_time_ms=processing_time,
                    alerts_created=alerts_created,
                    error_message=None if success else response_data.get("detail", "Unknown error")
                )
                
        except Exception as e:
            processing_time = int((time.time() - start_time) * 1000)
            
            return WebhookTestResult(
                source_type=source_type,
                success=False,
                response_status=0,
                response_data={},
                processing_time_ms=processing_time,
                alerts_created=0,
                error_message=str(e)
            )
    
    def _print_test_result(self, result: WebhookTestResult):
        """Print formatted test result"""
        
        status_icon = "✅" if result.success else "❌"
        print(f"  {status_icon} {result.source_type}")
        print(f"     Status: {result.response_status} | Time: {result.processing_time_ms}ms | Alerts: {result.alerts_created}")
        
        if result.error_message:
            print(f"     Error: {result.error_message}")
        
        if result.success and result.alerts_created > 0:
            print(f"     ✅ Successfully created {result.alerts_created} alert(s)")
    
    def _generate_webhook_test_report(self):
        """Generate comprehensive webhook test report"""
        
        print("\n" + "=" * 80)
        print("📋 WEBHOOK TESTING COMPREHENSIVE REPORT")
        print("=" * 80)
        
        # Calculate statistics
        total_tests = len(self.test_results)
        successful_tests = sum(1 for r in self.test_results if r.success)
        total_alerts_created = sum(r.alerts_created for r in self.test_results)
        avg_processing_time = sum(r.processing_time_ms for r in self.test_results) / max(total_tests, 1)
        
        # Group by source type
        by_source = {}
        for result in self.test_results:
            source_category = result.source_type.split(" - ")[0]
            if source_category not in by_source:
                by_source[source_category] = {"total": 0, "success": 0, "alerts": 0}
            
            by_source[source_category]["total"] += 1
            if result.success:
                by_source[source_category]["success"] += 1
            by_source[source_category]["alerts"] += result.alerts_created
        
        print(f"📊 OVERALL STATISTICS:")
        print(f"   • Total Tests: {total_tests}")
        print(f"   • Success Rate: {successful_tests}/{total_tests} ({(successful_tests/max(total_tests, 1)*100):.1f}%)")
        print(f"   • Total Alerts Created: {total_alerts_created}")
        print(f"   • Average Processing Time: {avg_processing_time:.1f}ms")
        
        print(f"\n🎯 RESULTS BY SOURCE TYPE:")
        for source, stats in by_source.items():
            success_rate = (stats["success"] / max(stats["total"], 1)) * 100
            print(f"   • {source}:")
            print(f"     Success: {stats['success']}/{stats['total']} ({success_rate:.1f}%)")
            print(f"     Alerts Created: {stats['alerts']}")
        
        print(f"\n🔍 DETAILED TEST RESULTS:")
        for result in self.test_results:
            status = "✅ PASS" if result.success else "❌ FAIL"
            print(f"   {status} {result.source_type}")
            print(f"      Status: {result.response_status} | Time: {result.processing_time_ms}ms | Alerts: {result.alerts_created}")
            if result.error_message:
                print(f"      Error: {result.error_message}")
        
        # Generate recommendations
        print(f"\n🔧 WEBHOOK SYSTEM EVALUATION:")
        
        if successful_tests == total_tests:
            print("   ✅ All webhook formats processed successfully!")
        elif successful_tests >= total_tests * 0.8:
            print("   ⚠️  Most webhook formats work, some edge cases need attention")
        else:
            print("   ❌ Multiple webhook formats failing, system needs improvements")
        
        if avg_processing_time < 500:
            print("   ✅ Webhook processing time is excellent")
        elif avg_processing_time < 1000:
            print("   ⚠️  Webhook processing time is acceptable") 
        else:
            print("   ❌ Webhook processing time is too slow")
        
        if total_alerts_created >= successful_tests * 0.8:
            print("   ✅ Alert creation rate is good")
        else:
            print("   ⚠️  Alert creation rate is low, check parsing logic")
        
        print(f"\n🚀 WEBHOOK SYSTEM READINESS:")
        webhook_score = (successful_tests / max(total_tests, 1)) * 0.7 + \
                       min(1.0, (500 / max(avg_processing_time, 1))) * 0.3
        
        if webhook_score >= 0.85:
            print("   🟢 WEBHOOK SYSTEM READY - Handles diverse formats well")
        elif webhook_score >= 0.7:
            print("   🟡 WEBHOOK SYSTEM MOSTLY READY - Minor improvements needed")
        else:
            print("   🔴 WEBHOOK SYSTEM NEEDS WORK - Major issues found")
        
        print(f"   Webhook Score: {webhook_score:.1%}")
        print("=" * 80)


async def main():
    """Main test execution"""
    
    # Test if NOC system is running
    client = WebhookTestClient()
    
    try:
        # Quick health check
        async with httpx.AsyncClient() as http_client:
            health_response = await http_client.get(f"{client.noc_base_url}/health")
            if health_response.status_code != 200:
                print(f"❌ NOC system not responding at {client.noc_base_url}")
                print("   Please ensure the NOC system is running with: docker-compose up -d")
                return
    except Exception as e:
        print(f"❌ Cannot connect to NOC system at {client.noc_base_url}")
        print(f"   Error: {e}")
        print("   Please ensure the NOC system is running with: docker-compose up -d")
        return
    
    print(f"✅ NOC system is running at {client.noc_base_url}")
    print()
    
    # Run comprehensive webhook tests
    await client.run_comprehensive_webhook_tests()


if __name__ == "__main__":
    asyncio.run(main())