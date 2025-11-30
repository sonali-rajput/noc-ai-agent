"""Performance Analysis Agent for NOC system."""

import asyncio
from typing import Dict, Any, List, Optional
from datetime import datetime, timedelta

from .base import BaseAgent
from ..models.alert import Alert


class PerformanceAnalyzerAgent(BaseAgent):
    """Agent specialized in performance analysis and bottleneck identification."""
    
    def __init__(self):
        system_prompt = """You are a Performance Analysis Agent for a Network Operations Center.
        
Your responsibilities:
1. Analyze performance metrics and bottlenecks
2. Identify capacity issues and scaling needs
3. Assess optimization opportunities
4. Evaluate resource utilization patterns
5. Provide performance improvement recommendations"""
        
        super().__init__(
            name="performance_analyzer",
            model_name="gpt-3.5-turbo",
            system_prompt=system_prompt
        )
        self.performance_indicators = [
            "latency", "response time", "throughput", "cpu", "memory", "disk",
            "network", "bandwidth", "queue", "timeout", "slow", "performance"
        ]
    
    async def _process_internal(self, alert: Alert, context: Dict[str, Any]) -> Dict[str, Any]:
        """Analyze alert for performance implications."""
        
        try:
            start_time = datetime.now()
            
            # Analyze performance metrics
            analysis = await self._analyze_performance_impact(alert, context)
            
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
            self.logger.error(f"Performance analysis failed: {e}")
            return {
                "agent_name": self.name,
                "success": False,
                "data": {},
                "error": str(e),
                "processing_time": (datetime.now() - start_time).total_seconds(),
                "timestamp": datetime.now().isoformat()
            }
    
    async def _analyze_performance_impact(self, alert: Alert, context: Dict[str, Any]) -> Dict[str, Any]:
        """Analyze performance impact and bottlenecks."""
        
        prompt = f"""
        Analyze the following alert for performance impact and bottlenecks:
        
        Alert: {alert.title}
        Description: {alert.description}
        Severity: {alert.severity}
        Source: {alert.source.system}/{alert.source.component}
        
        Provide analysis in JSON format:
        {{
            "performance_impact": "none|low|medium|high|critical",
            "bottleneck_type": "cpu|memory|disk|network|database|application",
            "affected_metrics": ["list of affected performance metrics"],
            "baseline_deviation": "percentage deviation from baseline",
            "trend_analysis": "improving|stable|degrading",
            "capacity_analysis": "current capacity utilization assessment",
            "scaling_recommendations": ["recommendations for scaling"],
            "optimization_opportunities": ["performance optimization suggestions"]
        }}
        """
        
        try:
            response = await self._call_llm(prompt)
            import json
            analysis_data = json.loads(response)
            
            # Add performance-specific insights
            insights = self._generate_performance_insights(analysis_data, alert)
            
            return {
                "performance_analysis": analysis_data,
                "impact_level": analysis_data.get("performance_impact", "medium"),
                "bottleneck_analysis": {
                    "primary_bottleneck": analysis_data.get("bottleneck_type", "unknown"),
                    "affected_metrics": analysis_data.get("affected_metrics", []),
                    "severity_assessment": self._assess_bottleneck_severity(analysis_data)
                },
                "recommendations": analysis_data.get("scaling_recommendations", []),
                "optimization_opportunities": analysis_data.get("optimization_opportunities", []),
                "insights": insights,
                "requires_capacity_planning": self._requires_capacity_planning(analysis_data)
            }
            
        except Exception as e:
            self.logger.error(f"Performance analysis failed: {e}")
            return {
                "performance_analysis": "Analysis failed - manual review required",
                "impact_level": "medium",
                "bottleneck_analysis": {"primary_bottleneck": "unknown"},
                "recommendations": ["Manual performance review required"],
                "requires_capacity_planning": True
            }
    
    def _generate_performance_insights(self, analysis: Dict[str, Any], alert: Alert) -> List[str]:
        """Generate performance-specific insights."""
        
        insights = []
        impact = analysis.get("performance_impact", "medium")
        bottleneck = analysis.get("bottleneck_type", "unknown")
        
        if impact in ["high", "critical"]:
            insights.append(f"Critical performance degradation detected in {bottleneck}")
            insights.append("Immediate intervention required to prevent service outage")
        
        if bottleneck == "database":
            insights.append("Database performance issues may cascade to dependent services")
        elif bottleneck == "memory":
            insights.append("Memory pressure may lead to garbage collection pauses")
        elif bottleneck == "network":
            insights.append("Network bottleneck affects inter-service communication")
        
        return insights
    
    def _assess_bottleneck_severity(self, analysis: Dict[str, Any]) -> str:
        """Assess the severity of identified bottlenecks."""
        
        impact = analysis.get("performance_impact", "medium")
        trend = analysis.get("trend_analysis", "stable")
        
        if impact == "critical":
            return "severe"
        elif impact == "high" and trend == "degrading":
            return "high"
        elif impact == "medium":
            return "moderate"
        else:
            return "low"
    
    def _requires_capacity_planning(self, analysis: Dict[str, Any]) -> bool:
        """Determine if capacity planning is required."""
        
        impact = analysis.get("performance_impact", "medium")
        trend = analysis.get("trend_analysis", "stable")
        
        return impact in ["high", "critical"] or trend == "degrading"

    def get_summary_report(self) -> str:
        """Return a single-line summary report of this agent's purpose."""
        return "⚡ Analyzes performance bottlenecks, capacity issues, and optimization opportunities"