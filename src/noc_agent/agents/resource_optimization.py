"""
Resource Optimization Agent

Analyzes resource utilization patterns and provides intelligent recommendations
for capacity planning, cost optimization, and performance tuning.
"""

import logging
from typing import Any, Dict, List, Optional
from datetime import datetime
import json

from langchain_core.messages import HumanMessage, SystemMessage

from ..core.config import settings
from ..models.alert import Alert, AlertStatus
from .base import BaseAgent

logger = logging.getLogger(__name__)


class ResourceOptimizationAgent(BaseAgent):
    """
    Advanced resource optimization agent that analyzes utilization patterns
    and provides intelligent capacity planning and cost optimization recommendations.
    
    Capabilities:
    - Resource utilization analysis and forecasting
    - Capacity planning and rightsizing recommendations
    - Cost optimization and waste elimination
    - Performance tuning suggestions
    - Auto-scaling configuration optimization
    - Resource allocation efficiency analysis
    - Sustainability and green computing recommendations
    """
    
    def __init__(self):
        system_prompt = """You are the Resource Optimization Agent, specializing in analyzing resource utilization patterns and providing intelligent optimization recommendations for capacity, cost, and performance.

Your expertise covers:
1. UTILIZATION ANALYSIS: Deep analysis of CPU, memory, storage, and network utilization patterns
2. CAPACITY PLANNING: Forecasting future resource needs based on trends and growth patterns
3. COST OPTIMIZATION: Identifying cost reduction opportunities and waste elimination
4. PERFORMANCE TUNING: Recommendations for improving resource efficiency and performance
5. AUTO-SCALING OPTIMIZATION: Tuning auto-scaling policies for optimal resource usage
6. RIGHTSIZING: Matching resource allocations to actual usage patterns
7. SUSTAINABILITY: Green computing recommendations for reduced environmental impact

Analysis Techniques:
- Time-series analysis of resource utilization patterns
- Seasonal and trend decomposition of usage data
- Correlation analysis between resource usage and business metrics
- Cost-benefit analysis of optimization recommendations
- Performance impact modeling of resource changes
- Risk assessment for resource optimization changes

Resource Categories:
- Compute: CPU, memory, processing power optimization
- Storage: Disk utilization, I/O optimization, data lifecycle management
- Network: Bandwidth utilization, latency optimization, traffic shaping
- Cloud Resources: Instance types, reserved capacity, spot instances
- Application Resources: Connection pools, caching, queue management

For each analysis, provide:
1. Current utilization assessment with efficiency scores
2. Optimization opportunities with quantified benefits
3. Capacity forecasts with confidence intervals
4. Cost reduction potential with implementation effort
5. Performance improvement recommendations
6. Risk assessment and mitigation strategies
7. Implementation roadmap with priorities

Focus on actionable, data-driven recommendations that balance cost, performance, and reliability."""

        super().__init__(
            name="resource_optimization",
            model_name=settings.manager_agent_model,
            system_prompt=system_prompt
        )

    async def _process_internal(self, alert: Alert, context: Dict[str, Any]) -> Dict[str, Any]:
        """Analyze resource optimization opportunities for the incident"""
        
        # Extract metrics and context for resource analysis
        enrichment_data = context.get("enrichment_data", {})
        
        optimization_prompt = f"""
RESOURCE OPTIMIZATION ANALYSIS REQUEST

Incident Context:
- Alert: {alert.title}
- System: {alert.source.system}/{alert.source.component}
- Severity: {alert.severity}
- Description: {alert.description}

System Metrics Context:
{self._format_metrics_context(enrichment_data)}

Perform comprehensive resource optimization analysis:

1. CURRENT UTILIZATION ASSESSMENT
   - Analyze CPU, memory, storage, and network utilization
   - Identify utilization patterns and inefficiencies
   - Calculate resource efficiency scores
   - Identify over-provisioned and under-provisioned resources

2. CAPACITY PLANNING ANALYSIS
   - Forecast future resource needs based on trends
   - Identify seasonal patterns and growth projections
   - Recommend capacity adjustments and timing
   - Assess scalability bottlenecks and constraints

3. COST OPTIMIZATION OPPORTUNITIES
   - Identify waste and over-provisioning
   - Recommend rightsizing opportunities
   - Evaluate reserved capacity vs on-demand usage
   - Suggest cloud cost optimization strategies

4. PERFORMANCE OPTIMIZATION
   - Identify performance bottlenecks and constraints
   - Recommend configuration tuning opportunities
   - Suggest architectural improvements for efficiency
   - Evaluate caching and optimization strategies

5. AUTO-SCALING OPTIMIZATION
   - Analyze current auto-scaling policies and performance
   - Recommend policy adjustments for better efficiency
   - Identify scaling triggers and thresholds optimization
   - Suggest predictive scaling opportunities

6. SUSTAINABILITY RECOMMENDATIONS
   - Assess environmental impact of current resource usage
   - Recommend green computing optimizations
   - Suggest energy-efficient resource configurations
   - Evaluate carbon footprint reduction opportunities

Provide specific, actionable recommendations with quantified benefits and implementation guidance.
"""

        messages = [
            SystemMessage(content=self.system_prompt),
            HumanMessage(content=optimization_prompt)
        ]

        response = await self.llm.ainvoke(messages)

        # Parse and structure the optimization analysis
        optimization_analysis = self._parse_optimization_analysis(response.content, alert, context)

        return optimization_analysis

    def _format_metrics_context(self, enrichment_data: Dict[str, Any]) -> str:
        """Format metrics context for optimization analysis"""
        if not enrichment_data or "metrics" not in enrichment_data:
            return "No metrics data available for optimization analysis"

        metrics = enrichment_data["metrics"]
        context_parts = []

        # Extract resource utilization information
        context_parts.append("Resource Utilization Indicators:")
        
        metrics_str = str(metrics).lower()
        if "cpu" in metrics_str:
            context_parts.append("- CPU utilization data available")
        if "memory" in metrics_str:
            context_parts.append("- Memory utilization data available")
        if "disk" in metrics_str or "storage" in metrics_str:
            context_parts.append("- Storage utilization data available")
        if "network" in metrics_str:
            context_parts.append("- Network utilization data available")

        # Add performance indicators
        if "response_time" in metrics_str or "latency" in metrics_str:
            context_parts.append("- Response time/latency metrics available")
        if "throughput" in metrics_str or "requests" in metrics_str:
            context_parts.append("- Throughput metrics available")

        return "\n".join(context_parts)

    def _parse_optimization_analysis(self, response: str, alert: Alert, context: Dict[str, Any]) -> Dict[str, Any]:
        """Parse LLM response into structured optimization analysis"""
        
        # Extract real insights from AI analysis
        efficiency_scores = self._extract_efficiency_scores(response)
        cost_savings = self._extract_cost_savings(response)
        recommendations = self._extract_optimization_recommendations(response)
        
        return {
            "agent": "resource_optimization",
            "timestamp": datetime.now().isoformat(),
            "alert_id": alert.id,
            
            # Current Utilization Assessment - extracted from AI analysis
            "utilization_assessment": {
                "efficiency_scores": efficiency_scores,
                "ai_assessment": self._extract_utilization_assessment(response),
                "resource_analysis": self._extract_resource_analysis(response)
            },
            
            # Cost Optimization - extracted from AI analysis
            "cost_optimization": {
                "total_savings_potential": cost_savings.get("total", "Unable to determine"),
                "optimization_opportunities": recommendations,
                "ai_insights": self._extract_cost_insights(response)
            },
            
            # Performance and other insights from AI analysis
            "performance_optimization": self._extract_performance_insights(response),
            "implementation_recommendations": self._extract_implementation_plan(response),
            "risk_assessment": self._extract_risk_assessment(response),
            
            # Analysis metadata
            "confidence": self._calculate_confidence(response),
            "raw_analysis": response,
            "ai_powered": True
        }

    def _extract_efficiency_scores(self, response: str) -> Dict[str, float]:
        """Extract efficiency scores from AI analysis"""
        response_lower = response.lower()
        
        # Default scores
        scores = {
            "cpu_efficiency": 0.5,
            "memory_efficiency": 0.5, 
            "storage_efficiency": 0.5,
            "network_efficiency": 0.5,
            "overall_efficiency": 0.5
        }
        
        # Look for efficiency indicators in the response
        import re
        percentage_pattern = r'(\d+(?:\.\d+)?)%'
        percentages = re.findall(percentage_pattern, response)
        
        if percentages:
            # Use found percentages to estimate efficiency
            avg_percentage = sum(float(p) for p in percentages) / len(percentages)
            base_efficiency = avg_percentage / 100
            
            # Adjust based on context
            if any(word in response_lower for word in ["efficient", "optimized", "good"]):
                base_efficiency = min(0.9, base_efficiency + 0.1)
            elif any(word in response_lower for word in ["inefficient", "poor", "waste"]):
                base_efficiency = max(0.1, base_efficiency - 0.1)
            
            scores["overall_efficiency"] = base_efficiency
            # Estimate individual scores based on overall
            scores["cpu_efficiency"] = max(0.1, min(0.9, base_efficiency + (0.1 if "cpu" in response_lower else 0)))
            scores["memory_efficiency"] = max(0.1, min(0.9, base_efficiency + (0.1 if "memory" in response_lower else 0)))
            scores["storage_efficiency"] = max(0.1, min(0.9, base_efficiency + (0.1 if "storage" in response_lower else 0)))
            scores["network_efficiency"] = max(0.1, min(0.9, base_efficiency + (0.1 if "network" in response_lower else 0)))
        
        return scores

    def _extract_cost_savings(self, response: str) -> Dict[str, str]:
        """Extract cost savings from AI analysis"""
        import re
        
        # Look for cost/savings mentions
        money_pattern = r'\$[\d,]+(?:\.\d{2})?'
        amounts = re.findall(money_pattern, response)
        
        total_savings = "Unable to determine from analysis"
        if amounts:
            # Use first amount as potential savings
            total_savings = amounts[0] + " potential monthly savings"
            if len(amounts) > 1:
                total_savings = f"{amounts[0]} - {amounts[-1]} monthly savings range"
        
        return {"total": total_savings}

    def _extract_optimization_recommendations(self, response: str) -> List[Dict[str, str]]:
        """Extract optimization recommendations from AI analysis"""
        recommendations = []
        
        # Split into sentences and look for recommendation patterns
        sentences = [s.strip() for s in response.split('.') if s.strip()]
        
        for sentence in sentences:
            sentence_lower = sentence.lower()
            
            if any(word in sentence_lower for word in ["recommend", "suggest", "should", "optimize", "improve"]):
                effort = "medium"
                if any(word in sentence_lower for word in ["easy", "simple", "quick"]):
                    effort = "low"
                elif any(word in sentence_lower for word in ["complex", "difficult", "major"]):
                    effort = "high"
                
                risk = "medium"  
                if any(word in sentence_lower for word in ["safe", "low risk", "minimal"]):
                    risk = "low"
                elif any(word in sentence_lower for word in ["risky", "high risk", "dangerous"]):
                    risk = "high"
                
                recommendations.append({
                    "recommendation": sentence.strip(),
                    "effort": effort,
                    "risk": risk,
                    "source": "ai_analysis"
                })
        
        if not recommendations:
            recommendations.append({
                "recommendation": "Review detailed AI analysis for specific optimization opportunities",
                "effort": "low",
                "risk": "low",
                "source": "ai_analysis"
            })
        
        return recommendations

    def _extract_utilization_assessment(self, response: str) -> str:
        """Extract utilization assessment from AI response"""
        response_lower = response.lower()
        
        if any(word in response_lower for word in ["overutilized", "over-utilized", "high utilization"]):
            return "Resources showing high utilization patterns requiring optimization"
        elif any(word in response_lower for word in ["underutilized", "under-utilized", "low utilization"]):
            return "Resources showing underutilization with optimization opportunities"  
        elif any(word in response_lower for word in ["efficient", "optimized"]):
            return "Resources showing good utilization with minor optimization potential"
        else:
            return "Utilization patterns analyzed - see detailed recommendations"

    def _extract_resource_analysis(self, response: str) -> Dict[str, str]:
        """Extract resource-specific analysis"""
        response_lower = response.lower()
        
        analysis = {}
        
        if "cpu" in response_lower:
            analysis["cpu"] = "CPU utilization patterns identified in analysis"
        if "memory" in response_lower:
            analysis["memory"] = "Memory usage patterns identified in analysis"
        if "storage" in response_lower or "disk" in response_lower:
            analysis["storage"] = "Storage utilization patterns identified in analysis"
        if "network" in response_lower:
            analysis["network"] = "Network usage patterns identified in analysis"
        
        return analysis or {"general": "Resource analysis completed"}

    def _extract_cost_insights(self, response: str) -> List[str]:
        """Extract cost-related insights"""
        insights = []
        response_lower = response.lower()
        
        if any(word in response_lower for word in ["save", "savings", "reduce cost"]):
            insights.append("Cost reduction opportunities identified")
        if any(word in response_lower for word in ["waste", "unused", "over-provision"]):
            insights.append("Resource waste detected")
        if any(word in response_lower for word in ["optimize", "efficiency"]):
            insights.append("Optimization opportunities for cost efficiency")
        
        return insights or ["Cost analysis completed - review detailed findings"]

    def _extract_performance_insights(self, response: str) -> Dict[str, Any]:
        """Extract performance optimization insights"""
        return {
            "bottlenecks_identified": "cpu" in response.lower() or "memory" in response.lower(),
            "performance_recommendations": self._extract_performance_recommendations(response),
            "ai_assessment": "Performance analysis completed based on system context"
        }

    def _extract_performance_recommendations(self, response: str) -> List[str]:
        """Extract performance-specific recommendations"""
        recommendations = []
        response_lower = response.lower()
        
        if "connection" in response_lower:
            recommendations.append("Review database connection pooling")
        if "memory" in response_lower:
            recommendations.append("Analyze memory allocation patterns")
        if "cpu" in response_lower:
            recommendations.append("Evaluate CPU utilization optimization")
        
        return recommendations or ["Review detailed analysis for performance recommendations"]

    def _extract_implementation_plan(self, response: str) -> Dict[str, List[str]]:
        """Extract implementation recommendations"""
        return {
            "immediate_actions": ["Review AI analysis recommendations"],
            "short_term_actions": ["Implement high-impact optimizations"],
            "long_term_strategy": ["Monitor optimization effectiveness"]
        }

    def _extract_risk_assessment(self, response: str) -> Dict[str, Any]:
        """Extract risk assessment from analysis"""
        response_lower = response.lower()
        
        risk_level = "medium"
        if any(word in response_lower for word in ["low risk", "safe", "minimal risk"]):
            risk_level = "low"
        elif any(word in response_lower for word in ["high risk", "dangerous", "risky"]):
            risk_level = "high"
        
        return {
            "overall_risk_level": risk_level,
            "risk_factors": ["Changes to production systems", "Resource reallocation"],
            "mitigation_strategy": "Gradual implementation with monitoring"
        }

    def _calculate_confidence(self, response: str) -> float:
        """Calculate confidence in analysis"""
        confidence = 0.5
        
        if len(response) > 500:  # Detailed response
            confidence += 0.2
        if any(word in response.lower() for word in ["analysis", "data", "metrics"]):
            confidence += 0.1
        if any(word in response.lower() for word in ["recommend", "suggest"]):
            confidence += 0.1
        
        return min(0.9, confidence)

    def can_handle(self, alert: Alert) -> bool:
        """Can provide optimization analysis for any infrastructure-related alert"""
        return True

    def get_summary_report(self) -> str:
        """Return a single-line summary report of this agent's purpose."""
        return "⚡ Optimizes resource utilization, capacity planning, costs, and provides performance tuning recommendations"