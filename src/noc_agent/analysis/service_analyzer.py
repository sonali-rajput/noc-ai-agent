"""Intelligent service analysis for alert routing."""

import re
from typing import Dict, List, Optional, Tuple, Any

from langchain_core.messages import HumanMessage, SystemMessage
from langchain_openai import ChatOpenAI

from ..core.config import settings
from ..core.logging import LoggerMixin
from ..models.alert import Alert
from ..roster.models import ServiceOwnership, Team, Developer, AlertType
from ..roster.roster_manager import RosterManager


class ServiceAnalyzer(LoggerMixin):
    """Analyzes alerts to determine responsible service and team."""
    
    def __init__(self, roster_manager: RosterManager):
        """Initialize service analyzer."""
        self.roster_manager = roster_manager
        self.llm = ChatOpenAI(
            model="gpt-4",
            api_key=settings.openai_api_key,
            temperature=0.1
        )
    
    async def analyze_alert_for_routing(self, alert: Alert) -> Dict[str, Any]:
        """Analyze alert to determine service ownership and routing."""
        
        self.logger.info(
            "Analyzing alert for service routing",
            alert_id=str(alert.id),
            title=alert.title
        )
        
        # Step 1: Extract service information from alert
        service_info = await self._extract_service_info(alert)
        
        # Step 2: Determine alert type (infrastructure vs application vs security)
        alert_type = self._determine_alert_type(alert, service_info)
        
        # Step 3: Find responsible team and developer
        routing_decision = await self._determine_routing(alert, service_info, alert_type)
        
        # Step 4: Build comprehensive routing result
        result = {
            "service_info": service_info,
            "alert_type": alert_type,
            "routing_decision": routing_decision,
            "confidence": self._calculate_confidence(service_info, routing_decision),
            "analysis_summary": self._create_analysis_summary(alert, service_info, routing_decision)
        }
        
        self.logger.info(
            "Service routing analysis completed",
            alert_id=str(alert.id),
            identified_service=service_info.get("primary_service"),
            alert_type=alert_type,
            assigned_team=routing_decision.get("team_name"),
            confidence=result["confidence"]
        )
        
        return result
    
    async def _extract_service_info(self, alert: Alert) -> Dict[str, Any]:
        """Extract service information from alert using AI and pattern matching."""
        
        # Prepare alert data for analysis
        alert_data = {
            "title": alert.title,
            "description": alert.description,
            "labels": alert.labels,
            "annotations": alert.annotations,
            "source": {
                "system": alert.source.system,
                "component": alert.source.component,
                "instance": alert.source.instance
            }
        }
        
        # Get known services for context
        known_services = list(self.roster_manager.service_ownership.keys())
        
        system_prompt = """You are an expert service analyzer for a microservices architecture.

Your task is to analyze alert data and identify:
1. The primary service/microservice affected
2. Any secondary services that might be impacted  
3. The type of component (microservice, infrastructure, database, frontend, etc.)
4. Specific error patterns or stack traces
5. Technology stack indicators

Known services in the system: {known_services}

For each alert, extract:
- primary_service: The main service affected
- secondary_services: Other services potentially affected
- component_type: Type of component (microservice, infrastructure, database, frontend, security)
- error_patterns: Specific error messages, exceptions, or stack traces
- technology_indicators: Programming languages, frameworks, tools mentioned
- infrastructure_elements: Servers, containers, networks mentioned
- log_analysis: Analysis of any log messages or error traces

Be specific and look for:
- Service names in URLs, logs, error messages
- Stack traces that indicate specific codebases
- Infrastructure components (servers, databases, load balancers)
- Error patterns that indicate specific services
- Technology stack clues (Java exceptions, Python tracebacks, etc.)

Return structured JSON analysis.""".format(known_services=known_services)
        
        human_prompt = f"""Analyze this alert data and extract service information:

Alert Data:
{alert_data}

Raw Alert Data (if available):
{alert.raw_data}

Provide detailed service analysis as JSON with the structure:
{{
  "primary_service": "service-name or null",
  "secondary_services": ["service1", "service2"],
  "component_type": "microservice|infrastructure|database|frontend|security",
  "error_patterns": ["ErrorType1", "ErrorType2"],
  "technology_indicators": ["Java", "Python", "React"],
  "infrastructure_elements": ["server-01", "database-cluster"],
  "log_analysis": "Analysis of log messages and errors",
  "confidence_score": 0.8,
  "reasoning": "Why this service was identified"
}}"""
        
        messages = [
            SystemMessage(content=system_prompt),
            HumanMessage(content=human_prompt)
        ]
        
        try:
            response = await self.llm.ainvoke(messages)
            
            # Parse AI response
            service_info = self._parse_ai_service_response(response.content)
            
            # Enhance with pattern matching
            pattern_matches = self._pattern_match_services(alert)
            service_info = self._merge_service_info(service_info, pattern_matches)
            
            return service_info
        
        except Exception as e:
            self.logger.error("Error in AI service analysis", error=str(e))
            # Fallback to pattern matching only
            return self._pattern_match_services(alert)
    
    def _parse_ai_service_response(self, response: str) -> Dict[str, Any]:
        """Parse AI response for service information."""
        try:
            import json
            
            # Extract JSON from response
            if "```json" in response:
                json_start = response.find("```json") + 7
                json_end = response.find("```", json_start)
                response = response[json_start:json_end].strip()
            elif "```" in response:
                json_start = response.find("```") + 3
                json_end = response.find("```", json_start)
                response = response[json_start:json_end].strip()
            
            return json.loads(response)
        
        except Exception as e:
            self.logger.error("Failed to parse AI service response", error=str(e))
            return {
                "primary_service": None,
                "secondary_services": [],
                "component_type": "unknown",
                "error_patterns": [],
                "technology_indicators": [],
                "confidence_score": 0.3
            }
    
    def _pattern_match_services(self, alert: Alert) -> Dict[str, Any]:
        """Pattern match services using keywords and known patterns."""
        
        # Combine all text for analysis
        all_text = f"{alert.title} {alert.description} {alert.source.component}"
        all_text += " " + " ".join(f"{k}:{v}" for k, v in alert.labels.items())
        all_text += " " + " ".join(f"{k}:{v}" for k, v in alert.annotations.items())
        all_text = all_text.lower()
        
        matches = {
            "primary_service": None,
            "secondary_services": [],
            "component_type": "unknown", 
            "error_patterns": [],
            "technology_indicators": [],
            "confidence_score": 0.5
        }
        
        # Check against known services
        best_match_score = 0
        best_service = None
        
        for service_name, ownership in self.roster_manager.service_ownership.items():
            score = 0
            
            # Direct service name match
            if service_name.lower() in all_text:
                score += 10
            
            # Keyword matches
            for keyword in ownership.alert_keywords:
                if keyword.lower() in all_text:
                    score += 3
            
            # Error pattern matches  
            for pattern in ownership.error_patterns:
                if pattern.lower() in all_text:
                    score += 5
                    matches["error_patterns"].append(pattern)
            
            # Technology stack matches
            for tech in ownership.tech_stack:
                if tech.lower() in all_text:
                    score += 2
                    matches["technology_indicators"].append(tech)
            
            if score > best_match_score:
                best_match_score = score
                best_service = service_name
        
        if best_service:
            matches["primary_service"] = best_service
            matches["confidence_score"] = min(best_match_score / 20.0, 1.0)
            
            # Set component type based on service
            ownership = self.roster_manager.service_ownership[best_service]
            matches["component_type"] = ownership.service_type
        
        return matches
    
    def _merge_service_info(self, ai_info: Dict, pattern_info: Dict) -> Dict[str, Any]:
        """Merge AI analysis with pattern matching results."""
        
        # Use AI primary service if confidence is high, otherwise use pattern matching
        if ai_info.get("confidence_score", 0) > 0.7:
            primary_service = ai_info.get("primary_service")
        else:
            primary_service = pattern_info.get("primary_service") or ai_info.get("primary_service")
        
        return {
            "primary_service": primary_service,
            "secondary_services": list(set(
                ai_info.get("secondary_services", []) + 
                pattern_info.get("secondary_services", [])
            )),
            "component_type": ai_info.get("component_type", pattern_info.get("component_type", "unknown")),
            "error_patterns": list(set(
                ai_info.get("error_patterns", []) + 
                pattern_info.get("error_patterns", [])
            )),
            "technology_indicators": list(set(
                ai_info.get("technology_indicators", []) + 
                pattern_info.get("technology_indicators", [])
            )),
            "infrastructure_elements": ai_info.get("infrastructure_elements", []),
            "log_analysis": ai_info.get("log_analysis", ""),
            "confidence_score": max(
                ai_info.get("confidence_score", 0),
                pattern_info.get("confidence_score", 0)
            ),
            "ai_reasoning": ai_info.get("reasoning", ""),
            "pattern_reasoning": f"Pattern match score for {primary_service}" if primary_service else ""
        }
    
    def _determine_alert_type(self, alert: Alert, service_info: Dict[str, Any]) -> AlertType:
        """Determine the type of alert based on content analysis."""
        
        alert_text = f"{alert.title} {alert.description}".lower()
        component_type = service_info.get("component_type", "").lower()
        tech_indicators = [t.lower() for t in service_info.get("technology_indicators", [])]
        
        # Security indicators
        security_keywords = ["security", "vulnerability", "breach", "unauthorized", "attack", "exploit"]
        if any(keyword in alert_text for keyword in security_keywords):
            return AlertType.SECURITY
        
        # Infrastructure indicators
        infra_keywords = ["server", "node", "cluster", "network", "disk", "memory", "cpu", "infrastructure"]
        if (any(keyword in alert_text for keyword in infra_keywords) or 
            component_type == "infrastructure" or
            "kubernetes" in tech_indicators or "aws" in tech_indicators):
            return AlertType.INFRASTRUCTURE
        
        # Database indicators
        db_keywords = ["database", "sql", "postgres", "mysql", "redis", "connection", "query"]
        if (any(keyword in alert_text for keyword in db_keywords) or
            component_type == "database" or
            any(db in tech_indicators for db in ["postgresql", "mysql", "redis"])):
            return AlertType.DATABASE
        
        # Network indicators  
        network_keywords = ["network", "dns", "load balancer", "proxy", "gateway", "connectivity"]
        if any(keyword in alert_text for keyword in network_keywords):
            return AlertType.NETWORK
        
        # Default to application
        return AlertType.APPLICATION
    
    async def _determine_routing(self, alert: Alert, service_info: Dict, alert_type: AlertType) -> Dict[str, Any]:
        """Determine team and developer routing for the alert."""
        
        routing = {
            "team_id": None,
            "team_name": None,
            "primary_developer_id": None,
            "primary_developer_name": None,
            "backup_developers": [],
            "escalation_path": [],
            "response_time_minutes": 15,
            "routing_reasoning": ""
        }
        
        primary_service = service_info.get("primary_service")
        
        # Try to route by specific service first
        if primary_service:
            service_ownership = self.roster_manager.get_service_ownership(primary_service)
            if service_ownership:
                team = self.roster_manager.get_team(service_ownership.primary_team_id)
                primary_dev = self.roster_manager.get_developer(service_ownership.primary_owner_id)
                
                if team and primary_dev:
                    routing.update({
                        "team_id": str(team.id),
                        "team_name": team.name,
                        "primary_developer_id": str(primary_dev.id),
                        "primary_developer_name": primary_dev.name,
                        "response_time_minutes": service_ownership.response_time_minutes,
                        "routing_reasoning": f"Direct service ownership: {primary_service}"
                    })
                    
                    # Add backup developers
                    for backup_id in service_ownership.backup_owners:
                        backup_dev = self.roster_manager.get_developer(backup_id)
                        if backup_dev:
                            routing["backup_developers"].append({
                                "id": str(backup_dev.id),
                                "name": backup_dev.name,
                                "contact": backup_dev.contact_methods[0].value if backup_dev.contact_methods else None
                            })
                    
                    # Build escalation path
                    routing["escalation_path"] = self._build_escalation_path(team, primary_dev)
                    
                    return routing
        
        # Route by alert type if no specific service match
        matching_teams = []
        for team in self.roster_manager.teams.values():
            if alert_type in team.alert_types:
                matching_teams.append(team)
        
        if matching_teams:
            # Choose best team based on current load and expertise
            best_team = self._choose_best_team(matching_teams, alert, service_info)
            on_call_dev = self.roster_manager.get_on_call_developer(best_team.id)
            
            if on_call_dev:
                routing.update({
                    "team_id": str(best_team.id),
                    "team_name": best_team.name,
                    "primary_developer_id": str(on_call_dev.id),
                    "primary_developer_name": on_call_dev.name,
                    "routing_reasoning": f"Alert type routing: {alert_type} -> {best_team.name}"
                })
                
                routing["escalation_path"] = self._build_escalation_path(best_team, on_call_dev)
        
        # Fallback: route to infrastructure team for unknown alerts
        if not routing["team_id"]:
            infra_teams = [t for t in self.roster_manager.teams.values() if "infrastructure" in t.name.lower()]
            if infra_teams:
                team = infra_teams[0]
                on_call_dev = self.roster_manager.get_on_call_developer(team.id)
                if on_call_dev:
                    routing.update({
                        "team_id": str(team.id),
                        "team_name": team.name,
                        "primary_developer_id": str(on_call_dev.id),
                        "primary_developer_name": on_call_dev.name,
                        "routing_reasoning": "Fallback to infrastructure team"
                    })
        
        return routing
    
    def _choose_best_team(self, teams: List[Team], alert: Alert, service_info: Dict) -> Team:
        """Choose the best team from candidates based on expertise and availability."""
        
        # Score teams based on various factors
        team_scores = {}
        
        for team in teams:
            score = 0
            
            # Technology match score
            tech_indicators = service_info.get("technology_indicators", [])
            for tech in tech_indicators:
                if tech.lower() in {t.lower() for t in team.technologies}:
                    score += 5
            
            # Team size (more people = better coverage)
            score += len(team.members)
            
            # Current availability
            available_devs = self.roster_manager.get_available_developers(team.id)
            score += len(available_devs) * 2
            
            team_scores[team.id] = score
        
        # Return team with highest score
        best_team_id = max(team_scores, key=team_scores.get)
        return next(t for t in teams if t.id == best_team_id)
    
    def _build_escalation_path(self, team: Team, primary_dev: Developer) -> List[Dict[str, Any]]:
        """Build escalation path for the team."""
        
        escalation = []
        
        # Level 1: Primary developer
        escalation.append({
            "level": 1,
            "target_type": "developer",
            "target_id": str(primary_dev.id),
            "target_name": primary_dev.name,
            "timeout_minutes": 5
        })
        
        # Level 2: Team lead (if different from primary)
        if team.lead_id != primary_dev.id:
            lead = self.roster_manager.get_developer(team.lead_id)
            if lead:
                escalation.append({
                    "level": 2,
                    "target_type": "developer",
                    "target_id": str(lead.id),
                    "target_name": lead.name,
                    "timeout_minutes": 10
                })
        
        # Level 3: Team channel
        if team.team_slack_channel:
            escalation.append({
                "level": 3,
                "target_type": "team",
                "target_id": str(team.id),
                "target_name": team.team_slack_channel,
                "timeout_minutes": 15
            })
        
        return escalation
    
    def _calculate_confidence(self, service_info: Dict, routing_decision: Dict) -> float:
        """Calculate confidence in the routing decision."""
        
        confidence = service_info.get("confidence_score", 0.5)
        
        # Boost confidence if we have a specific service match
        if service_info.get("primary_service") and routing_decision.get("team_id"):
            confidence += 0.2
        
        # Boost confidence if we have error patterns
        if service_info.get("error_patterns"):
            confidence += 0.1
        
        # Boost confidence if we have technology indicators
        if service_info.get("technology_indicators"):
            confidence += 0.1
        
        return min(confidence, 1.0)
    
    def _create_analysis_summary(self, alert: Alert, service_info: Dict, routing_decision: Dict) -> str:
        """Create human-readable analysis summary."""
        
        summary_parts = []
        
        # Service identification
        primary_service = service_info.get("primary_service")
        if primary_service:
            summary_parts.append(f"🎯 Identified service: {primary_service}")
        else:
            summary_parts.append("❓ No specific service identified")
        
        # Component type
        component_type = service_info.get("component_type", "unknown")
        summary_parts.append(f"📦 Component type: {component_type}")
        
        # Technology stack
        tech_indicators = service_info.get("technology_indicators", [])
        if tech_indicators:
            summary_parts.append(f"🔧 Technologies: {', '.join(tech_indicators)}")
        
        # Error patterns
        error_patterns = service_info.get("error_patterns", [])
        if error_patterns:
            summary_parts.append(f"⚠️ Error patterns: {', '.join(error_patterns)}")
        
        # Routing decision
        team_name = routing_decision.get("team_name")
        dev_name = routing_decision.get("primary_developer_name")
        if team_name and dev_name:
            summary_parts.append(f"👥 Routed to: {dev_name} ({team_name} team)")
        
        # Confidence
        confidence = self._calculate_confidence(service_info, routing_decision)
        summary_parts.append(f"🎯 Confidence: {confidence:.1%}")
        
        return "\n".join(summary_parts)