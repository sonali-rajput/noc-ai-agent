"""
Weaviate Schema Definitions for NOC Agent Vector Store

Defines the vector database schemas for:
- Incident History: Historical incident patterns for similarity matching
- Routing Decision: Human feedback on routing decisions for learning
- Alert Pattern: Alert fingerprints for deduplication and escalation
"""

from typing import List, Dict, Any
from datetime import datetime
import logging

logger = logging.getLogger(__name__)

class IncidentHistorySchema:
    """Schema for storing historical incidents with vector embeddings"""
    
    @staticmethod
    def get_class_definition() -> Dict[str, Any]:
        """Get the Weaviate class definition for incident history"""
        return {
            "class": "IncidentHistory",
            "description": "Historical incident records with semantic embeddings for pattern matching",
            "vectorizer": "text2vec-openai",
            "moduleConfig": {
                "text2vec-openai": {
                    "model": "text-embedding-3-large",
                    "dimensions": 3072,
                    "type": "text"
                },
                "generative-openai": {
                    "model": "gpt-4o"
                }
            },
            "properties": [
                {
                    "name": "incidentId", 
                    "dataType": ["text"],
                    "description": "Unique incident identifier"
                },
                {
                    "name": "title", 
                    "dataType": ["text"],
                    "description": "Incident title - vectorized for similarity matching",
                    "moduleConfig": {
                        "text2vec-openai": {
                            "skip": False,
                            "vectorizePropertyName": False
                        }
                    }
                },
                {
                    "name": "description", 
                    "dataType": ["text"],
                    "description": "Detailed incident description - vectorized",
                    "moduleConfig": {
                        "text2vec-openai": {
                            "skip": False,
                            "vectorizePropertyName": False
                        }
                    }
                },
                {
                    "name": "symptoms", 
                    "dataType": ["text"],
                    "description": "Observable symptoms - vectorized",
                    "moduleConfig": {
                        "text2vec-openai": {
                            "skip": False,
                            "vectorizePropertyName": False
                        }
                    }
                },
                {
                    "name": "resolutionSummary", 
                    "dataType": ["text"],
                    "description": "How the incident was resolved - vectorized",
                    "moduleConfig": {
                        "text2vec-openai": {
                            "skip": False,
                            "vectorizePropertyName": False
                        }
                    }
                },
                {
                    "name": "affectedSystems", 
                    "dataType": ["text[]"],
                    "description": "List of affected systems/services - vectorized as comma-separated",
                    "moduleConfig": {
                        "text2vec-openai": {
                            "skip": False,
                            "vectorizePropertyName": False
                        }
                    }
                },
                {
                    "name": "errorPatterns", 
                    "dataType": ["text"],
                    "description": "Error message patterns and stack traces - vectorized",
                    "moduleConfig": {
                        "text2vec-openai": {
                            "skip": False,
                            "vectorizePropertyName": False
                        }
                    }
                },
                {
                    "name": "businessImpact", 
                    "dataType": ["text"],
                    "description": "Business impact description - vectorized",
                    "moduleConfig": {
                        "text2vec-openai": {
                            "skip": False,
                            "vectorizePropertyName": False
                        }
                    }
                },
                {
                    "name": "severity", 
                    "dataType": ["text"],
                    "description": "Incident severity level",
                    "moduleConfig": {
                        "text2vec-openai": {
                            "skip": True
                        }
                    }
                },
                {
                    "name": "category", 
                    "dataType": ["text"],
                    "description": "Incident category/classification",
                    "moduleConfig": {
                        "text2vec-openai": {
                            "skip": True
                        }
                    }
                },
                {
                    "name": "occurredAt", 
                    "dataType": ["date"],
                    "description": "When the incident occurred"
                },
                {
                    "name": "resolvedAt", 
                    "dataType": ["date"],
                    "description": "When the incident was resolved"
                },
                {
                    "name": "durationMinutes", 
                    "dataType": ["int"],
                    "description": "Resolution time in minutes"
                },
                {
                    "name": "postMortemUrl", 
                    "dataType": ["text"],
                    "description": "URL to post-mortem document"
                },
                {
                    "name": "metricsAtTime", 
                    "dataType": ["object"],
                    "description": "System metrics snapshot at incident time"
                },
                {
                    "name": "tags", 
                    "dataType": ["text[]"],
                    "description": "Incident tags for filtering"
                },
                {
                    "name": "assignedTo", 
                    "dataType": ["text[]"],
                    "description": "Engineers who worked on the incident"
                },
                {
                    "name": "escalationPath", 
                    "dataType": ["text[]"],
                    "description": "Escalation chain followed during incident"
                }
            ],
            "vectorIndexConfig": {
                "distance": "cosine",
                "ef": 200,
                "efConstruction": 400,
                "maxConnections": 32
            }
        }

