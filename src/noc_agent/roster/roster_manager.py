"""Roster management system for developers and teams."""

import json
from datetime import datetime, time
from pathlib import Path
from typing import Dict, List, Optional, Set
from uuid import UUID

from ..core.logging import LoggerMixin
from .models import Developer, Team, ServiceOwnership, ContactMethod, DeveloperStatus, AlertType


class RosterManager(LoggerMixin):
    """Manages developer roster, teams, and service ownership."""
    
    def __init__(self, data_file: Optional[str] = None):
        """Initialize roster manager."""
        self.data_file = data_file or "roster_data.json"
        self.developers: Dict[UUID, Developer] = {}
        self.teams: Dict[UUID, Team] = {}
        self.service_ownership: Dict[str, ServiceOwnership] = {}
        self._load_sample_data()
    
    def _load_sample_data(self):
        """Load sample roster data."""
        self.logger.info("Loading sample roster data")
        
        # Create sample developers
        developers_data = [
            {
                "name": "Alice Chen",
                "email": "alice.chen@company.com",
                "username": "alice.chen",
                "employee_id": "EMP001",
                "skills": [
                    {"name": "Python", "proficiency": 9, "years_experience": 5},
                    {"name": "Kubernetes", "proficiency": 8, "years_experience": 3},
                    {"name": "AWS", "proficiency": 7, "years_experience": 4}
                ],
                "primary_languages": ["Python", "Go"],
                "specializations": ["Infrastructure", "DevOps", "Platform Engineering"],
                "seniority_level": "senior",
                "years_at_company": 3.5,
                "owned_services": {"auth-service", "user-service", "api-gateway"},
                "contact_methods": [
                    {"method": "phone", "value": "+1-555-0101", "priority": 1, "is_primary": True},
                    {"method": "slack", "value": "@alice.chen", "priority": 2},
                    {"method": "email", "value": "alice.chen@company.com", "priority": 3}
                ],
                "escalation_priority": 2
            },
            {
                "name": "Bob Rodriguez",
                "email": "bob.rodriguez@company.com", 
                "username": "bob.rodriguez",
                "employee_id": "EMP002",
                "skills": [
                    {"name": "Java", "proficiency": 9, "years_experience": 7},
                    {"name": "Spring Boot", "proficiency": 8, "years_experience": 5},
                    {"name": "PostgreSQL", "proficiency": 8, "years_experience": 6}
                ],
                "primary_languages": ["Java", "Kotlin"],
                "specializations": ["Backend Development", "Microservices", "Database Design"],
                "seniority_level": "senior",
                "years_at_company": 4.2,
                "owned_services": {"payment-service", "order-service", "inventory-service"},
                "contact_methods": [
                    {"method": "phone", "value": "+1-555-0102", "priority": 1, "is_primary": True},
                    {"method": "slack", "value": "@bob.rodriguez", "priority": 2}
                ],
                "escalation_priority": 1
            },
            {
                "name": "Carol Kim",
                "email": "carol.kim@company.com",
                "username": "carol.kim", 
                "employee_id": "EMP003",
                "skills": [
                    {"name": "React", "proficiency": 9, "years_experience": 4},
                    {"name": "TypeScript", "proficiency": 8, "years_experience": 3},
                    {"name": "Node.js", "proficiency": 7, "years_experience": 3}
                ],
                "primary_languages": ["JavaScript", "TypeScript"],
                "specializations": ["Frontend Development", "UI/UX", "Web Performance"],
                "seniority_level": "mid", 
                "years_at_company": 2.1,
                "owned_services": {"web-frontend", "mobile-api", "notification-service"},
                "contact_methods": [
                    {"method": "phone", "value": "+1-555-0103", "priority": 1, "is_primary": True},
                    {"method": "slack", "value": "@carol.kim", "priority": 2}
                ],
                "escalation_priority": 3
            },
            {
                "name": "David Park",
                "email": "david.park@company.com",
                "username": "david.park",
                "employee_id": "EMP004", 
                "skills": [
                    {"name": "Docker", "proficiency": 9, "years_experience": 6},
                    {"name": "Terraform", "proficiency": 8, "years_experience": 4},
                    {"name": "Monitoring", "proficiency": 9, "years_experience": 5}
                ],
                "primary_languages": ["Python", "Bash"],
                "specializations": ["Infrastructure", "Monitoring", "SRE"],
                "seniority_level": "lead",
                "years_at_company": 5.8,
                "owned_services": {"monitoring-stack", "logging-service", "metrics-collector"},
                "contact_methods": [
                    {"method": "phone", "value": "+1-555-0104", "priority": 1, "is_primary": True},
                    {"method": "slack", "value": "@david.park", "priority": 2}
                ],
                "escalation_priority": 1
            },
            {
                "name": "Emma Thompson", 
                "email": "emma.thompson@company.com",
                "username": "emma.thompson",
                "employee_id": "EMP005",
                "skills": [
                    {"name": "Security", "proficiency": 9, "years_experience": 8},
                    {"name": "Penetration Testing", "proficiency": 8, "years_experience": 6},
                    {"name": "Compliance", "proficiency": 7, "years_experience": 5}
                ],
                "primary_languages": ["Python", "Go"],
                "specializations": ["Security", "Compliance", "Incident Response"],
                "seniority_level": "principal",
                "years_at_company": 6.5,
                "owned_services": {"security-scanner", "auth-gateway", "audit-service"},
                "contact_methods": [
                    {"method": "phone", "value": "+1-555-0105", "priority": 1, "is_primary": True},
                    {"method": "slack", "value": "@emma.thompson", "priority": 2}
                ],
                "escalation_priority": 1
            }
        ]
        
        # Create developer objects
        for dev_data in developers_data:
            developer = Developer(**dev_data)
            self.developers[developer.id] = developer
        
        # Create teams
        dev_list = list(self.developers.values())
        
        # Infrastructure Team
        infra_team = Team(
            name="Infrastructure",
            description="Platform, DevOps, and Infrastructure team",
            lead_id=dev_list[0].id,  # Alice
            members={dev_list[0].id, dev_list[3].id},  # Alice, David
            owned_services={"auth-service", "user-service", "api-gateway", "monitoring-stack", "logging-service"},
            alert_types={AlertType.INFRASTRUCTURE, AlertType.NETWORK, AlertType.MONITORING},
            technologies={"Kubernetes", "AWS", "Docker", "Terraform", "Python"},
            current_on_call=dev_list[0].id,
            backup_on_call=dev_list[3].id,
            team_slack_channel="#infrastructure",
            team_email="infrastructure@company.com"
        )
        self.teams[infra_team.id] = infra_team
        
        # Backend Team 
        backend_team = Team(
            name="Backend",
            description="Backend services and APIs team",
            lead_id=dev_list[1].id,  # Bob
            members={dev_list[1].id},  # Bob
            owned_services={"payment-service", "order-service", "inventory-service"},
            alert_types={AlertType.APPLICATION, AlertType.DATABASE},
            technologies={"Java", "Spring Boot", "PostgreSQL", "Microservices"},
            current_on_call=dev_list[1].id,
            team_slack_channel="#backend",
            team_email="backend@company.com"
        )
        self.teams[backend_team.id] = backend_team
        
        # Frontend Team
        frontend_team = Team(
            name="Frontend", 
            description="Frontend and user experience team",
            lead_id=dev_list[2].id,  # Carol
            members={dev_list[2].id},  # Carol
            owned_services={"web-frontend", "mobile-api", "notification-service"},
            alert_types={AlertType.APPLICATION},
            technologies={"React", "TypeScript", "Node.js"},
            current_on_call=dev_list[2].id,
            team_slack_channel="#frontend",
            team_email="frontend@company.com"
        )
        self.teams[frontend_team.id] = frontend_team
        
        # Security Team
        security_team = Team(
            name="Security",
            description="Security and compliance team", 
            lead_id=dev_list[4].id,  # Emma
            members={dev_list[4].id},  # Emma
            owned_services={"security-scanner", "auth-gateway", "audit-service"},
            alert_types={AlertType.SECURITY},
            technologies={"Security", "Compliance", "Python", "Go"},
            current_on_call=dev_list[4].id,
            team_slack_channel="#security",
            team_email="security@company.com"
        )
        self.teams[security_team.id] = security_team
        
        # Create service ownership mappings
        services = [
            {
                "service_name": "auth-service",
                "service_type": "microservice",
                "primary_team_id": infra_team.id,
                "primary_owner_id": dev_list[0].id,  # Alice
                "tech_stack": ["Python", "FastAPI", "Redis"],
                "repositories": ["auth-service"],
                "alert_keywords": ["auth", "authentication", "login", "token"],
                "error_patterns": ["AuthenticationError", "TokenExpired", "InvalidCredentials"],
                "response_time_minutes": 10
            },
            {
                "service_name": "payment-service", 
                "service_type": "microservice",
                "primary_team_id": backend_team.id,
                "primary_owner_id": dev_list[1].id,  # Bob
                "tech_stack": ["Java", "Spring Boot", "PostgreSQL"],
                "repositories": ["payment-service"],
                "alert_keywords": ["payment", "transaction", "billing", "stripe"],
                "error_patterns": ["PaymentException", "TransactionFailed", "BillingError"],
                "response_time_minutes": 5
            },
            {
                "service_name": "web-frontend",
                "service_type": "frontend",
                "primary_team_id": frontend_team.id, 
                "primary_owner_id": dev_list[2].id,  # Carol
                "tech_stack": ["React", "TypeScript", "Webpack"],
                "repositories": ["web-frontend"],
                "alert_keywords": ["frontend", "ui", "web", "browser"],
                "error_patterns": ["TypeError", "ReferenceError", "NetworkError"],
                "response_time_minutes": 15
            },
            {
                "service_name": "monitoring-stack",
                "service_type": "infrastructure", 
                "primary_team_id": infra_team.id,
                "primary_owner_id": dev_list[3].id,  # David
                "tech_stack": ["Prometheus", "Grafana", "AlertManager"],
                "repositories": ["monitoring-config"],
                "alert_keywords": ["monitoring", "metrics", "grafana", "prometheus"],
                "error_patterns": ["MetricCollectionFailed", "AlertManagerDown"],
                "response_time_minutes": 10
            },
            {
                "service_name": "security-scanner",
                "service_type": "security",
                "primary_team_id": security_team.id,
                "primary_owner_id": dev_list[4].id,  # Emma
                "tech_stack": ["Python", "Security Tools"],
                "repositories": ["security-scanner"],
                "alert_keywords": ["security", "vulnerability", "scan", "compliance"],
                "error_patterns": ["SecurityException", "VulnerabilityDetected"],
                "response_time_minutes": 5
            }
        ]
        
        for service_data in services:
            service = ServiceOwnership(**service_data)
            self.service_ownership[service.service_name] = service
        
        self.logger.info(
            "Sample roster data loaded",
            developers=len(self.developers),
            teams=len(self.teams), 
            services=len(self.service_ownership)
        )
    
    def get_developer(self, developer_id: UUID) -> Optional[Developer]:
        """Get developer by ID."""
        return self.developers.get(developer_id)
    
    def get_team(self, team_id: UUID) -> Optional[Team]:
        """Get team by ID."""
        return self.teams.get(team_id)
    
    def get_service_ownership(self, service_name: str) -> Optional[ServiceOwnership]:
        """Get service ownership by service name."""
        return self.service_ownership.get(service_name)
    
    def find_developers_by_skill(self, skill_name: str, min_proficiency: int = 5) -> List[Developer]:
        """Find developers with specific skill."""
        matching_devs = []
        for dev in self.developers.values():
            for skill in dev.skills:
                if skill.name.lower() == skill_name.lower() and skill.proficiency >= min_proficiency:
                    matching_devs.append(dev)
                    break
        return matching_devs
    
    def find_team_by_service(self, service_name: str) -> Optional[Team]:
        """Find team responsible for a service."""
        for team in self.teams.values():
            if service_name in team.owned_services:
                return team
        return None
    
    def get_on_call_developer(self, team_id: UUID) -> Optional[Developer]:
        """Get current on-call developer for a team."""
        team = self.get_team(team_id)
        if team and team.current_on_call:
            return self.get_developer(team.current_on_call)
        return None
    
    def get_available_developers(self, team_id: Optional[UUID] = None) -> List[Developer]:
        """Get available developers, optionally filtered by team."""
        available = []
        for dev in self.developers.values():
            if dev.status in [DeveloperStatus.AVAILABLE, DeveloperStatus.ON_CALL]:
                if team_id is None:
                    available.append(dev)
                else:
                    team = self.get_team(team_id)
                    if team and dev.id in team.members:
                        available.append(dev)
        return available
    
    def get_developer_contact_info(self, developer_id: UUID, method: ContactMethod) -> Optional[str]:
        """Get contact information for developer."""
        dev = self.get_developer(developer_id)
        if not dev:
            return None
        
        for contact in dev.contact_methods:
            if contact.method == method:
                return contact.value
        return None