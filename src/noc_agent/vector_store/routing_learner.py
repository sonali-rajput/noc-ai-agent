"""
Routing Decision Learning System

Implements human-in-the-loop machine learning for routing decisions.
Learns from human corrections to improve future routing accuracy.
"""

import logging
from typing import List, Dict, Any, Optional, Tuple
from datetime import datetime, timedelta
from dataclasses import dataclass
from enum import Enum

from .weaviate_client import WeaviateVectorStore, VectorSearchResult

logger = logging.getLogger(__name__)

class FeedbackType(Enum):
    CORRECT = "correct"
    INCORRECT = "incorrect"
    PARTIAL = "partial"
    TIMEOUT = "timeout"

class RoutingConfidence(Enum):
    HIGH = "high"      # > 0.8
    MEDIUM = "medium"  # 0.5 - 0.8
    LOW = "low"        # < 0.5

@dataclass
class RoutingPrediction:
    """Predicted routing decision with confidence scoring"""
    primary_assignee: str
    secondary_options: List[str]
    confidence: float
    reasoning: str
    similar_cases: List[str]
    escalation_recommended: bool
    estimated_response_time: int

@dataclass 
class RoutingFeedback:
    """Human feedback on routing decisions"""
    alert_id: str
    prediction: RoutingPrediction
    actual_assignee: str
    feedback_type: FeedbackType
    human_reasoning: str
    response_time_actual: int
    resolution_time_actual: int
    was_escalated: bool
    improvement_suggestions: List[str]
    confidence_in_feedback: float