class RoutingDecisionSchema:
    """Schema for storing routing decisions and human feedback"""
    
    @staticmethod
    def get_class_definition() -> Dict[str, Any]:
        """Get the Weaviate class definition for routing decisions"""
        return {
            "class": "RoutingDecision",
            "description": "Routing decisions with human feedback for continuous learning",
            "vectorizer": "text2vec-openai",
            "moduleConfig": {
                "text2vec-openai": {
                    "model": "text-embedding-3-large", 
                    "dimensions": 3072,
                    "type": "text"
                },
                "generative-openai": {
                    "model": "gpt-4o"
                }
            },
            "properties": [
                {
                    "name": "alertId", 
                    "dataType": ["text"],
                    "description": "Original alert identifier"
                },
                {
                    "name": "incidentSignature", 
                    "dataType": ["text"],
                    "description": "Semantic signature of the incident - vectorized",
                    "moduleConfig": {
                        "text2vec-openai": {
                            "skip": False,
                            "vectorizePropertyName": False
                        }
                    }
                },
                {
                    "name": "alertContext", 
                    "dataType": ["text"],
                    "description": "Full alert context and metadata - vectorized",
                    "moduleConfig": {
                        "text2vec-openai": {
                            "skip": False,
                            "vectorizePropertyName": False
                        }
                    }
                },
                {
                    "name": "serviceKeywords", 
                    "dataType": ["text"],
                    "description": "Service and system keywords - vectorized",
                    "moduleConfig": {
                        "text2vec-openai": {
                            "skip": False,
                            "vectorizePropertyName": False
                        }
                    }
                },
                {
                    "name": "environmentContext", 
                    "dataType": ["text"],
                    "description": "Environment and deployment context - vectorized",
                    "moduleConfig": {
                        "text2vec-openai": {
                            "skip": False,
                            "vectorizePropertyName": False
                        }
                    }
                },
                {
                    "name": "initialRouting", 
                    "dataType": ["object"],
                    "description": "Initial AI routing decision"
                },
                {
                    "name": "finalRouting", 
                    "dataType": ["object"],
                    "description": "Final/corrected routing decision"
                },
                {
                    "name": "humanFeedback", 
                    "dataType": ["text"],
                    "description": "Human correction reasoning - vectorized",
                    "moduleConfig": {
                        "text2vec-openai": {
                            "skip": False,
                            "vectorizePropertyName": False
                        }
                    }
                },
                {
                    "name": "improvementNotes", 
                    "dataType": ["text"],
                    "description": "Notes for improvement - vectorized",
                    "moduleConfig": {
                        "text2vec-openai": {
                            "skip": False,
                            "vectorizePropertyName": False
                        }
                    }
                },
                {
                    "name": "confidenceScore", 
                    "dataType": ["number"],
                    "description": "AI confidence in routing decision (0-1)"
                },
                {
                    "name": "wasCorrect", 
                    "dataType": ["boolean"],
                    "description": "Whether the initial routing was correct"
                },
                {
                    "name": "feedbackTimestamp", 
                    "dataType": ["date"],
                    "description": "When human feedback was provided"
                },
                {
                    "name": "routingTimestamp", 
                    "dataType": ["date"],
                    "description": "When routing decision was made"
                },
                {
                    "name": "responseTimeSeconds", 
                    "dataType": ["int"],
                    "description": "Time to respond to alert"
                },
                {
                    "name": "resolutionTimeMinutes", 
                    "dataType": ["int"],
                    "description": "Time to resolve the incident"
                }
            ],
            "vectorIndexConfig": {
                "distance": "cosine",
                "ef": 200,
                "efConstruction": 400,
                "maxConnections": 32
            }
        }

