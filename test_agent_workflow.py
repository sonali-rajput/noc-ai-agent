#!/usr/bin/env python3
"""
Complete Agent Workflow Verification Test

Tests the complete NOC agent workflow end-to-end:
- Manager Agent orchestration and decision making  
- Metrics Evaluation Agent enrichment capabilities
- RCA Agent root cause analysis
- Triage Agent routing and assignment
- Specialized agent interactions
- Error handling and recovery mechanisms
"""

import asyncio
import json
import logging
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional
from dataclasses import dataclass

from src.noc_agent.models.alert import Alert, AlertStatus, AlertSeverity, AlertSource
from src.noc_agent.core.workflow import NOCWorkflow
from src.noc_agent.agents.manager import ManagerAgent
from src.noc_agent.agents.metrics_evaluation import MetricsEvaluationAgent
from src.noc_agent.agents.rca import RCAAgent
from src.noc_agent.agents.triage import TriageAgent
from src.noc_agent.agents.security_analyzer import SecurityAnalyzerAgent
from src.noc_agent.agents.performance_analyzer import PerformanceAnalyzerAgent

from mock_data_generator import MockDataGenerator, AlertCategory


@dataclass
class AgentTestResult:
    """Result from individual agent testing"""
    agent_name: str
    success: bool
    processing_time_ms: int
    data_enriched: bool
    error_message: Optional[str] = None
    output_data: Dict[str, Any] = None


@dataclass
class WorkflowTestResult:
    """Result from complete workflow testing"""
    alert_id: str
    alert_title: str
    alert_category: str
    overall_success: bool
    total_processing_time_ms: int
    agents_executed: List[str]
    agent_results: List[AgentTestResult]
    final_status: AlertStatus
    assignment_made: bool
    assignee_name: Optional[str] = None
    error_message: Optional[str] = None


