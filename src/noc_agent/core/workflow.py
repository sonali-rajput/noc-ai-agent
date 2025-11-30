"""LangGraph workflow for NOC alert processing."""

from typing import Any, Dict, List, Literal, Optional, TypedDict

from langgraph.graph import END, StateGraph
from langgraph.checkpoint.memory import MemorySaver

from ..agents.manager import ManagerAgent
from ..agents.metrics_evaluation import MetricsEvaluationAgent
from ..agents.rca import RCAAgent
from ..agents.triage import TriageAgent
from ..agents.security_analyzer import SecurityAnalyzerAgent
from ..agents.performance_analyzer import PerformanceAnalyzerAgent
from ..agents.dependency_tracker import DependencyTrackerAgent
from ..agents.sla_monitor import SLAMonitorAgent
from ..agents.cost_analyzer import CostAnalyzerAgent
from ..agents.compliance_checker import ComplianceCheckerAgent
from ..agents.communication_coordinator import CommunicationCoordinatorAgent
from ..agents.predictive_analytics import PredictiveAnalyticsAgent
from ..agents.business_impact_assessor import BusinessImpactAssessorAgent
from ..agents.infrastructure_correlation import InfrastructureCorrelationAgent
from ..agents.automation_orchestrator import AutomationOrchestratorAgent
from ..agents.knowledge_base import KnowledgeBaseAgent
from ..agents.multi_cloud_analyzer import MultiCloudAnalyzerAgent
from ..agents.customer_impact_analyzer import CustomerImpactAnalyzerAgent
from ..agents.resource_optimization import ResourceOptimizationAgent
from ..core.logging import LoggerMixin
from ..models.alert import Alert, AlertStatus


class AlertProcessingState(TypedDict):
    """State for alert processing workflow."""
    alert: Alert
    context: Dict[str, Any]
    current_agent: str
    next_agent: Optional[str]
    processing_complete: bool
    error: Optional[str]


