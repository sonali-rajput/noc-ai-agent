"""Command line interface for NOC agent."""

import asyncio
import json
from typing import Optional

import typer
from rich import print
from rich.console import Console
from rich.table import Table

from .api.main import app as fastapi_app
from .core.config import settings
from .core.logging import configure_logging, get_logger
from .core.workflow import NOCWorkflow
from .models.alert import Alert, AlertSeverity, AlertSource

# Configure logging
configure_logging()
logger = get_logger("cli")

# Create Typer app
app = typer.Typer(help="NOC Agent CLI")
console = Console()


@app.command()
def serve(
    host: str = typer.Option(settings.mcp_server_host, help="Host to bind to"),
    port: int = typer.Option(settings.mcp_server_port, help="Port to bind to"),
    reload: bool = typer.Option(settings.debug, help="Enable auto-reload"),
):
    """Start the NOC agent API server."""
    import uvicorn
    
    console.print(f"🚀 Starting NOC Agent server on {host}:{port}")
    
    uvicorn.run(
        "noc_agent.api.main:app",
        host=host,
        port=port,
        reload=reload,
        log_level=settings.log_level.lower()
    )


@app.command()
def process_alert(
    title: str = typer.Argument(..., help="Alert title"),
    description: str = typer.Argument(..., help="Alert description"),
    severity: AlertSeverity = typer.Option(AlertSeverity.MEDIUM, help="Alert severity"),
    system: str = typer.Option("unknown", help="Source system"),
    component: str = typer.Option("unknown", help="Source component"),
    environment: str = typer.Option("production", help="Environment"),
):
    """Process a single alert through the workflow."""
    
    async def _process():
        # Create alert
        alert = Alert(
            title=title,
            description=description,
            severity=severity,
            source=AlertSource(
                system=system,
                component=component,
                environment=environment
            )
        )
        
        console.print(f"📝 Created alert: {alert.id}")
        console.print(f"   Title: {alert.title}")
        console.print(f"   Severity: {alert.severity}")
        console.print(f"   Source: {alert.source.system}/{alert.source.component}")
        console.print()
        
        # Initialize workflow
        workflow = NOCWorkflow()
        console.print("🔄 Starting workflow processing...")
        
        # Process alert
        final_state = await workflow.process_alert(alert)
        
        # Display results
        if final_state.get("error"):
            console.print(f"❌ Processing failed: {final_state['error']}")
        else:
            console.print("✅ Processing completed successfully!")
            
            # Show processing summary
            alert = final_state["alert"]
            
            table = Table(title="Processing Summary")
            table.add_column("Step", style="cyan")
            table.add_column("Status", style="green")
            table.add_column("Details", style="yellow")
            
            if alert.enrichment_data:
                table.add_row(
                    "Metrics Evaluation", 
                    "✅ Complete",
                    f"Data quality: {alert.enrichment_data.get('data_quality', 'unknown')}"
                )
            
            if alert.root_cause_analysis:
                rca = alert.root_cause_analysis
                table.add_row(
                    "Root Cause Analysis",
                    "✅ Complete", 
                    f"Confidence: {rca.get('confidence', 'unknown')}"
                )
            
            if alert.triage_result:
                triage = alert.triage_result
                table.add_row(
                    "Triage",
                    "✅ Complete",
                    f"Team: {triage.get('primary_team', 'unknown')}"
                )
            
            console.print(table)
            
            # Show final status
            console.print(f"\n🎯 Final Status: {alert.status}")
            console.print(f"📊 Processing Steps: {len(alert.agent_processing_log)}")
    
    asyncio.run(_process())


