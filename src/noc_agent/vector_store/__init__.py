"""
NOC Agent Vector Store Module

Provides vector database functionality for:
- Historical incident pattern matching
- Routing decision feedback learning
- Alert deduplication and similarity detection
"""

from .weaviate_client import WeaviateVectorStore
from .schemas import IncidentHistorySchema, RoutingDecisionSchema, AlertPatternSchema
from .incident_matcher import IncidentMatcher
from .routing_learner import RoutingLearner
from .alert_deduplicator import AlertDeduplicator

__all__ = [
    "WeaviateVectorStore",
    "IncidentHistorySchema", 
    "RoutingDecisionSchema",
    "AlertPatternSchema",
    "IncidentMatcher",
    "RoutingLearner", 
    "AlertDeduplicator"
]