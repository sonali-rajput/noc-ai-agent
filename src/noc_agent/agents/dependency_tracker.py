"""Dependency Tracking Agent for NOC system."""

import asyncio
from typing import Dict, Any, List, Optional, Set
from datetime import datetime

from .base import BaseAgent
from ..models.alert import Alert


class DependencyTrackerAgent(BaseAgent):
    """Agent specialized in tracking service dependencies and cascade analysis."""
    
    def __init__(self):
        super().__init__(name="dependency_tracker", model_name="gpt-3.5-turbo", system_prompt="AI agent for NOC analysis")
        
        # Service dependency mapping (in real system, this would come from service mesh/discovery)
        self.dependency_map = {
            "payment-service": ["database", "auth-service", "notification-service"],
            "auth-service": ["database", "cache", "ldap"],
            "notification-service": ["email-service", "sms-service", "database"],
            "order-service": ["payment-service", "inventory-service", "database"],
            "inventory-service": ["database", "warehouse-api"],
            "user-service": ["auth-service", "database", "cache"],
            "api-gateway": ["auth-service", "rate-limiter", "load-balancer"],
            "monitoring-stack": ["prometheus", "grafana", "alertmanager"],
            "database": [],  # No dependencies
            "cache": [],
            "load-balancer": []
        }
    
    async def _process_internal(self, alert: Alert, context: Dict[str, Any] = None) -> Dict[str, Any]:
        """Analyze service dependencies and potential cascade effects."""
        
        try:
            start_time = datetime.now()
            
            # Identify affected service
            affected_service = self._identify_affected_service(alert)
            
            # Analyze dependency impact
            analysis = await self._analyze_dependency_impact(alert, affected_service, context)
            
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
            self.logger.error(f"Dependency analysis failed: {e}")
            return {
                "agent_name": self.name,
                "success": False,
                "data": {},
                "error": str(e),
                "processing_time": (datetime.now() - start_time).total_seconds(),
                "timestamp": datetime.now().isoformat()
            }
    
    def _identify_affected_service(self, alert: Alert) -> str:
        """Identify the primary affected service from alert details."""
        
        # Check alert source
        if alert.source.component in self.dependency_map:
            return alert.source.component
        
        # Check alert title and description for service mentions
        alert_text = f"{alert.title} {alert.description}".lower()
        
        for service in self.dependency_map.keys():
            if service.replace("-", " ") in alert_text or service in alert_text:
                return service
        
        # Check labels
        for key, value in alert.labels.items():
            if key == "service" or key == "component":
                return value
        
        return "unknown-service"
    
    async def _analyze_dependency_impact(self, alert: Alert, affected_service: str, context: Dict[str, Any]) -> Dict[str, Any]:
        """Analyze the dependency impact and cascade effects."""
        
        # Get dependencies
        direct_dependencies = self.dependency_map.get(affected_service, [])
        dependent_services = self._get_dependent_services(affected_service)
        
        # Calculate cascade risk
        cascade_analysis = self._analyze_cascade_risk(affected_service, alert.severity)
        
        prompt = f"""
        Analyze the dependency impact for the following alert:
        
        Alert: {alert.title}
        Affected Service: {affected_service}
        Direct Dependencies: {direct_dependencies}
        Dependent Services: {dependent_services}
        Severity: {alert.severity}
        
        Provide analysis in JSON format:
        {{
            "cascade_risk": "low|medium|high|critical",
            "impact_radius": "number of potentially affected services",
            "critical_path_services": ["services on critical path"],
            "isolation_strategy": "strategy to isolate the issue",
            "rollback_requirements": ["what needs to be rolled back"],
            "circuit_breaker_recommendations": ["circuit breakers to activate"],
            "monitoring_focus": ["services to monitor closely"]
        }}
        """
        
        try:
            response = await self._call_llm(prompt)
            import json
            analysis_data = json.loads(response)
            
            return {
                "affected_service": affected_service,
                "dependency_analysis": {
                    "direct_dependencies": direct_dependencies,
                    "dependent_services": dependent_services,
                    "total_impact_radius": len(dependent_services) + len(direct_dependencies)
                },
                "cascade_analysis": cascade_analysis,
                "llm_analysis": analysis_data,
                "recommendations": self._generate_dependency_recommendations(
                    affected_service, cascade_analysis, analysis_data
                ),
                "requires_coordination": len(dependent_services) > 2,
                "isolation_priority": self._calculate_isolation_priority(cascade_analysis)
            }
            
        except Exception as e:
            self.logger.error(f"Dependency LLM analysis failed: {e}")
            return {
                "affected_service": affected_service,
                "dependency_analysis": {
                    "direct_dependencies": direct_dependencies,
                    "dependent_services": dependent_services,
                    "total_impact_radius": len(dependent_services) + len(direct_dependencies)
                },
                "cascade_analysis": cascade_analysis,
                "recommendations": ["Manual dependency review required"],
                "requires_coordination": True
            }
    
    def _get_dependent_services(self, service: str) -> List[str]:
        """Find all services that depend on the given service."""
        
        dependents = []
        for svc, deps in self.dependency_map.items():
            if service in deps:
                dependents.append(svc)
        
        return dependents
    
    def _analyze_cascade_risk(self, affected_service: str, severity: str) -> Dict[str, Any]:
        """Analyze the risk of cascade failures."""
        
        dependent_services = self._get_dependent_services(affected_service)
        direct_dependencies = self.dependency_map.get(affected_service, [])
        
        # Calculate risk factors
        dependents_count = len(dependent_services)
        dependencies_count = len(direct_dependencies)
        
        # Risk calculation
        if dependents_count > 5:
            risk_level = "critical"
        elif dependents_count > 2:
            risk_level = "high"
        elif dependents_count > 0:
            risk_level = "medium"
        else:
            risk_level = "low"
        
        # Adjust based on severity
        if severity in ["critical", "high"] and risk_level != "low":
            risk_level = "critical" if risk_level == "high" else "high"
        
        return {
            "risk_level": risk_level,
            "affected_dependents": dependents_count,
            "dependency_depth": dependencies_count,
            "critical_services": [svc for svc in dependent_services if "payment" in svc or "auth" in svc],
            "blast_radius": dependents_count + dependencies_count
        }
    
    def _generate_dependency_recommendations(
        self, 
        affected_service: str, 
        cascade_analysis: Dict[str, Any], 
        llm_analysis: Dict[str, Any]
    ) -> List[str]:
        """Generate dependency-specific recommendations."""
        
        recommendations = []
        risk_level = cascade_analysis.get("risk_level", "medium")
        
        if risk_level == "critical":
            recommendations.extend([
                "Activate incident commander",
                "Implement circuit breakers for dependent services",
                "Prepare rollback strategy",
                "Notify all affected service teams"
            ])
        elif risk_level == "high":
            recommendations.extend([
                "Monitor dependent services closely",
                "Prepare isolation strategy",
                "Alert service owners"
            ])
        
        # Add service-specific recommendations
        if "database" in affected_service:
            recommendations.append("Consider read-only mode for dependent services")
        elif "auth" in affected_service:
            recommendations.append("Enable authentication bypass for critical flows")
        
        return recommendations
    
    def _calculate_isolation_priority(self, cascade_analysis: Dict[str, Any]) -> str:
        """Calculate the priority for isolating the affected service."""
        
        risk_level = cascade_analysis.get("risk_level", "medium")
        blast_radius = cascade_analysis.get("blast_radius", 0)
        
        if risk_level == "critical" or blast_radius > 10:
            return "immediate"
        elif risk_level == "high" or blast_radius > 5:
            return "high"
        else:
            return "medium"

    def get_summary_report(self) -> str:
        """Return a single-line summary report of this agent's purpose."""
        return "🔗 Tracks service dependencies and analyzes cascade failure risks"