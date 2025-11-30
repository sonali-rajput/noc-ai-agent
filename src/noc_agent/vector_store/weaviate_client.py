"""
Weaviate Vector Database Client for NOC Agent

Provides comprehensive vector database functionality with latest Weaviate features:
- Multi-modal embeddings with text2vec-openai (3072 dimensions)
- Generative AI capabilities with GPT-4o
- Advanced filtering and hybrid search
- Automatic schema management
- Connection pooling and error handling
"""

import os
import json
import logging
from typing import List, Dict, Any, Optional, Union, Tuple
from datetime import datetime, timedelta
import asyncio
from dataclasses import dataclass

import weaviate
from weaviate.classes.config import Property, DataType, Configure
from weaviate.classes.query import Filter, MetadataQuery
from weaviate.classes.data import DataObject
from weaviate.config import Timeout
import weaviate.classes as wvc

from .schemas import get_all_schemas, SCHEMA_REGISTRY

logger = logging.getLogger(__name__)

@dataclass
class VectorSearchResult:
    """Result from vector similarity search"""
    object_id: str
    distance: float
    certainty: float
    properties: Dict[str, Any]
    score: float

class WeaviateVectorStore:
    """
    Advanced Weaviate client for NOC Agent vector operations
    
    Features:
    - Latest Weaviate v4 API with enhanced capabilities
    - Text2Vec-OpenAI with 3072-dimensional embeddings  
    - Generative AI integration for intelligent responses
    - Hybrid search combining vector and BM25
    - Advanced filtering and aggregations
    - Automatic schema management
    - Connection pooling and retry logic
    """
    
    def __init__(
        self, 
        url: Optional[str] = None,
        api_key: Optional[str] = None,
        openai_api_key: Optional[str] = None
    ):
        """Initialize Weaviate client with enhanced configuration"""
        self.url = url or os.getenv("WEAVIATE_URL", "http://localhost:8080")
        self.api_key = api_key or os.getenv("WEAVIATE_API_KEY")
        self.openai_api_key = openai_api_key or os.getenv("OPENAI_API_KEY")
        
        if not self.openai_api_key:
            raise ValueError("OpenAI API key is required for text2vec-openai")
            
        self._client = None
        self._connection_pool_size = 10
        self._request_timeout = 30
        
        logger.info(f"Initializing WeaviateVectorStore with URL: {self.url}")
        
    async def __aenter__(self):
        """Async context manager entry"""
        await self.connect()
        return self
        
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Async context manager exit"""
        await self.close()
        
    async def connect(self):
        """Establish connection to Weaviate with advanced configuration"""
        try:
            # Configure authentication
            auth_config = None
            if self.api_key:
                auth_config = weaviate.AuthApiKey(api_key=self.api_key)
            
            # Configure additional headers for OpenAI
            additional_headers = {
                "X-OpenAI-Api-Key": self.openai_api_key
            }
            
            # Create client with latest v4 API
            self._client = weaviate.connect_to_local(
                host=self.url.replace("http://", "").replace("https://", ""),
                auth_credentials=auth_config,
                headers=additional_headers,
                timeout_config=Timeout(
                    init=10,
                    query=self._request_timeout,
                    insert=self._request_timeout * 2
                )
            )
            
            # Test connection
            await self._test_connection()
            
            # Initialize schemas
            await self._initialize_schemas()
            
            logger.info("Successfully connected to Weaviate")
            
        except Exception as e:
            logger.error(f"Failed to connect to Weaviate: {e}")
            raise
    
    async def close(self):
        """Close Weaviate connection"""
        if self._client:
            self._client.close()
            self._client = None
            logger.info("Weaviate connection closed")
    
    async def _test_connection(self):
        """Test Weaviate connection and capabilities"""
        try:
            meta = self._client.get_meta()
            logger.info(f"Connected to Weaviate version: {meta.get('version', 'unknown')}")
            
            # Check available modules
            modules = meta.get('modules', {})
            if 'text2vec-openai' not in modules:
                raise ValueError("text2vec-openai module not available")
            if 'generative-openai' not in modules:
                logger.warning("generative-openai module not available - some features disabled")
                
        except Exception as e:
            logger.error(f"Connection test failed: {e}")
            raise
    
    async def _initialize_schemas(self):
        """Initialize all required schemas"""
        try:
            existing_classes = [cls.name for cls in self._client.collections.list_all()]
            
            for schema in get_all_schemas():
                class_name = schema["class"]
                
                if class_name not in existing_classes:
                    logger.info(f"Creating schema for {class_name}")
                    await self._create_collection(schema)
                else:
                    logger.info(f"Schema {class_name} already exists")
                    
        except Exception as e:
            logger.error(f"Schema initialization failed: {e}")
            raise
    
    async def _create_collection(self, schema: Dict[str, Any]):
        """Create a new collection with the latest Weaviate v4 API"""
        try:
            class_name = schema["class"]
            
            # Convert old schema format to new v4 format
            properties = []
            for prop in schema["properties"]:
                # Map dataTypes to new format
                data_type_map = {
                    "text": DataType.TEXT,
                    "text[]": DataType.TEXT_ARRAY,
                    "int": DataType.INT,
                    "number": DataType.NUMBER,
                    "boolean": DataType.BOOL,
                    "date": DataType.DATE,
                    "object": DataType.OBJECT
                }
                
                data_type = data_type_map.get(prop["dataType"][0], DataType.TEXT)
                
                properties.append(
                    Property(
                        name=prop["name"],
                        data_type=data_type,
                        description=prop.get("description", "")
                    )
                )
            
            # Create collection with latest configuration
            collection = self._client.collections.create(
                name=class_name,
                properties=properties,
                description=schema.get("description", ""),
                vectorizer_config=Configure.Vectorizer.text2vec_openai(
                    model="text-embedding-3-large",
                    dimensions=3072,
                    vectorize_collection_name=False
                ),
                generative_config=Configure.Generative.openai(
                    model="gpt-4o"
                ),
                vector_index_config=Configure.VectorIndex.hnsw(
                    distance_metric=wvc.config.VectorDistances.COSINE,
                    ef=200,
                    ef_construction=400,
                    max_connections=32
                )
            )
            
            logger.info(f"Successfully created collection: {class_name}")
            
        except Exception as e:
            logger.error(f"Failed to create collection {schema.get('class')}: {e}")
            raise
    
    async def store_incident_history(
        self, 
        incident_data: Dict[str, Any]
    ) -> str:
        """Store historical incident data for similarity matching"""
        try:
            collection = self._client.collections.get("IncidentHistory")
            
            # Prepare data object
            properties = {
                "incidentId": incident_data.get("incident_id"),
                "title": incident_data.get("title"),
                "description": incident_data.get("description"),
                "symptoms": incident_data.get("symptoms", ""),
                "resolutionSummary": incident_data.get("resolution_summary", ""),
                "affectedSystems": incident_data.get("affected_systems", []),
                "errorPatterns": incident_data.get("error_patterns", ""),
                "businessImpact": incident_data.get("business_impact", ""),
                "severity": incident_data.get("severity"),
                "category": incident_data.get("category"),
                "occurredAt": datetime.fromisoformat(incident_data.get("occurred_at", datetime.now().isoformat())),
                "resolvedAt": datetime.fromisoformat(incident_data.get("resolved_at", datetime.now().isoformat())) if incident_data.get("resolved_at") else None,
                "durationMinutes": incident_data.get("duration_minutes", 0),
                "postMortemUrl": incident_data.get("post_mortem_url", ""),
                "metricsAtTime": incident_data.get("metrics_at_time", {}),
                "tags": incident_data.get("tags", []),
                "assignedTo": incident_data.get("assigned_to", []),
                "escalationPath": incident_data.get("escalation_path", [])
            }
            
            # Insert with automatic vectorization
            result = collection.data.insert(properties)
            
            logger.info(f"Stored incident history with ID: {result}")
            return result
            
        except Exception as e:
            logger.error(f"Failed to store incident history: {e}")
            raise
    
    async def find_similar_incidents(
        self,
        query_text: str,
        limit: int = 5,
        certainty_threshold: float = 0.7,
        filters: Optional[Dict[str, Any]] = None
    ) -> List[VectorSearchResult]:
        """Find similar historical incidents using hybrid search"""
        try:
            collection = self._client.collections.get("IncidentHistory")
            
            # Build filter if provided
            where_filter = None
            if filters:
                # Convert filters to Weaviate v4 format
                filter_conditions = []
                for key, value in filters.items():
                    if isinstance(value, list):
                        filter_conditions.append(
                            Filter.by_property(key).contains_any(value)
                        )
                    else:
                        filter_conditions.append(
                            Filter.by_property(key).equal(value)
                        )
                
                if filter_conditions:
                    where_filter = Filter.all_of(filter_conditions) if len(filter_conditions) > 1 else filter_conditions[0]
            
            # Perform hybrid search (vector + BM25)
            results = collection.query.hybrid(
                query=query_text,
                limit=limit,
                where=where_filter,
                return_metadata=MetadataQuery(certainty=True, distance=True, score=True),
                alpha=0.7  # Weight towards vector search
            )
            
            # Convert results to our format
            search_results = []
            for obj in results.objects:
                if obj.metadata.certainty >= certainty_threshold:
                    search_results.append(
                        VectorSearchResult(
                            object_id=str(obj.uuid),
                            distance=obj.metadata.distance or 0,
                            certainty=obj.metadata.certainty or 0,
                            properties=dict(obj.properties),
                            score=obj.metadata.score or 0
                        )
                    )
            
            logger.info(f"Found {len(search_results)} similar incidents")
            return search_results
            
        except Exception as e:
            logger.error(f"Failed to find similar incidents: {e}")
            raise
    
    async def store_routing_decision(
        self,
        routing_data: Dict[str, Any]
    ) -> str:
        """Store routing decision with human feedback"""
        try:
            collection = self._client.collections.get("RoutingDecision")
            
            properties = {
                "alertId": routing_data.get("alert_id"),
                "incidentSignature": routing_data.get("incident_signature"),
                "alertContext": routing_data.get("alert_context"),
                "serviceKeywords": routing_data.get("service_keywords"),
                "environmentContext": routing_data.get("environment_context"),
                "initialRouting": routing_data.get("initial_routing"),
                "finalRouting": routing_data.get("final_routing"),
                "humanFeedback": routing_data.get("human_feedback", ""),
                "improvementNotes": routing_data.get("improvement_notes", ""),
                "confidenceScore": routing_data.get("confidence_score", 0.5),
                "wasCorrect": routing_data.get("was_correct", True),
                "feedbackTimestamp": datetime.fromisoformat(routing_data.get("feedback_timestamp", datetime.now().isoformat())),
                "routingTimestamp": datetime.fromisoformat(routing_data.get("routing_timestamp", datetime.now().isoformat())),
                "responseTimeSeconds": routing_data.get("response_time_seconds", 0),
                "resolutionTimeMinutes": routing_data.get("resolution_time_minutes", 0)
            }
            
            result = collection.data.insert(properties)
            
            logger.info(f"Stored routing decision with ID: {result}")
            return result
            
        except Exception as e:
            logger.error(f"Failed to store routing decision: {e}")
            raise
    
    async def find_similar_routing_decisions(
        self,
        query_text: str,
        limit: int = 10,
        certainty_threshold: float = 0.8
    ) -> List[VectorSearchResult]:
        """Find similar routing decisions for learning"""
        try:
            collection = self._client.collections.get("RoutingDecision")
            
            results = collection.query.near_text(
                query=query_text,
                limit=limit,
                where=Filter.by_property("wasCorrect").equal(True),  # Only learn from correct decisions
                return_metadata=MetadataQuery(certainty=True, distance=True)
            )
            
            search_results = []
            for obj in results.objects:
                if obj.metadata.certainty >= certainty_threshold:
                    search_results.append(
                        VectorSearchResult(
                            object_id=str(obj.uuid),
                            distance=obj.metadata.distance or 0,
                            certainty=obj.metadata.certainty or 0,
                            properties=dict(obj.properties),
                            score=obj.metadata.certainty or 0
                        )
                    )
            
            logger.info(f"Found {len(search_results)} similar routing decisions")
            return search_results
            
        except Exception as e:
            logger.error(f"Failed to find similar routing decisions: {e}")
            raise
    
    async def store_alert_pattern(
        self,
        pattern_data: Dict[str, Any]
    ) -> str:
        """Store alert pattern for deduplication"""
        try:
            collection = self._client.collections.get("AlertPattern")
            
            properties = {
                "alertFingerprint": pattern_data.get("alert_fingerprint"),
                "normalizedMessage": pattern_data.get("normalized_message"),
                "rawMessage": pattern_data.get("raw_message"),
                "sourceSystem": pattern_data.get("source_system"),
                "sourceEnvironment": pattern_data.get("source_environment", "production"),
                "firstSeen": datetime.fromisoformat(pattern_data.get("first_seen", datetime.now().isoformat())),
                "lastSeen": datetime.fromisoformat(pattern_data.get("last_seen", datetime.now().isoformat())),
                "occurrenceCount": pattern_data.get("occurrence_count", 1),
                "occurrencesLast24h": pattern_data.get("occurrences_last_24h", 1),
                "occurrencesLastWeek": pattern_data.get("occurrences_last_week", 1),
                "severityTrend": pattern_data.get("severity_trend", "stable"),
                "relatedIncidents": pattern_data.get("related_incidents", []),
                "businessImpactScore": pattern_data.get("business_impact_score", 0.5),
                "autoResolutionRate": pattern_data.get("auto_resolution_rate", 0.0),
                "patternTags": pattern_data.get("pattern_tags", []),
                "averageResolutionMinutes": pattern_data.get("average_resolution_minutes", 0),
                "falsePositiveRate": pattern_data.get("false_positive_rate", 0.0),
                "escalationRequired": pattern_data.get("escalation_required", False)
            }
            
            result = collection.data.insert(properties)
            
            logger.info(f"Stored alert pattern with ID: {result}")
            return result
            
        except Exception as e:
            logger.error(f"Failed to store alert pattern: {e}")
            raise
    
    async def find_duplicate_alerts(
        self,
        alert_text: str,
        time_window_hours: int = 24,
        similarity_threshold: float = 0.9
    ) -> List[VectorSearchResult]:
        """Find potential duplicate alerts within time window"""
        try:
            collection = self._client.collections.get("AlertPattern")
            
            # Time window filter
            cutoff_time = datetime.now() - timedelta(hours=time_window_hours)
            
            results = collection.query.near_text(
                query=alert_text,
                limit=20,
                where=Filter.by_property("lastSeen").greater_than(cutoff_time),
                return_metadata=MetadataQuery(certainty=True, distance=True)
            )
            
            duplicates = []
            for obj in results.objects:
                if obj.metadata.certainty >= similarity_threshold:
                    duplicates.append(
                        VectorSearchResult(
                            object_id=str(obj.uuid),
                            distance=obj.metadata.distance or 0,
                            certainty=obj.metadata.certainty or 0,
                            properties=dict(obj.properties),
                            score=obj.metadata.certainty or 0
                        )
                    )
            
            logger.info(f"Found {len(duplicates)} potential duplicate alerts")
            return duplicates
            
        except Exception as e:
            logger.error(f"Failed to find duplicate alerts: {e}")
            raise
    
    async def update_alert_pattern_stats(
        self,
        pattern_id: str,
        occurrence_increment: int = 1,
        new_severity_trend: Optional[str] = None,
        business_impact_adjustment: Optional[float] = None
    ):
        """Update alert pattern statistics"""
        try:
            collection = self._client.collections.get("AlertPattern")
            
            # Get current object
            current = collection.query.fetch_object_by_id(pattern_id)
            if not current:
                raise ValueError(f"Alert pattern {pattern_id} not found")
            
            # Prepare updates
            updates = {
                "lastSeen": datetime.now(),
                "occurrenceCount": current.properties.get("occurrenceCount", 0) + occurrence_increment,
                "occurrencesLast24h": current.properties.get("occurrencesLast24h", 0) + occurrence_increment,
                "occurrencesLastWeek": current.properties.get("occurrencesLastWeek", 0) + occurrence_increment
            }
            
            if new_severity_trend:
                updates["severityTrend"] = new_severity_trend
            
            if business_impact_adjustment:
                current_score = current.properties.get("businessImpactScore", 0.5)
                updates["businessImpactScore"] = min(1.0, max(0.0, current_score + business_impact_adjustment))
            
            # Update object
            collection.data.update(
                uuid=pattern_id,
                properties=updates
            )
            
            logger.info(f"Updated alert pattern {pattern_id} statistics")
            
        except Exception as e:
            logger.error(f"Failed to update alert pattern stats: {e}")
            raise
    
    async def get_trending_patterns(
        self,
        days_back: int = 7,
        min_occurrences: int = 5,
        limit: int = 20
    ) -> List[Dict[str, Any]]:
        """Get trending alert patterns with high occurrence rates"""
        try:
            collection = self._client.collections.get("AlertPattern")
            
            cutoff_time = datetime.now() - timedelta(days=days_back)
            
            results = collection.query.fetch_objects(
                where=Filter.all_of([
                    Filter.by_property("firstSeen").greater_than(cutoff_time),
                    Filter.by_property("occurrenceCount").greater_than(min_occurrences)
                ]),
                limit=limit,
                sort=collection.query.sort.by_property("occurrenceCount", ascending=False)
            )
            
            patterns = []
            for obj in results.objects:
                patterns.append({
                    "id": str(obj.uuid),
                    "properties": dict(obj.properties)
                })
            
            logger.info(f"Retrieved {len(patterns)} trending patterns")
            return patterns
            
        except Exception as e:
            logger.error(f"Failed to get trending patterns: {e}")
            raise
    
    async def generate_incident_summary(
        self,
        incident_data: Dict[str, Any],
        context_limit: int = 3
    ) -> str:
        """Generate AI summary of incident using generative capabilities"""
        try:
            # Find similar incidents for context
            similar_incidents = await self.find_similar_incidents(
                query_text=f"{incident_data.get('title', '')} {incident_data.get('description', '')}",
                limit=context_limit,
                certainty_threshold=0.6
            )
            
            collection = self._client.collections.get("IncidentHistory")
            
            # Use generative search to create summary
            context_text = f"""
            Current Incident:
            Title: {incident_data.get('title', '')}
            Description: {incident_data.get('description', '')}
            Symptoms: {incident_data.get('symptoms', '')}
            Affected Systems: {', '.join(incident_data.get('affected_systems', []))}
            
            Please provide a comprehensive incident summary including:
            1. Root cause analysis based on similar historical incidents
            2. Recommended resolution steps
            3. Business impact assessment
            4. Prevention recommendations
            """
            
            result = collection.generate.near_text(
                query=context_text,
                limit=context_limit,
                single_prompt=context_text
            )
            
            return result.generated
            
        except Exception as e:
            logger.error(f"Failed to generate incident summary: {e}")
            return f"Error generating summary: {str(e)}"
    
    async def health_check(self) -> Dict[str, Any]:
        """Comprehensive health check of vector database"""
        try:
            # Basic connection test
            meta = self._client.get_meta()
            
            # Count objects in each collection
            counts = {}
            for schema_name in SCHEMA_REGISTRY.keys():
                try:
                    collection = self._client.collections.get(schema_name)
                    result = collection.aggregate.over_all(total_count=True)
                    counts[schema_name] = result.total_count
                except Exception as e:
                    counts[schema_name] = f"Error: {str(e)}"
            
            return {
                "status": "healthy",
                "version": meta.get("version", "unknown"),
                "collections": counts,
                "timestamp": datetime.now().isoformat()
            }
            
        except Exception as e:
            return {
                "status": "unhealthy",
                "error": str(e),
                "timestamp": datetime.now().isoformat()
            }