"""SLA Monitoring Agent for NOC system."""

import asyncio
from typing import Dict, Any, List, Optional
from datetime import datetime, timedelta

from .base import BaseAgent
from ..models.alert import Alert


class SLAMonitorAgent(BaseAgent):
    """Agent specialized in SLA monitoring and compliance tracking."""
    
    def __init__(self):
        super().__init__(name="sla_monitor", model_name="gpt-3.5-turbo", system_prompt="AI agent for NOC analysis")
        
        # Service SLA definitions (in real system, this would come from SLA database)
        self.sla_definitions = {
            "payment-service": {
                "availability": 99.9,  # 99.9% uptime
                "response_time": 500,  # 500ms p95
                "error_rate": 0.1,     # 0.1% error rate
                "mttr": 15,            # 15 minutes MTTR
                "business_critical": True
            },
            "auth-service": {
                "availability": 99.95,
                "response_time": 200,
                "error_rate": 0.05,
                "mttr": 10,
                "business_critical": True
            },
            "order-service": {
                "availability": 99.5,
                "response_time": 1000,
                "error_rate": 0.5,
                "mttr": 30,
                "business_critical": True
            },
            "notification-service": {
                "availability": 99.0,
                "response_time": 2000,
                "error_rate": 1.0,
                "mttr": 60,
                "business_critical": False
            },
            "monitoring-stack": {
                "availability": 99.5,
                "response_time": 1000,
                "error_rate": 0.5,
                "mttr": 45,
                "business_critical": False
            }
        }
    
    async def _process_internal(self, alert: Alert, context: Dict[str, Any] = None) -> Dict[str, Any]:
        """Monitor SLA compliance and calculate impact."""
        
        try:
            start_time = datetime.now()
            
            # Identify affected service
            affected_service = self._identify_affected_service(alert)
            
            # Analyze SLA impact
            analysis = await self._analyze_sla_impact(alert, affected_service, context)
            
            processing_time = (datetime.now() - start_time).total_seconds()
            
            return {
                "agent_name": self.name,
                "success": True,
                "data": analysis,
                "error": None,
                "processing_time": processing_time,
                "timestamp": datetime.now().isoformat()
            }
            
        except Exception as e:
            self.logger.error(f"SLA analysis failed: {e}")
            return {
                "agent_name": self.name,
                "success": False,
                "data": {},
                "error": str(e),
                "processing_time": (datetime.now() - start_time).total_seconds(),
                "timestamp": datetime.now().isoformat()
            }
    
    def _identify_affected_service(self, alert: Alert) -> str:
        """Identify the service affected by the alert."""
        
        # Check alert source
        source_component = alert.source.component
        if source_component in self.sla_definitions:
            return source_component
        
        # Check alert content for service mentions
        alert_text = f"{alert.title} {alert.description}".lower()
        for service in self.sla_definitions.keys():
            if service.replace("-", " ") in alert_text or service in alert_text:
                return service
        
        return "unknown-service"
    
    async def _analyze_sla_impact(self, alert: Alert, affected_service: str, context: Dict[str, Any]) -> Dict[str, Any]:
        """Analyze the impact on SLA compliance."""
        
        sla_config = self.sla_definitions.get(affected_service, {})
        
        if not sla_config:
            return {
                "affected_service": affected_service,
                "sla_impact": "unknown - no SLA defined",
                "breach_risk": "unknown",
                "recommendations": ["Define SLA for this service"]
            }
        
        # Calculate current SLA status
        current_status = self._calculate_current_sla_status(alert, sla_config)
        
        # Predict SLA breach risk
        breach_analysis = self._analyze_breach_risk(alert, sla_config, current_status)
        
        prompt = f"""
        Analyze SLA impact for the following alert:
        
        Alert: {alert.title}
        Severity: {alert.severity}
        Affected Service: {affected_service}
        SLA Requirements: {sla_config}
        Current Status: {current_status}
        
        Provide analysis in JSON format:
        {{
            "sla_breach_probability": "low|medium|high|imminent",
            "affected_sla_metrics": ["availability", "response_time", "error_rate"],
            "estimated_downtime": "estimated downtime in minutes",
            "customer_impact": "description of customer impact",
            "business_impact": "financial/business impact",
            "compliance_risk": "regulatory compliance implications",
            "recovery_actions": ["actions needed to restore SLA compliance"]
        }}
        """
        
        try:
            response = await self._call_llm(prompt)
            import json
            analysis_data = json.loads(response)
            
            return {
                "affected_service": affected_service,
                "sla_configuration": sla_config,
                "current_sla_status": current_status,
                "breach_analysis": breach_analysis,
                "llm_analysis": analysis_data,
                "recommendations": self._generate_sla_recommendations(
                    sla_config, breach_analysis, analysis_data
                ),
                "escalation_required": self._requires_escalation(sla_config, breach_analysis),
                "business_critical": sla_config.get("business_critical", False)
            }
            
        except Exception as e:
            self.logger.error(f"SLA LLM analysis failed: {e}")
            return {
                "affected_service": affected_service,
                "sla_configuration": sla_config,
                "breach_analysis": breach_analysis,
                "recommendations": ["Manual SLA review required"],
                "escalation_required": True
            }
    
    def _calculate_current_sla_status(self, alert: Alert, sla_config: Dict[str, Any]) -> Dict[str, Any]:
        """Calculate current SLA compliance status."""
        
        # In real system, this would query metrics systems
        # For now, simulate based on alert severity
        
        if alert.severity == "critical":
            availability_impact = 5.0  # 5% availability impact
            response_time_impact = 200  # 200% response time increase
            error_rate_impact = 2.0     # 2% error rate increase
        elif alert.severity == "high":
            availability_impact = 1.0
            response_time_impact = 50
            error_rate_impact = 0.5
        elif alert.severity == "medium":
            availability_impact = 0.1
            response_time_impact = 10
            error_rate_impact = 0.1
        else:
            availability_impact = 0.0
            response_time_impact = 0
            error_rate_impact = 0.0
        
        current_availability = max(0, 100 - availability_impact)
        target_availability = sla_config.get("availability", 99.0)
        
        return {
            "current_availability": current_availability,
            "target_availability": target_availability,
            "availability_status": "breached" if current_availability < target_availability else "compliant",
            "estimated_response_time_impact": response_time_impact,
            "estimated_error_rate_impact": error_rate_impact,
            "time_to_breach": self._calculate_time_to_breach(alert.severity)
        }
    
    def _analyze_breach_risk(self, alert: Alert, sla_config: Dict[str, Any], current_status: Dict[str, Any]) -> Dict[str, Any]:
        """Analyze the risk of SLA breach."""
        
        risk_factors = []
        risk_level = "low"
        
        # Check availability breach
        if current_status["availability_status"] == "breached":
            risk_factors.append("Availability already breached")
            risk_level = "imminent"
        elif current_status["current_availability"] < sla_config.get("availability", 99.0) + 0.5:
            risk_factors.append("Close to availability breach")
            risk_level = "high"
        
        # Check business criticality
        if sla_config.get("business_critical", False):
            risk_factors.append("Business critical service")
            if risk_level == "low":
                risk_level = "medium"
        
        # Check alert severity
        if alert.severity in ["critical", "high"]:
            risk_factors.append(f"High severity alert: {alert.severity}")
            if risk_level in ["low", "medium"]:
                risk_level = "high"
        
        return {
            "risk_level": risk_level,
            "risk_factors": risk_factors,
            "mttr_target": sla_config.get("mttr", 60),
            "time_remaining": self._calculate_time_remaining(sla_config, current_status),
            "breach_cost_estimate": self._estimate_breach_cost(sla_config)
        }
    
    def _calculate_time_to_breach(self, severity: str) -> int:
        """Calculate estimated time until SLA breach in minutes."""
        
        severity_mapping = {
            "critical": 5,   # 5 minutes
            "high": 15,      # 15 minutes
            "medium": 60,    # 1 hour
            "low": 240       # 4 hours
        }
        
        return severity_mapping.get(severity, 60)
    
    def _calculate_time_remaining(self, sla_config: Dict[str, Any], current_status: Dict[str, Any]) -> int:
        """Calculate time remaining before SLA breach."""
        
        if current_status["availability_status"] == "breached":
            return 0
        
        # Simplified calculation - in real system would be more sophisticated
        mttr_target = sla_config.get("mttr", 60)
        return max(0, mttr_target - 5)  # Assume 5 minutes already elapsed
    
    def _estimate_breach_cost(self, sla_config: Dict[str, Any]) -> str:
        """Estimate the financial cost of SLA breach."""
        
        if sla_config.get("business_critical", False):
            return "High ($10K-$100K+ potential penalty)"
        else:
            return "Medium ($1K-$10K potential penalty)"
    
    def _generate_sla_recommendations(
        self, 
        sla_config: Dict[str, Any], 
        breach_analysis: Dict[str, Any],
        llm_analysis: Dict[str, Any]
    ) -> List[str]:
        """Generate SLA-specific recommendations."""
        
        recommendations = []
        risk_level = breach_analysis.get("risk_level", "low")
        
        if risk_level == "imminent":
            recommendations.extend([
                "IMMEDIATE: Activate SLA breach protocol",
                "Notify customer success team",
                "Prepare customer communications",
                "Document breach for compliance"
            ])
        elif risk_level == "high":
            recommendations.extend([
                "Escalate to service owner immediately",
                "Prepare SLA breach mitigation plan",
                "Monitor SLA metrics closely"
            ])
        
        if sla_config.get("business_critical", False):
            recommendations.append("Notify business stakeholders")
        
        return recommendations
    
    def _requires_escalation(self, sla_config: Dict[str, Any], breach_analysis: Dict[str, Any]) -> bool:
        """Determine if escalation is required based on SLA impact."""
        
        risk_level = breach_analysis.get("risk_level", "low")
        business_critical = sla_config.get("business_critical", False)
        
        return risk_level in ["high", "imminent"] or business_critical

    def get_summary_report(self) -> str:
        """Return a single-line summary report of this agent's purpose."""
        return "📊 Monitors SLA compliance, breach risks, and business impact calculations"