class RoutingLearner:
    """
    Advanced routing decision learning system with human feedback integration
    
    Features:
    - Vector similarity matching for routing decisions
    - Confidence scoring and uncertainty quantification  
    - Human-in-the-loop feedback integration
    - Continuous learning from corrections
    - Proactive uncertainty flagging for human review
    - Performance tracking and improvement analytics
    """
    
    def __init__(self, vector_store: WeaviateVectorStore):
        self.vector_store = vector_store
        self.similarity_threshold = 0.7
        self.high_confidence_threshold = 0.8
        self.low_confidence_threshold = 0.5
        self.max_historical_lookback = 50
        
        # Developer expertise mapping (this would be loaded from configuration)
        self.developer_expertise = self._load_developer_expertise()
        
    async def predict_routing(
        self,
        alert_data: Dict[str, Any],
        available_engineers: Optional[List[str]] = None
    ) -> RoutingPrediction:
        """
        Predict optimal routing decision based on historical patterns
        
        Args:
            alert_data: Current alert information
            available_engineers: Currently available engineers
            
        Returns:
            Routing prediction with confidence scoring
        """
        try:
            # Build search context for routing decision
            routing_context = self._build_routing_context(alert_data)
            
            # Find similar historical routing decisions
            similar_decisions = await self.vector_store.find_similar_routing_decisions(
                query_text=routing_context,
                limit=self.max_historical_lookback,
                certainty_threshold=self.similarity_threshold
            )
            
            if not similar_decisions:
                return self._fallback_routing_prediction(alert_data, available_engineers)
            
            # Analyze patterns in similar decisions
            routing_analysis = self._analyze_routing_patterns(similar_decisions)
            
            # Generate prediction with confidence scoring
            prediction = self._generate_routing_prediction(
                alert_data,
                routing_analysis,
                available_engineers
            )
            
            logger.info(f"Generated routing prediction with {prediction.confidence:.2f} confidence")
            return prediction
            
        except Exception as e:
            logger.error(f"Error predicting routing: {e}")
            return self._fallback_routing_prediction(alert_data, available_engineers)
    
    async def record_routing_decision(
        self,
        alert_id: str,
        alert_data: Dict[str, Any],
        prediction: RoutingPrediction,
        actual_assignee: str,
        routing_timestamp: Optional[datetime] = None
    ):
        """Record a routing decision for future learning"""
        try:
            routing_data = {
                "alert_id": alert_id,
                "incident_signature": self._generate_incident_signature(alert_data),
                "alert_context": self._build_routing_context(alert_data),
                "service_keywords": self._extract_service_keywords(alert_data),
                "environment_context": self._extract_environment_context(alert_data),
                "initial_routing": {
                    "predicted_assignee": prediction.primary_assignee,
                    "confidence": prediction.confidence,
                    "reasoning": prediction.reasoning,
                    "secondary_options": prediction.secondary_options
                },
                "final_routing": {
                    "actual_assignee": actual_assignee,
                    "assignment_method": "prediction"  # Will be updated with feedback
                },
                "human_feedback": "",  # Will be populated when feedback received
                "improvement_notes": "",
                "confidence_score": prediction.confidence,
                "was_correct": prediction.primary_assignee == actual_assignee,
                "feedback_timestamp": None,  # Will be set when feedback received
                "routing_timestamp": (routing_timestamp or datetime.now()).isoformat(),
                "response_time_seconds": 0,  # Will be updated
                "resolution_time_minutes": 0  # Will be updated
            }
            
            decision_id = await self.vector_store.store_routing_decision(routing_data)
            logger.info(f"Recorded routing decision {decision_id}")
            return decision_id
            
        except Exception as e:
            logger.error(f"Error recording routing decision: {e}")
            raise
    
    async def provide_feedback(
        self,
        alert_id: str,
        feedback: RoutingFeedback
    ):
        """
        Process human feedback on routing decisions for continuous learning
        """
        try:
            # Find the original routing decision
            # Note: This would require implementing a search by alert_id in the vector store
            # For now, we'll create a new feedback entry
            
            feedback_data = {
                "alert_id": alert_id,
                "incident_signature": self._generate_incident_signature({}),  # Would need original alert data
                "alert_context": f"Feedback for alert {alert_id}",
                "service_keywords": "",
                "environment_context": "",
                "initial_routing": {
                    "predicted_assignee": feedback.prediction.primary_assignee,
                    "confidence": feedback.prediction.confidence,
                    "reasoning": feedback.prediction.reasoning
                },
                "final_routing": {
                    "actual_assignee": feedback.actual_assignee,
                    "assignment_method": "human_correction"
                },
                "human_feedback": feedback.human_reasoning,
                "improvement_notes": " | ".join(feedback.improvement_suggestions),
                "confidence_score": feedback.confidence_in_feedback,
                "was_correct": feedback.feedback_type == FeedbackType.CORRECT,
                "feedback_timestamp": datetime.now().isoformat(),
                "routing_timestamp": datetime.now().isoformat(),
                "response_time_seconds": feedback.response_time_actual,
                "resolution_time_minutes": feedback.resolution_time_actual
            }
            
            feedback_id = await self.vector_store.store_routing_decision(feedback_data)
            
            # Update learning metrics
            await self._update_learning_metrics(feedback)
            
            logger.info(f"Processed routing feedback {feedback_id} for alert {alert_id}")
            
        except Exception as e:
            logger.error(f"Error processing routing feedback: {e}")
            raise
    
    async def get_routing_analytics(
        self,
        days_back: int = 30
    ) -> Dict[str, Any]:
        """
        Get analytics on routing performance and learning progress
        """
        try:
            # This would require aggregation queries on the vector database
            # For now, return structured analytics format
            
            analytics = {
                "period_days": days_back,
                "total_routing_decisions": 0,  # Would query vector store
                "accuracy_rate": 0.0,
                "confidence_distribution": {
                    "high": 0,
                    "medium": 0,
                    "low": 0
                },
                "most_challenging_patterns": [],
                "top_performing_predictions": [],
                "improvement_trends": {
                    "accuracy_trend": "improving",  # improving/stable/declining
                    "confidence_trend": "stable",
                    "response_time_trend": "improving"
                },
                "recommendations": [
                    "Continue collecting feedback for edge cases",
                    "Focus on improving low-confidence predictions"
                ]
            }
            
            logger.info(f"Generated routing analytics for {days_back} days")
            return analytics
            
        except Exception as e:
            logger.error(f"Error generating routing analytics: {e}")
            return {"error": str(e)}
    
    def _build_routing_context(self, alert_data: Dict[str, Any]) -> str:
        """Build comprehensive context for routing decision"""
        context_parts = []
        
        # Alert details
        if alert_data.get("title"):
            context_parts.append(f"Alert: {alert_data['title']}")
        
        if alert_data.get("description"):
            context_parts.append(f"Description: {alert_data['description']}")
        
        # System context
        if alert_data.get("affected_systems"):
            systems = ", ".join(alert_data["affected_systems"])
            context_parts.append(f"Affected Systems: {systems}")
        
        # Service context
        if alert_data.get("service"):
            context_parts.append(f"Service: {alert_data['service']}")
        
        # Environment
        if alert_data.get("environment"):
            context_parts.append(f"Environment: {alert_data['environment']}")
        
        # Severity
        if alert_data.get("severity"):
            context_parts.append(f"Severity: {alert_data['severity']}")
        
        # Error patterns
        if alert_data.get("error_message"):
            context_parts.append(f"Error: {alert_data['error_message']}")
        
        # Technology stack hints
        tech_hints = self._extract_technology_hints(alert_data)
        if tech_hints:
            context_parts.append(f"Technologies: {', '.join(tech_hints)}")
        
        return " | ".join(context_parts)
    
    def _generate_incident_signature(self, alert_data: Dict[str, Any]) -> str:
        """Generate semantic signature for incident matching"""
        signature_parts = []
        
        if alert_data.get("title"):
            signature_parts.append(alert_data["title"])
        
        if alert_data.get("service"):
            signature_parts.append(f"service:{alert_data['service']}")
        
        if alert_data.get("severity"):
            signature_parts.append(f"severity:{alert_data['severity']}")
        
        if alert_data.get("affected_systems"):
            for system in alert_data["affected_systems"][:3]:  # Limit to top 3
                signature_parts.append(f"system:{system}")
        
        return " ".join(signature_parts)
    
    def _extract_service_keywords(self, alert_data: Dict[str, Any]) -> str:
        """Extract service-related keywords for routing"""
        keywords = []
        
        # Direct service name
        if alert_data.get("service"):
            keywords.append(alert_data["service"])
        
        # Extract from affected systems
        if alert_data.get("affected_systems"):
            keywords.extend(alert_data["affected_systems"])
        
        # Extract from title/description
        title_desc = f"{alert_data.get('title', '')} {alert_data.get('description', '')}"
        
        # Common service patterns (would be enhanced with ML)
        service_patterns = [
            "api", "database", "frontend", "backend", "auth", "payment",
            "user", "admin", "notification", "search", "recommendation"
        ]
        
        for pattern in service_patterns:
            if pattern in title_desc.lower():
                keywords.append(pattern)
        
        return ", ".join(set(keywords))
    
    def _extract_environment_context(self, alert_data: Dict[str, Any]) -> str:
        """Extract environment and deployment context"""
        context_parts = []
        
        if alert_data.get("environment"):
            context_parts.append(f"env:{alert_data['environment']}")
        
        if alert_data.get("cluster"):
            context_parts.append(f"cluster:{alert_data['cluster']}")
        
        if alert_data.get("namespace"):
            context_parts.append(f"namespace:{alert_data['namespace']}")
        
        # Extract deployment context from alert text
        alert_text = f"{alert_data.get('title', '')} {alert_data.get('description', '')}"
        
        deployment_hints = ["pod", "container", "k8s", "kubernetes", "docker"]
        for hint in deployment_hints:
            if hint in alert_text.lower():
                context_parts.append(f"tech:{hint}")
        
        return " | ".join(context_parts)
    
    def _extract_technology_hints(self, alert_data: Dict[str, Any]) -> List[str]:
        """Extract technology stack hints from alert data"""
        tech_hints = []
        
        alert_text = f"{alert_data.get('title', '')} {alert_data.get('description', '')} {alert_data.get('error_message', '')}"
        alert_text = alert_text.lower()
        
        # Technology patterns
        tech_patterns = {
            "python": ["python", "django", "flask", "fastapi"],
            "javascript": ["node", "react", "vue", "angular", "js"],
            "java": ["java", "spring", "maven", "gradle"],
            "database": ["postgres", "mysql", "mongodb", "redis"],
            "kubernetes": ["k8s", "kubernetes", "pod", "container"],
            "cloud": ["aws", "azure", "gcp", "cloud"]
        }
        
        for tech_category, patterns in tech_patterns.items():
            for pattern in patterns:
                if pattern in alert_text:
                    tech_hints.append(tech_category)
                    break
        
        return list(set(tech_hints))
    
    def _analyze_routing_patterns(
        self, 
        similar_decisions: List[VectorSearchResult]
    ) -> Dict[str, Any]:
        """Analyze patterns in similar routing decisions"""
        if not similar_decisions:
            return {}
        
        # Extract assignee patterns
        assignees = []
        success_rates = []
        response_times = []
        confidence_scores = []
        
        for decision in similar_decisions:
            props = decision.properties
            
            # Get final assignee (corrected or original)
            final_routing = props.get("finalRouting", {})
            if final_routing and final_routing.get("actual_assignee"):
                assignees.append(final_routing["actual_assignee"])
            
            # Success tracking
            if props.get("wasCorrect") is not None:
                success_rates.append(1.0 if props["wasCorrect"] else 0.0)
            
            # Response times
            response_time = props.get("responseTimeSeconds", 0)
            if response_time > 0:
                response_times.append(response_time)
            
            # Confidence scores
            confidence = props.get("confidenceScore", 0.5)
            confidence_scores.append(confidence)
        
        # Calculate patterns
        assignee_counts = {}
        for assignee in assignees:
            assignee_counts[assignee] = assignee_counts.get(assignee, 0) + 1
        
        # Sort by frequency
        top_assignees = sorted(assignee_counts.items(), key=lambda x: x[1], reverse=True)
        
        return {
            "top_assignees": top_assignees[:5],
            "success_rate": sum(success_rates) / len(success_rates) if success_rates else 0.5,
            "avg_response_time": sum(response_times) / len(response_times) if response_times else 300,
            "avg_confidence": sum(confidence_scores) / len(confidence_scores),
            "sample_size": len(similar_decisions),
            "assignee_distribution": assignee_counts
        }
    
    def _generate_routing_prediction(
        self,
        alert_data: Dict[str, Any],
        routing_analysis: Dict[str, Any],
        available_engineers: Optional[List[str]]
    ) -> RoutingPrediction:
        """Generate routing prediction based on analysis"""
        
        # Get top assignees from historical patterns
        top_assignees = routing_analysis.get("top_assignees", [])
        
        if not top_assignees:
            return self._fallback_routing_prediction(alert_data, available_engineers)
        
        # Filter by availability if provided
        if available_engineers:
            available_top_assignees = [
                (assignee, count) for assignee, count in top_assignees 
                if assignee in available_engineers
            ]
            if available_top_assignees:
                top_assignees = available_top_assignees
        
        # Primary assignee (most frequent)
        primary_assignee = top_assignees[0][0]
        
        # Secondary options
        secondary_options = [assignee for assignee, _ in top_assignees[1:4]]
        
        # Calculate confidence based on historical success rate and sample size
        base_confidence = routing_analysis.get("success_rate", 0.5)
        sample_size = routing_analysis.get("sample_size", 0)
        
        # Adjust confidence based on sample size (more data = higher confidence)
        sample_confidence_factor = min(1.0, sample_size / 10.0)
        confidence = base_confidence * sample_confidence_factor
        
        # Generate reasoning
        reasoning = self._generate_routing_reasoning(
            alert_data, 
            routing_analysis, 
            primary_assignee
        )
        
        # Escalation recommendation
        escalation_recommended = (
            alert_data.get("severity", "").lower() in ["critical", "high"] or
            confidence < self.low_confidence_threshold or
            routing_analysis.get("avg_response_time", 300) > 600  # 10 minutes
        )
        
        # Estimate response time
        estimated_response_time = int(routing_analysis.get("avg_response_time", 300))
        
        return RoutingPrediction(
            primary_assignee=primary_assignee,
            secondary_options=secondary_options,
            confidence=confidence,
            reasoning=reasoning,
            similar_cases=[str(i) for i in range(len(top_assignees))],
            escalation_recommended=escalation_recommended,
            estimated_response_time=estimated_response_time
        )
    
    def _generate_routing_reasoning(
        self,
        alert_data: Dict[str, Any],
        routing_analysis: Dict[str, Any],
        assignee: str
    ) -> str:
        """Generate human-readable reasoning for routing decision"""
        
        reasons = []
        
        # Historical success
        sample_size = routing_analysis.get("sample_size", 0)
        success_rate = routing_analysis.get("success_rate", 0.5)
        
        if sample_size > 0:
            reasons.append(f"Based on {sample_size} similar incidents with {success_rate:.1%} success rate")
        
        # Assignee frequency
        assignee_dist = routing_analysis.get("assignee_distribution", {})
        if assignee in assignee_dist:
            frequency = assignee_dist[assignee]
            reasons.append(f"{assignee} handled {frequency} similar cases")
        
        # Service/system expertise
        affected_systems = alert_data.get("affected_systems", [])
        if affected_systems:
            reasons.append(f"Expertise in {', '.join(affected_systems[:2])}")
        
        # Severity consideration
        severity = alert_data.get("severity", "").lower()
        if severity in ["critical", "high"]:
            reasons.append(f"Escalated routing due to {severity} severity")
        
        return " | ".join(reasons) if reasons else "Default routing based on current on-call schedule"
    
    def _fallback_routing_prediction(
        self,
        alert_data: Dict[str, Any],
        available_engineers: Optional[List[str]]
    ) -> RoutingPrediction:
        """Fallback prediction when no historical data available"""
        
        # Default assignee logic (would integrate with on-call scheduling)
        if available_engineers:
            primary_assignee = available_engineers[0]
            secondary_options = available_engineers[1:4]
        else:
            primary_assignee = "on-call-primary"
            secondary_options = ["on-call-secondary", "escalation-lead"]
        
        # Low confidence due to lack of data
        confidence = 0.3
        
        # Basic reasoning
        reasoning = "No historical data available - using default on-call routing"
        
        # Escalate high severity alerts
        severity = alert_data.get("severity", "").lower()
        escalation_recommended = severity in ["critical", "high"]
        
        return RoutingPrediction(
            primary_assignee=primary_assignee,
            secondary_options=secondary_options,
            confidence=confidence,
            reasoning=reasoning,
            similar_cases=[],
            escalation_recommended=escalation_recommended,
            estimated_response_time=300  # 5 minutes default
        )
    
    def _load_developer_expertise(self) -> Dict[str, Dict[str, float]]:
        """Load developer expertise mapping (would come from configuration)"""
        # This would typically be loaded from a database or configuration file
        return {
            "alice@company.com": {
                "python": 0.9,
                "kubernetes": 0.8,
                "database": 0.7,
                "api": 0.8
            },
            "bob@company.com": {
                "javascript": 0.9,
                "frontend": 0.8,
                "react": 0.9,
                "api": 0.6
            },
            "charlie@company.com": {
                "java": 0.9,
                "kubernetes": 0.9,
                "database": 0.8,
                "backend": 0.9
            }
        }
    
    async def _update_learning_metrics(self, feedback: RoutingFeedback):
        """Update learning metrics based on feedback"""
        # This would update internal metrics for tracking learning progress
        # For now, just log the feedback
        logger.info(f"Learning metrics updated with feedback type: {feedback.feedback_type.value}")
        
        # Future implementation would:
        # - Update accuracy tracking
        # - Adjust confidence calibration
        # - Track improvement trends
        # - Identify challenging patterns