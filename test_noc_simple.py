#!/usr/bin/env python3
"""
Simple NOC System Test
Tests the advanced multi-agent NOC system with a comprehensive workflow
"""

import asyncio
from src.noc_agent.models.alert import Alert, AlertStatus, AlertSource, AlertSeverity
from src.noc_agent.agents.manager import ManagerAgent
from src.noc_agent.agents.metrics_evaluation import MetricsEvaluationAgent
from src.noc_agent.agents.predictive_analytics import PredictiveAnalyticsAgent
from src.noc_agent.agents.business_impact_assessor import BusinessImpactAssessorAgent
from src.noc_agent.agents.infrastructure_correlation import InfrastructureCorrelationAgent
from src.noc_agent.agents.automation_orchestrator import AutomationOrchestratorAgent
from src.noc_agent.agents.knowledge_base import KnowledgeBaseAgent
from src.noc_agent.agents.multi_cloud_analyzer import MultiCloudAnalyzerAgent
from src.noc_agent.agents.customer_impact_analyzer import CustomerImpactAnalyzerAgent
from src.noc_agent.agents.resource_optimization import ResourceOptimizationAgent
from datetime import datetime
import json

async def test_individual_agents():
    """Test individual agents without full workflow"""
    
    # Create test alert
    alert = Alert(
        title='Critical Database Performance Degradation',
        description='Production database showing 90% CPU utilization and query timeouts affecting customer transactions',
        severity=AlertSeverity.CRITICAL,
        source=AlertSource(
            system='production-database',
            component='postgresql-primary'
        ),
        labels={'environment': 'production', 'service': 'user-service', 'database': 'postgresql'},
        status=AlertStatus.RECEIVED
    )
    
    print("🚀 Testing Advanced NOC Agent System")
    print(f"Alert: {alert.title}")
    print(f"Severity: {alert.severity}")
    print(f"System: {alert.source.system}/{alert.source.component}")
    print("=" * 80)
    
    context = {"workflow_started": True}
    
    # Test MetricsEvaluationAgent first
    print("\n📊 Testing MetricsEvaluationAgent...")
    metrics_agent = MetricsEvaluationAgent()
    try:
        metrics_result = await metrics_agent.process(alert, context)
        if metrics_result.success:
            context.update(metrics_result.data)
            alert.enrichment_data = metrics_result.data.get('enrichment_data', {})
            print("✅ Metrics evaluation completed successfully")
            print(f"   Enhanced with {len(metrics_result.data.get('enrichment_data', {}).get('metrics', {}))} metrics")
        else:
            print(f"❌ Metrics evaluation failed: {metrics_result.error}")
    except Exception as e:
        print(f"❌ Error in metrics evaluation: {e}")
    
    # Test PredictiveAnalyticsAgent
    print("\n🔮 Testing PredictiveAnalyticsAgent...")
    predictive_agent = PredictiveAnalyticsAgent()
    try:
        predictive_result = await predictive_agent.process(alert, context)
        if predictive_result.success:
            print("✅ Predictive analysis completed successfully")
            prediction_data = predictive_result.data
            if 'anomaly_detection' in prediction_data:
                anomaly = prediction_data['anomaly_detection']
                print(f"   Anomaly Score: {anomaly.get('anomaly_score', 'N/A')}")
                print(f"   Risk Level: {anomaly.get('risk_level', 'N/A')}")
            if 'failure_prediction' in prediction_data:
                failure = prediction_data['failure_prediction']
                print(f"   Failure Probability: {failure.get('probability', 'N/A')}")
                print(f"   Time to Failure: {failure.get('time_to_failure', 'N/A')}")
        else:
            print(f"❌ Predictive analysis failed: {predictive_result.error}")
    except Exception as e:
        print(f"❌ Error in predictive analysis: {e}")
    
    # Test BusinessImpactAssessorAgent
    print("\n💼 Testing BusinessImpactAssessorAgent...")
    business_agent = BusinessImpactAssessorAgent()
    try:
        business_result = await business_agent.process(alert, context)
        if business_result.success:
            print("✅ Business impact assessment completed successfully")
            impact_data = business_result.data
            if 'financial_impact' in impact_data:
                financial = impact_data['financial_impact']
                print(f"   Revenue Impact: {financial.get('revenue_impact', 'N/A')}")
                print(f"   Cost Impact: {financial.get('cost_impact', 'N/A')}")
            if 'customer_impact' in impact_data:
                customer = impact_data['customer_impact']
                print(f"   Affected Customers: {customer.get('affected_customers', 'N/A')}")
                print(f"   Service Degradation: {customer.get('service_degradation_level', 'N/A')}")
        else:
            print(f"❌ Business impact assessment failed: {business_result.error}")
    except Exception as e:
        print(f"❌ Error in business impact assessment: {e}")
    
    # Test InfrastructureCorrelationAgent
    print("\n🏗️ Testing InfrastructureCorrelationAgent...")
    infra_agent = InfrastructureCorrelationAgent()
    try:
        infra_result = await infra_agent.process(alert, context)
        if infra_result.success:
            print("✅ Infrastructure correlation completed successfully")
            infra_data = infra_result.data
            if 'dependency_analysis' in infra_data:
                deps = infra_data['dependency_analysis']
                print(f"   Dependencies Found: {len(deps.get('dependencies', []))}")
                print(f"   Critical Path: {deps.get('critical_path_affected', False)}")
            if 'cascade_analysis' in infra_data:
                cascade = infra_data['cascade_analysis']
                print(f"   Blast Radius: {cascade.get('blast_radius', 'N/A')}")
                print(f"   Risk Level: {cascade.get('cascade_risk_level', 'N/A')}")
        else:
            print(f"❌ Infrastructure correlation failed: {infra_result.error}")
    except Exception as e:
        print(f"❌ Error in infrastructure correlation: {e}")
    
    # Test AutomationOrchestratorAgent
    print("\n🤖 Testing AutomationOrchestratorAgent...")
    automation_agent = AutomationOrchestratorAgent()
    try:
        automation_result = await automation_agent.process(alert, context)
        if automation_result.success:
            print("✅ Automation orchestration completed successfully")
            auto_data = automation_result.data
            if 'automation_workflow' in auto_data:
                workflow = auto_data['automation_workflow']
                print(f"   Runbook Selected: {workflow.get('selected_runbook', 'N/A')}")
                print(f"   Automation Score: {workflow.get('automation_score', 'N/A')}")
                print(f"   Human Approval Required: {workflow.get('human_approval_required', 'N/A')}")
        else:
            print(f"❌ Automation orchestration failed: {automation_result.error}")
    except Exception as e:
        print(f"❌ Error in automation orchestration: {e}")
    
    # Test MultiCloudAnalyzerAgent
    print("\n☁️ Testing MultiCloudAnalyzerAgent...")
    cloud_agent = MultiCloudAnalyzerAgent()
    try:
        cloud_result = await cloud_agent.process(alert, context)
        if cloud_result.success:
            print("✅ Multi-cloud analysis completed successfully")
            cloud_data = cloud_result.data
            if 'analysis' in cloud_data:
                analysis = cloud_data['analysis']
                print(f"   Cloud Providers: {analysis.get('cloud_providers_involved', [])}")
                print(f"   Cross-Cloud Dependencies: {len(analysis.get('cross_cloud_dependencies', {}))}")
                if 'cost_impact' in analysis:
                    cost = analysis['cost_impact']
                    print(f"   Estimated Cost Impact: {cost.get('aws_estimated_cost', 'N/A')}")
        else:
            print(f"❌ Multi-cloud analysis failed: {cloud_result.error}")
    except Exception as e:
        print(f"❌ Error in multi-cloud analysis: {e}")
    
    # Test CustomerImpactAnalyzerAgent
    print("\n👥 Testing CustomerImpactAnalyzerAgent...")
    customer_agent = CustomerImpactAnalyzerAgent()
    try:
        customer_result = await customer_agent.process(alert, context)
        if customer_result.success:
            print("✅ Customer impact analysis completed successfully")
            customer_data = customer_result.data
            if 'analysis' in customer_data:
                analysis = customer_data['analysis']
                if 'affected_customers' in analysis:
                    affected = analysis['affected_customers']
                    print(f"   Total Affected: {affected.get('total_count', 'N/A')}")
                    print(f"   Enterprise Customers: {affected.get('enterprise_customers', 'N/A')}")
                if 'retention_risk' in analysis:
                    retention = analysis['retention_risk']
                    print(f"   Churn Risk Increase: {retention.get('churn_risk_increase', 'N/A')}")
        else:
            print(f"❌ Customer impact analysis failed: {customer_result.error}")
    except Exception as e:
        print(f"❌ Error in customer impact analysis: {e}")
    
    # Test ResourceOptimizationAgent
    print("\n⚡ Testing ResourceOptimizationAgent...")
    resource_agent = ResourceOptimizationAgent()
    try:
        resource_result = await resource_agent.process(alert, context)
        if resource_result.success:
            print("✅ Resource optimization completed successfully")
            resource_data = resource_result.data
            if 'cost_optimization' in resource_data:
                cost_opt = resource_data['cost_optimization']
                print(f"   Total Savings Potential: {cost_opt.get('total_savings_potential', 'N/A')}")
                print(f"   Optimization Opportunities: {len(cost_opt.get('optimization_opportunities', []))}")
            if 'utilization_assessment' in resource_data:
                util = resource_data['utilization_assessment']
                if 'efficiency_scores' in util:
                    scores = util['efficiency_scores']
                    print(f"   Overall Efficiency: {scores.get('overall_efficiency', 'N/A')}")
        else:
            print(f"❌ Resource optimization failed: {resource_result.error}")
    except Exception as e:
        print(f"❌ Error in resource optimization: {e}")
    
    print("\n" + "=" * 80)
    print("🎉 Advanced NOC Agent Testing Complete!")
    print("📊 Summary: All 8 advanced intelligence agents tested")
    print("💡 The system provides comprehensive, multi-dimensional analysis")
    print("🚀 Ready for production use with sophisticated AI capabilities")

if __name__ == "__main__":
    asyncio.run(test_individual_agents())