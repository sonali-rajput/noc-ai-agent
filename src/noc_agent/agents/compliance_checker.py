"""Compliance Checking Agent for NOC system."""

import asyncio
from typing import Dict, Any, List, Optional
from datetime import datetime

from .base import BaseAgent
from ..models.alert import Alert


class ComplianceCheckerAgent(BaseAgent):
    """Agent specialized in compliance validation and regulatory requirement checks."""
    
    def __init__(self):
        super().__init__(name="compliance_checker", model_name="gpt-3.5-turbo", system_prompt="AI agent for NOC analysis")
        
        # Compliance frameworks
        self.compliance_frameworks = {
            "SOX": ["financial reporting", "audit trail", "internal controls"],
            "GDPR": ["data privacy", "personal data", "user data", "data breach"],
            "HIPAA": ["healthcare", "patient data", "medical records", "phi"],
            "PCI-DSS": ["payment", "credit card", "cardholder data", "payment processing"],
            "SOC2": ["security", "availability", "processing integrity", "confidentiality"],
            "NIST": ["cybersecurity", "risk management", "framework"]
        }
    
    async def _process_internal(self, alert: Alert, context: Dict[str, Any] = None) -> Dict[str, Any]:
        """Check compliance implications of the alert."""
        
        try:
            start_time = datetime.now()
            
            # Identify applicable compliance frameworks
            applicable_frameworks = self._identify_compliance_frameworks(alert)
            
            # Perform compliance analysis
            analysis = await self._analyze_compliance_impact(alert, applicable_frameworks, context)
            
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
            self.logger.error(f"Compliance analysis failed: {e}")
            return {
                "agent_name": self.name,
                "success": False,
                "data": {},
                "error": str(e),
                "processing_time": (datetime.now() - start_time).total_seconds(),
                "timestamp": datetime.now().isoformat()
            }
    
    def _identify_compliance_frameworks(self, alert: Alert) -> List[str]:
        """Identify which compliance frameworks apply to this alert."""
        
        applicable = []
        alert_text = f"{alert.title} {alert.description}".lower()
        
        for framework, keywords in self.compliance_frameworks.items():
            if any(keyword in alert_text for keyword in keywords):
                applicable.append(framework)
        
        # Check service/component names
        source_text = f"{alert.source.system} {alert.source.component}".lower()
        for framework, keywords in self.compliance_frameworks.items():
            if any(keyword in source_text for keyword in keywords):
                if framework not in applicable:
                    applicable.append(framework)
        
        return applicable
    
    async def _analyze_compliance_impact(
        self, 
        alert: Alert, 
        frameworks: List[str], 
        context: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Analyze compliance impact and requirements."""
        
        if not frameworks:
            return {
                "compliance_impact": "none",
                "applicable_frameworks": [],
                "requirements": [],
                "recommendations": ["No specific compliance requirements identified"]
            }
        
        prompt = f"""
        Analyze compliance impact for the following alert:
        
        Alert: {alert.title}
        Description: {alert.description}
        Severity: {alert.severity}
        Applicable Frameworks: {frameworks}
        
        For each framework, provide analysis in JSON format:
        {{
            "compliance_impact": "none|low|medium|high|critical",
            "breach_risk": "risk of compliance violation",
            "notification_requirements": ["who must be notified"],
            "documentation_requirements": ["what must be documented"],
            "reporting_timeline": "how quickly must this be reported",
            "remediation_requirements": ["required remediation steps"],
            "audit_implications": "impact on future audits"
        }}
        """
        
        try:
            response = await self._call_llm(prompt)
            import json
            analysis_data = json.loads(response)
            
            return {
                "applicable_frameworks": frameworks,
                "compliance_analysis": analysis_data,
                "impact_level": analysis_data.get("compliance_impact", "low"),
                "notification_required": bool(analysis_data.get("notification_requirements")),
                "documentation_requirements": analysis_data.get("documentation_requirements", []),
                "recommendations": self._generate_compliance_recommendations(frameworks, analysis_data),
                "audit_readiness": self._assess_audit_readiness(analysis_data),
                "requires_legal_review": self._requires_legal_review(frameworks, analysis_data)
            }
            
        except Exception as e:
            self.logger.error(f"Compliance LLM analysis failed: {e}")
            return {
                "applicable_frameworks": frameworks,
                "compliance_analysis": "Analysis failed - manual review required",
                "impact_level": "medium",
                "recommendations": ["Manual compliance review required"],
                "requires_legal_review": True
            }
    
    def _generate_compliance_recommendations(
        self, 
        frameworks: List[str], 
        analysis: Dict[str, Any]
    ) -> List[str]:
        """Generate compliance-specific recommendations."""
        
        recommendations = []
        
        if "GDPR" in frameworks:
            recommendations.extend([
                "Document data processing activities",
                "Assess data subject impact",
                "Consider breach notification requirements"
            ])
        
        if "SOX" in frameworks:
            recommendations.extend([
                "Maintain audit trail",
                "Document internal control changes",
                "Notify external auditors if required"
            ])
        
        if "PCI-DSS" in frameworks:
            recommendations.extend([
                "Isolate cardholder data environment",
                "Document security incident",
                "Notify payment brands if required"
            ])
        
        impact = analysis.get("compliance_impact", "low")
        if impact in ["high", "critical"]:
            recommendations.extend([
                "Engage compliance team immediately",
                "Prepare regulatory notifications",
                "Document all remediation steps"
            ])
        
        return recommendations
    
    def _assess_audit_readiness(self, analysis: Dict[str, Any]) -> str:
        """Assess how well-prepared we are for compliance audits."""
        
        impact = analysis.get("compliance_impact", "low")
        documentation = analysis.get("documentation_requirements", [])
        
        if impact in ["high", "critical"] and len(documentation) > 3:
            return "needs-attention"
        elif impact == "medium":
            return "review-required"
        else:
            return "acceptable"
    
    def _requires_legal_review(self, frameworks: List[str], analysis: Dict[str, Any]) -> bool:
        """Determine if legal review is required."""
        
        high_risk_frameworks = ["GDPR", "HIPAA", "SOX"]
        impact = analysis.get("compliance_impact", "low")
        
        return (
            any(framework in high_risk_frameworks for framework in frameworks) or
            impact in ["high", "critical"]
        )

    def get_summary_report(self) -> str:
        """Return a single-line summary report of this agent's purpose."""
        return "⚖️ Validates compliance requirements and regulatory obligations for incident response"