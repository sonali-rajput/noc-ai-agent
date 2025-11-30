"""Cost Analysis Agent for NOC system."""

import asyncio
from typing import Dict, Any, List, Optional
from datetime import datetime, timedelta

from .base import BaseAgent
from ..models.alert import Alert


class CostAnalyzerAgent(BaseAgent):
    """Agent specialized in analyzing the financial impact and cost implications of incidents."""
    
    def __init__(self):
        super().__init__(name="cost_analyzer", model_name="gpt-3.5-turbo", system_prompt="AI agent for NOC analysis")
        
        # Service cost models (in real system, this would come from cloud billing APIs)
        self.service_costs = {
            "payment-service": {
                "hourly_revenue_impact": 50000,  # $50K/hour revenue loss
                "infrastructure_cost": 200,      # $200/hour infrastructure
                "scaling_cost_per_instance": 50, # $50/hour per additional instance
                "sla_penalty_rate": 10000        # $10K SLA penalty
            },
            "auth-service": {
                "hourly_revenue_impact": 30000,
                "infrastructure_cost": 150,
                "scaling_cost_per_instance": 40,
                "sla_penalty_rate": 5000
            },
            "order-service": {
                "hourly_revenue_impact": 40000,
                "infrastructure_cost": 180,
                "scaling_cost_per_instance": 45,
                "sla_penalty_rate": 8000
            },
            "monitoring-stack": {
                "hourly_revenue_impact": 0,      # No direct revenue impact
                "infrastructure_cost": 100,
                "scaling_cost_per_instance": 25,
                "sla_penalty_rate": 0
            }
        }
    
    async def _process_internal(self, alert: Alert, context: Dict[str, Any] = None) -> Dict[str, Any]:
        """Analyze the financial impact and cost implications."""
        
        try:
            start_time = datetime.now()
            
            # Identify affected service and calculate costs
            analysis = await self._analyze_cost_impact(alert, context)
            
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
            self.logger.error(f"Cost analysis failed: {e}")
            return {
                "agent_name": self.name,
                "success": False,
                "data": {},
                "error": str(e),
                "processing_time": (datetime.now() - start_time).total_seconds(),
                "timestamp": datetime.now().isoformat()
            }
    
    async def _analyze_cost_impact(self, alert: Alert, context: Dict[str, Any]) -> Dict[str, Any]:
        """Analyze the comprehensive cost impact of the incident."""
        
        affected_service = self._identify_affected_service(alert)
        cost_model = self.service_costs.get(affected_service, {})
        
        # Calculate immediate costs
        immediate_costs = self._calculate_immediate_costs(alert, cost_model)
        
        # Estimate projected costs
        projected_costs = self._estimate_projected_costs(alert, cost_model)
        
        prompt = f"""
        Analyze the cost impact for the following incident:
        
        Alert: {alert.title}
        Severity: {alert.severity}
        Affected Service: {affected_service}
        Cost Model: {cost_model}
        
        Provide analysis in JSON format:
        {{
            "customer_impact_cost": "cost of customer dissatisfaction",
            "operational_overhead": "cost of incident response team",
            "opportunity_cost": "cost of diverted engineering resources",
            "reputation_damage": "estimated reputation impact cost",
            "recovery_costs": "cost of recovery actions",
            "prevention_investment": "recommended investment to prevent recurrence",
            "cost_optimization_opportunities": ["opportunities to reduce costs"]
        }}
        """
        
        try:
            response = await self._call_llm(prompt)
            import json
            analysis_data = json.loads(response)
            
            # Calculate total cost impact
            total_impact = self._calculate_total_cost_impact(
                immediate_costs, projected_costs, analysis_data
            )
            
            return {
                "affected_service": affected_service,
                "cost_model": cost_model,
                "immediate_costs": immediate_costs,
                "projected_costs": projected_costs,
                "extended_analysis": analysis_data,
                "total_cost_impact": total_impact,
                "cost_justifications": self._generate_cost_justifications(total_impact),
                "investment_recommendations": self._generate_investment_recommendations(
                    alert, total_impact, analysis_data
                ),
                "requires_financial_approval": total_impact["total_estimated_cost"] > 100000
            }
            
        except Exception as e:
            self.logger.error(f"Cost LLM analysis failed: {e}")
            return {
                "affected_service": affected_service,
                "immediate_costs": immediate_costs,
                "projected_costs": projected_costs,
                "total_cost_impact": {"total_estimated_cost": 0},
                "recommendations": ["Manual cost analysis required"]
            }
    
    def _identify_affected_service(self, alert: Alert) -> str:
        """Identify the service affected by the alert."""
        
        # Check alert source
        source_component = alert.source.component
        if source_component in self.service_costs:
            return source_component
        
        # Check alert content
        alert_text = f"{alert.title} {alert.description}".lower()
        for service in self.service_costs.keys():
            if service.replace("-", " ") in alert_text or service in alert_text:
                return service
        
        return "unknown-service"
    
    def _calculate_immediate_costs(self, alert: Alert, cost_model: Dict[str, Any]) -> Dict[str, Any]:
        """Calculate immediate costs already incurred."""
        
        if not cost_model:
            return {"total_immediate": 0, "breakdown": {}}
        
        # Estimate time since incident started (simplified)
        incident_duration_hours = self._estimate_incident_duration(alert)
        
        # Calculate revenue impact
        revenue_impact = cost_model.get("hourly_revenue_impact", 0) * incident_duration_hours
        
        # Infrastructure costs
        infrastructure_cost = cost_model.get("infrastructure_cost", 0) * incident_duration_hours
        
        # SLA penalties
        sla_penalty = 0
        if alert.severity in ["critical", "high"]:
            sla_penalty = cost_model.get("sla_penalty_rate", 0)
        
        return {
            "revenue_impact": revenue_impact,
            "infrastructure_cost": infrastructure_cost,
            "sla_penalties": sla_penalty,
            "incident_duration_hours": incident_duration_hours,
            "total_immediate": revenue_impact + infrastructure_cost + sla_penalty,
            "breakdown": {
                "revenue_loss": revenue_impact,
                "infrastructure": infrastructure_cost,
                "penalties": sla_penalty
            }
        }
    
    def _estimate_projected_costs(self, alert: Alert, cost_model: Dict[str, Any]) -> Dict[str, Any]:
        """Estimate projected costs if incident continues."""
        
        if not cost_model:
            return {"total_projected": 0}
        
        # Estimate resolution time based on severity
        estimated_resolution_hours = self._estimate_resolution_time(alert)
        
        # Project costs
        projected_revenue_impact = (
            cost_model.get("hourly_revenue_impact", 0) * estimated_resolution_hours
        )
        
        projected_infrastructure = (
            cost_model.get("infrastructure_cost", 0) * estimated_resolution_hours
        )
        
        # Additional scaling costs if needed
        scaling_costs = 0
        if alert.severity in ["critical", "high"]:
            additional_instances = 2  # Assume need 2 additional instances
            scaling_costs = (
                cost_model.get("scaling_cost_per_instance", 0) * 
                additional_instances * 
                estimated_resolution_hours
            )
        
        return {
            "projected_revenue_impact": projected_revenue_impact,
            "projected_infrastructure": projected_infrastructure,
            "scaling_costs": scaling_costs,
            "estimated_resolution_hours": estimated_resolution_hours,
            "total_projected": projected_revenue_impact + projected_infrastructure + scaling_costs
        }
    
    def _estimate_incident_duration(self, alert: Alert) -> float:
        """Estimate how long the incident has been ongoing."""
        
        # Simplified - assume incident started when alert was created
        now = datetime.now()
        duration = now - alert.created_at
        return duration.total_seconds() / 3600  # Convert to hours
    
    def _estimate_resolution_time(self, alert: Alert) -> float:
        """Estimate time to resolution based on alert severity."""
        
        resolution_times = {
            "critical": 2.0,   # 2 hours
            "high": 4.0,       # 4 hours
            "medium": 8.0,     # 8 hours
            "low": 24.0        # 24 hours
        }
        
        return resolution_times.get(alert.severity, 8.0)
    
    def _calculate_total_cost_impact(
        self, 
        immediate: Dict[str, Any], 
        projected: Dict[str, Any], 
        extended: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Calculate total comprehensive cost impact."""
        
        immediate_total = immediate.get("total_immediate", 0)
        projected_total = projected.get("total_projected", 0)
        
        # Add operational overhead (estimated)
        operational_overhead = 5000  # $5K for incident response team
        
        total_estimated = immediate_total + projected_total + operational_overhead
        
        return {
            "immediate_costs": immediate_total,
            "projected_costs": projected_total,
            "operational_overhead": operational_overhead,
            "total_estimated_cost": total_estimated,
            "cost_category": self._categorize_cost_impact(total_estimated),
            "financial_priority": self._determine_financial_priority(total_estimated)
        }
    
    def _categorize_cost_impact(self, total_cost: float) -> str:
        """Categorize the financial impact."""
        
        if total_cost > 500000:
            return "catastrophic"
        elif total_cost > 100000:
            return "severe"
        elif total_cost > 50000:
            return "significant"
        elif total_cost > 10000:
            return "moderate"
        else:
            return "minimal"
    
    def _determine_financial_priority(self, total_cost: float) -> str:
        """Determine financial priority level."""
        
        if total_cost > 100000:
            return "executive-escalation"
        elif total_cost > 50000:
            return "management-attention"
        elif total_cost > 10000:
            return "team-lead-awareness"
        else:
            return "standard-process"
    
    def _generate_cost_justifications(self, total_impact: Dict[str, Any]) -> List[str]:
        """Generate justifications for cost-related decisions."""
        
        justifications = []
        cost_category = total_impact.get("cost_category", "minimal")
        
        if cost_category in ["catastrophic", "severe"]:
            justifications.extend([
                "Justifies immediate emergency scaling",
                "Warrants pulling engineers from other projects",
                "Supports bringing in external contractors if needed"
            ])
        elif cost_category == "significant":
            justifications.extend([
                "Justifies overtime for resolution team",
                "Supports expedited vendor support"
            ])
        
        return justifications
    
    def _generate_investment_recommendations(
        self, 
        alert: Alert, 
        total_impact: Dict[str, Any], 
        extended_analysis: Dict[str, Any]
    ) -> List[str]:
        """Generate investment recommendations based on cost analysis."""
        
        recommendations = []
        total_cost = total_impact.get("total_estimated_cost", 0)
        
        if total_cost > 50000:
            recommendations.extend([
                f"Invest up to ${total_cost * 0.1:.0f} in prevention measures",
                "Consider redundancy improvements",
                "Evaluate monitoring enhancements"
            ])
        
        if alert.severity in ["critical", "high"]:
            recommendations.extend([
                "Invest in automated recovery mechanisms",
                "Consider chaos engineering to test resilience"
            ])
        
        return recommendations

    def get_summary_report(self) -> str:
        """Return a single-line summary report of this agent's purpose."""
        return "💰 Calculates financial impact, revenue loss, and cost-justified response investments"