@app.command()
def test_agents():
    """Test individual agents with sample data."""
    
    async def _test():
        # Create test alert
        alert = Alert(
            title="High Memory Usage Alert",
            description="Memory usage exceeded 85% threshold on web server",
            severity=AlertSeverity.HIGH,
            source=AlertSource(
                system="monitoring",
                component="web-server-01",
                environment="production"
            ),
            labels={"service": "web", "environment": "prod"},
            annotations={"runbook": "https://runbooks.example.com/memory"}
        )
        
        console.print("🧪 Testing individual agents...")
        console.print(f"Test alert: {alert.title}")
        console.print()
        
        # Test Manager Agent
        from .agents.manager import ManagerAgent
        manager = ManagerAgent()
        
        console.print("🎯 Testing Manager Agent...")
        result = await manager.process(alert, {})
        
        if result.success:
            console.print("✅ Manager Agent: SUCCESS")
            console.print(f"   Next agent: {result.data.get('next_agent')}")
            console.print(f"   Priority: {result.data.get('priority')}")
        else:
            console.print(f"❌ Manager Agent: FAILED - {result.error}")
        
        console.print()
        
        # Test Metrics Evaluation Agent
        from .agents.metrics_evaluation import MetricsEvaluationAgent
        metrics_agent = MetricsEvaluationAgent()
        
        console.print("📊 Testing Metrics Evaluation Agent...")
        result = await metrics_agent.process(alert, {})
        
        if result.success:
            console.print("✅ Metrics Evaluation Agent: SUCCESS")
            console.print(f"   Data quality: {result.data.get('data_quality')}")
            console.print(f"   Recommendations: {len(result.data.get('next_recommendations', []))}")
        else:
            console.print(f"❌ Metrics Evaluation Agent: FAILED - {result.error}")
        
        console.print()
        
        # Test RCA Agent (needs enrichment data)
        if alert.enrichment_data:
            from .agents.rca import RCAAgent
            rca_agent = RCAAgent()
            
            console.print("🔍 Testing RCA Agent...")
            result = await rca_agent.process(alert, {})
            
            if result.success:
                console.print("✅ RCA Agent: SUCCESS")
                console.print(f"   Root cause: {result.data.get('root_cause', 'N/A')[:50]}...")
                console.print(f"   Confidence: {result.data.get('confidence')}")
            else:
                console.print(f"❌ RCA Agent: FAILED - {result.error}")
        
        console.print()
        
        # Test Triage Agent (needs RCA data)
        if alert.root_cause_analysis:
            from .agents.triage import TriageAgent
            triage_agent = TriageAgent()
            
            console.print("👥 Testing Triage Agent...")
            result = await triage_agent.process(alert, {})
            
            if result.success:
                console.print("✅ Triage Agent: SUCCESS")
                console.print(f"   Primary team: {result.data.get('primary_team')}")
                console.print(f"   Urgency: {result.data.get('urgency_level')}")
            else:
                console.print(f"❌ Triage Agent: FAILED - {result.error}")
        
        console.print("\n🎉 Agent testing completed!")
    
    asyncio.run(_test())


@app.command()
def config():
    """Show current configuration."""
    
    table = Table(title="NOC Agent Configuration")
    table.add_column("Setting", style="cyan")
    table.add_column("Value", style="green")
    
    # Core settings
    table.add_row("Environment", settings.environment)
    table.add_row("Log Level", settings.log_level)
    table.add_row("Debug Mode", str(settings.debug))
    
    # API settings
    table.add_row("API Host", settings.mcp_server_host)
    table.add_row("API Port", str(settings.mcp_server_port))
    
    # LLM settings
    table.add_row("Manager Model", settings.manager_agent_model)
    table.add_row("Metrics Model", settings.metrics_agent_model)
    table.add_row("RCA Model", settings.rca_agent_model)
    table.add_row("Triage Model", settings.triage_agent_model)
    
    # External services
    table.add_row("Grafana URL", settings.grafana_url)
    table.add_row("Database URL", settings.database_url[:50] + "..." if len(settings.database_url) > 50 else settings.database_url)
    table.add_row("Redis URL", settings.redis_url)
    
    console.print(table)


@app.command()
def version():
    """Show version information."""
    from . import __version__
    
    console.print(f"NOC Agent v{__version__}")
    console.print("Multi-LLM Network Operations Center Agent System")


if __name__ == "__main__":
    app()