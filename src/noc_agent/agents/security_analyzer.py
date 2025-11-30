"""Security Analysis Agent for NOC system."""

import asyncio
from typing import Dict, Any, List, Optional
from datetime import datetime

from .base import BaseAgent
from ..models.alert import Alert


class SecurityAnalyzerAgent(BaseAgent):
    """Agent specialized in security threat analysis and vulnerability assessment."""
    
    def __init__(self):
        system_prompt = """You are a Security Analysis Agent for a Network Operations Center.
        
Your responsibilities:
1. Analyze alerts for security threats and vulnerabilities
2. Assess threat levels and attack vectors
3. Identify compliance implications
4. Recommend immediate security actions
5. Evaluate breach risks and containment strategies
        
Provide structured analysis with threat assessment, impact evaluation, and actionable recommendations."""
        
        super().__init__(
            name="security_analyzer",
            model_name="gpt-3.5-turbo",
            system_prompt=system_prompt
        )
        self.security_patterns = [
            "authentication failure", "unauthorized access", "sql injection",
            "xss", "csrf", "privilege escalation", "data breach", "malware",
            "intrusion", "ddos", "brute force", "vulnerability"
        ]
    
    async def _process_internal(self, alert: Alert, context: Dict[str, Any]) -> Dict[str, Any]:
        """Analyze alert for security implications."""
        
        try:
            start_time = datetime.now()
            
            # Check if this is a security-related alert
            is_security_alert = self._is_security_related(alert)
            
            if not is_security_alert:
                return {
                    "agent_name": self.name,
                    "success": True,
                    "data": {
                        "security_analysis": "No security implications detected",
                        "threat_level": "none",
                        "recommendations": ["Continue with standard alert processing"],
                        "requires_security_team": False
                    },
                    "error": None,
                    "processing_time": (datetime.now() - start_time).total_seconds(),
                    "timestamp": datetime.now().isoformat()
                }
            
            # Perform detailed security analysis
            analysis = await self._analyze_security_threat(alert, context)
            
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
            self.logger.error(f"Security analysis failed: {e}")
            return {
                "agent_name": self.name,
                "success": False,
                "data": {},
                "error": str(e),
                "processing_time": (datetime.now() - start_time).total_seconds(),
                "timestamp": datetime.now().isoformat()
            }
    
    def _is_security_related(self, alert: Alert) -> bool:
        """Check if alert has security implications."""
        
        alert_text = f"{alert.title} {alert.description}".lower()
        
        for pattern in self.security_patterns:
            if pattern in alert_text:
                return True
        
        # Check labels and annotations
        for key, value in alert.labels.items():
            if any(pattern in f"{key} {value}".lower() for pattern in self.security_patterns):
                return True
        
        return False
    
    async def _analyze_security_threat(self, alert: Alert, context: Dict[str, Any]) -> Dict[str, Any]:
        """Perform detailed security threat analysis."""
        
        prompt = f"""
        Analyze the following alert for security threats and vulnerabilities:
        
        Alert: {alert.title}
        Description: {alert.description}
        Severity: {alert.severity}
        Source: {alert.source.system}/{alert.source.component}
        Labels: {alert.labels}
        
        Provide analysis in JSON format:
        {{
            "threat_level": "none|low|medium|high|critical",
            "threat_type": "description of threat type",
            "attack_vector": "potential attack vector",
            "impact_assessment": "potential impact",
            "affected_assets": ["list of affected systems"],
            "immediate_actions": ["list of immediate actions needed"],
            "investigation_steps": ["steps for further investigation"],
            "requires_security_team": true/false,
            "estimated_containment_time": "time estimate",
            "compliance_implications": "any compliance issues"
        }}
        """
        
        try:
            # Use LLM for security analysis
            from langchain_core.messages import HumanMessage, SystemMessage
            messages = [
                SystemMessage(content=self.system_prompt),
                HumanMessage(content=prompt)
            ]
            response = await self.llm.ainvoke(messages)
            
            # Parse LLM response
            import json
            analysis_data = json.loads(response.content)
            
            # Add security-specific recommendations
            recommendations = self._generate_security_recommendations(analysis_data)
            
            return {
                "security_analysis": analysis_data,
                "threat_level": analysis_data.get("threat_level", "medium"),
                "recommendations": recommendations,
                "requires_security_team": analysis_data.get("requires_security_team", True),
                "containment_priority": self._calculate_containment_priority(analysis_data),
                "next_steps": analysis_data.get("immediate_actions", [])
            }
            
        except Exception as e:
            self.logger.error(f"LLM security analysis failed: {e}")
            
            # Fallback analysis
            return {
                "security_analysis": "Failed to perform detailed analysis - manual review required",
                "threat_level": "medium",
                "recommendations": ["Manual security review required", "Isolate affected systems"],
                "requires_security_team": True,
                "containment_priority": "high",
                "next_steps": ["Contact security team immediately"]
            }
    
    def _generate_security_recommendations(self, analysis: Dict[str, Any]) -> List[str]:
        """Generate security-specific recommendations."""
        
        recommendations = []
        threat_level = analysis.get("threat_level", "medium")
        
        if threat_level in ["high", "critical"]:
            recommendations.extend([
                "Immediate incident response activation",
                "Isolate affected systems",
                "Preserve forensic evidence",
                "Notify security team and management"
            ])
        elif threat_level == "medium":
            recommendations.extend([
                "Enhanced monitoring of affected systems",
                "Review access logs",
                "Update security controls"
            ])
        else:
            recommendations.extend([
                "Document findings",
                "Review security policies"
            ])
        
        return recommendations
    
    def _calculate_containment_priority(self, analysis: Dict[str, Any]) -> str:
        """Calculate containment priority based on threat analysis."""
        
        threat_level = analysis.get("threat_level", "medium")
        requires_security_team = analysis.get("requires_security_team", False)
        
        if threat_level == "critical":
            return "immediate"
        elif threat_level == "high" or requires_security_team:
            return "high"
        elif threat_level == "medium":
            return "medium"
        else:
            return "low"

    def get_summary_report(self) -> str:
        """Return a single-line summary report of this agent's purpose."""
        return "🔒 Analyzes alerts for security threats, vulnerabilities, and compliance implications"