class NOCWorkflow(LoggerMixin):
    """LangGraph workflow for NOC alert processing."""
    
    def __init__(self):
        """Initialize the workflow with agents."""
        self.manager = ManagerAgent()
        self.metrics_evaluator = MetricsEvaluationAgent()
        self.rca_agent = RCAAgent()
        self.triage_agent = TriageAgent()
        
        # Add specialized analysis agents
        self.security_analyzer = SecurityAnalyzerAgent()
        self.performance_analyzer = PerformanceAnalyzerAgent()
        self.dependency_tracker = DependencyTrackerAgent()
        self.sla_monitor = SLAMonitorAgent()
        self.cost_analyzer = CostAnalyzerAgent()
        self.compliance_checker = ComplianceCheckerAgent()
        self.communication_coordinator = CommunicationCoordinatorAgent()
        
        # Add advanced intelligence agents
        self.predictive_analytics = PredictiveAnalyticsAgent()
        self.business_impact_assessor = BusinessImpactAssessorAgent()
        self.infrastructure_correlation = InfrastructureCorrelationAgent()
        self.automation_orchestrator = AutomationOrchestratorAgent()
        self.knowledge_base = KnowledgeBaseAgent()
        self.multi_cloud_analyzer = MultiCloudAnalyzerAgent()
        self.customer_impact_analyzer = CustomerImpactAnalyzerAgent()
        self.resource_optimization = ResourceOptimizationAgent()
        
        # Create workflow graph
        self.graph = self._create_workflow_graph()
        
        # Compile the graph with memory
        self.compiled_graph = self.graph.compile(
            checkpointer=MemorySaver()
        )
    
    def _create_workflow_graph(self) -> StateGraph:
        """Create the LangGraph workflow."""
        
        # Define the workflow graph
        workflow = StateGraph(AlertProcessingState)
        
        # Add nodes for each agent
        workflow.add_node("manager", self._manager_node)
        workflow.add_node("metrics_evaluation", self._metrics_evaluation_node)
        workflow.add_node("security_analysis", self._security_analysis_node)
        workflow.add_node("performance_analysis", self._performance_analysis_node)
        workflow.add_node("dependency_tracking", self._dependency_tracking_node)
        workflow.add_node("sla_monitoring", self._sla_monitoring_node)
        workflow.add_node("cost_analysis", self._cost_analysis_node)
        workflow.add_node("compliance_check", self._compliance_check_node)
        workflow.add_node("rca", self._rca_node)
        workflow.add_node("communication_coordination", self._communication_coordination_node)
        workflow.add_node("triage", self._triage_node)
        workflow.add_node("notification", self._notification_node)
        workflow.add_node("complete", self._complete_node)
        
        # Define the entry point
        workflow.set_entry_point("manager")
        
        # Define conditional edges based on manager decisions
        workflow.add_conditional_edges(
            "manager",
            self._route_from_manager,
            {
                "metrics_evaluation": "metrics_evaluation",
                "security_analysis": "security_analysis",
                "performance_analysis": "performance_analysis",
                "dependency_tracking": "dependency_tracking",
                "sla_monitoring": "sla_monitoring",
                "cost_analysis": "cost_analysis",
                "compliance_check": "compliance_check",
                "rca": "rca",
                "communication_coordination": "communication_coordination",
                "triage": "triage",
                "complete": "complete",
                "error": END
            }
        )
        
        # All analysis agents go back to manager for next routing decision
        workflow.add_edge("metrics_evaluation", "manager")
        workflow.add_edge("security_analysis", "manager")
        workflow.add_edge("performance_analysis", "manager")
        workflow.add_edge("dependency_tracking", "manager")
        workflow.add_edge("sla_monitoring", "manager")
        workflow.add_edge("cost_analysis", "manager")
        workflow.add_edge("compliance_check", "manager")
        workflow.add_edge("rca", "manager")
        workflow.add_edge("communication_coordination", "manager")
        
        # Triage goes to notification
        workflow.add_edge("triage", "notification")
        
        # Notification goes to complete
        workflow.add_edge("notification", "complete")
        
        # Complete is the end
        workflow.add_edge("complete", END)
        
        return workflow
    
    def _set_agent_caller(self, agent, caller_name: str):
        """Set the caller for an agent to track who called it."""
        if hasattr(agent, 'set_caller'):
            agent.set_caller(caller_name)
    
    async def _manager_node(self, state: AlertProcessingState) -> AlertProcessingState:
        """Manager agent processing node."""
        try:
            self.logger.info(
                f"Manager processing alert {str(state['alert'].id)} with status {state['alert'].status}"
            )
            
            # Manager is always called by the workflow itself or previous agents
            caller = state.get("current_agent", "workflow")
            self._set_agent_caller(self.manager, caller)
            
            result = await self.manager.process(state["alert"], state["context"])
            
            if result.success:
                state["context"].update(result.data)
                state["next_agent"] = result.data.get("next_agent")
                state["current_agent"] = "manager"
            else:
                state["error"] = result.error
                state["next_agent"] = "error"
            
            return state
            
        except Exception as e:
            self.logger.error(f"Manager node error: {str(e)}")
            state["error"] = str(e)
            state["next_agent"] = "error"
            return state
    
    async def _metrics_evaluation_node(self, state: AlertProcessingState) -> AlertProcessingState:
        """Metrics evaluation agent processing node."""
        try:
            self.logger.info(
                f"Metrics evaluation processing alert {str(state['alert'].id)}"
            )
            
            # Track agent execution
            if "agents_used" not in state["context"]:
                state["context"]["agents_used"] = []
            state["context"]["agents_used"].append("metrics_evaluation")
            
            self._set_agent_caller(self.metrics_evaluator, "manager")
            result = await self.metrics_evaluator.process(state["alert"], state["context"])
            
            if result.success:
                state["context"].update(result.data)
                state["alert"].status = AlertStatus.EVALUATING
                
                self.logger.info(
                    f"Metrics evaluation completed for alert {str(state['alert'].id)} - has_enrichment_data={bool(state['alert'].enrichment_data)}"
                )
            else:
                state["error"] = result.error
            
            state["current_agent"] = "metrics_evaluation"
            return state
            
        except Exception as e:
            self.logger.error(f"Metrics evaluation node error: {str(e)}")
            state["error"] = str(e)
            return state
    
    async def _security_analysis_node(self, state: AlertProcessingState) -> AlertProcessingState:
        """Security analysis agent processing node."""
        try:
            self._set_agent_caller(self.security_analyzer, "manager")
            result = await self.security_analyzer.process(state["alert"], state["context"])
            
            if result.success:
                state["context"].update(result.data)
            else:
                state["error"] = result.error
            
            state["current_agent"] = "security_analysis"
            return state
        except Exception as e:
            self.logger.error(f"Security analysis node error: {str(e)}")
            state["error"] = str(e)
            return state
    
    async def _performance_analysis_node(self, state: AlertProcessingState) -> AlertProcessingState:
        """Performance analysis agent processing node."""
        try:
            self._set_agent_caller(self.performance_analyzer, "manager")
            result = await self.performance_analyzer.process(state["alert"], state["context"])
            
            if result.success:
                state["context"].update(result.data)
            else:
                state["error"] = result.error
            
            state["current_agent"] = "performance_analysis"
            return state
        except Exception as e:
            self.logger.error(f"Performance analysis node error: {str(e)}")
            state["error"] = str(e)
            return state
    
    async def _dependency_tracking_node(self, state: AlertProcessingState) -> AlertProcessingState:
        """Dependency tracking agent processing node."""
        try:
            self._set_agent_caller(self.dependency_tracker, "manager")
            result = await self.dependency_tracker.process(state["alert"], state["context"])
            
            if result.success:
                state["context"].update(result.data)
            else:
                state["error"] = result.error
            
            state["current_agent"] = "dependency_tracking"
            return state
        except Exception as e:
            self.logger.error(f"Dependency tracking node error: {str(e)}")
            state["error"] = str(e)
            return state
    
    async def _sla_monitoring_node(self, state: AlertProcessingState) -> AlertProcessingState:
        """SLA monitoring agent processing node."""
        try:
            self._set_agent_caller(self.sla_monitor, "manager")
            result = await self.sla_monitor.process(state["alert"], state["context"])
            
            if result.success:
                state["context"].update(result.data)
            else:
                state["error"] = result.error
            
            state["current_agent"] = "sla_monitoring"
            return state
        except Exception as e:
            self.logger.error(f"SLA monitoring node error: {str(e)}")
            state["error"] = str(e)
            return state
    
    async def _cost_analysis_node(self, state: AlertProcessingState) -> AlertProcessingState:
        """Cost analysis agent processing node."""
        try:
            self._set_agent_caller(self.cost_analyzer, "manager")
            result = await self.cost_analyzer.process(state["alert"], state["context"])
            
            if result.success:
                state["context"].update(result.data)
            else:
                state["error"] = result.error
            
            state["current_agent"] = "cost_analysis"
            return state
        except Exception as e:
            self.logger.error(f"Cost analysis node error: {str(e)}")
            state["error"] = str(e)
            return state
    
    async def _compliance_check_node(self, state: AlertProcessingState) -> AlertProcessingState:
        """Compliance checking agent processing node."""
        try:
            self._set_agent_caller(self.compliance_checker, "manager")
            result = await self.compliance_checker.process(state["alert"], state["context"])
            
            if result.success:
                state["context"].update(result.data)
            else:
                state["error"] = result.error
            
            state["current_agent"] = "compliance_check"
            return state
        except Exception as e:
            self.logger.error(f"Compliance check node error: {str(e)}")
            state["error"] = str(e)
            return state
    
    async def _communication_coordination_node(self, state: AlertProcessingState) -> AlertProcessingState:
        """Communication coordination agent processing node."""
        try:
            self._set_agent_caller(self.communication_coordinator, "manager")
            result = await self.communication_coordinator.process(state["alert"], state["context"])
            
            if result.success:
                state["context"].update(result.data)
            else:
                state["error"] = result.error
            
            state["current_agent"] = "communication_coordination"
            return state
        except Exception as e:
            self.logger.error(f"Communication coordination node error: {str(e)}")
            state["error"] = str(e)
            return state
    
    async def _rca_node(self, state: AlertProcessingState) -> AlertProcessingState:
        """RCA agent processing node."""
        try:
            self.logger.info(
                f"RCA processing alert {str(state['alert'].id)}"
            )
            
            # Track agent execution
            if "agents_used" not in state["context"]:
                state["context"]["agents_used"] = []
            state["context"]["agents_used"].append("rca")
            
            self._set_agent_caller(self.rca_agent, "manager")
            result = await self.rca_agent.process(state["alert"], state["context"])
            
            if result.success:
                state["context"].update(result.data)
                state["alert"].status = AlertStatus.ANALYZING
                
                # Ensure alert object updates are preserved in state
                # The RCA agent should have updated alert.root_cause_analysis
                self.logger.info(
                    f"RCA completed for alert {str(state['alert'].id)} - has_rca_data={bool(state['alert'].root_cause_analysis)}"
                )
            else:
                state["error"] = result.error
            
            state["current_agent"] = "rca"
            return state
            
        except Exception as e:
            self.logger.error(f"RCA node error: {str(e)}")
            state["error"] = str(e)
            return state
    
    async def _triage_node(self, state: AlertProcessingState) -> AlertProcessingState:
        """Triage agent processing node."""
        try:
            self.logger.info(
                f"Triage processing alert {str(state['alert'].id)}"
            )
            
            # Track agent execution
            if "agents_used" not in state["context"]:
                state["context"]["agents_used"] = []
            state["context"]["agents_used"].append("triage")
            
            self._set_agent_caller(self.triage_agent, "manager")
            result = await self.triage_agent.process(state["alert"], state["context"])
            
            if result.success:
                state["context"].update(result.data)
                state["alert"].status = AlertStatus.TRIAGING
                
                # Ensure alert object updates are preserved in state
                # The Triage agent should have updated alert.triage_result
                self.logger.info(
                    f"Triage completed for alert {str(state['alert'].id)} - has_triage_data={bool(state['alert'].triage_result)}, has_rca_data={bool(state['alert'].root_cause_analysis)}"
                )
            else:
                state["error"] = result.error
            
            state["current_agent"] = "triage"
            return state
            
        except Exception as e:
            self.logger.error(f"Triage node error: {str(e)}")
            state["error"] = str(e)
            return state
    
    async def _notification_node(self, state: AlertProcessingState) -> AlertProcessingState:
        """Notification processing node."""
        try:
            # Calculate processing time at notification
            from datetime import datetime
            start_time = state["context"].get("start_time")
            print(f"WORKFLOW_DEBUG: Notification node - start_time = {start_time}")
            if start_time:
                current_time = datetime.utcnow()
                processing_time = (current_time - start_time).total_seconds()
                state["context"]["processing_time"] = processing_time
                print(f"WORKFLOW_DEBUG: Notification node - calculated processing_time = {processing_time}")
            else:
                print("WORKFLOW_DEBUG: Notification node - start_time is None!")
            
            self.logger.info(
                f"Processing notifications for alert {str(state['alert'].id)} - has_triage_data={bool(state['alert'].triage_result)}, has_rca_data={bool(state['alert'].root_cause_analysis)}, processing_time={state['context'].get('processing_time', 0)}, agents_used={state['context'].get('agents_used', [])}"
            )
            
            # Send Slack notification with processing results
            await self._send_slack_notification(state["alert"], state["context"])
            
            # Get notification plan from triage result
            triage_result = state["alert"].triage_result
            if triage_result and triage_result.get("notification_plan"):
                notification_plan = triage_result["notification_plan"]
                
                # Process notifications
                notifications_sent = await self._send_notifications(
                    state["alert"], 
                    notification_plan
                )
                
                state["context"]["notifications_sent"] = notifications_sent
                state["alert"].status = AlertStatus.NOTIFYING
            
            state["current_agent"] = "notification"
            return state
            
        except Exception as e:
            self.logger.error(f"Notification node error: {str(e)}")
            state["error"] = str(e)
            return state
    
    async def _complete_node(self, state: AlertProcessingState) -> AlertProcessingState:
        """Complete processing node."""
        try:
            print(f"WORKFLOW_DEBUG: Complete node reached for alert {state['alert'].id}")
            self.logger.info(
                f"Completing alert processing for {str(state['alert'].id)}"
            )
            
            state["alert"].status = AlertStatus.RESOLVED
            state["processing_complete"] = True
            state["current_agent"] = "complete"
            print(f"WORKFLOW_DEBUG: Alert status set to RESOLVED")
            
            # Log final processing summary
            self.logger.info(
                f"Alert processing completed for {str(state['alert'].id)} - final_status={state['alert'].status}, processing_steps={len(state['alert'].agent_processing_log)}"
            )
            
            return state
            
        except Exception as e:
            self.logger.error(f"Complete node error: {str(e)}")
            state["error"] = str(e)
            return state
    
    def _route_from_manager(self, state: AlertProcessingState) -> Literal[
        "metrics_evaluation", "security_analysis", "performance_analysis", 
        "dependency_tracking", "sla_monitoring", "cost_analysis", "compliance_check",
        "rca", "communication_coordination", "triage", "complete", "error"
    ]:
        """Route from manager based on next_agent decision."""
        
        if state.get("error"):
            return "error"
        
        next_agent = state.get("next_agent", "complete")
        
        # Validate routing decisions
        valid_routes = [
            "metrics_evaluation", "security_analysis", "performance_analysis",
            "dependency_tracking", "sla_monitoring", "cost_analysis", "compliance_check",
            "rca", "communication_coordination", "triage", "complete"
        ]
        
        if next_agent not in valid_routes:
            self.logger.warning(
                "Invalid routing decision from manager",
                next_agent=next_agent,
                valid_routes=valid_routes
            )
            return "complete"
        
        return next_agent
    
    async def _send_notifications(
        self, 
        alert: Alert, 
        notification_plan: Dict[str, Any]
    ) -> List[Dict[str, Any]]:
        """Send notifications based on the plan."""
        notifications_sent = []
        
        for channel in notification_plan.get("channels", []):
            try:
                # This would integrate with actual notification services
                notification_result = {
                    "channel": channel["type"],
                    "target": channel["target"],
                    "status": "sent",
                    "timestamp": alert.updated_at.isoformat()
                }
                
                self.logger.info(
                    "Notification sent",
                    alert_id=str(alert.id),
                    channel=channel["type"],
                    target=channel["target"]
                )
                
                notifications_sent.append(notification_result)
                
            except Exception as e:
                self.logger.error(
                    "Failed to send notification",
                    alert_id=str(alert.id),
                    channel=channel["type"],
                    error=str(e)
                )
                
                notifications_sent.append({
                    "channel": channel["type"],
                    "target": channel["target"],
                    "status": "failed",
                    "error": str(e),
                    "timestamp": alert.updated_at.isoformat()
                })
        
        return notifications_sent
    
    async def _send_slack_notification(self, alert: Alert, context: Dict[str, Any]):
        """Send notification to Slack with processing results."""
        try:
            # Import here to avoid circular imports
            from ..notifications.slack_sender import slack_sender
            
            # Build processing summary
            processing_summary = {
                "total_processing_time_seconds": context.get("processing_time", 0),
                "agents_involved": context.get("agents_used", []),
                "triage_result": alert.triage_result,
                "root_cause_analysis": alert.root_cause_analysis,
                "actions_taken": context.get("actions_taken", [])
            }
            
            # Log detailed information before sending to Slack
            print(f"WORKFLOW_DEBUG: Preparing Slack notification for alert {alert.id}")
            print(f"WORKFLOW_DEBUG: Alert status = {alert.status}")
            print(f"WORKFLOW_DEBUG: Processing time = {context.get('processing_time', 0)}")
            print(f"WORKFLOW_DEBUG: Agents used = {context.get('agents_used', [])}")
            
            self.logger.info(
                f"Preparing Slack notification data for alert {str(alert.id)} - status={alert.status}, processing_time={context.get('processing_time', 0)}, agents_used={context.get('agents_used', [])}, has_triage={bool(alert.triage_result)}, has_rca={bool(alert.root_cause_analysis)}, has_enrichment={bool(alert.enrichment_data)}"
            )
            
            # Add additional context from triage
            additional_context = {}
            if alert.triage_result:
                triage = alert.triage_result
                additional_context.update({
                    "assigned_to": triage.get("primary_developer", "Unknown"),
                    "escalation_level": triage.get("escalation_level", 1),
                    "root_cause": alert.root_cause_analysis.get("summary", "Unknown") if alert.root_cause_analysis else "Unknown"
                })
            
            # Send completion notification
            success = await slack_sender.send_processing_complete_notification(
                alert, 
                processing_summary,
                channel=None  # Use default channel
            )
            
            if success:
                self.logger.info(
                    f"Slack notification sent successfully for alert {str(alert.id)}"
                )
            else:
                self.logger.warning(
                    f"Failed to send Slack notification for alert {str(alert.id)}"
                )
                
        except Exception as e:
            self.logger.error(
                f"Error sending Slack notification for alert {str(alert.id)}: {str(e)}"
            )
    
    async def process_alert(self, alert: Alert) -> AlertProcessingState:
        """Process an alert through the complete workflow."""
        
        from datetime import datetime
        start_time = datetime.utcnow()
        
        initial_state: AlertProcessingState = {
            "alert": alert,
            "context": {
                "workflow_started": True,
                "start_time": start_time,
                "agents_used": [],
                "processing_time": 0  # Initialize processing time
            },
            "current_agent": "manager",
            "next_agent": None,
            "processing_complete": False,
            "error": None
        }
        
        try:
            # Run the workflow
            config = {"configurable": {"thread_id": str(alert.id)}}
            
            final_state = await self.compiled_graph.ainvoke(
                initial_state,
                config=config
            )
            
            # Calculate total processing time
            end_time = datetime.utcnow()
            processing_time = (end_time - start_time).total_seconds()
            final_state["context"]["processing_time"] = processing_time
            
            self.logger.info(
                f"Workflow processing completed for alert {str(alert.id)} - processing_time={processing_time}, agents_used={final_state['context'].get('agents_used', [])}, has_triage_data={bool(final_state['alert'].triage_result)}, has_rca_data={bool(final_state['alert'].root_cause_analysis)}"
            )
            
            return final_state
            
        except Exception as e:
            self.logger.error(
                f"Workflow execution error for alert {str(alert.id)}: {str(e)}"
            )
            
            initial_state["error"] = str(e)
            initial_state["processing_complete"] = True
            
            return initial_state
    
    async def get_workflow_state(self, alert_id: str) -> Optional[AlertProcessingState]:
        """Get current workflow state for an alert."""
        try:
            config = {"configurable": {"thread_id": alert_id}}
            state = await self.compiled_graph.aget_state(config)
            return state.values if state else None
        except Exception as e:
            self.logger.error(
                f"Error getting workflow state for alert {alert_id}: {str(e)}"
            )
            return None