#!/usr/bin/env python3
"""
Comprehensive NOC System Test
Tests the complete NOC system end-to-end including webhook integration,
agent interactions, and assignee routing.
"""

import asyncio
import json
import logging
from datetime import datetime
from typing import Dict, Any, List

from src.noc_agent.models.alert import Alert, AlertStatus, AlertSource, AlertSeverity
from src.noc_agent.core.workflow import NOCWorkflow
from src.noc_agent.agents.manager import ManagerAgent
from src.noc_agent.agents.triage import TriageAgent

# Set up logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class NOCSystemTester:
    """Comprehensive NOC system tester"""
    
    def __init__(self):
        self.test_results = []
        self.alerts_processed = 0
        self.successful_assignments = 0
        
    async def run_comprehensive_test(self):
        """Run complete system evaluation"""
        
        print("🔥 COMPREHENSIVE NOC SYSTEM EVALUATION")
        print("=" * 80)
        print("🎯 Testing: Agent interactions, workflow orchestration, assignee routing")
        print("🚀 Goal: Evaluate system quality and identify improvements needed")
        print()
        
        # Test different alert scenarios
        test_scenarios = [
            {
                "name": "Critical Database Performance Issue",
                "alert": Alert(
                    title='Critical Database Performance Degradation',
                    description='Production PostgreSQL database showing 95% CPU utilization, query timeouts >10s, and connection pool exhaustion affecting 50,000+ users',
                    severity=AlertSeverity.CRITICAL,
                    source=AlertSource(
                        system='production-database',
                        component='postgresql-primary',
                        environment='production'
                    ),
                    labels={
                        'environment': 'production',
                        'service': 'user-service', 
                        'database': 'postgresql',
                        'team': 'platform',
                        'priority': 'p0'
                    }
                )
            },
            {
                "name": "High API Gateway Error Rate",
                "alert": Alert(
                    title='API Gateway 5xx Error Rate Spike',
                    description='API Gateway showing 15% error rate (normal <1%), 500ms average response time, affecting payment and user registration flows',
                    severity=AlertSeverity.HIGH,
                    source=AlertSource(
                        system='api-gateway',
                        component='nginx-ingress',
                        environment='production'
                    ),
                    labels={
                        'environment': 'production',
                        'service': 'api-gateway',
                        'team': 'infrastructure',
                        'priority': 'p1'
                    }
                )
            },
            {
                "name": "Medium Storage Capacity Warning",
                "alert": Alert(
                    title='Storage Volume Capacity Warning',
                    description='Production storage volume at 82% capacity, growth rate 3% weekly, projected full in 6 weeks',
                    severity=AlertSeverity.MEDIUM,
                    source=AlertSource(
                        system='storage-cluster',
                        component='ebs-volume-prod',
                        environment='production'
                    ),
                    labels={
                        'environment': 'production',
                        'service': 'storage',
                        'team': 'infrastructure',
                        'priority': 'p2'
                    }
                )
            }
        ]
        
        # Test each scenario
        for i, scenario in enumerate(test_scenarios, 1):
            await self._test_scenario(i, scenario)
        
        # Test assignee routing specifically
        await self._test_assignee_routing()
        
        # Generate comprehensive report
        self._generate_final_report()
    
    async def _test_scenario(self, scenario_num: int, scenario: Dict[str, Any]):
        """Test a specific alert scenario"""
        
        print(f"📊 SCENARIO {scenario_num}: {scenario['name']}")
        print("-" * 70)
        
        alert = scenario['alert']
        
        print(f"🚨 Alert: {alert.title}")
        print(f"🔥 Severity: {alert.severity.value.upper()}")
        print(f"🖥️  System: {alert.source.system}/{alert.source.component}")
        print(f"🏷️  Labels: {alert.labels}")
        print()
        
        # Test workflow processing
        try:
            workflow = NOCWorkflow()
            
            print("⚡ Processing through NOC Workflow...")
            start_time = datetime.now()
            
            final_state = await workflow.process_alert(alert)
            
            processing_time = (datetime.now() - start_time).total_seconds()
            
            # Analyze results
            success = final_state.get('processing_complete', False)
            error = final_state.get('error')
            agent_log = final_state.get('alert', alert).agent_processing_log
            
            print(f"✅ Processing Status: {'SUCCESS' if success else 'FAILED'}")
            print(f"⏱️  Processing Time: {processing_time:.2f} seconds")
            print(f"🔄 Agents Involved: {len(agent_log)} agent calls")
            print(f"❌ Error: {error or 'None'}")
            
            # Show agent progression
            if agent_log:
                print("\n🤖 Agent Processing Chain:")
                for step in agent_log:
                    status = "✅" if step.get('success', False) else "❌"
                    print(f"   {status} {step.get('agent', 'Unknown')}: {step.get('action', 'N/A')}")
            
            # Test assignee assignment
            assignee_info = await self._test_assignee_for_alert(alert)
            if assignee_info:
                print(f"\n👤 Assignee: {assignee_info.get('assignee', 'Not assigned')}")
                print(f"🎯 Assignment Reason: {assignee_info.get('reasoning', 'N/A')}")
                print(f"📊 Confidence: {assignee_info.get('confidence', 'N/A')}")
                
                if assignee_info.get('assignee') and assignee_info['assignee'] != 'Not assigned':
                    self.successful_assignments += 1
            
            # Record results
            self.test_results.append({
                'scenario': scenario['name'],
                'success': success,
                'processing_time': processing_time,
                'agents_used': len(agent_log),
                'error': error,
                'assignee': assignee_info.get('assignee') if assignee_info else None
            })
            
            self.alerts_processed += 1
            
        except Exception as e:
            logger.error(f"Error processing scenario {scenario_num}: {e}")
            print(f"❌ CRITICAL ERROR: {e}")
            
            self.test_results.append({
                'scenario': scenario['name'],
                'success': False,
                'error': str(e),
                'processing_time': 0,
                'agents_used': 0
            })
        
        print("\n" + "=" * 70 + "\n")
    
    async def _test_assignee_for_alert(self, alert: Alert) -> Dict[str, Any]:
        """Test assignee routing for an alert"""
        
        try:
            triage_agent = TriageAgent()
            context = {"workflow_started": True}
            
            result = await triage_agent.process(alert, context)
            
            if result.success:
                triage_data = result.data
                
                # Check if we have escalation record (new intelligent path)
                escalation_record = triage_data.get('escalation_record', {})
                if escalation_record:
                    return {
                        'assignee': escalation_record.get('current_assignee', 'Not assigned'),
                        'reasoning': 'Intelligent routing via service analysis',
                        'confidence': triage_data.get('confidence', 'Unknown'),
                        'team': triage_data.get('primary_team', 'Unknown')
                    }
                
                # Fall back to traditional triage result
                return {
                    'assignee': triage_data.get('primary_owner', 'Not assigned'),
                    'reasoning': triage_data.get('analysis_summary', 'No reasoning provided'),
                    'confidence': triage_data.get('assignment_confidence', 'Unknown'),
                    'team': triage_data.get('primary_team', 'Unknown')
                }
            else:
                return {'assignee': 'Assignment failed', 'reasoning': result.error}
                
        except Exception as e:
            logger.error(f"Error testing assignee for alert: {e}")
            return {'assignee': 'Error in assignment', 'reasoning': str(e)}
    
    async def _test_assignee_routing(self):
        """Test assignee routing capabilities in detail"""
        
        print("👥 DETAILED ASSIGNEE ROUTING TEST")
        print("-" * 70)
        
        # Test different team scenarios
        routing_scenarios = [
            {
                "team": "Database Team",
                "alert": Alert(
                    title='Database Connection Pool Exhausted',
                    description='PostgreSQL connection pool at 100% utilization',
                    severity=AlertSeverity.CRITICAL,
                    source=AlertSource(system='database', component='postgresql'),
                    labels={'service': 'database', 'team': 'platform'}
                )
            },
            {
                "team": "Infrastructure Team", 
                "alert": Alert(
                    title='Kubernetes Node High CPU',
                    description='K8s worker node showing 95% CPU usage',
                    severity=AlertSeverity.HIGH,
                    source=AlertSource(system='kubernetes', component='worker-node'),
                    labels={'service': 'infrastructure', 'team': 'infrastructure'}
                )
            },
            {
                "team": "Security Team",
                "alert": Alert(
                    title='Suspicious Login Activity Detected',
                    description='Multiple failed login attempts from unusual IP addresses',
                    severity=AlertSeverity.MEDIUM,
                    source=AlertSource(system='auth-service', component='login-handler'),
                    labels={'service': 'security', 'team': 'security'}
                )
            }
        ]
        
        print("Testing assignee routing for different teams:")
        
        for scenario in routing_scenarios:
            assignee_info = await self._test_assignee_for_alert(scenario['alert'])
            
            expected_team = scenario['team']
            actual_assignee = assignee_info.get('assignee', 'Not assigned')
            
            print(f"\n🎯 {expected_team}:")
            print(f"   Alert: {scenario['alert'].title}")
            print(f"   Assignee: {actual_assignee}")
            print(f"   Reasoning: {assignee_info.get('reasoning', 'N/A')}")
            
            # Evaluate assignment quality
            if actual_assignee and actual_assignee != 'Not assigned':
                print(f"   ✅ Assignment successful")
            else:
                print(f"   ❌ Assignment failed or incomplete")
        
        print("\n" + "=" * 70 + "\n")
    
    def _generate_final_report(self):
        """Generate comprehensive test report"""
        
        print("📋 COMPREHENSIVE NOC SYSTEM EVALUATION REPORT")
        print("=" * 80)
        
        # Overall statistics
        successful_alerts = sum(1 for r in self.test_results if r.get('success', False))
        avg_processing_time = sum(r.get('processing_time', 0) for r in self.test_results) / max(len(self.test_results), 1)
        total_agents_used = sum(r.get('agents_used', 0) for r in self.test_results)
        
        print(f"📊 SYSTEM PERFORMANCE:")
        print(f"   • Alerts Processed: {self.alerts_processed}")
        print(f"   • Success Rate: {successful_alerts}/{len(self.test_results)} ({(successful_alerts/max(len(self.test_results), 1)*100):.1f}%)")
        print(f"   • Average Processing Time: {avg_processing_time:.2f} seconds")
        print(f"   • Total Agent Interactions: {total_agents_used}")
        print(f"   • Successful Assignments: {self.successful_assignments}/{self.alerts_processed} ({(self.successful_assignments/max(self.alerts_processed, 1)*100):.1f}%)")
        
        print(f"\n🎯 DETAILED RESULTS:")
        for result in self.test_results:
            status = "✅ PASS" if result.get('success', False) else "❌ FAIL"
            print(f"   {status} {result['scenario']}")
            print(f"      Time: {result.get('processing_time', 0):.2f}s | Agents: {result.get('agents_used', 0)} | Assignee: {result.get('assignee', 'None')}")
            if result.get('error'):
                print(f"      Error: {result['error']}")
        
        # Generate recommendations
        print(f"\n🔧 SYSTEM EVALUATION & RECOMMENDATIONS:")
        
        if successful_alerts == len(self.test_results):
            print("   ✅ All scenarios processed successfully - System is working well!")
        else:
            print("   ⚠️  Some scenarios failed - System needs improvements")
        
        if avg_processing_time > 10:
            print("   ⚠️  Average processing time is high - Consider optimization")
        else:
            print("   ✅ Processing time is acceptable")
        
        if self.successful_assignments < self.alerts_processed * 0.8:
            print("   ⚠️  Assignment success rate is low - Improve assignee routing logic")
        else:
            print("   ✅ Assignment routing is working well")
        
        print(f"\n🚀 SYSTEM READINESS:")
        overall_score = (successful_alerts / max(len(self.test_results), 1)) * 0.6 + \
                       min(1.0, (10 / max(avg_processing_time, 1))) * 0.2 + \
                       (self.successful_assignments / max(self.alerts_processed, 1)) * 0.2
        
        if overall_score >= 0.8:
            print("   🟢 PRODUCTION READY - System performs well across all metrics")
        elif overall_score >= 0.6:
            print("   🟡 NEEDS MINOR IMPROVEMENTS - System works but has areas for enhancement") 
        else:
            print("   🔴 NEEDS MAJOR IMPROVEMENTS - System requires significant fixes")
        
        print(f"   Overall Score: {overall_score:.1%}")
        print("=" * 80)

async def main():
    """Main test execution"""
    
    # Set log level to WARNING to reduce noise during testing
    logging.getLogger('src.noc_agent').setLevel(logging.WARNING)
    
    tester = NOCSystemTester()
    await tester.run_comprehensive_test()

if __name__ == "__main__":
    asyncio.run(main())