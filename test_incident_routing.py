#!/usr/bin/env python3
"""
Incident Assignment and Routing Verification Test

Tests the intelligent incident routing and assignment system:
- Team-specific routing based on alert characteristics
- Developer assignment based on skills and availability
- Escalation procedures and call initiation
- Service ownership mapping
- Routing accuracy and confidence scoring
"""

import asyncio
import json
import logging
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional, Tuple
from dataclasses import dataclass

from src.noc_agent.models.alert import Alert, AlertSeverity, AlertSource
from src.noc_agent.agents.triage import TriageAgent
from src.noc_agent.roster.roster_manager import RosterManager
from src.noc_agent.analysis.service_analyzer import ServiceAnalyzer
from src.noc_agent.notifications.caller import MockCaller

from mock_data_generator import MockDataGenerator, AlertCategory, MockDeveloper, MockService


@dataclass 
class RoutingTestResult:
    """Result from routing test"""
    alert_id: str
    alert_title: str
    alert_category: str
    expected_team: str
    actual_team: Optional[str]
    expected_assignee: Optional[str]
    actual_assignee: Optional[str]
    routing_success: bool
    assignment_success: bool
    confidence_score: float
    processing_time_ms: int
    routing_reasoning: str
    escalation_initiated: bool
    error_message: Optional[str] = None


