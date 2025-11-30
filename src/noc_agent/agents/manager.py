"""Manager agent - orchestrates the workflow with vector database intelligence."""

from typing import Any, Dict, List, Optional
import logging

from langchain_core.messages import HumanMessage, SystemMessage

from ..core.config import settings
from ..models.alert import Alert, AlertStatus, AgentHandoff
from ..vector_store.weaviate_client import WeaviateVectorStore
from ..vector_store.incident_matcher import IncidentMatcher
from ..vector_store.routing_learner import RoutingLearner
from ..vector_store.alert_deduplicator import AlertDeduplicator
from .base import BaseAgent

logger = logging.getLogger(__name__)


class ManagerAgent(BaseAgent):
    """Manager agent that orchestrates the alert processing workflow with AI-powered deduplication and routing."""
    
    def __init__(self):
        system_prompt = """You are the Manager Agent for a Network Operations Center (NOC) alert processing system with advanced AI capabilities.

Your responsibilities:
1. Receive and assess incoming alerts with AI-powered deduplication
2. Check for similar historical incidents using vector similarity search
3. Determine processing workflow based on alert characteristics and historical patterns
4. Orchestrate handoffs between specialized agents with intelligent routing
5. Evaluate the quality of work from other agents
6. Make final decisions on alert resolution and learn from feedback

Enhanced capabilities:
- Vector-based deduplication to prevent alert storms
- Historical incident pattern matching for faster resolution
- Intelligent routing based on past successful assignments
- Automatic criticality escalation for recurring issues
- Human-in-the-loop learning from routing corrections

Available agents to coordinate:
- MetricsEvaluationAgent: Enriches alerts with additional metrics and context
- RCAAgent: Performs root cause analysis with historical incident context
- TriageAgent: Determines ownership and escalation using ML-enhanced routing
- PredictiveAnalyticsAgent: Predicts failures, forecasts capacity, detects anomalies
- BusinessImpactAssessorAgent: Quantifies financial, customer, and operational business impact
- InfrastructureCorrelationAgent: Maps dependencies, identifies cascade risks across infrastructure
- AutomationOrchestratorAgent: Orchestrates intelligent automation workflows with safety checks
- KnowledgeBaseAgent: Retrieves relevant knowledge, identifies gaps, extracts best practices
- MultiCloudAnalyzerAgent: Analyzes multi-cloud dependencies, costs, and cloud-native strategies
- CustomerImpactAnalyzerAgent: Analyzes customer impact, UX effects, retention strategies
- ResourceOptimizationAgent: Optimizes resource utilization, capacity planning, and costs

For each alert, analyze:
- Deduplication against recent similar alerts
- Historical incident patterns and resolution approaches
- Severity and urgency with business impact assessment
- Required data enrichment based on similar past cases
- Complexity of root cause analysis needed
- Appropriate triage approach using learned routing patterns

Return your decision as a structured plan with:
- deduplication_result: Whether alert is duplicate and should be suppressed
- historical_context: Similar incidents found and their resolutions
- next_agent: Which agent should handle this next
- context: Additional context for the next agent including historical insights
- priority: Processing priority (high/medium/low) adjusted by escalation logic
- reasoning: Why you chose this approach including AI insights
"""
        
        super().__init__(
            name="manager",
            model_name=settings.manager_agent_model,
            system_prompt=system_prompt
        )
        
        # Initialize vector store components
        self.vector_store = None
        self.incident_matcher = None
        self.routing_learner = None
        self.alert_deduplicator = None
        
    async def initialize_vector_components(self):
        """Initialize vector database components"""
        try:
            self.vector_store = WeaviateVectorStore()
            await self.vector_store.connect()
            
            self.incident_matcher = IncidentMatcher(self.vector_store)
            self.routing_learner = RoutingLearner(self.vector_store)
            self.alert_deduplicator = AlertDeduplicator(self.vector_store)
            
            logger.info("Vector database components initialized successfully")
        except Exception as e:
            logger.error(f"Failed to initialize vector components: {e}")
            # Continue without vector capabilities
            pass
    
    async def _process_internal(self, alert: Alert, context: Dict[str, Any]) -> Dict[str, Any]:
        """Orchestrate the alert processing workflow with vector intelligence."""
        
        # Initialize vector components if not done
        if self.vector_store is None:
            await self.initialize_vector_components()
        
        # Perform deduplication and pattern analysis
        try:
            deduplication_result = await self._perform_deduplication_analysis(alert)
        except Exception as e:
            logger.error(f"Deduplication analysis failed: {e}")
            deduplication_result = {"status": "error", "is_duplicate": False}
        
        try:
            historical_context = await self._get_historical_context(alert)
        except Exception as e:
            logger.error(f"Historical context failed: {e}")
            historical_context = {"status": "error", "similar_incidents": []}
        
        try:
            routing_prediction = await self._get_routing_prediction(alert, context)
        except Exception as e:
            logger.error(f"Routing prediction failed: {e}")
            routing_prediction = {"status": "error", "prediction": None}
        
        # Create enhanced prompt with AI insights
        alert_summary = f"""
Alert Details:
- ID: {alert.id}
- Title: {alert.title}
- Severity: {alert.severity}
- Source: {alert.source.system}/{alert.source.component}
- Description: {alert.description}
- Labels: {alert.labels}
- Status: {alert.status}

AI-Enhanced Intelligence:
{self._format_ai_insights(deduplication_result, historical_context, routing_prediction)}

Current Context: {context}

Previous Processing: {alert.agent_processing_log}
"""
        
        messages = [
            SystemMessage(content=self.system_prompt),
            HumanMessage(content=f"Analyze this alert and determine the next processing step using AI insights:\n{alert_summary}")
        ]
        
        try:
            response = await self.llm.ainvoke(messages)
        except Exception as e:
            logger.error(f"LLM invocation failed: {e}")
            # Return a safe default decision
            return {
                "next_agent": "triage", 
                "context": {"manager_assessment": "LLM failed", "error": str(e)},
                "priority": "medium",
                "reasoning": f"LLM failure, routing directly to triage: {str(e)}"
            }
        
        # Parse the response to determine next steps  
        try:
            decision = self._parse_enhanced_decision(
                response.content, 
                alert, 
                deduplication_result, 
                historical_context, 
                routing_prediction
            )
        except Exception as e:
            logger.error(f"Decision parsing failed: {e}")
            # Use fallback decision with proper workflow routing
            decision = self._parse_decision(response.content, alert)
            decision["context"].update({
                "deduplication_result": deduplication_result or {},
                "historical_context": historical_context or {},
                "routing_prediction": routing_prediction or {},
                "parsing_error": str(e)
            })
            decision["reasoning"] += f" | Enhanced parsing failed: {str(e)}"
        
        # Update alert status based on decision
        if decision["next_agent"] == "metrics_evaluation":
            alert.status = AlertStatus.EVALUATING
        elif decision["next_agent"] == "rca":
            alert.status = AlertStatus.ANALYZING
        elif decision["next_agent"] == "triage":
            alert.status = AlertStatus.TRIAGING
        elif decision["next_agent"] == "complete":
            alert.status = AlertStatus.RESOLVED
        elif decision["next_agent"] == "suppress":
            alert.status = AlertStatus.SUPPRESSED
        
        return decision
    
    def _parse_decision(self, response: str, alert: Alert) -> Dict[str, Any]:
        """Parse LLM response to extract structured decision."""
        # This would use more sophisticated parsing in production
        # For now, implement basic logic based on alert characteristics
        
        decision = {
            "next_agent": "metrics_evaluation",  # Default start
            "context": {
                "manager_assessment": response,
                "alert_complexity": self._assess_complexity(alert),
                "processing_priority": self._determine_priority(alert)
            },
            "priority": "medium",
            "reasoning": "Standard workflow starting with metrics evaluation"
        }
        
        # Log current alert state for decision making
        logger.info(
            f"Manager decision analysis: alert_id={str(alert.id)}, has_enrichment_data={bool(alert.enrichment_data)}, has_root_cause_analysis={bool(alert.root_cause_analysis)}, has_triage_result={bool(alert.triage_result)}, alert_status={alert.status}, enrichment_keys={list(alert.enrichment_data.keys()) if alert.enrichment_data else []}, rca_keys={list(alert.root_cause_analysis.keys()) if alert.root_cause_analysis else []}, triage_keys={list(alert.triage_result.keys()) if alert.triage_result else []}"
        )
        
        # Determine next agent based on alert characteristics and previous processing
        # Enhanced workflow - ensure RCA runs before Triage
        if not alert.enrichment_data:
            decision["next_agent"] = "metrics_evaluation"
            decision["reasoning"] = "Alert needs data enrichment first"
            logger.info(
                f"Manager routing decision: alert_id={str(alert.id)}, next_agent=metrics_evaluation, reasoning=No enrichment data found"
            )
        elif alert.enrichment_data and not alert.root_cause_analysis:
            decision["next_agent"] = "rca"
            decision["reasoning"] = "Run root cause analysis after metrics enrichment"
            logger.info(
                f"Manager routing decision: alert_id={str(alert.id)}, next_agent=rca, reasoning=Has enrichment data but no RCA"
            )
        elif alert.root_cause_analysis and not alert.triage_result:
            decision["next_agent"] = "triage"
            decision["reasoning"] = "RCA complete, proceeding to triage and ownership assignment"
            logger.info(
                f"Manager routing decision: alert_id={str(alert.id)}, next_agent=triage, reasoning=Has RCA but no triage result"
            )
        else:
            decision["next_agent"] = "complete"
            decision["reasoning"] = "All analysis and triage complete"
            logger.info(
                f"Manager routing decision: alert_id={str(alert.id)}, next_agent=complete, reasoning=All processing steps complete"
            )
        
        # Adjust priority based on severity
        if alert.severity in ["critical", "high"]:
            decision["priority"] = "high"
        elif alert.severity == "low":
            decision["priority"] = "low"
        
        return decision
    
    def _assess_complexity(self, alert: Alert) -> str:
        """Assess alert complexity for processing decisions."""
        factors = []
        
        if alert.severity in ["critical", "high"]:
            factors.append("high_severity")
        
        if len(alert.labels) > 5:
            factors.append("many_labels")
        
        if "database" in alert.description.lower() or "network" in alert.description.lower():
            factors.append("infrastructure_issue")
        
        if len(factors) >= 2:
            return "high"
        elif len(factors) == 1:
            return "medium"
        else:
            return "low"
    
    def _determine_priority(self, alert: Alert) -> str:
        """Determine processing priority."""
        if alert.severity == "critical":
            return "high"
        elif alert.severity == "high":
            return "medium"
        else:
            return "low"
    
    def can_handle(self, alert: Alert) -> bool:
        """Manager can handle all alerts."""
        return True
    
    async def _perform_deduplication_analysis(self, alert: Alert) -> Dict[str, Any]:
        """Perform deduplication analysis using vector similarity"""
        if self.alert_deduplicator is None:
            return {"status": "unavailable", "is_duplicate": False}
        
        try:
            alert_data = {
                "alert_id": alert.id,
                "title": alert.title,
                "description": alert.description,
                "message": alert.description,
                "severity": alert.severity,
                "source": alert.source.system,
                "affected_systems": list(alert.labels.keys()) if alert.labels else [],
                "environment": alert.labels.get("environment", "production") if alert.labels else "production"
            }
            
            result = await self.alert_deduplicator.process_alert(alert_data)
            logger.info(f"Deduplication analysis for {alert.id}: {result['is_duplicate']} duplicate, {result.get('should_suppress', False)} suppress")
            return result
            
        except Exception as e:
            logger.error(f"Error in deduplication analysis: {e}")
            return {"status": "error", "is_duplicate": False, "error": str(e)}
    
    async def _get_historical_context(self, alert: Alert) -> Dict[str, Any]:
        """Get historical incident context using vector similarity"""
        if self.incident_matcher is None:
            return {"status": "unavailable", "similar_incidents": []}
        
        try:
            alert_data = {
                "title": alert.title,
                "description": alert.description,
                "severity": alert.severity,
                "affected_systems": list(alert.labels.keys()) if alert.labels else [],
                "symptoms": alert.description  # Using description as symptoms for now
            }
            
            similar_incidents = await self.incident_matcher.find_similar_incidents(
                alert_data,
                include_recent_bias=True,
                severity_filter=None
            )
            
            # Generate resolution recommendation
            recommendation = await self.incident_matcher.generate_resolution_recommendation(
                alert_data,
                similar_incidents
            )
            
            context = {
                "status": "success",
                "similar_incidents_count": len(similar_incidents),
                "similar_incidents": [
                    {
                        "id": incident.incident_id,
                        "title": incident.title,
                        "similarity_score": incident.similarity_score,
                        "resolution_time": incident.resolution_time_minutes,
                        "business_impact": incident.business_impact
                    }
                    for incident in similar_incidents[:3]  # Top 3
                ],
                "recommendation": {
                    "estimated_resolution_time": recommendation.estimated_resolution_time,
                    "confidence_score": recommendation.confidence_score,
                    "business_impact_assessment": recommendation.business_impact_assessment,
                    "escalation_recommendation": recommendation.escalation_recommendation,
                    "recommended_steps": recommendation.recommended_steps[:3]  # Top 3 steps
                }
            }
            
            logger.info(f"Historical context for {alert.id}: {len(similar_incidents)} similar incidents found")
            return context
            
        except Exception as e:
            logger.error(f"Error getting historical context: {e}")
            return {"status": "error", "similar_incidents": [], "error": str(e)}
    
    async def _get_routing_prediction(self, alert: Alert, context: Dict[str, Any]) -> Dict[str, Any]:
        """Get intelligent routing prediction"""
        if self.routing_learner is None:
            return {"status": "unavailable", "prediction": None}
        
        try:
            alert_data = {
                "title": alert.title,
                "description": alert.description,
                "severity": alert.severity,
                "service": alert.labels.get("service", "unknown") if alert.labels else "unknown",
                "environment": alert.labels.get("environment", "production") if alert.labels else "production",
                "affected_systems": list(alert.labels.keys()) if alert.labels else [],
                "error_message": alert.description  # Using description as error message
            }
            
            # Get available engineers from context or use defaults
            available_engineers = context.get("available_engineers", ["on-call-primary", "on-call-secondary"])
            
            prediction = await self.routing_learner.predict_routing(
                alert_data,
                available_engineers
            )
            
            routing_context = {
                "status": "success", 
                "prediction": {
                    "primary_assignee": prediction.primary_assignee,
                    "secondary_options": prediction.secondary_options,
                    "confidence": prediction.confidence,
                    "reasoning": prediction.reasoning,
                    "escalation_recommended": prediction.escalation_recommended,
                    "estimated_response_time": prediction.estimated_response_time
                }
            }
            
            logger.info(f"Routing prediction for {alert.id}: {prediction.primary_assignee} (confidence: {prediction.confidence:.2f})")
            return routing_context
            
        except Exception as e:
            logger.error(f"Error getting routing prediction: {e}")
            return {"status": "error", "prediction": None, "error": str(e)}
    
    def _format_ai_insights(
        self, 
        deduplication_result: Dict[str, Any], 
        historical_context: Dict[str, Any], 
        routing_prediction: Dict[str, Any]
    ) -> str:
        """Format AI insights for the LLM prompt"""
        insights = []
        
        # Handle None values safely
        deduplication_result = deduplication_result or {}
        historical_context = historical_context or {}
        routing_prediction = routing_prediction or {}
        
        # Deduplication insights
        if deduplication_result.get("status") == "success" or "is_duplicate" in deduplication_result:
            if deduplication_result.get("is_duplicate"):
                insights.append(f"🔄 DUPLICATE ALERT: Found {deduplication_result.get('duplicate_count', 0)} similar alerts")
                if deduplication_result.get("should_suppress"):
                    insights.append("⚠️ SUPPRESSION RECOMMENDED: This alert should be suppressed to prevent noise")
                
                escalation = deduplication_result.get("escalation_decision", {})
                if escalation.get("should_escalate"):
                    insights.append(f"🚨 ESCALATION REQUIRED: {escalation.get('escalation_reason', 'Pattern detected')}")
            else:
                insights.append("✅ UNIQUE ALERT: No recent duplicates found")
        
        # Historical insights
        if historical_context.get("status") == "success":
            similar_count = historical_context.get("similar_incidents_count", 0)
            if similar_count > 0:
                insights.append(f"📚 HISTORICAL CONTEXT: {similar_count} similar incidents found")
                
                recommendation = historical_context.get("recommendation", {})
                if recommendation:
                    est_time = recommendation.get("estimated_resolution_time", 0)
                    confidence = recommendation.get("confidence_score", 0)
                    insights.append(f"⏱️ ESTIMATED RESOLUTION: {est_time} minutes (confidence: {confidence:.1%})")
                    
                    business_impact = recommendation.get("business_impact_assessment", "")
                    if business_impact:
                        insights.append(f"💼 BUSINESS IMPACT: {business_impact}")
                        
                    escalation_rec = recommendation.get("escalation_recommendation", "")
                    if "immediate" in escalation_rec.lower():
                        insights.append(f"🔺 ESCALATION: {escalation_rec}")
            else:
                insights.append("📭 NEW PATTERN: No similar historical incidents found")
        
        # Routing insights
        if routing_prediction.get("status") == "success":
            prediction = routing_prediction.get("prediction", {})
            if prediction:
                assignee = prediction.get("primary_assignee", "unknown")
                confidence = prediction.get("confidence", 0)
                insights.append(f"👤 ROUTING PREDICTION: {assignee} (confidence: {confidence:.1%})")
                
                reasoning = prediction.get("reasoning", "")
                if reasoning:
                    insights.append(f"💡 ROUTING REASONING: {reasoning}")
                
                if prediction.get("escalation_recommended"):
                    insights.append("⬆️ IMMEDIATE ESCALATION RECOMMENDED based on routing analysis")
        
        return "\n".join(f"- {insight}" for insight in insights) if insights else "- No AI insights available"
    
    def _parse_enhanced_decision(
        self, 
        response: str, 
        alert: Alert,
        deduplication_result: Dict[str, Any],
        historical_context: Dict[str, Any], 
        routing_prediction: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Parse LLM response with enhanced AI context"""
        
        # Ensure all parameters are proper dictionaries
        if deduplication_result is None:
            deduplication_result = {"status": "unavailable", "is_duplicate": False}
        if historical_context is None:
            historical_context = {"status": "unavailable", "similar_incidents": []}
        if routing_prediction is None:
            routing_prediction = {"status": "unavailable", "prediction": None}
        
        # Check if alert should be suppressed
        if deduplication_result.get("should_suppress", False):
            return {
                "next_agent": "suppress",
                "context": {
                    "manager_assessment": response,
                    "deduplication_result": deduplication_result,
                    "suppression_reason": "Duplicate alert detected by AI deduplication"
                },
                "priority": "low", 
                "reasoning": "Alert suppressed due to recent duplicates"
            }
        
        # Check for immediate escalation
        escalation_decision = deduplication_result.get("escalation_decision") or {}
        if escalation_decision.get("should_escalate", False):
            priority = "critical" if escalation_decision.get("escalation_level", 1) >= 2 else "high"
            
            return {
                "next_agent": "triage",  # Skip to triage for immediate escalation
                "context": {
                    "manager_assessment": response,
                    "deduplication_result": deduplication_result,
                    "historical_context": historical_context,
                    "routing_prediction": routing_prediction,
                    "immediate_escalation": True,
                    "escalation_reason": escalation_decision.get("escalation_reason", "AI escalation triggered")
                },
                "priority": priority,
                "reasoning": f"Immediate escalation: {escalation_decision.get('escalation_reason', 'Pattern-based escalation')}"
            }
        
        # Use base decision logic with enhancements
        base_decision = self._parse_decision(response, alert)
        
        # Ensure context exists and enhance with AI insights
        if "context" not in base_decision or base_decision["context"] is None:
            base_decision["context"] = {}
            
        base_decision["context"].update({
            "deduplication_result": deduplication_result,
            "historical_context": historical_context, 
            "routing_prediction": routing_prediction
        })
        
        # Adjust priority based on AI insights
        recommendation = historical_context.get("recommendation") or {}
        business_impact = recommendation.get("business_impact_assessment", "")
        if business_impact and business_impact.lower().find("high") != -1:
            if base_decision["priority"] == "medium":
                base_decision["priority"] = "high"
            elif base_decision["priority"] == "low":
                base_decision["priority"] = "medium"
        
        # Add AI reasoning
        try:
            ai_reasoning_parts = []
            if deduplication_result and deduplication_result.get("is_duplicate"):
                ai_reasoning_parts.append("duplicate pattern detected")
            if historical_context and historical_context.get("similar_incidents_count", 0) > 0:
                ai_reasoning_parts.append(f"{historical_context['similar_incidents_count']} similar incidents provide context")
            prediction = (routing_prediction or {}).get("prediction") or {}
            if prediction.get("confidence", 0) > 0.7:
                ai_reasoning_parts.append("high-confidence routing available")
            
            if ai_reasoning_parts and base_decision.get("reasoning"):
                base_decision["reasoning"] += f" | AI insights: {', '.join(ai_reasoning_parts)}"
        except Exception as e:
            logger.error(f"Error adding AI reasoning: {e}")
            # Continue without AI reasoning enhancement
        
        return base_decision

    def get_summary_report(self) -> str:
        """Return a single-line summary report of this agent's purpose."""
        return "🎯 Orchestrates workflow with AI-powered deduplication, historical matching, and intelligent routing"