class AgentWorkflowTester:
    """Comprehensive agent workflow testing"""
    
    def __init__(self):
        self.mock_generator = MockDataGenerator()
        self.workflow_results = []
        
        # Set up logging
        logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
        self.logger = logging.getLogger(__name__)
        
        # Reduce noise from agents during testing
        logging.getLogger('src.noc_agent').setLevel(logging.WARNING)
    
    async def run_comprehensive_workflow_tests(self):
        """Run comprehensive workflow testing across different scenarios"""
        
        print("🔄 COMPREHENSIVE AGENT WORKFLOW TESTING")
        print("=" * 80)
        print("🎯 Testing complete end-to-end agent processing")
        print("🤖 Verifying agent interactions and workflow orchestration")
        print()
        
        # Test different alert scenarios through complete workflow
        await self._test_workflow_scenarios()
        
        # Test individual agent capabilities
        await self._test_individual_agents()
        
        # Test error handling and recovery
        await self._test_error_scenarios()
        
        # Test workflow routing decisions
        await self._test_routing_logic()
        
        # Generate comprehensive report
        self._generate_workflow_report()
    
    async def _test_workflow_scenarios(self):
        """Test different alert scenarios through complete workflow"""
        
        print("📊 Testing Complete Workflow Scenarios")
        print("-" * 60)
        
        # Create diverse test scenarios
        test_scenarios = [
            {
                "name": "Critical Database Outage",
                "category": AlertCategory.DATABASE,
                "severity": AlertSeverity.CRITICAL,
                "expected_agents": ["manager", "metrics_evaluation", "rca", "triage"],
                "expected_assignee_team": "database"
            },
            {
                "name": "High Infrastructure Load",
                "category": AlertCategory.INFRASTRUCTURE,
                "severity": AlertSeverity.HIGH,
                "expected_agents": ["manager", "metrics_evaluation", "performance_analysis", "rca", "triage"],
                "expected_assignee_team": "infrastructure"
            },
            {
                "name": "Security Breach Detection",
                "category": AlertCategory.SECURITY,
                "severity": AlertSeverity.HIGH,
                "expected_agents": ["manager", "metrics_evaluation", "security_analysis", "rca", "triage"],
                "expected_assignee_team": "security"
            },
            {
                "name": "Application Performance Issue",
                "category": AlertCategory.APPLICATION,
                "severity": AlertSeverity.MEDIUM,
                "expected_agents": ["manager", "metrics_evaluation", "performance_analysis", "rca", "triage"],
                "expected_assignee_team": "application"
            },
            {
                "name": "Storage Capacity Warning",
                "category": AlertCategory.STORAGE,
                "severity": AlertSeverity.MEDIUM,
                "expected_agents": ["manager", "metrics_evaluation", "rca", "triage"],
                "expected_assignee_team": "infrastructure"
            }
        ]
        
        for scenario in test_scenarios:
            await self._test_workflow_scenario(scenario)
    
    async def _test_workflow_scenario(self, scenario: Dict[str, Any]):
        """Test a specific workflow scenario"""
        
        print(f"  🎯 {scenario['name']}")
        
        # Generate realistic alert for scenario
        alert = self.mock_generator.generate_realistic_alert(scenario["category"])
        alert.severity = scenario["severity"]
        
        start_time = datetime.now()
        
        try:
            # Run through complete workflow
            workflow = NOCWorkflow()
            final_state = await workflow.process_alert(alert)
            
            processing_time = int((datetime.now() - start_time).total_seconds() * 1000)
            
            # Analyze results
            success = final_state.get('processing_complete', False)
            error = final_state.get('error')
            agents_executed = self._extract_agents_from_log(alert.agent_processing_log)
            
            # Check assignment
            assignment_made = bool(alert.triage_result)
            assignee_name = None
            if assignment_made:
                triage_result = alert.triage_result
                escalation_record = triage_result.get('escalation_record', {})
                assignee_name = escalation_record.get('current_assignee') or triage_result.get('primary_owner')
            
            # Create workflow test result
            workflow_result = WorkflowTestResult(
                alert_id=str(alert.id),
                alert_title=alert.title,
                alert_category=scenario["category"].value,
                overall_success=success and not error,
                total_processing_time_ms=processing_time,
                agents_executed=agents_executed,
                agent_results=[],  # Populated separately
                final_status=alert.status,
                assignment_made=assignment_made,
                assignee_name=assignee_name,
                error_message=error
            )
            
            self.workflow_results.append(workflow_result)
            
            # Print result summary
            status_icon = "✅" if workflow_result.overall_success else "❌"
            print(f"     {status_icon} Status: {'SUCCESS' if workflow_result.overall_success else 'FAILED'}")
            print(f"     ⏱️  Processing Time: {processing_time}ms")
            print(f"     🤖 Agents Used: {len(agents_executed)} ({', '.join(agents_executed)})")
            print(f"     👤 Assignment: {assignee_name or 'Not assigned'}")
            
            if error:
                print(f"     ❌ Error: {error}")
            
            # Validate expected agents were used
            expected_agents = set(scenario["expected_agents"])
            actual_agents = set(agents_executed)
            missing_agents = expected_agents - actual_agents
            
            if missing_agents:
                print(f"     ⚠️  Missing Expected Agents: {', '.join(missing_agents)}")
            
        except Exception as e:
            processing_time = int((datetime.now() - start_time).total_seconds() * 1000)
            
            workflow_result = WorkflowTestResult(
                alert_id=str(alert.id),
                alert_title=alert.title,
                alert_category=scenario["category"].value,
                overall_success=False,
                total_processing_time_ms=processing_time,
                agents_executed=[],
                agent_results=[],
                final_status=AlertStatus.RECEIVED,
                assignment_made=False,
                error_message=str(e)
            )
            
            self.workflow_results.append(workflow_result)
            
            print(f"     ❌ EXCEPTION: {str(e)}")
            self.logger.error(f"Workflow test failed for {scenario['name']}: {e}")
        
        print()
    
    async def _test_individual_agents(self):
        """Test individual agent capabilities"""
        
        print("🤖 Testing Individual Agent Capabilities") 
        print("-" * 60)
        
        # Create test alert
        test_alert = self.mock_generator.generate_realistic_alert(AlertCategory.DATABASE)
        test_context = {"workflow_started": True, "test_mode": True}
        
        # Test each agent individually
        agents_to_test = [
            ("Manager Agent", ManagerAgent()),
            ("Metrics Evaluation", MetricsEvaluationAgent()), 
            ("RCA Agent", RCAAgent()),
            ("Triage Agent", TriageAgent()),
            ("Security Analyzer", SecurityAnalyzerAgent()),
            ("Performance Analyzer", PerformanceAnalyzerAgent())
        ]
        
        for agent_name, agent in agents_to_test:
            await self._test_individual_agent(agent_name, agent, test_alert, test_context)
    
    async def _test_individual_agent(
        self, 
        agent_name: str, 
        agent, 
        alert: Alert, 
        context: Dict[str, Any]
    ):
        """Test individual agent processing"""
        
        print(f"  🔬 Testing {agent_name}")
        
        start_time = datetime.now()
        
        try:
            # Test agent processing
            result = await agent.process(alert, context.copy())
            
            processing_time = int((datetime.now() - start_time).total_seconds() * 1000)
            
            # Analyze result
            success = result.success if hasattr(result, 'success') else bool(result)
            data_enriched = bool(result.data if hasattr(result, 'data') else result)
            error_message = result.error if hasattr(result, 'error') and not success else None
            
            agent_result = AgentTestResult(
                agent_name=agent_name,
                success=success,
                processing_time_ms=processing_time,
                data_enriched=data_enriched,
                error_message=error_message,
                output_data=result.data if hasattr(result, 'data') else result
            )
            
            # Print result
            status_icon = "✅" if success else "❌"
            print(f"     {status_icon} {agent_name}: {'SUCCESS' if success else 'FAILED'}")
            print(f"        Time: {processing_time}ms | Data Enriched: {data_enriched}")
            
            if error_message:
                print(f"        Error: {error_message}")
            
            if data_enriched and hasattr(result, 'data'):
                data_keys = list(result.data.keys()) if isinstance(result.data, dict) else []
                print(f"        Data Keys: {data_keys[:5]}{'...' if len(data_keys) > 5 else ''}")
            
        except Exception as e:
            processing_time = int((datetime.now() - start_time).total_seconds() * 1000)
            
            print(f"     ❌ {agent_name}: EXCEPTION")
            print(f"        Error: {str(e)}")
            print(f"        Time: {processing_time}ms")
            
            self.logger.error(f"Individual agent test failed for {agent_name}: {e}")
    
    async def _test_error_scenarios(self):
        """Test error handling and recovery mechanisms"""
        
        print("⚠️ Testing Error Handling and Recovery")
        print("-" * 60)
        
        # Test scenarios that should trigger error handling
        error_scenarios = [
            {
                "name": "Missing Alert Data",
                "alert_override": {
                    "title": "",  # Empty title
                    "description": "",  # Empty description
                    "severity": AlertSeverity.MEDIUM
                }
            },
            {
                "name": "Invalid Alert Source", 
                "alert_override": {
                    "source": AlertSource(
                        system="",  # Empty system
                        component="invalid-component",
                        environment=""  # Empty environment
                    )
                }
            },
            {
                "name": "Corrupted Alert Labels",
                "alert_override": {
                    "labels": {"invalid": None, "team": "", "severity": "unknown"}
                }
            }
        ]
        
        for scenario in error_scenarios:
            print(f"  ⚠️ {scenario['name']}")
            
            # Create problematic alert
            alert = self.mock_generator.generate_realistic_alert(AlertCategory.APPLICATION)
            
            # Apply overrides to create error conditions
            for key, value in scenario["alert_override"].items():
                if hasattr(alert, key):
                    setattr(alert, key, value)
            
            start_time = datetime.now()
            
            try:
                workflow = NOCWorkflow()
                final_state = await workflow.process_alert(alert)
                
                processing_time = int((datetime.now() - start_time).total_seconds() * 1000)
                
                # Analyze error handling
                has_error = bool(final_state.get('error'))
                completed_gracefully = final_state.get('processing_complete', False)
                
                print(f"     📊 Processing Time: {processing_time}ms")
                print(f"     🔄 Completed Gracefully: {completed_gracefully}")
                print(f"     ❌ Has Error: {has_error}")
                
                if has_error:
                    print(f"     📝 Error Message: {final_state.get('error')}")
                else:
                    print(f"     ✅ System handled gracefully")
                
            except Exception as e:
                processing_time = int((datetime.now() - start_time).total_seconds() * 1000)
                print(f"     💥 UNHANDLED EXCEPTION: {str(e)}")
                print(f"     ⏱️  Time to Exception: {processing_time}ms")
                
                self.logger.error(f"Error scenario test failed for {scenario['name']}: {e}")
            
            print()
    
    async def _test_routing_logic(self):
        """Test workflow routing decision logic"""
        
        print("🧭 Testing Workflow Routing Logic")
        print("-" * 60)
        
        # Test different routing scenarios
        routing_scenarios = [
            {
                "name": "High Severity -> Fast Track",
                "alert_config": {"severity": AlertSeverity.CRITICAL, "category": AlertCategory.DATABASE},
                "expected_behavior": "Should route quickly through essential agents"
            },
            {
                "name": "Security Alert -> Security Analysis",
                "alert_config": {"category": AlertCategory.SECURITY, "severity": AlertSeverity.HIGH},
                "expected_behavior": "Should include security analysis agent"
            },
            {
                "name": "Performance Issue -> Performance Analysis", 
                "alert_config": {"category": AlertCategory.APPLICATION, "severity": AlertSeverity.MEDIUM},
                "expected_behavior": "Should include performance analysis agent"
            },
            {
                "name": "Low Severity -> Standard Processing",
                "alert_config": {"severity": AlertSeverity.LOW, "category": AlertCategory.STORAGE},
                "expected_behavior": "Should process through standard workflow"
            }
        ]
        
        for scenario in routing_scenarios:
            print(f"  🧭 {scenario['name']}")
            
            # Create alert with specific characteristics
            alert = self.mock_generator.generate_realistic_alert(scenario["alert_config"]["category"])
            alert.severity = scenario["alert_config"]["severity"]
            
            start_time = datetime.now()
            
            try:
                workflow = NOCWorkflow()
                final_state = await workflow.process_alert(alert)
                
                processing_time = int((datetime.now() - start_time).total_seconds() * 1000)
                agents_used = self._extract_agents_from_log(alert.agent_processing_log)
                
                print(f"     ⏱️  Processing Time: {processing_time}ms")
                print(f"     🤖 Agents Used: {', '.join(agents_used)}")
                print(f"     🎯 Expected: {scenario['expected_behavior']}")
                
                # Validate routing logic
                self._validate_routing_logic(scenario, agents_used, alert.severity)
                
            except Exception as e:
                print(f"     ❌ Routing test failed: {str(e)}")
                self.logger.error(f"Routing logic test failed for {scenario['name']}: {e}")
            
            print()
    
    def _validate_routing_logic(self, scenario: Dict[str, Any], agents_used: List[str], severity: AlertSeverity):
        """Validate routing logic against expectations"""
        
        scenario_name = scenario["name"]
        
        if "Fast Track" in scenario_name:
            # Critical alerts should process quickly with core agents
            expected_agents = {"manager", "metrics_evaluation", "rca", "triage"}
            actual_agents = set(agents_used)
            
            if expected_agents.issubset(actual_agents):
                print("     ✅ Fast track routing validated")
            else:
                missing = expected_agents - actual_agents
                print(f"     ⚠️  Missing core agents: {', '.join(missing)}")
        
        elif "Security Analysis" in scenario_name:
            if "security_analysis" in agents_used:
                print("     ✅ Security analysis routing validated")
            else:
                print("     ⚠️  Security analysis agent not used")
        
        elif "Performance Analysis" in scenario_name:
            if "performance_analysis" in agents_used:
                print("     ✅ Performance analysis routing validated")
            else:
                print("     ⚠️  Performance analysis agent not used")
        
        elif "Standard Processing" in scenario_name:
            # Low severity should still go through main workflow
            if len(agents_used) >= 3:
                print("     ✅ Standard processing routing validated")
            else:
                print(f"     ⚠️  Too few agents used ({len(agents_used)})")
    
    def _extract_agents_from_log(self, agent_log: List[Dict[str, Any]]) -> List[str]:
        """Extract agent names from processing log"""
        
        agents = []
        for entry in agent_log:
            agent_name = entry.get('agent', 'unknown')
            if agent_name not in agents:
                agents.append(agent_name)
        
        return agents
    
    def _generate_workflow_report(self):
        """Generate comprehensive workflow testing report"""
        
        print("=" * 80)
        print("📋 AGENT WORKFLOW TESTING COMPREHENSIVE REPORT")
        print("=" * 80)
        
        if not self.workflow_results:
            print("❌ No workflow results to analyze")
            return
        
        # Calculate statistics
        total_workflows = len(self.workflow_results)
        successful_workflows = sum(1 for r in self.workflow_results if r.overall_success)
        total_assignments = sum(1 for r in self.workflow_results if r.assignment_made)
        
        avg_processing_time = sum(r.total_processing_time_ms for r in self.workflow_results) / max(total_workflows, 1)
        
        # Group by category
        by_category = {}
        for result in self.workflow_results:
            category = result.alert_category
            if category not in by_category:
                by_category[category] = {"total": 0, "success": 0, "assignments": 0}
            
            by_category[category]["total"] += 1
            if result.overall_success:
                by_category[category]["success"] += 1
            if result.assignment_made:
                by_category[category]["assignments"] += 1
        
        print(f"📊 OVERALL WORKFLOW STATISTICS:")
        print(f"   • Total Workflows Tested: {total_workflows}")
        print(f"   • Success Rate: {successful_workflows}/{total_workflows} ({(successful_workflows/max(total_workflows, 1)*100):.1f}%)")
        print(f"   • Assignment Rate: {total_assignments}/{total_workflows} ({(total_assignments/max(total_workflows, 1)*100):.1f}%)")
        print(f"   • Average Processing Time: {avg_processing_time:.1f}ms")
        
        print(f"\n🎯 RESULTS BY ALERT CATEGORY:")
        for category, stats in by_category.items():
            success_rate = (stats["success"] / max(stats["total"], 1)) * 100
            assignment_rate = (stats["assignments"] / max(stats["total"], 1)) * 100
            print(f"   • {category.upper()}:")
            print(f"     Success: {stats['success']}/{stats['total']} ({success_rate:.1f}%)")
            print(f"     Assignments: {stats['assignments']}/{stats['total']} ({assignment_rate:.1f}%)")
        
        print(f"\n🔍 DETAILED WORKFLOW RESULTS:")
        for result in self.workflow_results:
            status = "✅ PASS" if result.overall_success else "❌ FAIL"
            print(f"   {status} {result.alert_category} - {result.alert_title[:50]}...")
            print(f"      Time: {result.total_processing_time_ms}ms | Agents: {len(result.agents_executed)} | Assigned: {'Yes' if result.assignment_made else 'No'}")
            if result.assignee_name:
                print(f"      Assignee: {result.assignee_name}")
            if result.error_message:
                print(f"      Error: {result.error_message}")
        
        # Generate recommendations
        print(f"\n🔧 AGENT WORKFLOW EVALUATION:")
        
        if successful_workflows == total_workflows:
            print("   ✅ All workflows completed successfully - Agent system is robust!")
        elif successful_workflows >= total_workflows * 0.8:
            print("   ⚠️  Most workflows succeed, some edge cases need attention")
        else:
            print("   ❌ Multiple workflow failures, agent system needs improvements")
        
        if avg_processing_time < 5000:  # 5 seconds
            print("   ✅ Agent processing time is excellent")
        elif avg_processing_time < 15000:  # 15 seconds
            print("   ⚠️  Agent processing time is acceptable")
        else:
            print("   ❌ Agent processing time is too slow")
        
        if total_assignments >= total_workflows * 0.8:
            print("   ✅ Assignment success rate is excellent")
        else:
            print("   ⚠️  Assignment success rate needs improvement")
        
        print(f"\n🚀 AGENT WORKFLOW READINESS:")
        workflow_score = (successful_workflows / max(total_workflows, 1)) * 0.5 + \
                        min(1.0, (5000 / max(avg_processing_time, 1))) * 0.3 + \
                        (total_assignments / max(total_workflows, 1)) * 0.2
        
        if workflow_score >= 0.85:
            print("   🟢 AGENT WORKFLOW PRODUCTION READY - Excellent performance")
        elif workflow_score >= 0.7:
            print("   🟡 AGENT WORKFLOW MOSTLY READY - Minor optimizations needed")
        else:
            print("   🔴 AGENT WORKFLOW NEEDS IMPROVEMENT - Address major issues")
        
        print(f"   Agent Workflow Score: {workflow_score:.1%}")
        print("=" * 80)


async def main():
    """Main test execution"""
    
    print("🔄 Starting Comprehensive Agent Workflow Testing")
    print(f"⏰ Test started at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print()
    
    tester = AgentWorkflowTester()
    await tester.run_comprehensive_workflow_tests()
    
    print(f"\n⏰ Test completed at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")


if __name__ == "__main__":
    asyncio.run(main())