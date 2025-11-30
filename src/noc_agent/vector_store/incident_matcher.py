"""
Incident Pattern Matcher

Uses vector similarity search to find historical incidents similar to current alerts.
Provides intelligent recommendations based on past resolutions and patterns.
"""

import logging
from typing import List, Dict, Any, Optional, Tuple
from datetime import datetime, timedelta
from dataclasses import dataclass

from .weaviate_client import WeaviateVectorStore, VectorSearchResult

logger = logging.getLogger(__name__)

@dataclass
class IncidentMatch:
    """Represents a matched historical incident"""
    incident_id: str
    title: str
    description: str
    resolution_summary: str
    similarity_score: float
    resolution_time_minutes: int
    business_impact: str
    assigned_engineers: List[str]
    escalation_path: List[str]
    post_mortem_url: str
    occurred_at: datetime
    tags: List[str]

@dataclass
class ResolutionRecommendation:
    """AI-generated resolution recommendation based on historical patterns"""
    recommended_steps: List[str]
    estimated_resolution_time: int
    confidence_score: float
    similar_incidents_count: int
    business_impact_assessment: str
    escalation_recommendation: str
    prevention_suggestions: List[str]

class IncidentMatcher:
    """
    Advanced incident pattern matching with AI-powered recommendations
    
    Features:
    - Semantic similarity matching using vector embeddings
    - Multi-factor scoring (recency, similarity, success rate)
    - Resolution time prediction based on historical data
    - Automatic escalation recommendations
    - Prevention pattern analysis
    """
    
    def __init__(self, vector_store: WeaviateVectorStore):
        self.vector_store = vector_store
        self.similarity_threshold = 0.7
        self.max_matches = 10
        
    async def find_similar_incidents(
        self,
        alert_data: Dict[str, Any],
        include_recent_bias: bool = True,
        severity_filter: Optional[str] = None,
        system_filter: Optional[List[str]] = None
    ) -> List[IncidentMatch]:
        """
        Find historically similar incidents with intelligent filtering
        
        Args:
            alert_data: Current alert information
            include_recent_bias: Weight recent incidents higher
            severity_filter: Filter by specific severity level
            system_filter: Filter by affected systems
            
        Returns:
            List of similar incidents ranked by relevance
        """
        try:
            # Build comprehensive search query
            search_text = self._build_search_query(alert_data)
            
            # Build filters
            filters = {}
            if severity_filter:
                filters["severity"] = severity_filter
            if system_filter:
                filters["affectedSystems"] = system_filter
            
            # Search for similar incidents
            search_results = await self.vector_store.find_similar_incidents(
                query_text=search_text,
                limit=self.max_matches,
                certainty_threshold=self.similarity_threshold,
                filters=filters
            )
            
            # Convert to IncidentMatch objects with enhanced scoring
            matches = []
            for result in search_results:
                props = result.properties
                
                # Calculate composite score
                composite_score = self._calculate_composite_score(
                    result,
                    alert_data,
                    include_recent_bias
                )
                
                match = IncidentMatch(
                    incident_id=props.get("incidentId", ""),
                    title=props.get("title", ""),
                    description=props.get("description", ""),
                    resolution_summary=props.get("resolutionSummary", ""),
                    similarity_score=composite_score,
                    resolution_time_minutes=props.get("durationMinutes", 0),
                    business_impact=props.get("businessImpact", ""),
                    assigned_engineers=props.get("assignedTo", []),
                    escalation_path=props.get("escalationPath", []),
                    post_mortem_url=props.get("postMortemUrl", ""),
                    occurred_at=props.get("occurredAt", datetime.now()),
                    tags=props.get("tags", [])
                )
                matches.append(match)
            
            # Sort by composite score
            matches.sort(key=lambda x: x.similarity_score, reverse=True)
            
            logger.info(f"Found {len(matches)} similar incidents for alert")
            return matches
            
        except Exception as e:
            logger.error(f"Error finding similar incidents: {e}")
            raise
    
    async def generate_resolution_recommendation(
        self,
        alert_data: Dict[str, Any],
        similar_incidents: List[IncidentMatch]
    ) -> ResolutionRecommendation:
        """
        Generate AI-powered resolution recommendations based on historical patterns
        """
        try:
            if not similar_incidents:
                return self._default_recommendation()
            
            # Analyze patterns from similar incidents
            resolution_patterns = self._analyze_resolution_patterns(similar_incidents)
            
            # Generate recommendations using vector store AI capabilities
            incident_context = {
                "title": alert_data.get("title", ""),
                "description": alert_data.get("description", ""),
                "symptoms": alert_data.get("symptoms", ""),
                "affected_systems": alert_data.get("affected_systems", []),
                "severity": alert_data.get("severity", "medium")
            }
            
            ai_summary = await self.vector_store.generate_incident_summary(
                incident_context,
                context_limit=len(similar_incidents[:3])
            )
            
            # Extract structured recommendations from AI summary
            recommended_steps = self._extract_resolution_steps(ai_summary, resolution_patterns)
            
            # Calculate estimates based on historical data
            estimated_time = self._estimate_resolution_time(similar_incidents)
            confidence_score = self._calculate_recommendation_confidence(similar_incidents)
            
            # Generate business impact assessment
            business_impact = self._assess_business_impact(alert_data, similar_incidents)
            
            # Determine escalation needs
            escalation_rec = self._determine_escalation_recommendation(
                alert_data, 
                similar_incidents,
                estimated_time
            )
            
            # Generate prevention suggestions
            prevention_suggestions = self._generate_prevention_suggestions(similar_incidents)
            
            return ResolutionRecommendation(
                recommended_steps=recommended_steps,
                estimated_resolution_time=estimated_time,
                confidence_score=confidence_score,
                similar_incidents_count=len(similar_incidents),
                business_impact_assessment=business_impact,
                escalation_recommendation=escalation_rec,
                prevention_suggestions=prevention_suggestions
            )
            
        except Exception as e:
            logger.error(f"Error generating resolution recommendation: {e}")
            return self._default_recommendation()
    
    async def learn_from_resolution(
        self,
        alert_id: str,
        resolution_data: Dict[str, Any],
        feedback: Optional[Dict[str, Any]] = None
    ):
        """
        Learn from incident resolution to improve future recommendations
        """
        try:
            # Store the completed incident for future similarity matching
            incident_data = {
                "incident_id": resolution_data.get("incident_id", alert_id),
                "title": resolution_data.get("title", ""),
                "description": resolution_data.get("description", ""),
                "symptoms": resolution_data.get("symptoms", ""),
                "resolution_summary": resolution_data.get("resolution_summary", ""),
                "affected_systems": resolution_data.get("affected_systems", []),
                "error_patterns": resolution_data.get("error_patterns", ""),
                "business_impact": resolution_data.get("business_impact", ""),
                "severity": resolution_data.get("severity", "medium"),
                "category": resolution_data.get("category", "operational"),
                "occurred_at": resolution_data.get("occurred_at", datetime.now().isoformat()),
                "resolved_at": resolution_data.get("resolved_at", datetime.now().isoformat()),
                "duration_minutes": resolution_data.get("duration_minutes", 0),
                "post_mortem_url": resolution_data.get("post_mortem_url", ""),
                "metrics_at_time": resolution_data.get("metrics_at_time", {}),
                "tags": resolution_data.get("tags", []),
                "assigned_to": resolution_data.get("assigned_to", []),
                "escalation_path": resolution_data.get("escalation_path", [])
            }
            
            incident_id = await self.vector_store.store_incident_history(incident_data)
            
            # If feedback provided, store routing decision learning data
            if feedback:
                routing_data = {
                    "alert_id": alert_id,
                    "incident_signature": f"{resolution_data.get('title', '')} {resolution_data.get('description', '')}",
                    "alert_context": resolution_data.get("alert_context", ""),
                    "service_keywords": ", ".join(resolution_data.get("affected_systems", [])),
                    "environment_context": resolution_data.get("environment", "production"),
                    "initial_routing": feedback.get("initial_routing", {}),
                    "final_routing": feedback.get("final_routing", {}),
                    "human_feedback": feedback.get("human_feedback", ""),
                    "improvement_notes": feedback.get("improvement_notes", ""),
                    "confidence_score": feedback.get("confidence_score", 0.8),
                    "was_correct": feedback.get("was_correct", True),
                    "feedback_timestamp": datetime.now().isoformat(),
                    "routing_timestamp": resolution_data.get("occurred_at", datetime.now().isoformat()),
                    "response_time_seconds": feedback.get("response_time_seconds", 0),
                    "resolution_time_minutes": resolution_data.get("duration_minutes", 0)
                }
                
                await self.vector_store.store_routing_decision(routing_data)
            
            logger.info(f"Learned from resolution of incident {incident_id}")
            
        except Exception as e:
            logger.error(f"Error learning from resolution: {e}")
            raise
    
    def _build_search_query(self, alert_data: Dict[str, Any]) -> str:
        """Build comprehensive search query from alert data"""
        query_parts = []
        
        if alert_data.get("title"):
            query_parts.append(f"Title: {alert_data['title']}")
        
        if alert_data.get("description"):
            query_parts.append(f"Description: {alert_data['description']}")
        
        if alert_data.get("symptoms"):
            query_parts.append(f"Symptoms: {alert_data['symptoms']}")
        
        if alert_data.get("affected_systems"):
            systems = ", ".join(alert_data["affected_systems"])
            query_parts.append(f"Affected Systems: {systems}")
        
        if alert_data.get("error_message"):
            query_parts.append(f"Error: {alert_data['error_message']}")
        
        return " ".join(query_parts)
    
    def _calculate_composite_score(
        self,
        result: VectorSearchResult,
        alert_data: Dict[str, Any],
        include_recent_bias: bool
    ) -> float:
        """Calculate composite relevance score"""
        base_score = result.certainty
        
        if not include_recent_bias:
            return base_score
        
        # Apply recency bias
        props = result.properties
        occurred_at = props.get("occurredAt")
        
        if occurred_at:
            if isinstance(occurred_at, str):
                occurred_at = datetime.fromisoformat(occurred_at)
            
            days_ago = (datetime.now() - occurred_at).days
            
            # Recent incidents get higher weight
            if days_ago <= 7:
                recency_boost = 0.2
            elif days_ago <= 30:
                recency_boost = 0.1
            elif days_ago <= 90:
                recency_boost = 0.05
            else:
                recency_boost = 0.0
            
            base_score += recency_boost
        
        # Apply severity matching bonus
        alert_severity = alert_data.get("severity", "").lower()
        incident_severity = props.get("severity", "").lower()
        
        if alert_severity and incident_severity and alert_severity == incident_severity:
            base_score += 0.1
        
        return min(1.0, base_score)
    
    def _analyze_resolution_patterns(self, incidents: List[IncidentMatch]) -> Dict[str, Any]:
        """Analyze common patterns in resolution approaches"""
        if not incidents:
            return {}
        
        # Common resolution steps
        all_resolutions = [i.resolution_summary for i in incidents if i.resolution_summary]
        
        # Common escalation patterns
        escalation_patterns = [i.escalation_path for i in incidents if i.escalation_path]
        
        # Average resolution time
        times = [i.resolution_time_minutes for i in incidents if i.resolution_time_minutes > 0]
        avg_time = sum(times) / len(times) if times else 60
        
        return {
            "resolution_summaries": all_resolutions,
            "escalation_patterns": escalation_patterns,
            "average_resolution_time": avg_time,
            "incident_count": len(incidents)
        }
    
    def _extract_resolution_steps(
        self,
        ai_summary: str,
        patterns: Dict[str, Any]
    ) -> List[str]:
        """Extract actionable resolution steps from AI summary and patterns"""
        # This would typically use NLP to extract steps from the AI summary
        # For now, provide structured steps based on common patterns
        
        default_steps = [
            "1. Verify alert details and affected systems",
            "2. Check system health dashboards for anomalies",
            "3. Review recent deployments or changes",
            "4. Analyze logs for error patterns",
            "5. Implement remediation based on similar incidents",
            "6. Monitor system recovery",
            "7. Document resolution for future reference"
        ]
        
        # TODO: Implement NLP extraction from AI summary
        # For now, return default steps
        return default_steps
    
    def _estimate_resolution_time(self, incidents: List[IncidentMatch]) -> int:
        """Estimate resolution time based on historical data"""
        if not incidents:
            return 60  # Default 1 hour
        
        times = [i.resolution_time_minutes for i in incidents if i.resolution_time_minutes > 0]
        if not times:
            return 60
        
        # Use median for more robust estimate
        times.sort()
        n = len(times)
        if n % 2 == 0:
            return int((times[n//2 - 1] + times[n//2]) / 2)
        else:
            return times[n//2]
    
    def _calculate_recommendation_confidence(self, incidents: List[IncidentMatch]) -> float:
        """Calculate confidence in recommendations based on historical data quality"""
        if not incidents:
            return 0.3
        
        # Base confidence on number of similar incidents and their similarity scores
        similarity_scores = [i.similarity_score for i in incidents]
        avg_similarity = sum(similarity_scores) / len(similarity_scores)
        
        # More incidents with high similarity = higher confidence
        confidence = avg_similarity * min(1.0, len(incidents) / 5.0)
        
        return min(0.95, max(0.3, confidence))
    
    def _assess_business_impact(
        self,
        alert_data: Dict[str, Any],
        incidents: List[IncidentMatch]
    ) -> str:
        """Assess potential business impact based on historical patterns"""
        if not incidents:
            return "Unknown impact - no historical data available"
        
        # Analyze business impact from similar incidents
        impact_descriptions = [i.business_impact for i in incidents if i.business_impact]
        
        if not impact_descriptions:
            return "Moderate impact expected based on alert severity"
        
        # Simple impact assessment (could be enhanced with NLP)
        high_impact_keywords = ["critical", "outage", "down", "unavailable", "revenue"]
        medium_impact_keywords = ["degraded", "slow", "delayed", "reduced"]
        
        impact_text = " ".join(impact_descriptions).lower()
        
        if any(keyword in impact_text for keyword in high_impact_keywords):
            return "High business impact likely - similar incidents caused service disruption"
        elif any(keyword in impact_text for keyword in medium_impact_keywords):
            return "Medium business impact expected - performance degradation likely"
        else:
            return "Low to medium business impact expected"
    
    def _determine_escalation_recommendation(
        self,
        alert_data: Dict[str, Any],
        incidents: List[IncidentMatch],
        estimated_time: int
    ) -> str:
        """Determine if/when escalation should occur"""
        severity = alert_data.get("severity", "medium").lower()
        
        # Check escalation patterns from similar incidents
        escalated_count = sum(1 for i in incidents if i.escalation_path)
        escalation_rate = escalated_count / len(incidents) if incidents else 0
        
        if severity == "critical" or escalation_rate > 0.6:
            return "Immediate escalation recommended based on severity and historical patterns"
        elif severity == "high" or escalation_rate > 0.3:
            return f"Escalate if not resolved within {max(15, estimated_time // 4)} minutes"
        elif estimated_time > 120:  # 2 hours
            return "Escalate if resolution takes longer than estimated"
        else:
            return "Standard escalation procedures - escalate if no progress after 1 hour"
    
    def _generate_prevention_suggestions(self, incidents: List[IncidentMatch]) -> List[str]:
        """Generate prevention suggestions based on incident patterns"""
        if not incidents:
            return ["Monitor system health metrics", "Review recent changes"]
        
        suggestions = []
        
        # Analyze common causes (this would be enhanced with NLP)
        recent_incidents = [i for i in incidents if 
                          (datetime.now() - i.occurred_at).days <= 30]
        
        if len(recent_incidents) >= 2:
            suggestions.append("Frequent similar incidents detected - consider proactive monitoring")
        
        # Check for deployment-related patterns
        deployment_related = sum(1 for i in incidents if 
                               "deploy" in i.description.lower() or 
                               "release" in i.description.lower())
        
        if deployment_related > len(incidents) * 0.4:
            suggestions.append("Consider enhanced deployment testing and rollback procedures")
        
        # Default suggestions
        suggestions.extend([
            "Implement automated monitoring for early detection",
            "Review and update runbooks based on recent resolutions",
            "Consider infrastructure improvements to prevent recurrence"
        ])
        
        return suggestions[:5]  # Limit to top 5 suggestions
    
    def _default_recommendation(self) -> ResolutionRecommendation:
        """Return default recommendation when no historical data available"""
        return ResolutionRecommendation(
            recommended_steps=[
                "1. Verify alert details and scope",
                "2. Check system dashboards and metrics",
                "3. Review recent changes or deployments",
                "4. Analyze relevant logs and error messages",
                "5. Apply standard troubleshooting procedures",
                "6. Escalate if no resolution within 1 hour"
            ],
            estimated_resolution_time=60,
            confidence_score=0.3,
            similar_incidents_count=0,
            business_impact_assessment="Impact assessment unavailable - treat as medium priority",
            escalation_recommendation="Escalate if no progress within 1 hour",
            prevention_suggestions=[
                "Establish baseline monitoring for similar alerts",
                "Document resolution steps for future reference"
            ]
        )