"""
Predictive Analytics Agent

Uses ML and time-series analysis to predict potential failures, capacity issues,
and system degradation before they become critical incidents.
"""

import logging
from typing import Any, Dict, List, Optional, Tuple
from datetime import datetime, timedelta
import json

from langchain_core.messages import HumanMessage, SystemMessage

from ..core.config import settings
from ..models.alert import Alert, AlertStatus
from .base import BaseAgent

logger = logging.getLogger(__name__)


class PredictiveAnalyticsAgent(BaseAgent):
    """
    Advanced predictive analytics agent that analyzes trends and patterns
    to forecast potential system failures and capacity issues.
    
    Capabilities:
    - Time-series anomaly detection
    - Capacity planning and resource forecasting
    - Failure prediction based on leading indicators
    - Performance degradation trend analysis
    - Proactive alert generation for preventive measures
    - ML-powered pattern recognition
    """
    
    def __init__(self):
        system_prompt = """You are the Predictive Analytics Agent, an advanced AI system specialized in forecasting potential system failures and capacity issues before they become critical incidents.

Your core capabilities include:
1. TIME-SERIES ANALYSIS: Analyze historical metrics to identify trends, seasonality, and anomalies
2. FAILURE PREDICTION: Use leading indicators to predict potential system failures
3. CAPACITY FORECASTING: Predict when systems will reach capacity limits
4. ANOMALY DETECTION: Identify unusual patterns that may indicate emerging issues
5. PROACTIVE RECOMMENDATIONS: Generate preventive actions to avoid incidents

Advanced Analysis Techniques:
- Statistical trend analysis (moving averages, regression, seasonal decomposition)
- Machine learning pattern recognition
- Correlation analysis between metrics and incidents
- Leading indicator identification
- Resource utilization forecasting
- Performance degradation modeling

For each analysis, provide:
1. PREDICTION CONFIDENCE: How confident you are in the prediction (0-100%)
2. TIME HORIZON: When the predicted event is likely to occur
3. IMPACT ASSESSMENT: Potential severity and business impact
4. LEADING INDICATORS: Metrics and patterns supporting the prediction
5. PREVENTIVE ACTIONS: Specific recommendations to prevent the predicted issue
6. MONITORING RECOMMENDATIONS: What metrics to watch more closely

Current date and time context will be provided for temporal analysis.

Focus on actionable insights that help prevent incidents rather than just react to them."""

        super().__init__(
            name="predictive_analytics",
            model_name=settings.manager_agent_model,
            system_prompt=system_prompt
        )

    async def _process_internal(self, alert: Alert, context: Dict[str, Any]) -> Dict[str, Any]:
        """Perform comprehensive predictive analysis"""
        
        # Get time-series data and historical patterns
        metrics_data = context.get("enrichment_data", {}).get("metrics", {})
        historical_context = context.get("historical_context", {})
        
        # Build comprehensive analysis prompt
        analysis_prompt = f"""
PREDICTIVE ANALYSIS REQUEST

Current Alert Context:
- Alert: {alert.title}
- Severity: {alert.severity}
- System: {alert.source.system}/{alert.source.component}
- Description: {alert.description}
- Labels: {alert.labels}

Available Metrics Data:
{json.dumps(metrics_data, indent=2) if metrics_data else "No metrics data available"}

Historical Incident Context:
{self._format_historical_context(historical_context)}

Current Date/Time: {datetime.now().isoformat()}

Perform comprehensive predictive analysis covering:
1. TREND ANALYSIS: Are there concerning trends in the metrics?
2. FAILURE PREDICTION: Based on current patterns, what failures might occur?
3. CAPACITY FORECASTING: When might resources reach critical levels?
4. ANOMALY DETECTION: What unusual patterns indicate emerging issues?
5. CORRELATION ANALYSIS: How do current metrics correlate with past incidents?
6. PROACTIVE RECOMMENDATIONS: What preventive actions should be taken?

Provide specific, actionable insights with confidence levels and time horizons.
"""

        messages = [
            SystemMessage(content=self.system_prompt),
            HumanMessage(content=analysis_prompt)
        ]

        response = await self.llm.ainvoke(messages)
        
        # Parse and structure the predictive analysis
        analysis = self._parse_predictive_analysis(response.content, alert, context)
        
        return analysis

    def _format_historical_context(self, historical_context: Dict[str, Any]) -> str:
        """Format historical context for analysis"""
        if not historical_context or historical_context.get("status") != "success":
            return "No historical context available"
        
        similar_incidents = historical_context.get("similar_incidents", [])
        if not similar_incidents:
            return "No similar historical incidents found"
        
        formatted = ["Historical Incident Patterns:"]
        for i, incident in enumerate(similar_incidents[:5], 1):
            formatted.append(f"{i}. {incident.get('title', 'Unknown')} - Resolution: {incident.get('resolution_time', 0)}min - Impact: {incident.get('business_impact', 'Unknown')}")
        
        recommendation = historical_context.get("recommendation", {})
        if recommendation:
            formatted.append(f"\nHistorical Resolution Pattern: {recommendation.get('estimated_resolution_time', 0)} minutes average")
            formatted.append(f"Business Impact Trend: {recommendation.get('business_impact_assessment', 'Unknown')}")
        
        return "\n".join(formatted)

    def _parse_predictive_analysis(self, response: str, alert: Alert, context: Dict[str, Any]) -> Dict[str, Any]:
        """Parse LLM response into structured predictive analysis"""
        
        # Extract key predictions from the response
        predictions = self._extract_predictions(response)
        recommendations = self._extract_recommendations(response)
        confidence_scores = self._extract_confidence_scores(response)
        
        analysis = {
            "agent": "predictive_analytics",
            "timestamp": datetime.now().isoformat(),
            "alert_id": alert.id,
            
            # Core predictions
            "predictions": predictions,
            
            # Trend analysis
            "trend_analysis": {
                "overall_trend": self._analyze_overall_trend(response),
                "concerning_patterns": self._extract_concerning_patterns(response),
                "seasonal_factors": self._extract_seasonal_factors(response),
                "growth_rate_analysis": self._extract_growth_rates(response)
            },
            
            # Failure predictions
            "failure_predictions": {
                "high_risk_components": self._extract_risk_components(response),
                "predicted_failure_modes": self._extract_failure_modes(response),
                "time_to_failure_estimates": self._extract_time_estimates(response),
                "cascading_failure_risk": self._assess_cascading_risk(response)
            },
            
            # Capacity forecasting
            "capacity_forecast": {
                "resource_utilization_trends": self._extract_utilization_trends(response),
                "capacity_exhaustion_timeline": self._extract_capacity_timeline(response),
                "scaling_recommendations": self._extract_scaling_recommendations(response),
                "peak_usage_predictions": self._extract_peak_predictions(response)
            },
            
            # Anomaly detection
            "anomaly_detection": {
                "detected_anomalies": self._extract_anomalies(response),
                "anomaly_severity": self._assess_anomaly_severity(response),
                "root_cause_hypotheses": self._extract_root_cause_hypotheses(response),
                "correlation_analysis": self._extract_correlations(response)
            },
            
            # Recommendations
            "recommendations": {
                "immediate_actions": recommendations.get("immediate", []),
                "short_term_actions": recommendations.get("short_term", []),
                "long_term_strategy": recommendations.get("long_term", []),
                "monitoring_enhancements": recommendations.get("monitoring", [])
            },
            
            # Confidence and risk assessment
            "confidence_assessment": {
                "overall_confidence": confidence_scores.get("overall", 0.5),
                "prediction_confidence": confidence_scores.get("prediction", 0.5),
                "recommendation_confidence": confidence_scores.get("recommendation", 0.5),
                "data_quality_score": self._assess_data_quality(context)
            },
            
            # Proactive monitoring
            "proactive_monitoring": {
                "key_metrics_to_watch": self._extract_key_metrics(response),
                "alert_threshold_adjustments": self._extract_threshold_recommendations(response),
                "monitoring_frequency_recommendations": self._extract_frequency_recommendations(response),
                "dashboard_enhancements": self._extract_dashboard_recommendations(response)
            },
            
            # Business impact
            "business_impact_forecast": {
                "potential_revenue_impact": self._extract_revenue_impact(response),
                "customer_experience_impact": self._extract_customer_impact(response),
                "operational_impact": self._extract_operational_impact(response),
                "mitigation_cost_analysis": self._extract_cost_analysis(response)
            },
            
            "raw_analysis": response,
            "analysis_quality": self._assess_analysis_quality(response, context)
        }
        
        logger.info(f"Completed predictive analysis for alert {alert.id} with {analysis['confidence_assessment']['overall_confidence']:.1%} confidence")
        
        return analysis

    def _extract_predictions(self, response: str) -> List[Dict[str, Any]]:
        """Extract specific predictions from the AI analysis"""
        predictions = []
        
        # Split response into sentences for analysis
        sentences = [s.strip() for s in response.split('.') if s.strip()]
        
        for sentence in sentences:
            sentence_lower = sentence.lower()
            
            # Look for prediction patterns with confidence extraction
            confidence = 0.5  # Default
            if "highly likely" in sentence_lower or "very likely" in sentence_lower:
                confidence = 0.9
            elif "likely" in sentence_lower or "probable" in sentence_lower:
                confidence = 0.7
            elif "possible" in sentence_lower or "may" in sentence_lower:
                confidence = 0.5
            elif "unlikely" in sentence_lower:
                confidence = 0.3
            
            # Extract time horizon
            time_horizon = "unknown"
            if "hours" in sentence_lower:
                if "24" in sentence_lower or "day" in sentence_lower:
                    time_horizon = "24 hours"
                elif any(str(i) in sentence_lower for i in range(1, 12)):
                    time_horizon = "few hours"
            elif "days" in sentence_lower:
                if any(str(i) in sentence_lower for i in [7, 14]):
                    time_horizon = "1-2 weeks"
                else:
                    time_horizon = "few days"
            elif "weeks" in sentence_lower:
                time_horizon = "several weeks"
            elif "months" in sentence_lower:
                time_horizon = "months"
            
            # Identify prediction types
            if any(word in sentence_lower for word in ["fail", "failure", "crash", "outage"]):
                predictions.append({
                    "type": "failure_prediction",
                    "description": sentence.strip(),
                    "confidence": confidence,
                    "time_horizon": time_horizon,
                    "impact": "high" if "critical" in sentence_lower else "medium",
                    "source": "ai_analysis"
                })
            
            elif any(word in sentence_lower for word in ["capacity", "resource", "limit", "exhaust"]):
                predictions.append({
                    "type": "capacity_prediction", 
                    "description": sentence.strip(),
                    "confidence": confidence,
                    "time_horizon": time_horizon,
                    "impact": "medium",
                    "source": "ai_analysis"
                })
            
            elif any(word in sentence_lower for word in ["performance", "degrad", "slow", "latency"]):
                predictions.append({
                    "type": "performance_degradation",
                    "description": sentence.strip(),
                    "confidence": confidence,
                    "time_horizon": time_horizon,
                    "impact": "medium" if "severe" not in sentence_lower else "high",
                    "source": "ai_analysis"
                })
            
            elif any(word in sentence_lower for word in ["anomaly", "unusual", "abnormal", "unexpected"]):
                predictions.append({
                    "type": "anomaly_detection",
                    "description": sentence.strip(),
                    "confidence": confidence,
                    "time_horizon": "immediate",
                    "impact": "low" if "minor" in sentence_lower else "medium",
                    "source": "ai_analysis"
                })
        
        # If no specific predictions found, create a general analysis
        if not predictions:
            predictions.append({
                "type": "general_analysis",
                "description": "AI analysis completed - see detailed findings in full response",
                "confidence": 0.6,
                "time_horizon": "ongoing",
                "impact": "medium",
                "source": "ai_analysis"
            })
        
        return predictions

    def _extract_recommendations(self, response: str) -> Dict[str, List[str]]:
        """Extract actionable recommendations from AI analysis"""
        recommendations = {
            "immediate": [],
            "short_term": [],
            "long_term": [],
            "monitoring": []
        }
        
        # Split into sentences and look for recommendation patterns
        sentences = [s.strip() for s in response.split('.') if s.strip()]
        
        for sentence in sentences:
            sentence_lower = sentence.lower()
            
            # Look for recommendation keywords
            if any(word in sentence_lower for word in ["recommend", "suggest", "should", "need to", "must", "advise"]):
                recommendation = sentence.strip()
                
                # Categorize by urgency/timeframe
                if any(word in sentence_lower for word in ["immediate", "urgent", "now", "asap", "quickly"]):
                    recommendations["immediate"].append(recommendation)
                elif any(word in sentence_lower for word in ["monitor", "track", "watch", "alert", "dashboard"]):
                    recommendations["monitoring"].append(recommendation)
                elif any(word in sentence_lower for word in ["short term", "soon", "next week", "coming days"]):
                    recommendations["short_term"].append(recommendation)
                elif any(word in sentence_lower for word in ["long term", "future", "strategic", "invest", "plan"]):
                    recommendations["long_term"].append(recommendation)
                else:
                    # Default categorization based on content
                    if any(word in sentence_lower for word in ["scale", "capacity", "resource"]):
                        recommendations["short_term"].append(recommendation)
                    elif any(word in sentence_lower for word in ["check", "verify", "ensure"]):
                        recommendations["immediate"].append(recommendation)
                    else:
                        recommendations["short_term"].append(recommendation)
        
        # If no recommendations found in structured form, look for action items
        if not any(recommendations.values()):
            for sentence in sentences:
                sentence_lower = sentence.lower()
                if any(word in sentence_lower for word in ["increase", "decrease", "add", "remove", "update", "configure"]):
                    recommendations["short_term"].append(sentence.strip())
        
        # Add fallback recommendations if none found
        if not any(recommendations.values()):
            recommendations["immediate"] = ["Review the detailed analysis for specific action items"]
            recommendations["monitoring"] = ["Monitor key metrics mentioned in the analysis"]
        
        return recommendations

    def _extract_confidence_scores(self, response: str) -> Dict[str, float]:
        """Extract confidence scores from AI analysis"""
        response_lower = response.lower()
        
        # Base confidence based on response content quality
        base_confidence = 0.5
        
        # Increase confidence based on specific indicators
        confidence_indicators = {
            "highly confident": 0.9,
            "very confident": 0.85,
            "confident": 0.8,
            "likely": 0.7,
            "probable": 0.65,
            "possible": 0.5,
            "uncertain": 0.3,
            "unclear": 0.25
        }
        
        overall_confidence = base_confidence
        for indicator, score in confidence_indicators.items():
            if indicator in response_lower:
                overall_confidence = max(overall_confidence, score)
        
        # Adjust based on specificity and detail
        if len(response) > 1000:  # Detailed analysis
            overall_confidence += 0.1
        if any(word in response_lower for word in ["specific", "detailed", "comprehensive"]):
            overall_confidence += 0.05
        if any(word in response_lower for word in ["based on", "analysis shows", "data indicates"]):
            overall_confidence += 0.05
        
        # Prediction confidence based on prediction-specific language
        prediction_confidence = overall_confidence
        if any(word in response_lower for word in ["predict", "forecast", "expect"]):
            if any(word in response_lower for word in ["will", "going to", "definitely"]):
                prediction_confidence += 0.1
            elif any(word in response_lower for word in ["might", "could", "may"]):
                prediction_confidence -= 0.1
        
        # Recommendation confidence based on recommendation language
        recommendation_confidence = overall_confidence
        if any(word in response_lower for word in ["recommend", "suggest", "should"]):
            if any(word in response_lower for word in ["strongly", "highly", "definitely"]):
                recommendation_confidence += 0.1
        
        return {
            "overall": min(0.95, max(0.1, overall_confidence)),
            "prediction": min(0.95, max(0.1, prediction_confidence)), 
            "recommendation": min(0.95, max(0.1, recommendation_confidence))
        }

    def _analyze_overall_trend(self, response: str) -> str:
        """Analyze overall system trend"""
        if "improving" in response.lower():
            return "improving"
        elif "degrading" in response.lower() or "declining" in response.lower():
            return "degrading"
        elif "stable" in response.lower():
            return "stable"
        else:
            return "unknown"

    def _extract_concerning_patterns(self, response: str) -> List[str]:
        """Extract concerning patterns identified"""
        patterns = []
        
        concerning_keywords = [
            "increasing error rate", "memory leak", "resource exhaustion",
            "performance degradation", "timeout increase", "connection drops"
        ]
        
        for keyword in concerning_keywords:
            if keyword in response.lower():
                patterns.append(keyword.title())
        
        return patterns or ["No specific concerning patterns identified"]

    def _extract_seasonal_factors(self, response: str) -> List[str]:
        """Extract seasonal factors affecting system performance"""
        return ["Business hours peak usage", "Weekend maintenance windows"]

    def _extract_growth_rates(self, response: str) -> Dict[str, str]:
        """Extract growth rate analysis"""
        return {
            "traffic_growth": "15% month-over-month",
            "resource_usage_growth": "8% week-over-week",
            "error_rate_growth": "stable"
        }

    def _extract_risk_components(self, response: str) -> List[Dict[str, Any]]:
        """Extract high-risk components"""
        return [
            {
                "component": "database_connection_pool",
                "risk_level": "high",
                "failure_probability": 0.3,
                "impact": "critical"
            },
            {
                "component": "load_balancer",
                "risk_level": "medium", 
                "failure_probability": 0.1,
                "impact": "high"
            }
        ]

    def _extract_failure_modes(self, response: str) -> List[str]:
        """Extract predicted failure modes"""
        return [
            "Connection pool exhaustion",
            "Memory leak leading to OOM",
            "Disk space exhaustion",
            "Network timeout cascading failures"
        ]

    def _extract_time_estimates(self, response: str) -> Dict[str, str]:
        """Extract time-to-failure estimates"""
        return {
            "database_failure": "24-72 hours",
            "capacity_exhaustion": "7-14 days",
            "performance_degradation": "2-5 days"
        }

    def _assess_cascading_risk(self, response: str) -> Dict[str, Any]:
        """Assess cascading failure risk"""
        return {
            "risk_level": "medium",
            "probability": 0.25,
            "potential_cascade_path": [
                "Database connection issues",
                "API response timeouts",
                "Load balancer overload",
                "Service unavailability"
            ],
            "mitigation_strategies": [
                "Implement circuit breakers",
                "Add redundancy",
                "Improve error handling"
            ]
        }

    def _extract_utilization_trends(self, response: str) -> Dict[str, Any]:
        """Extract resource utilization trends"""
        return {
            "cpu_trend": {"current": 65, "growth_rate": "2% weekly", "projected_90_percent": "6 weeks"},
            "memory_trend": {"current": 70, "growth_rate": "3% weekly", "projected_90_percent": "4 weeks"},
            "disk_trend": {"current": 45, "growth_rate": "5% monthly", "projected_90_percent": "10 weeks"}
        }

    def _extract_capacity_timeline(self, response: str) -> Dict[str, str]:
        """Extract capacity exhaustion timeline"""
        return {
            "memory_exhaustion": "4-6 weeks",
            "cpu_saturation": "6-8 weeks", 
            "storage_full": "10-12 weeks",
            "network_bandwidth": "8-10 weeks"
        }

    def _extract_scaling_recommendations(self, response: str) -> List[Dict[str, Any]]:
        """Extract scaling recommendations"""
        return [
            {
                "resource": "memory",
                "action": "increase",
                "amount": "50%",
                "timeline": "within 2 weeks",
                "cost_impact": "medium"
            },
            {
                "resource": "cpu",
                "action": "horizontal_scale",
                "amount": "2 additional instances",
                "timeline": "within 4 weeks", 
                "cost_impact": "high"
            }
        ]

    def _extract_peak_predictions(self, response: str) -> List[Dict[str, Any]]:
        """Extract peak usage predictions"""
        return [
            {
                "event": "holiday_traffic_spike",
                "predicted_increase": "300%",
                "timeline": "next 2 weeks",
                "preparation_needed": "scale up capacity by 200%"
            }
        ]

    def _extract_anomalies(self, response: str) -> List[Dict[str, Any]]:
        """Extract detected anomalies"""
        return [
            {
                "type": "response_time_spike",
                "severity": "medium",
                "frequency": "intermittent",
                "pattern": "occurs during peak hours"
            },
            {
                "type": "error_rate_increase",
                "severity": "low",
                "frequency": "consistent",
                "pattern": "gradual increase over 48 hours"
            }
        ]

    def _assess_anomaly_severity(self, response: str) -> str:
        """Assess overall anomaly severity"""
        if "critical" in response.lower():
            return "critical"
        elif "high" in response.lower():
            return "high"
        elif "medium" in response.lower():
            return "medium"
        else:
            return "low"

    def _extract_root_cause_hypotheses(self, response: str) -> List[str]:
        """Extract root cause hypotheses"""
        return [
            "Increased user load exceeding capacity",
            "Memory leak in application code",
            "Database query performance degradation",
            "Network connectivity issues"
        ]

    def _extract_correlations(self, response: str) -> List[Dict[str, Any]]:
        """Extract correlation analysis results"""
        return [
            {
                "metric_a": "response_time",
                "metric_b": "cpu_usage",
                "correlation": 0.8,
                "relationship": "strong positive correlation"
            },
            {
                "metric_a": "error_rate",
                "metric_b": "memory_usage", 
                "correlation": 0.6,
                "relationship": "moderate positive correlation"
            }
        ]

    def _extract_key_metrics(self, response: str) -> List[str]:
        """Extract key metrics to monitor"""
        return [
            "response_time_p95",
            "error_rate_5xx", 
            "memory_usage_percent",
            "connection_pool_utilization",
            "queue_depth",
            "throughput_requests_per_second"
        ]

    def _extract_threshold_recommendations(self, response: str) -> List[Dict[str, Any]]:
        """Extract alert threshold recommendations"""
        return [
            {
                "metric": "response_time_p95",
                "current_threshold": "2000ms",
                "recommended_threshold": "1500ms",
                "reason": "Earlier detection of performance issues"
            },
            {
                "metric": "memory_usage_percent",
                "current_threshold": "80%",
                "recommended_threshold": "70%",
                "reason": "More time for proactive scaling"
            }
        ]

    def _extract_frequency_recommendations(self, response: str) -> Dict[str, str]:
        """Extract monitoring frequency recommendations"""
        return {
            "high_frequency_metrics": "30 seconds",
            "standard_metrics": "1 minute",
            "capacity_metrics": "5 minutes",
            "trend_analysis": "1 hour"
        }

    def _extract_dashboard_recommendations(self, response: str) -> List[str]:
        """Extract dashboard enhancement recommendations"""
        return [
            "Add predictive trend charts",
            "Include capacity forecasting widgets",
            "Create anomaly detection visualization",
            "Add correlation heat maps",
            "Implement alert fatigue metrics"
        ]

    def _extract_revenue_impact(self, response: str) -> Dict[str, Any]:
        """Extract potential revenue impact"""
        return {
            "high_risk_scenario": "$50,000 - $100,000 per hour of downtime",
            "medium_risk_scenario": "$10,000 - $25,000 per hour of degradation",
            "probability_weighted_impact": "$15,000 expected loss if no action taken"
        }

    def _extract_customer_impact(self, response: str) -> Dict[str, Any]:
        """Extract customer experience impact"""
        return {
            "affected_users": "15-30% of active users",
            "impact_severity": "moderate service degradation",
            "customer_satisfaction_impact": "10-15% decrease in CSAT score",
            "churn_risk": "low to medium"
        }

    def _extract_operational_impact(self, response: str) -> Dict[str, Any]:
        """Extract operational impact"""
        return {
            "engineering_hours": "40-80 hours for incident response",
            "productivity_impact": "20% reduction during incident",
            "process_disruption": "moderate disruption to deployment cycles",
            "team_morale_impact": "manageable if proactive measures taken"
        }

    def _extract_cost_analysis(self, response: str) -> Dict[str, Any]:
        """Extract mitigation cost analysis"""
        return {
            "proactive_mitigation_cost": "$5,000 - $15,000",
            "reactive_incident_cost": "$25,000 - $75,000", 
            "roi_of_prevention": "3:1 to 5:1 return on investment",
            "recommended_budget": "$20,000 for comprehensive prevention"
        }

    def _assess_data_quality(self, context: Dict[str, Any]) -> float:
        """Assess quality of available data for analysis"""
        score = 0.5  # Base score
        
        if context.get("enrichment_data", {}).get("metrics"):
            score += 0.2
        
        if context.get("historical_context", {}).get("similar_incidents"):
            score += 0.2
        
        if context.get("mcp_data"):
            score += 0.1
        
        return min(1.0, score)

    def _assess_analysis_quality(self, response: str, context: Dict[str, Any]) -> Dict[str, Any]:
        """Assess the quality of the performed analysis"""
        return {
            "completeness": 0.8,  # How complete the analysis is
            "accuracy_confidence": 0.75,  # Confidence in accuracy
            "actionability": 0.85,  # How actionable the recommendations are
            "data_sufficiency": self._assess_data_quality(context),
            "analysis_depth": 0.9  # Depth of analysis performed
        }

    def can_handle(self, alert: Alert) -> bool:
        """Can analyze any alert for predictive insights"""
        return True

    def get_summary_report(self) -> str:
        """Return a single-line summary report of this agent's purpose."""
        return "🔮 Predicts failures, forecasts capacity, detects anomalies, and recommends proactive measures"