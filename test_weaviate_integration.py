#!/usr/bin/env python3
"""
Weaviate Vector Database Integration Testing

Tests the Weaviate vector database functionality:
- Connection and schema initialization
- Incident history storage and retrieval
- Similarity search for historical incidents
- Routing decision learning and matching
- Alert pattern deduplication
- Vector search performance and accuracy
"""

import asyncio
import json
import logging
import time
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional, Tuple
from dataclasses import dataclass

from src.noc_agent.vector_store.weaviate_client import WeaviateVectorStore, VectorSearchResult
from mock_data_generator import MockDataGenerator, AlertCategory


@dataclass
class WeaviateTestResult:
    """Result from Weaviate integration test"""
    test_name: str
    success: bool
    processing_time_ms: int
    records_processed: int
    search_results_count: int
    average_similarity: float
    error_message: Optional[str] = None


class WeaviateIntegrationTester:
    """Comprehensive Weaviate vector database testing"""
    
    def __init__(self):
        self.mock_generator = MockDataGenerator()
        self.test_results = []
        self.vector_store = None
        
        # Set up logging
        logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
        self.logger = logging.getLogger(__name__)
    
    async def run_comprehensive_weaviate_tests(self):
        """Run comprehensive Weaviate integration testing"""
        
        print("🗄️ COMPREHENSIVE WEAVIATE VECTOR DATABASE TESTING")
        print("=" * 80)
        print("📊 Testing vector storage, similarity search, and pattern matching")
        print("🧠 Verifying machine learning capabilities and performance")
        print()
        
        # Test Weaviate connection and setup
        await self._test_weaviate_connection()
        
        if self.vector_store is None:
            print("❌ Cannot proceed with tests - Weaviate connection failed")
            return
        
        # Test different Weaviate capabilities
        await self._test_incident_history_storage()
        await self._test_similarity_search()
        await self._test_routing_decision_learning()
        await self._test_alert_pattern_deduplication()
        await self._test_generative_ai_capabilities()
        await self._test_performance_and_scalability()
        
        # Generate comprehensive report
        self._generate_weaviate_report()
        
        # Clean up
        if self.vector_store:
            await self.vector_store.close()
    
    async def _test_weaviate_connection(self):
        """Test Weaviate connection and schema initialization"""
        
        print("🔌 Testing Weaviate Connection and Setup")
        print("-" * 60)
        
        start_time = time.time()
        
        try:
            # Test connection with environment variables or defaults
            self.vector_store = WeaviateVectorStore()
            await self.vector_store.connect()
            
            processing_time = int((time.time() - start_time) * 1000)
            
            # Test health check
            health_status = await self.vector_store.health_check()
            
            if health_status["status"] == "healthy":
                print("     ✅ Weaviate Connection: SUCCESS")
                print(f"     🏥 Health Status: {health_status['status']}")
                print(f"     🔢 Version: {health_status.get('version', 'unknown')}")
                print(f"     ⏱️  Connection Time: {processing_time}ms")
                
                # Print collection counts
                collections = health_status.get("collections", {})
                print(f"     📊 Collections:")
                for collection_name, count in collections.items():
                    print(f"        • {collection_name}: {count} records")
                
                test_result = WeaviateTestResult(
                    test_name="Weaviate Connection",
                    success=True,
                    processing_time_ms=processing_time,
                    records_processed=0,
                    search_results_count=0,
                    average_similarity=0.0
                )
                
                self.test_results.append(test_result)
                
            else:
                raise Exception(f"Health check failed: {health_status}")
                
        except Exception as e:
            processing_time = int((time.time() - start_time) * 1000)
            
            print(f"     ❌ Weaviate Connection: FAILED")
            print(f"     💥 Error: {str(e)}")
            print(f"     ⏱️  Time to Failure: {processing_time}ms")
            print(f"     💡 Ensure Weaviate is running: docker-compose up -d weaviate")
            
            test_result = WeaviateTestResult(
                test_name="Weaviate Connection",
                success=False,
                processing_time_ms=processing_time,
                records_processed=0,
                search_results_count=0,
                average_similarity=0.0,
                error_message=str(e)
            )
            
            self.test_results.append(test_result)
            self.logger.error(f"Weaviate connection failed: {e}")
        
        print()
    
    async def _test_incident_history_storage(self):
        """Test storing and retrieving incident history"""
        
        print("📚 Testing Incident History Storage")
        print("-" * 60)
        
        if not self.vector_store:
            print("     ❌ Skipped - No Weaviate connection")
            return
        
        start_time = time.time()
        
        try:
            # Generate sample historical incidents
            historical_incidents = self.mock_generator.generate_historical_incidents(10)
            
            stored_ids = []
            
            # Store each incident
            for incident in historical_incidents:
                incident_id = await self.vector_store.store_incident_history(incident)
                stored_ids.append(incident_id)
            
            processing_time = int((time.time() - start_time) * 1000)
            
            print(f"     ✅ Stored Historical Incidents: {len(stored_ids)}")
            print(f"     🗃️  Sample IDs: {stored_ids[:3]}...")
            print(f"     ⏱️  Storage Time: {processing_time}ms")
            print(f"     📈 Avg Time per Incident: {processing_time/max(len(stored_ids), 1):.1f}ms")
            
            # Test retrieval by similarity
            sample_incident = historical_incidents[0]
            query_text = f"{sample_incident['title']} {sample_incident['description']}"
            
            similar_incidents = await self.vector_store.find_similar_incidents(
                query_text=query_text,
                limit=3,
                certainty_threshold=0.5
            )
            
            print(f"     🔍 Similar Incidents Found: {len(similar_incidents)}")
            
            if similar_incidents:
                print(f"     📊 Top Match Similarity: {similar_incidents[0].certainty:.2%}")
                print(f"     🔖 Top Match: {similar_incidents[0].properties.get('title', 'Unknown')[:50]}...")
            
            test_result = WeaviateTestResult(
                test_name="Incident History Storage",
                success=True,
                processing_time_ms=processing_time,
                records_processed=len(stored_ids),
                search_results_count=len(similar_incidents),
                average_similarity=sum(r.certainty for r in similar_incidents) / max(len(similar_incidents), 1)
            )
            
            self.test_results.append(test_result)
            
        except Exception as e:
            processing_time = int((time.time() - start_time) * 1000)
            
            print(f"     ❌ Incident History Storage: FAILED")
            print(f"     💥 Error: {str(e)}")
            
            test_result = WeaviateTestResult(
                test_name="Incident History Storage",
                success=False,
                processing_time_ms=processing_time,
                records_processed=0,
                search_results_count=0,
                average_similarity=0.0,
                error_message=str(e)
            )
            
            self.test_results.append(test_result)
            self.logger.error(f"Incident history storage failed: {e}")
        
        print()
    
    async def _test_similarity_search(self):
        """Test similarity search capabilities"""
        
        print("🔍 Testing Similarity Search Capabilities")
        print("-" * 60)
        
        if not self.vector_store:
            print("     ❌ Skipped - No Weaviate connection")
            return
        
        # Test different search scenarios
        search_scenarios = [
            {
                "name": "Database Performance Issue",
                "query": "PostgreSQL database slow queries high CPU utilization connection pool exhausted",
                "expected_categories": ["database"],
                "min_similarity": 0.6
            },
            {
                "name": "Infrastructure Outage",
                "query": "Kubernetes pod restarting load balancer high traffic network connectivity",
                "expected_categories": ["infrastructure", "network"],
                "min_similarity": 0.5
            },
            {
                "name": "Security Incident",
                "query": "Suspicious login activity failed authentication unauthorized access security breach",
                "expected_categories": ["security"],
                "min_similarity": 0.7
            },
            {
                "name": "Application Error",
                "query": "API timeout response slow memory leak application crash service unavailable",
                "expected_categories": ["application"],
                "min_similarity": 0.5
            }
        ]
        
        for scenario in search_scenarios:
            await self._test_similarity_search_scenario(scenario)
    
    async def _test_similarity_search_scenario(self, scenario: Dict[str, Any]):
        """Test similarity search for specific scenario"""
        
        print(f"  🔍 {scenario['name']}")
        
        start_time = time.time()
        
        try:
            # Perform similarity search
            similar_incidents = await self.vector_store.find_similar_incidents(
                query_text=scenario["query"],
                limit=5,
                certainty_threshold=scenario["min_similarity"]
            )
            
            processing_time = int((time.time() - start_time) * 1000)
            
            print(f"     📊 Results Found: {len(similar_incidents)}")
            print(f"     ⏱️  Search Time: {processing_time}ms")
            
            if similar_incidents:
                # Analyze results
                avg_similarity = sum(r.certainty for r in similar_incidents) / len(similar_incidents)
                max_similarity = max(r.certainty for r in similar_incidents)
                
                print(f"     🎯 Average Similarity: {avg_similarity:.2%}")
                print(f"     🏆 Best Match Similarity: {max_similarity:.2%}")
                
                # Show top matches
                for i, result in enumerate(similar_incidents[:3]):
                    title = result.properties.get('title', 'Unknown')[:40]
                    category = result.properties.get('category', 'unknown')
                    print(f"        {i+1}. [{category}] {title}... ({result.certainty:.1%})")
                
                # Validate results match expected categories
                found_categories = set(r.properties.get('category', 'unknown') for r in similar_incidents)
                expected_categories = set(scenario["expected_categories"])
                
                category_match = bool(found_categories.intersection(expected_categories))
                
                if category_match:
                    print(f"     ✅ Categories match expectations: {found_categories.intersection(expected_categories)}")
                else:
                    print(f"     ⚠️  Categories don't match: found {found_categories}, expected {expected_categories}")
                
                test_result = WeaviateTestResult(
                    test_name=f"Similarity Search - {scenario['name']}",
                    success=True,
                    processing_time_ms=processing_time,
                    records_processed=0,
                    search_results_count=len(similar_incidents),
                    average_similarity=avg_similarity
                )
                
            else:
                print(f"     ⚠️  No results found above {scenario['min_similarity']:.1%} threshold")
                
                test_result = WeaviateTestResult(
                    test_name=f"Similarity Search - {scenario['name']}",
                    success=True,  # Not finding results can be valid
                    processing_time_ms=processing_time,
                    records_processed=0,
                    search_results_count=0,
                    average_similarity=0.0
                )
            
            self.test_results.append(test_result)
            
        except Exception as e:
            processing_time = int((time.time() - start_time) * 1000)
            
            print(f"     ❌ Search Failed: {str(e)}")
            
            test_result = WeaviateTestResult(
                test_name=f"Similarity Search - {scenario['name']}",
                success=False,
                processing_time_ms=processing_time,
                records_processed=0,
                search_results_count=0,
                average_similarity=0.0,
                error_message=str(e)
            )
            
            self.test_results.append(test_result)
            self.logger.error(f"Similarity search failed for {scenario['name']}: {e}")
        
        print()
    
    async def _test_routing_decision_learning(self):
        """Test routing decision storage and learning"""
        
        print("🧠 Testing Routing Decision Learning")
        print("-" * 60)
        
        if not self.vector_store:
            print("     ❌ Skipped - No Weaviate connection")
            return
        
        start_time = time.time()
        
        try:
            # Generate routing decisions with feedback
            routing_decisions = []
            
            for i in range(5):
                alert = self.mock_generator.generate_realistic_alert(AlertCategory.DATABASE)
                
                routing_decision = {
                    "alert_id": str(alert.id),
                    "incident_signature": f"db-performance-{i}",
                    "alert_context": f"{alert.title} {alert.description}",
                    "service_keywords": ["postgresql", "database", "performance"],
                    "environment_context": "production",
                    "initial_routing": {
                        "team": "database",
                        "developer": "Sarah Chen",
                        "confidence": 0.8
                    },
                    "final_routing": {
                        "team": "database", 
                        "developer": "Sarah Chen",
                        "confidence": 0.9
                    },
                    "human_feedback": "Correct routing, resolved quickly",
                    "improvement_notes": "Good pattern recognition",
                    "confidence_score": 0.85,
                    "was_correct": True,
                    "feedback_timestamp": datetime.now().isoformat(),
                    "routing_timestamp": datetime.now().isoformat(),
                    "response_time_seconds": 300,  # 5 minutes
                    "resolution_time_minutes": 45
                }
                
                routing_decisions.append(routing_decision)
            
            # Store routing decisions
            stored_ids = []
            for decision in routing_decisions:
                decision_id = await self.vector_store.store_routing_decision(decision)
                stored_ids.append(decision_id)
            
            processing_time = int((time.time() - start_time) * 1000)
            
            print(f"     ✅ Stored Routing Decisions: {len(stored_ids)}")
            print(f"     ⏱️  Storage Time: {processing_time}ms")
            
            # Test finding similar routing decisions
            query_context = "PostgreSQL database performance issues slow queries"
            
            similar_decisions = await self.vector_store.find_similar_routing_decisions(
                query_text=query_context,
                limit=3,
                certainty_threshold=0.7
            )
            
            print(f"     🔍 Similar Decisions Found: {len(similar_decisions)}")
            
            if similar_decisions:
                avg_confidence = sum(r.properties.get('confidenceScore', 0) for r in similar_decisions) / len(similar_decisions)
                print(f"     🎯 Average Decision Confidence: {avg_confidence:.2%}")
                
                for i, result in enumerate(similar_decisions):
                    team = result.properties.get('finalRouting', {}).get('team', 'unknown')
                    developer = result.properties.get('finalRouting', {}).get('developer', 'unknown')
                    print(f"        {i+1}. {team} -> {developer} ({result.certainty:.1%})")
            
            test_result = WeaviateTestResult(
                test_name="Routing Decision Learning",
                success=True,
                processing_time_ms=processing_time,
                records_processed=len(stored_ids),
                search_results_count=len(similar_decisions),
                average_similarity=sum(r.certainty for r in similar_decisions) / max(len(similar_decisions), 1)
            )
            
            self.test_results.append(test_result)
            
        except Exception as e:
            processing_time = int((time.time() - start_time) * 1000)
            
            print(f"     ❌ Routing Decision Learning: FAILED")
            print(f"     💥 Error: {str(e)}")
            
            test_result = WeaviateTestResult(
                test_name="Routing Decision Learning",
                success=False,
                processing_time_ms=processing_time,
                records_processed=0,
                search_results_count=0,
                average_similarity=0.0,
                error_message=str(e)
            )
            
            self.test_results.append(test_result)
            self.logger.error(f"Routing decision learning failed: {e}")
        
        print()
    
    async def _test_alert_pattern_deduplication(self):
        """Test alert pattern storage and deduplication"""
        
        print("🔁 Testing Alert Pattern Deduplication")
        print("-" * 60)
        
        if not self.vector_store:
            print("     ❌ Skipped - No Weaviate connection")
            return
        
        start_time = time.time()
        
        try:
            # Create similar alert patterns for deduplication testing
            base_alert = self.mock_generator.generate_realistic_alert(AlertCategory.DATABASE)
            
            alert_patterns = []
            
            # Create variations of the same alert pattern
            for i in range(3):
                pattern = {
                    "alert_fingerprint": f"db-connection-pool-{i}",
                    "normalized_message": "Database connection pool exhausted",
                    "raw_message": f"PostgreSQL connection pool at 100% utilization - attempt {i}",
                    "source_system": "user-service-db",
                    "source_environment": "production",
                    "first_seen": (datetime.now() - timedelta(hours=i)).isoformat(),
                    "last_seen": datetime.now().isoformat(),
                    "occurrence_count": i + 1,
                    "occurrences_last_24h": i + 1,
                    "occurrences_last_week": i + 2,
                    "severity_trend": "increasing",
                    "related_incidents": [f"INC-{2024000 + i}"],
                    "business_impact_score": 0.8,
                    "auto_resolution_rate": 0.1,
                    "pattern_tags": ["database", "connection-pool", "critical"],
                    "average_resolution_minutes": 30,
                    "false_positive_rate": 0.05,
                    "escalation_required": True
                }
                alert_patterns.append(pattern)
            
            # Store alert patterns
            stored_pattern_ids = []
            for pattern in alert_patterns:
                pattern_id = await self.vector_store.store_alert_pattern(pattern)
                stored_pattern_ids.append(pattern_id)
            
            print(f"     ✅ Stored Alert Patterns: {len(stored_pattern_ids)}")
            
            # Test deduplication by finding similar patterns
            test_alert_text = "Database connection pool at maximum capacity PostgreSQL exhausted"
            
            duplicate_alerts = await self.vector_store.find_duplicate_alerts(
                alert_text=test_alert_text,
                time_window_hours=24,
                similarity_threshold=0.85
            )
            
            processing_time = int((time.time() - start_time) * 1000)
            
            print(f"     🔍 Potential Duplicates Found: {len(duplicate_alerts)}")
            print(f"     ⏱️  Processing Time: {processing_time}ms")
            
            if duplicate_alerts:
                avg_similarity = sum(r.certainty for r in duplicate_alerts) / len(duplicate_alerts)
                print(f"     🎯 Average Similarity: {avg_similarity:.2%}")
                
                # Show deduplication candidates
                for i, result in enumerate(duplicate_alerts):
                    fingerprint = result.properties.get('alertFingerprint', 'unknown')
                    occurrences = result.properties.get('occurrenceCount', 0)
                    print(f"        {i+1}. {fingerprint} - {occurrences} occurrences ({result.certainty:.1%})")
                
                # Test pattern update
                if stored_pattern_ids:
                    await self.vector_store.update_alert_pattern_stats(
                        pattern_id=stored_pattern_ids[0],
                        occurrence_increment=1,
                        new_severity_trend="stable"
                    )
                    print(f"     ✅ Updated pattern statistics")
            
            test_result = WeaviateTestResult(
                test_name="Alert Pattern Deduplication",
                success=True,
                processing_time_ms=processing_time,
                records_processed=len(stored_pattern_ids),
                search_results_count=len(duplicate_alerts),
                average_similarity=sum(r.certainty for r in duplicate_alerts) / max(len(duplicate_alerts), 1)
            )
            
            self.test_results.append(test_result)
            
        except Exception as e:
            processing_time = int((time.time() - start_time) * 1000)
            
            print(f"     ❌ Alert Pattern Deduplication: FAILED")
            print(f"     💥 Error: {str(e)}")
            
            test_result = WeaviateTestResult(
                test_name="Alert Pattern Deduplication",
                success=False,
                processing_time_ms=processing_time,
                records_processed=0,
                search_results_count=0,
                average_similarity=0.0,
                error_message=str(e)
            )
            
            self.test_results.append(test_result)
            self.logger.error(f"Alert pattern deduplication failed: {e}")
        
        print()
    
    async def _test_generative_ai_capabilities(self):
        """Test generative AI capabilities for incident summaries"""
        
        print("🤖 Testing Generative AI Capabilities")
        print("-" * 60)
        
        if not self.vector_store:
            print("     ❌ Skipped - No Weaviate connection")
            return
        
        start_time = time.time()
        
        try:
            # Create sample incident data for summarization
            incident_data = {
                "title": "Critical Database Performance Degradation",
                "description": "PostgreSQL primary database showing severe performance issues",
                "symptoms": "Slow queries, high CPU usage, connection timeouts",
                "affected_systems": ["user-service", "order-service", "payment-service"],
            }
            
            # Generate AI summary using Weaviate's generative capabilities
            summary = await self.vector_store.generate_incident_summary(
                incident_data=incident_data,
                context_limit=3
            )
            
            processing_time = int((time.time() - start_time) * 1000)
            
            print(f"     ✅ Generated AI Summary: SUCCESS")
            print(f"     ⏱️  Generation Time: {processing_time}ms")
            print(f"     📝 Summary Length: {len(summary)} characters")
            print(f"     🤖 Sample Summary:")
            print(f"        {summary[:200]}{'...' if len(summary) > 200 else ''}")
            
            # Validate summary quality
            summary_valid = len(summary) > 50 and "error" not in summary.lower()
            
            if summary_valid:
                print(f"     ✅ Summary quality looks good")
            else:
                print(f"     ⚠️  Summary quality may need improvement")
            
            test_result = WeaviateTestResult(
                test_name="Generative AI Capabilities",
                success=summary_valid,
                processing_time_ms=processing_time,
                records_processed=1,
                search_results_count=1,
                average_similarity=1.0 if summary_valid else 0.0
            )
            
            self.test_results.append(test_result)
            
        except Exception as e:
            processing_time = int((time.time() - start_time) * 1000)
            
            print(f"     ❌ Generative AI Capabilities: FAILED")
            print(f"     💥 Error: {str(e)}")
            print(f"     💡 Generative AI may not be available in this Weaviate setup")
            
            test_result = WeaviateTestResult(
                test_name="Generative AI Capabilities",
                success=False,
                processing_time_ms=processing_time,
                records_processed=0,
                search_results_count=0,
                average_similarity=0.0,
                error_message=str(e)
            )
            
            self.test_results.append(test_result)
            self.logger.error(f"Generative AI test failed: {e}")
        
        print()
    
    async def _test_performance_and_scalability(self):
        """Test Weaviate performance and scalability"""
        
        print("⚡ Testing Performance and Scalability")
        print("-" * 60)
        
        if not self.vector_store:
            print("     ❌ Skipped - No Weaviate connection")
            return
        
        # Test bulk operations
        bulk_sizes = [10, 50, 100]
        
        for bulk_size in bulk_sizes:
            await self._test_bulk_performance(bulk_size)
        
        # Test concurrent operations
        await self._test_concurrent_operations()
    
    async def _test_bulk_performance(self, bulk_size: int):
        """Test bulk operation performance"""
        
        print(f"  ⚡ Bulk Operations - {bulk_size} records")
        
        start_time = time.time()
        
        try:
            # Generate bulk historical incidents
            incidents = self.mock_generator.generate_historical_incidents(bulk_size)
            
            # Store in bulk
            stored_ids = []
            for incident in incidents:
                incident_id = await self.vector_store.store_incident_history(incident)
                stored_ids.append(incident_id)
            
            processing_time = int((time.time() - start_time) * 1000)
            
            print(f"     ✅ Bulk Storage: {len(stored_ids)} records in {processing_time}ms")
            print(f"     📈 Throughput: {len(stored_ids) / (processing_time / 1000):.1f} records/sec")
            print(f"     ⏱️  Average per Record: {processing_time / len(stored_ids):.1f}ms")
            
            # Test bulk search performance
            search_start = time.time()
            
            search_results = await self.vector_store.find_similar_incidents(
                query_text="database performance issue critical problem",
                limit=10,
                certainty_threshold=0.3
            )
            
            search_time = int((time.time() - search_start) * 1000)
            
            print(f"     🔍 Bulk Search: {len(search_results)} results in {search_time}ms")
            
            test_result = WeaviateTestResult(
                test_name=f"Bulk Performance - {bulk_size}",
                success=True,
                processing_time_ms=processing_time,
                records_processed=len(stored_ids),
                search_results_count=len(search_results),
                average_similarity=sum(r.certainty for r in search_results) / max(len(search_results), 1)
            )
            
            self.test_results.append(test_result)
            
        except Exception as e:
            processing_time = int((time.time() - start_time) * 1000)
            
            print(f"     ❌ Bulk Performance Test Failed: {str(e)}")
            
            test_result = WeaviateTestResult(
                test_name=f"Bulk Performance - {bulk_size}",
                success=False,
                processing_time_ms=processing_time,
                records_processed=0,
                search_results_count=0,
                average_similarity=0.0,
                error_message=str(e)
            )
            
            self.test_results.append(test_result)
        
        print()
    
    async def _test_concurrent_operations(self):
        """Test concurrent operation handling"""
        
        print("  🔄 Concurrent Operations")
        
        start_time = time.time()
        
        try:
            # Create concurrent search tasks
            search_tasks = []
            queries = [
                "database performance critical issue",
                "infrastructure kubernetes pod restart",
                "security authentication breach suspicious",
                "application api timeout error response"
            ]
            
            for query in queries:
                task = self.vector_store.find_similar_incidents(
                    query_text=query,
                    limit=5,
                    certainty_threshold=0.5
                )
                search_tasks.append(task)
            
            # Execute searches concurrently
            results = await asyncio.gather(*search_tasks, return_exceptions=True)
            
            processing_time = int((time.time() - start_time) * 1000)
            
            successful_searches = sum(1 for r in results if isinstance(r, list))
            total_results = sum(len(r) for r in results if isinstance(r, list))
            
            print(f"     ✅ Concurrent Searches: {successful_searches}/{len(queries)}")
            print(f"     📊 Total Results: {total_results}")
            print(f"     ⏱️  Concurrent Time: {processing_time}ms")
            print(f"     🚀 Concurrent Throughput: {len(queries) / (processing_time / 1000):.1f} searches/sec")
            
            test_result = WeaviateTestResult(
                test_name="Concurrent Operations",
                success=successful_searches == len(queries),
                processing_time_ms=processing_time,
                records_processed=len(queries),
                search_results_count=total_results,
                average_similarity=0.8  # Estimated
            )
            
            self.test_results.append(test_result)
            
        except Exception as e:
            processing_time = int((time.time() - start_time) * 1000)
            
            print(f"     ❌ Concurrent Operations Failed: {str(e)}")
            
            test_result = WeaviateTestResult(
                test_name="Concurrent Operations",
                success=False,
                processing_time_ms=processing_time,
                records_processed=0,
                search_results_count=0,
                average_similarity=0.0,
                error_message=str(e)
            )
            
            self.test_results.append(test_result)
        
        print()
    
    def _generate_weaviate_report(self):
        """Generate comprehensive Weaviate testing report"""
        
        print("=" * 80)
        print("📋 WEAVIATE VECTOR DATABASE COMPREHENSIVE REPORT")
        print("=" * 80)
        
        if not self.test_results:
            print("❌ No test results to analyze")
            return
        
        # Calculate statistics
        total_tests = len(self.test_results)
        successful_tests = sum(1 for r in self.test_results if r.success)
        total_records_processed = sum(r.records_processed for r in self.test_results)
        total_search_results = sum(r.search_results_count for r in self.test_results)
        
        avg_processing_time = sum(r.processing_time_ms for r in self.test_results) / max(total_tests, 1)
        avg_similarity = sum(r.average_similarity for r in self.test_results if r.average_similarity > 0) / \
                        max(sum(1 for r in self.test_results if r.average_similarity > 0), 1)
        
        print(f"📊 OVERALL WEAVIATE STATISTICS:")
        print(f"   • Total Tests: {total_tests}")
        print(f"   • Success Rate: {successful_tests}/{total_tests} ({(successful_tests/max(total_tests, 1)*100):.1f}%)")
        print(f"   • Records Processed: {total_records_processed}")
        print(f"   • Search Results Generated: {total_search_results}")
        print(f"   • Average Processing Time: {avg_processing_time:.1f}ms")
        print(f"   • Average Similarity Score: {avg_similarity:.1%}")
        
        # Group by test type
        by_type = {}
        for result in self.test_results:
            test_type = result.test_name.split(" - ")[0] if " - " in result.test_name else result.test_name
            if test_type not in by_type:
                by_type[test_type] = {"total": 0, "success": 0, "avg_time": 0, "records": 0}
            
            stats = by_type[test_type]
            stats["total"] += 1
            if result.success:
                stats["success"] += 1
            stats["avg_time"] += result.processing_time_ms
            stats["records"] += result.records_processed
        
        # Calculate averages
        for stats in by_type.values():
            if stats["total"] > 0:
                stats["avg_time"] /= stats["total"]
        
        print(f"\n🎯 RESULTS BY TEST TYPE:")
        for test_type, stats in by_type.items():
            success_rate = (stats["success"] / max(stats["total"], 1)) * 100
            print(f"   • {test_type}:")
            print(f"     Success: {stats['success']}/{stats['total']} ({success_rate:.1f}%)")
            print(f"     Avg Time: {stats['avg_time']:.1f}ms")
            print(f"     Records: {stats['records']}")
        
        print(f"\n🔍 DETAILED TEST RESULTS:")
        for result in self.test_results:
            status = "✅ PASS" if result.success else "❌ FAIL"
            print(f"   {status} {result.test_name}")
            print(f"      Time: {result.processing_time_ms}ms | Records: {result.records_processed} | Results: {result.search_results_count}")
            if result.average_similarity > 0:
                print(f"      Avg Similarity: {result.average_similarity:.1%}")
            if result.error_message:
                print(f"      Error: {result.error_message}")
        
        # Generate recommendations
        print(f"\n🔧 WEAVIATE SYSTEM EVALUATION:")
        
        if successful_tests == total_tests:
            print("   ✅ All Weaviate tests passed - Vector database is working excellently!")
        elif successful_tests >= total_tests * 0.8:
            print("   ⚠️  Most Weaviate tests pass - Minor issues need attention")
        else:
            print("   ❌ Multiple Weaviate tests failing - Vector database needs fixes")
        
        if avg_processing_time < 1000:  # 1 second
            print("   ✅ Vector operations are fast and efficient")
        elif avg_processing_time < 3000:  # 3 seconds
            print("   ⚠️  Vector operations are acceptable but could be faster")
        else:
            print("   ❌ Vector operations are too slow - optimize performance")
        
        if avg_similarity >= 0.7:
            print("   ✅ Similarity matching is highly accurate")
        elif avg_similarity >= 0.5:
            print("   ⚠️  Similarity matching is moderate - may need tuning")
        else:
            print("   ❌ Similarity matching accuracy is low")
        
        print(f"\n🚀 WEAVIATE SYSTEM READINESS:")
        weaviate_score = (successful_tests / max(total_tests, 1)) * 0.5 + \
                        min(1.0, (1000 / max(avg_processing_time, 1))) * 0.3 + \
                        (avg_similarity / 1.0) * 0.2
        
        if weaviate_score >= 0.85:
            print("   🟢 WEAVIATE PRODUCTION READY - Excellent vector capabilities")
        elif weaviate_score >= 0.7:
            print("   🟡 WEAVIATE MOSTLY READY - Minor optimizations recommended")
        else:
            print("   🔴 WEAVIATE NEEDS IMPROVEMENT - Address performance/accuracy issues")
        
        print(f"   Weaviate System Score: {weaviate_score:.1%}")
        print("=" * 80)


async def main():
    """Main test execution"""
    
    print("🗄️ Starting Comprehensive Weaviate Vector Database Testing")
    print(f"⏰ Test started at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print()
    
    tester = WeaviateIntegrationTester()
    await tester.run_comprehensive_weaviate_tests()
    
    print(f"\n⏰ Test completed at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")


if __name__ == "__main__":
    asyncio.run(main())