class IncidentRoutingTester:
    """Comprehensive incident routing and assignment testing"""
    
    def __init__(self):
        self.mock_generator = MockDataGenerator()
        self.routing_results = []
        
        # Set up logging
        logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
        self.logger = logging.getLogger(__name__)
        
        # Reduce noise during testing
        logging.getLogger('src.noc_agent').setLevel(logging.WARNING)
    
    async def run_comprehensive_routing_tests(self):
        """Run comprehensive routing and assignment testing"""
        
        print("🎯 COMPREHENSIVE INCIDENT ROUTING & ASSIGNMENT TESTING")
        print("=" * 80)
        print("👥 Testing intelligent developer routing and assignment")
        print("📞 Verifying escalation and calling procedures")
        print("🧠 Evaluating routing accuracy and confidence")
        print()
        
        # Test different routing scenarios
        await self._test_team_specific_routing()
        await self._test_developer_assignment_accuracy()
        await self._test_escalation_procedures()
        await self._test_service_ownership_mapping()
        await self._test_routing_confidence_scoring()
        await self._test_edge_case_routing()
        
        # Generate comprehensive report
        self._generate_routing_report()
    
    async def _test_team_specific_routing(self):
        """Test routing to appropriate teams based on alert characteristics"""
        
        print("🏢 Testing Team-Specific Routing")
        print("-" * 60)
        
        # Define team routing scenarios
        team_scenarios = [
            {
                "name": "Database Performance Issues",
                "category": AlertCategory.DATABASE,
                "alert_keywords": ["postgresql", "database", "query", "connection"],
                "expected_team": "database",
                "expected_assignees": ["Sarah Chen", "Mike Rodriguez"]
            },
            {
                "name": "Infrastructure Problems",
                "category": AlertCategory.INFRASTRUCTURE,
                "alert_keywords": ["kubernetes", "server", "load balancer", "network"],
                "expected_team": "infrastructure", 
                "expected_assignees": ["Alice Johnson", "Bob Wilson"]
            },
            {
                "name": "Security Incidents",
                "category": AlertCategory.SECURITY,
                "alert_keywords": ["authentication", "breach", "suspicious", "unauthorized"],
                "expected_team": "security",
                "expected_assignees": ["Diana Kim"]
            },
            {
                "name": "Application Errors",
                "category": AlertCategory.APPLICATION,
                "alert_keywords": ["api", "application", "service", "timeout"],
                "expected_team": "application",
                "expected_assignees": ["Carlos Martinez", "Emily Foster"]
            }
        ]
        
        for scenario in team_scenarios:
            await self._test_team_routing_scenario(scenario)
    
    async def _test_team_routing_scenario(self, scenario: Dict[str, Any]):
        """Test routing for a specific team scenario"""
        
        print(f"  🎯 {scenario['name']}")
        
        # Generate alert for this scenario
        alert = self.mock_generator.generate_realistic_alert(scenario["category"])
        
        # Enhance alert with scenario-specific keywords
        if scenario["alert_keywords"]:
            keyword = scenario["alert_keywords"][0]
            alert.description += f" {keyword} system showing issues"
            alert.source.component = f"{keyword}-component"
        
        start_time = datetime.now()
        
        try:
            # Test routing through triage agent
            triage_agent = TriageAgent()
            context = {"workflow_started": True, "test_mode": True}
            
            result = await triage_agent.process(alert, context)
            
            processing_time = int((datetime.now() - start_time).total_seconds() * 1000)
            
            if result.success:
                triage_data = result.data
                
                # Extract routing information
                actual_team = triage_data.get('primary_team') or triage_data.get('routing_decision', {}).get('team_name')
                
                # Extract assignee information
                escalation_record = triage_data.get('escalation_record', {})
                actual_assignee = escalation_record.get('current_assignee') or triage_data.get('primary_owner')
                
                confidence = triage_data.get('confidence', 0) or triage_data.get('assignment_confidence', 'unknown')
                if isinstance(confidence, str):
                    confidence_map = {"high": 0.9, "medium": 0.7, "low": 0.5, "unknown": 0.0}
                    confidence = confidence_map.get(confidence, 0.5)
                
                routing_reasoning = triage_data.get('analysis_summary', 'No reasoning provided')
                escalation_initiated = bool(escalation_record)
                
                # Evaluate routing success
                routing_success = actual_team == scenario["expected_team"]
                assignment_success = actual_assignee in scenario["expected_assignees"] if actual_assignee else False
                
                routing_result = RoutingTestResult(
                    alert_id=str(alert.id),
                    alert_title=alert.title,
                    alert_category=scenario["category"].value,
                    expected_team=scenario["expected_team"],
                    actual_team=actual_team,
                    expected_assignee=", ".join(scenario["expected_assignees"]),
                    actual_assignee=actual_assignee,
                    routing_success=routing_success,
                    assignment_success=assignment_success,
                    confidence_score=confidence,
                    processing_time_ms=processing_time,
                    routing_reasoning=routing_reasoning,
                    escalation_initiated=escalation_initiated
                )
                
                self.routing_results.append(routing_result)
                
                # Print results
                team_status = "✅" if routing_success else "❌"
                assignment_status = "✅" if assignment_success else "❌"
                
                print(f"     {team_status} Team Routing: {actual_team} (expected: {scenario['expected_team']})")
                print(f"     {assignment_status} Assignment: {actual_assignee or 'None'}")
                print(f"     🎯 Confidence: {confidence:.1%}")
                print(f"     ⏱️  Processing Time: {processing_time}ms")
                print(f"     📞 Escalation Initiated: {'Yes' if escalation_initiated else 'No'}")
                
            else:
                # Handle processing failure
                routing_result = RoutingTestResult(
                    alert_id=str(alert.id),
                    alert_title=alert.title,
                    alert_category=scenario["category"].value,
                    expected_team=scenario["expected_team"],
                    actual_team=None,
                    expected_assignee=", ".join(scenario["expected_assignees"]),
                    actual_assignee=None,
                    routing_success=False,
                    assignment_success=False,
                    confidence_score=0.0,
                    processing_time_ms=processing_time,
                    routing_reasoning="Processing failed",
                    escalation_initiated=False,
                    error_message=result.error
                )
                
                self.routing_results.append(routing_result)
                print(f"     ❌ Processing Failed: {result.error}")
                
        except Exception as e:
            processing_time = int((datetime.now() - start_time).total_seconds() * 1000)
            
            routing_result = RoutingTestResult(
                alert_id=str(alert.id),
                alert_title=alert.title,
                alert_category=scenario["category"].value,
                expected_team=scenario["expected_team"],
                actual_team=None,
                expected_assignee=", ".join(scenario["expected_assignees"]),
                actual_assignee=None,
                routing_success=False,
                assignment_success=False,
                confidence_score=0.0,
                processing_time_ms=processing_time,
                routing_reasoning="Exception occurred",
                escalation_initiated=False,
                error_message=str(e)
            )
            
            self.routing_results.append(routing_result)
            print(f"     💥 Exception: {str(e)}")
            self.logger.error(f"Routing test exception for {scenario['name']}: {e}")
        
        print()
    
    async def _test_developer_assignment_accuracy(self):
        """Test accuracy of individual developer assignments"""
        
        print("👨‍💻 Testing Developer Assignment Accuracy")
        print("-" * 60)
        
        # Test specific developer assignment scenarios
        assignment_scenarios = [
            {
                "name": "Database Expert for Critical DB Issue",
                "alert_config": {
                    "category": AlertCategory.DATABASE,
                    "severity": AlertSeverity.CRITICAL,
                    "keywords": ["postgresql", "connection pool", "critical"]
                },
                "expected_developer": "Sarah Chen",  # Database team primary
                "reasoning": "Sarah Chen is the primary database expert with PostgreSQL skills"
            },
            {
                "name": "Infrastructure Lead for K8s Issue", 
                "alert_config": {
                    "category": AlertCategory.INFRASTRUCTURE,
                    "severity": AlertSeverity.HIGH,
                    "keywords": ["kubernetes", "worker node", "high cpu"]
                },
                "expected_developer": "Alice Johnson",  # Infrastructure principal
                "reasoning": "Alice Johnson is the principal infrastructure engineer with K8s expertise"
            },
            {
                "name": "Security Analyst for Security Breach",
                "alert_config": {
                    "category": AlertCategory.SECURITY,
                    "severity": AlertSeverity.HIGH,
                    "keywords": ["suspicious login", "security breach"]
                },
                "expected_developer": "Diana Kim",  # Security team primary
                "reasoning": "Diana Kim is the security team lead with incident response experience"
            },
            {
                "name": "Application Developer for API Issue",
                "alert_config": {
                    "category": AlertCategory.APPLICATION,
                    "severity": AlertSeverity.MEDIUM,
                    "keywords": ["api", "response time", "python"]
                },
                "expected_developer": "Carlos Martinez",  # Application team primary
                "reasoning": "Carlos Martinez is the senior application developer with Python/API expertise"
            }
        ]
        
        for scenario in assignment_scenarios:
            await self._test_developer_assignment_scenario(scenario)
    
    async def _test_developer_assignment_scenario(self, scenario: Dict[str, Any]):
        """Test developer assignment for specific scenario"""
        
        print(f"  👨‍💻 {scenario['name']}")
        
        # Create alert with specific characteristics
        alert = self.mock_generator.generate_realistic_alert(scenario["alert_config"]["category"])
        alert.severity = scenario["alert_config"]["severity"]
        
        # Enhance with keywords
        for keyword in scenario["alert_config"]["keywords"]:
            alert.description += f" {keyword}"
        
        start_time = datetime.now()
        
        try:
            # Test assignment through service analyzer and roster manager
            roster_manager = RosterManager()
            service_analyzer = ServiceAnalyzer(roster_manager)
            
            # Analyze alert for routing
            routing_analysis = await service_analyzer.analyze_alert_for_routing(alert)
            
            processing_time = int((datetime.now() - start_time).total_seconds() * 1000)
            
            # Extract assignment information
            routing_decision = routing_analysis.get("routing_decision", {})
            actual_developer = routing_decision.get("primary_developer_name")
            team_assigned = routing_decision.get("team_name")
            confidence = routing_analysis.get("confidence", 0.5)
            
            # Evaluate assignment accuracy
            assignment_correct = actual_developer == scenario["expected_developer"]
            
            print(f"     👤 Assigned Developer: {actual_developer or 'None'}")
            print(f"     🎯 Expected Developer: {scenario['expected_developer']}")
            print(f"     🏢 Team: {team_assigned or 'None'}")
            print(f"     🎯 Confidence: {confidence:.1%}")
            print(f"     ⏱️  Processing Time: {processing_time}ms")
            
            if assignment_correct:
                print(f"     ✅ Assignment Correct!")
            else:
                print(f"     ❌ Assignment Incorrect")
            
            print(f"     💡 Reasoning: {scenario['reasoning']}")
            
            # Store detailed results for reporting
            routing_result = RoutingTestResult(
                alert_id=str(alert.id),
                alert_title=alert.title,
                alert_category=scenario["alert_config"]["category"].value,
                expected_team=scenario["expected_developer"].split()[1] if len(scenario["expected_developer"].split()) > 1 else "unknown",
                actual_team=team_assigned,
                expected_assignee=scenario["expected_developer"],
                actual_assignee=actual_developer,
                routing_success=team_assigned is not None,
                assignment_success=assignment_correct,
                confidence_score=confidence,
                processing_time_ms=processing_time,
                routing_reasoning=routing_analysis.get("analysis_summary", scenario["reasoning"]),
                escalation_initiated=False  # Service analyzer doesn't initiate escalation
            )
            
            self.routing_results.append(routing_result)
            
        except Exception as e:
            processing_time = int((datetime.now() - start_time).total_seconds() * 1000)
            print(f"     💥 Assignment Test Exception: {str(e)}")
            self.logger.error(f"Assignment test exception for {scenario['name']}: {e}")
        
        print()
    
    async def _test_escalation_procedures(self):
        """Test escalation and calling procedures"""
        
        print("📞 Testing Escalation and Calling Procedures")
        print("-" * 60)
        
        escalation_scenarios = [
            {
                "name": "Critical Alert Immediate Escalation",
                "alert_config": {
                    "category": AlertCategory.DATABASE,
                    "severity": AlertSeverity.CRITICAL
                },
                "expected_escalation": True,
                "expected_call_attempts": 1
            },
            {
                "name": "High Severity Alert Escalation",
                "alert_config": {
                    "category": AlertCategory.INFRASTRUCTURE,
                    "severity": AlertSeverity.HIGH
                },
                "expected_escalation": True,
                "expected_call_attempts": 1
            },
            {
                "name": "Medium Severity Standard Processing",
                "alert_config": {
                    "category": AlertCategory.APPLICATION,
                    "severity": AlertSeverity.MEDIUM
                },
                "expected_escalation": True,  # MockCaller still creates escalation record
                "expected_call_attempts": 1
            }
        ]
        
        for scenario in escalation_scenarios:
            await self._test_escalation_scenario(scenario)
    
    async def _test_escalation_scenario(self, scenario: Dict[str, Any]):
        """Test escalation for specific scenario"""
        
        print(f"  📞 {scenario['name']}")
        
        alert = self.mock_generator.generate_realistic_alert(scenario["alert_config"]["category"])
        alert.severity = scenario["alert_config"]["severity"]
        
        start_time = datetime.now()
        
        try:
            # Test full triage process including escalation
            triage_agent = TriageAgent()
            context = {"workflow_started": True}
            
            result = await triage_agent.process(alert, context)
            
            processing_time = int((datetime.now() - start_time).total_seconds() * 1000)
            
            if result.success:
                triage_data = result.data
                escalation_record = triage_data.get('escalation_record', {})
                
                escalation_initiated = bool(escalation_record)
                call_attempts = escalation_record.get('call_attempts', 0)
                assignee = escalation_record.get('current_assignee', 'None')
                escalation_level = escalation_record.get('escalation_level', 0)
                
                print(f"     📞 Escalation Initiated: {'Yes' if escalation_initiated else 'No'}")
                print(f"     👤 Current Assignee: {assignee}")
                print(f"     📊 Escalation Level: {escalation_level}")
                print(f"     ☎️  Call Attempts: {call_attempts}")
                print(f"     ⏱️  Processing Time: {processing_time}ms")
                
                # Validate escalation behavior
                escalation_correct = escalation_initiated == scenario["expected_escalation"]
                
                if escalation_correct:
                    print(f"     ✅ Escalation behavior correct")
                else:
                    print(f"     ❌ Escalation behavior incorrect")
                
            else:
                print(f"     ❌ Escalation test failed: {result.error}")
            
        except Exception as e:
            processing_time = int((datetime.now() - start_time).total_seconds() * 1000)
            print(f"     💥 Escalation Test Exception: {str(e)}")
            self.logger.error(f"Escalation test exception for {scenario['name']}: {e}")
        
        print()
    
    async def _test_service_ownership_mapping(self):
        """Test service ownership mapping accuracy"""
        
        print("🗺️ Testing Service Ownership Mapping")
        print("-" * 60)
        
        # Test mapping from alert components to service owners
        service_mapping_tests = [
            {
                "component": "postgresql-primary",
                "system": "user-service-db",
                "expected_team": "database",
                "expected_service": "user-service-db"
            },
            {
                "component": "nginx-ingress", 
                "system": "api-gateway",
                "expected_team": "infrastructure",
                "expected_service": "api-gateway"
            },
            {
                "component": "auth-service",
                "system": "authentication",
                "expected_team": "security",
                "expected_service": "auth-service"
            },
            {
                "component": "api-server",
                "system": "payment-service",
                "expected_team": "application",
                "expected_service": "payment-service"
            }
        ]
        
        for mapping_test in service_mapping_tests:
            print(f"  🗺️ {mapping_test['component']} -> {mapping_test['expected_service']}")
            
            # Create alert for specific component
            alert = Alert(
                title=f"{mapping_test['component']} Issue",
                description=f"Issue detected in {mapping_test['component']}",
                severity=AlertSeverity.MEDIUM,
                source=AlertSource(
                    system=mapping_test["system"],
                    component=mapping_test["component"],
                    environment="production"
                ),
                labels={"service": mapping_test["system"]}
            )
            
            try:
                # Test service mapping
                roster_manager = RosterManager()
                service_analyzer = ServiceAnalyzer(roster_manager)
                
                analysis = await service_analyzer.analyze_alert_for_routing(alert)
                
                routing_decision = analysis.get("routing_decision", {})
                mapped_team = routing_decision.get("team_name")
                mapped_service = routing_decision.get("service_name", "unknown")
                confidence = analysis.get("confidence", 0.5)
                
                team_correct = mapped_team == mapping_test["expected_team"]
                
                team_status = "✅" if team_correct else "❌"
                print(f"     {team_status} Team: {mapped_team} (expected: {mapping_test['expected_team']})")
                print(f"     🔗 Service: {mapped_service}")
                print(f"     🎯 Confidence: {confidence:.1%}")
                
            except Exception as e:
                print(f"     💥 Service Mapping Exception: {str(e)}")
                self.logger.error(f"Service mapping test exception: {e}")
            
            print()
    
    async def _test_routing_confidence_scoring(self):
        """Test routing confidence scoring accuracy"""
        
        print("🎯 Testing Routing Confidence Scoring")
        print("-" * 60)
        
        confidence_scenarios = [
            {
                "name": "Clear Database Alert - High Confidence",
                "alert_config": {
                    "category": AlertCategory.DATABASE,
                    "keywords": ["postgresql", "database", "connection", "primary"],
                    "severity": AlertSeverity.CRITICAL
                },
                "expected_confidence_range": (0.8, 1.0),
                "reasoning": "Clear database keywords should result in high confidence"
            },
            {
                "name": "Ambiguous Infrastructure Alert - Medium Confidence",
                "alert_config": {
                    "category": AlertCategory.INFRASTRUCTURE,
                    "keywords": ["system", "issue", "problem"],
                    "severity": AlertSeverity.MEDIUM
                },
                "expected_confidence_range": (0.4, 0.8),
                "reasoning": "Vague keywords should result in medium confidence"
            },
            {
                "name": "Security Alert - High Confidence",
                "alert_config": {
                    "category": AlertCategory.SECURITY,
                    "keywords": ["authentication", "unauthorized", "breach"],
                    "severity": AlertSeverity.HIGH
                },
                "expected_confidence_range": (0.7, 1.0),
                "reasoning": "Security keywords are usually clear indicators"
            }
        ]
        
        for scenario in confidence_scenarios:
            await self._test_confidence_scenario(scenario)
    
    async def _test_confidence_scenario(self, scenario: Dict[str, Any]):
        """Test confidence scoring for specific scenario"""
        
        print(f"  🎯 {scenario['name']}")
        
        alert = self.mock_generator.generate_realistic_alert(scenario["alert_config"]["category"])
        alert.severity = scenario["alert_config"]["severity"]
        
        # Add specific keywords
        for keyword in scenario["alert_config"]["keywords"]:
            alert.description += f" {keyword}"
        
        try:
            roster_manager = RosterManager()
            service_analyzer = ServiceAnalyzer(roster_manager)
            
            analysis = await service_analyzer.analyze_alert_for_routing(alert)
            
            confidence = analysis.get("confidence", 0.0)
            min_expected, max_expected = scenario["expected_confidence_range"]
            
            confidence_correct = min_expected <= confidence <= max_expected
            
            confidence_status = "✅" if confidence_correct else "❌"
            print(f"     {confidence_status} Confidence: {confidence:.1%}")
            print(f"     🎯 Expected Range: {min_expected:.1%} - {max_expected:.1%}")
            print(f"     💡 {scenario['reasoning']}")
            
            if not confidence_correct:
                if confidence < min_expected:
                    print(f"     ⚠️  Confidence too low - routing system may be too conservative")
                else:
                    print(f"     ⚠️  Confidence too high - routing system may be overconfident")
            
        except Exception as e:
            print(f"     💥 Confidence Test Exception: {str(e)}")
            self.logger.error(f"Confidence test exception for {scenario['name']}: {e}")
        
        print()
    
    async def _test_edge_case_routing(self):
        """Test routing for edge cases and unusual scenarios"""
        
        print("🔬 Testing Edge Case Routing")
        print("-" * 60)
        
        edge_cases = [
            {
                "name": "Empty Alert Description",
                "alert_override": {"description": ""},
                "expected_behavior": "Should fall back to default routing"
            },
            {
                "name": "Unknown Component Type",
                "alert_override": {
                    "source": AlertSource(
                        system="unknown-system",
                        component="mysterious-component",
                        environment="production"
                    )
                },
                "expected_behavior": "Should route to on-call team"
            },
            {
                "name": "Multiple Team Keywords",
                "alert_override": {"description": "Database API security infrastructure issue"},
                "expected_behavior": "Should pick strongest signal"
            },
            {
                "name": "Very Long Alert Title",
                "alert_override": {"title": "A" * 500 + " Critical Issue"},
                "expected_behavior": "Should handle gracefully"
            }
        ]
        
        for edge_case in edge_cases:
            print(f"  🔬 {edge_case['name']}")
            
            # Create base alert and apply overrides
            alert = self.mock_generator.generate_realistic_alert(AlertCategory.APPLICATION)
            
            for key, value in edge_case["alert_override"].items():
                setattr(alert, key, value)
            
            try:
                triage_agent = TriageAgent()
                context = {"workflow_started": True}
                
                result = await triage_agent.process(alert, context)
                
                if result.success:
                    triage_data = result.data
                    team_assigned = triage_data.get('primary_team', 'None')
                    assignee = triage_data.get('primary_owner', 'None')
                    
                    print(f"     🏢 Team Assigned: {team_assigned}")
                    print(f"     👤 Assignee: {assignee}")
                    print(f"     🎯 Expected: {edge_case['expected_behavior']}")
                    print(f"     ✅ Handled gracefully")
                else:
                    print(f"     ❌ Processing failed: {result.error}")
                    
            except Exception as e:
                print(f"     💥 Edge Case Exception: {str(e)}")
                self.logger.error(f"Edge case test exception for {edge_case['name']}: {e}")
            
            print()
    
    def _generate_routing_report(self):
        """Generate comprehensive routing and assignment report"""
        
        print("=" * 80)
        print("📋 INCIDENT ROUTING & ASSIGNMENT COMPREHENSIVE REPORT")
        print("=" * 80)
        
        if not self.routing_results:
            print("❌ No routing results to analyze")
            return
        
        # Calculate statistics
        total_tests = len(self.routing_results)
        successful_routing = sum(1 for r in self.routing_results if r.routing_success)
        successful_assignments = sum(1 for r in self.routing_results if r.assignment_success)
        escalations_initiated = sum(1 for r in self.routing_results if r.escalation_initiated)
        
        avg_processing_time = sum(r.processing_time_ms for r in self.routing_results) / max(total_tests, 1)
        avg_confidence = sum(r.confidence_score for r in self.routing_results) / max(total_tests, 1)
        
        # Group by category
        by_category = {}
        for result in self.routing_results:
            category = result.alert_category
            if category not in by_category:
                by_category[category] = {
                    "total": 0, "routing_success": 0, "assignment_success": 0, 
                    "escalations": 0, "avg_confidence": 0
                }
            
            stats = by_category[category]
            stats["total"] += 1
            if result.routing_success:
                stats["routing_success"] += 1
            if result.assignment_success:
                stats["assignment_success"] += 1
            if result.escalation_initiated:
                stats["escalations"] += 1
            stats["avg_confidence"] += result.confidence_score
        
        # Calculate averages for categories
        for stats in by_category.values():
            if stats["total"] > 0:
                stats["avg_confidence"] /= stats["total"]
        
        print(f"📊 OVERALL ROUTING STATISTICS:")
        print(f"   • Total Tests: {total_tests}")
        print(f"   • Routing Success Rate: {successful_routing}/{total_tests} ({(successful_routing/max(total_tests, 1)*100):.1f}%)")
        print(f"   • Assignment Success Rate: {successful_assignments}/{total_tests} ({(successful_assignments/max(total_tests, 1)*100):.1f}%)")
        print(f"   • Escalations Initiated: {escalations_initiated}/{total_tests} ({(escalations_initiated/max(total_tests, 1)*100):.1f}%)")
        print(f"   • Average Processing Time: {avg_processing_time:.1f}ms")
        print(f"   • Average Confidence Score: {avg_confidence:.1%}")
        
        print(f"\n🎯 RESULTS BY ALERT CATEGORY:")
        for category, stats in by_category.items():
            routing_rate = (stats["routing_success"] / max(stats["total"], 1)) * 100
            assignment_rate = (stats["assignment_success"] / max(stats["total"], 1)) * 100
            escalation_rate = (stats["escalations"] / max(stats["total"], 1)) * 100
            
            print(f"   • {category.upper()}:")
            print(f"     Routing: {stats['routing_success']}/{stats['total']} ({routing_rate:.1f}%)")
            print(f"     Assignment: {stats['assignment_success']}/{stats['total']} ({assignment_rate:.1f}%)")
            print(f"     Escalations: {stats['escalations']}/{stats['total']} ({escalation_rate:.1f}%)")
            print(f"     Avg Confidence: {stats['avg_confidence']:.1%}")
        
        print(f"\n🔍 DETAILED ROUTING RESULTS:")
        for result in self.routing_results:
            routing_status = "✅" if result.routing_success else "❌"
            assignment_status = "✅" if result.assignment_success else "❌"
            
            print(f"   {routing_status}{assignment_status} {result.alert_category} - {result.alert_title[:40]}...")
            print(f"      Team: {result.actual_team or 'None'} | Assignee: {result.actual_assignee or 'None'}")
            print(f"      Confidence: {result.confidence_score:.1%} | Time: {result.processing_time_ms}ms")
            
            if result.error_message:
                print(f"      Error: {result.error_message}")
        
        # Generate recommendations
        print(f"\n🔧 ROUTING SYSTEM EVALUATION:")
        
        if successful_routing >= total_tests * 0.9:
            print("   ✅ Routing accuracy is excellent - system reliably identifies correct teams")
        elif successful_routing >= total_tests * 0.7:
            print("   ⚠️  Routing accuracy is good but has room for improvement")
        else:
            print("   ❌ Routing accuracy is low - system needs significant improvements")
        
        if successful_assignments >= total_tests * 0.8:
            print("   ✅ Assignment accuracy is excellent - developers properly identified")
        elif successful_assignments >= total_tests * 0.6:
            print("   ⚠️  Assignment accuracy is acceptable but could be better")
        else:
            print("   ❌ Assignment accuracy is low - improve developer matching logic")
        
        if avg_confidence >= 0.7:
            print("   ✅ Confidence scoring is appropriate - system knows when it's accurate")
        elif avg_confidence >= 0.5:
            print("   ⚠️  Confidence scoring is moderate - consider tuning confidence calculations")
        else:
            print("   ❌ Confidence scoring is low - system may be too conservative")
        
        if avg_processing_time < 1000:
            print("   ✅ Routing processing time is excellent")
        elif avg_processing_time < 3000:
            print("   ⚠️  Routing processing time is acceptable")
        else:
            print("   ❌ Routing processing time is too slow")
        
        print(f"\n🚀 ROUTING SYSTEM READINESS:")
        routing_score = (successful_routing / max(total_tests, 1)) * 0.4 + \
                       (successful_assignments / max(total_tests, 1)) * 0.4 + \
                       min(1.0, avg_confidence / 0.8) * 0.2
        
        if routing_score >= 0.85:
            print("   🟢 ROUTING SYSTEM PRODUCTION READY - Excellent accuracy and performance")
        elif routing_score >= 0.7:
            print("   🟡 ROUTING SYSTEM MOSTLY READY - Minor improvements recommended")
        else:
            print("   🔴 ROUTING SYSTEM NEEDS IMPROVEMENT - Address accuracy issues")
        
        print(f"   Routing System Score: {routing_score:.1%}")
        print("=" * 80)


async def main():
    """Main test execution"""
    
    print("🎯 Starting Comprehensive Incident Routing Testing")
    print(f"⏰ Test started at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print()
    
    tester = IncidentRoutingTester()
    await tester.run_comprehensive_routing_tests()
    
    print(f"\n⏰ Test completed at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")


if __name__ == "__main__":
    asyncio.run(main())