class AlertPatternSchema:
    """Schema for storing alert patterns for deduplication"""
    
    @staticmethod 
    def get_class_definition() -> Dict[str, Any]:
        """Get the Weaviate class definition for alert patterns"""
        return {
            "class": "AlertPattern",
            "description": "Alert patterns for deduplication and criticality escalation",
            "vectorizer": "text2vec-openai",
            "moduleConfig": {
                "text2vec-openai": {
                    "model": "text-embedding-3-large",
                    "dimensions": 3072,
                    "type": "text"
                },
                "generative-openai": {
                    "model": "gpt-4o"
                }
            },
            "properties": [
                {
                    "name": "alertFingerprint", 
                    "dataType": ["text"],
                    "description": "Unique alert fingerprint - vectorized",
                    "moduleConfig": {
                        "text2vec-openai": {
                            "skip": False,
                            "vectorizePropertyName": False
                        }
                    }
                },
                {
                    "name": "normalizedMessage", 
                    "dataType": ["text"],
                    "description": "Normalized alert message - vectorized",
                    "moduleConfig": {
                        "text2vec-openai": {
                            "skip": False,
                            "vectorizePropertyName": False
                        }
                    }
                },
                {
                    "name": "rawMessage", 
                    "dataType": ["text"],
                    "description": "Original raw alert message - vectorized",
                    "moduleConfig": {
                        "text2vec-openai": {
                            "skip": False,
                            "vectorizePropertyName": False
                        }
                    }
                },
                {
                    "name": "sourceSystem", 
                    "dataType": ["text"],
                    "description": "Alert source system"
                },
                {
                    "name": "sourceEnvironment", 
                    "dataType": ["text"],
                    "description": "Environment (prod, staging, dev)"
                },
                {
                    "name": "firstSeen", 
                    "dataType": ["date"],
                    "description": "When this pattern was first observed"
                },
                {
                    "name": "lastSeen", 
                    "dataType": ["date"],
                    "description": "Most recent occurrence"
                },
                {
                    "name": "occurrenceCount", 
                    "dataType": ["int"],
                    "description": "Total number of occurrences"
                },
                {
                    "name": "occurrencesLast24h", 
                    "dataType": ["int"],
                    "description": "Occurrences in last 24 hours"
                },
                {
                    "name": "occurrencesLastWeek", 
                    "dataType": ["int"],
                    "description": "Occurrences in last week"
                },
                {
                    "name": "severityTrend", 
                    "dataType": ["text"],
                    "description": "Trend: escalating, stable, decreasing"
                },
                {
                    "name": "relatedIncidents", 
                    "dataType": ["text[]"],
                    "description": "Related incident IDs"
                },
                {
                    "name": "businessImpactScore", 
                    "dataType": ["number"],
                    "description": "Business impact score (0-1)"
                },
                {
                    "name": "autoResolutionRate", 
                    "dataType": ["number"],
                    "description": "Rate of automatic resolution (0-1)"
                },
                {
                    "name": "patternTags", 
                    "dataType": ["text[]"],
                    "description": "Pattern classification tags - vectorized as comma-separated",
                    "moduleConfig": {
                        "text2vec-openai": {
                            "skip": False,
                            "vectorizePropertyName": False
                        }
                    }
                },
                {
                    "name": "averageResolutionMinutes", 
                    "dataType": ["int"],
                    "description": "Average time to resolve this pattern"
                },
                {
                    "name": "falsePositiveRate", 
                    "dataType": ["number"],
                    "description": "Rate of false positive alerts (0-1)"
                },
                {
                    "name": "escalationRequired", 
                    "dataType": ["boolean"],
                    "description": "Whether this pattern typically requires escalation"
                }
            ],
            "vectorIndexConfig": {
                "distance": "cosine",
                "ef": 200,
                "efConstruction": 400,
                "maxConnections": 32
            }
        }

# Schema registry for easy access
SCHEMA_REGISTRY = {
    "IncidentHistory": IncidentHistorySchema,
    "RoutingDecision": RoutingDecisionSchema, 
    "AlertPattern": AlertPatternSchema
}

def get_all_schemas() -> List[Dict[str, Any]]:
    """Get all schema definitions for Weaviate setup"""
    return [
        IncidentHistorySchema.get_class_definition(),
        RoutingDecisionSchema.get_class_definition(),
        AlertPatternSchema.get_class_definition()
    ]