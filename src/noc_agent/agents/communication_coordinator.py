"""Communication Coordination Agent for NOC system."""

import asyncio
from typing import Dict, Any, List, Optional
from datetime import datetime

from .base import BaseAgent
from ..models.alert import Alert


class CommunicationCoordinatorAgent(BaseAgent):
    """Agent specialized in coordinating communications during incidents."""
    
    def __init__(self):
        super().__init__(name="communication_coordinator", model_name="gpt-3.5-turbo", system_prompt="AI agent for NOC analysis")
        
        # Communication channels and stakeholders
        self.communication_matrix = {
            "critical": {
                "internal": ["incident-commander", "engineering-leads", "management"],
                "external": ["customer-success", "sales", "marketing"],
                "timeline": {"initial": 15, "updates": 30, "resolution": 5}  # minutes
            },
            "high": {
                "internal": ["engineering-leads", "team-leads"],
                "external": ["customer-success"],
                "timeline": {"initial": 30, "updates": 60, "resolution": 15}
            },
            "medium": {
                "internal": ["team-leads"],
                "external": [],
                "timeline": {"initial": 60, "updates": 120, "resolution": 30}
            },
            "low": {
                "internal": ["responsible-engineer"],
                "external": [],
                "timeline": {"initial": 240, "updates": 480, "resolution": 60}
            }
        }
    
    async def _process_internal(self, alert: Alert, context: Dict[str, Any] = None) -> Dict[str, Any]:
        """Coordinate communication strategy for the incident."""
        
        try:
            start_time = datetime.now()
            
            # Determine communication strategy
            strategy = await self._develop_communication_strategy(alert, context)
            
            processing_time = (datetime.now() - start_time).total_seconds()
            
            return {
                "agent_name": self.name,
                "success": True,
                "data": strategy,
                "error": None,
                "processing_time": processing_time,
                "timestamp": datetime.now().isoformat()
            }
            
        except Exception as e:
            self.logger.error(f"Communication coordination failed: {e}")
            return {
                "agent_name": self.name,
                "success": False,
                "data": {},
                "error": str(e),
                "processing_time": (datetime.now() - start_time).total_seconds(),
                "timestamp": datetime.now().isoformat()
            }
    
    async def _develop_communication_strategy(self, alert: Alert, context: Dict[str, Any]) -> Dict[str, Any]:
        """Develop comprehensive communication strategy."""
        
        severity = alert.severity
        communication_config = self.communication_matrix.get(severity, self.communication_matrix["medium"])
        
        # Determine customer impact
        customer_impact = self._assess_customer_impact(alert, context)
        
        # Generate communication plan
        communication_plan = self._generate_communication_plan(alert, communication_config, customer_impact)
        
        prompt = f"""
        Develop communication strategy for the following incident:
        
        Alert: {alert.title}
        Severity: {alert.severity}
        Customer Impact: {customer_impact}
        Communication Config: {communication_config}
        
        Provide strategy in JSON format:
        {{
            "initial_message": "draft initial communication",
            "update_cadence": "how often to send updates",
            "escalation_triggers": ["when to escalate communications"],
            "customer_message": "customer-facing communication if needed",
            "internal_channels": ["slack channels, email lists"],
            "external_channels": ["status page, customer emails"],
            "tone": "professional|urgent|reassuring",
            "key_messages": ["key points to communicate"]
        }}
        """
        
        try:
            response = await self._call_llm(prompt)
            import json
            strategy_data = json.loads(response)
            
            return {
                "communication_plan": communication_plan,
                "llm_strategy": strategy_data,
                "timeline": communication_config["timeline"],
                "stakeholder_matrix": {
                    "internal": communication_config["internal"],
                    "external": communication_config["external"]
                },
                "customer_impact_assessment": customer_impact,
                "recommendations": self._generate_communication_recommendations(
                    alert, customer_impact, strategy_data
                ),
                "requires_status_page": customer_impact["level"] in ["high", "critical"],
                "requires_customer_notification": customer_impact["customer_facing"]
            }
            
        except Exception as e:
            self.logger.error(f"Communication strategy LLM failed: {e}")
            return {
                "communication_plan": communication_plan,
                "timeline": communication_config["timeline"],
                "recommendations": ["Manual communication review required"],
                "requires_status_page": severity in ["critical", "high"]
            }
    
    def _assess_customer_impact(self, alert: Alert, context: Dict[str, Any]) -> Dict[str, Any]:
        """Assess the impact on customers."""
        
        # Determine if this affects customer-facing services
        customer_facing_indicators = [
            "api", "frontend", "payment", "auth", "login", "checkout", "order"
        ]
        
        alert_text = f"{alert.title} {alert.description}".lower()
        is_customer_facing = any(indicator in alert_text for indicator in customer_facing_indicators)
        
        # Assess impact level
        if alert.severity == "critical" and is_customer_facing:
            impact_level = "critical"
            description = "Service disruption affecting customer operations"
        elif alert.severity in ["critical", "high"] and is_customer_facing:
            impact_level = "high"
            description = "Potential service degradation for customers"
        elif is_customer_facing:
            impact_level = "medium"
            description = "Minor impact on customer experience"
        else:
            impact_level = "low"
            description = "Internal systems only, no customer impact"
        
        return {
            "level": impact_level,
            "customer_facing": is_customer_facing,
            "description": description,
            "affected_features": self._identify_affected_features(alert),
            "estimated_users_affected": self._estimate_users_affected(impact_level, is_customer_facing)
        }
    
    def _identify_affected_features(self, alert: Alert) -> List[str]:
        """Identify which customer features are affected."""
        
        features = []
        alert_text = f"{alert.title} {alert.description}".lower()
        
        feature_mapping = {
            "payment": ["payments", "billing", "checkout"],
            "authentication": ["login", "signup", "auth"],
            "orders": ["ordering", "cart", "purchase"],
            "search": ["search", "discovery"],
            "notifications": ["email", "sms", "push"]
        }
        
        for feature, keywords in feature_mapping.items():
            if any(keyword in alert_text for keyword in keywords):
                features.append(feature)
        
        return features
    
    def _estimate_users_affected(self, impact_level: str, is_customer_facing: bool) -> str:
        """Estimate number of users affected."""
        
        if not is_customer_facing:
            return "0"
        
        estimates = {
            "critical": "All users (100%)",
            "high": "Majority of users (70-90%)",
            "medium": "Some users (20-40%)",
            "low": "Few users (<10%)"
        }
        
        return estimates.get(impact_level, "Unknown")
    
    def _generate_communication_plan(
        self, 
        alert: Alert, 
        config: Dict[str, Any], 
        customer_impact: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Generate detailed communication plan."""
        
        return {
            "initial_notification": {
                "targets": config["internal"],
                "timeline_minutes": config["timeline"]["initial"],
                "content_type": "immediate_alert"
            },
            "customer_communication": {
                "required": customer_impact["customer_facing"],
                "channels": ["status_page", "email", "in_app"] if customer_impact["customer_facing"] else [],
                "timeline_minutes": config["timeline"]["initial"] if customer_impact["level"] in ["high", "critical"] else 60
            },
            "update_schedule": {
                "frequency_minutes": config["timeline"]["updates"],
                "stakeholders": config["internal"] + config["external"]
            },
            "escalation_plan": {
                "triggers": ["no progress after 1 hour", "customer complaints increase"],
                "escalation_targets": ["incident-commander", "vp-engineering"]
            }
        }
    
    def _generate_communication_recommendations(
        self, 
        alert: Alert, 
        customer_impact: Dict[str, Any], 
        strategy: Dict[str, Any]
    ) -> List[str]:
        """Generate communication-specific recommendations."""
        
        recommendations = []
        
        if customer_impact["customer_facing"]:
            recommendations.extend([
                "Update status page immediately",
                "Prepare customer-facing communication",
                "Monitor social media and support channels"
            ])
        
        if alert.severity in ["critical", "high"]:
            recommendations.extend([
                "Activate incident commander",
                "Set up war room communication channel",
                "Prepare executive briefing materials"
            ])
        
        if customer_impact["level"] == "critical":
            recommendations.extend([
                "Consider proactive customer outreach",
                "Prepare credit/compensation strategy",
                "Notify key account managers"
            ])
        
        return recommendations

    def get_summary_report(self) -> str:
        """Return a single-line summary report of this agent's purpose."""
        return "📢 Orchestrates stakeholder communications and customer notifications during incidents"