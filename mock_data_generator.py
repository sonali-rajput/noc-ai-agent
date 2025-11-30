#!/usr/bin/env python3
"""
Mock Data Generator for NOC System Testing

Generates realistic test data including:
- Diverse alert scenarios
- Historical incident data
- Developer roster information
- Service mapping configurations
- Grafana-style webhook payloads
"""

import json
import random
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional
from dataclasses import dataclass
from enum import Enum

from src.noc_agent.models.alert import Alert, AlertSeverity, AlertSource


class AlertCategory(Enum):
    """Categories of alerts for realistic scenario generation"""
    DATABASE = "database"
    INFRASTRUCTURE = "infrastructure"
    APPLICATION = "application"
    SECURITY = "security"
    NETWORK = "network"
    STORAGE = "storage"
    PERFORMANCE = "performance"


@dataclass
class MockDeveloper:
    """Mock developer for roster management"""
    id: str
    name: str
    email: str
    team: str
    skills: List[str]
    on_call_priority: int  # 1 = primary, 2 = secondary, etc.
    response_time_minutes: int
    expertise_level: str  # junior, mid, senior, principal


@dataclass
class MockService:
    """Mock service for routing decisions"""
    name: str
    team: str
    primary_developer_id: str
    backup_developer_id: str
    technologies: List[str]
    business_criticality: str  # low, medium, high, critical


class MockDataGenerator:
    """Generates comprehensive mock data for NOC testing"""
    
    def __init__(self):
        self.developers = self._create_mock_developers()
        self.services = self._create_mock_services()
        self.alert_templates = self._create_alert_templates()
    
    def _create_mock_developers(self) -> List[MockDeveloper]:
        """Create realistic developer roster"""
        return [
            # Database Team
            MockDeveloper(
                id="dev_001",
                name="Sarah Chen",
                email="sarah.chen@company.com",
                team="database",
                skills=["postgresql", "mongodb", "redis", "sql_optimization", "database_architecture"],
                on_call_priority=1,
                response_time_minutes=5,
                expertise_level="senior"
            ),
            MockDeveloper(
                id="dev_002", 
                name="Mike Rodriguez",
                email="mike.rodriguez@company.com",
                team="database",
                skills=["mysql", "elasticsearch", "database_monitoring", "performance_tuning"],
                on_call_priority=2,
                response_time_minutes=10,
                expertise_level="mid"
            ),
            
            # Infrastructure Team
            MockDeveloper(
                id="dev_003",
                name="Alice Johnson",
                email="alice.johnson@company.com",
                team="infrastructure",
                skills=["kubernetes", "docker", "aws", "terraform", "monitoring"],
                on_call_priority=1,
                response_time_minutes=7,
                expertise_level="principal"
            ),
            MockDeveloper(
                id="dev_004",
                name="Bob Wilson",
                email="bob.wilson@company.com", 
                team="infrastructure",
                skills=["linux", "networking", "load_balancing", "nginx", "prometheus"],
                on_call_priority=2,
                response_time_minutes=12,
                expertise_level="senior"
            ),
            
            # Security Team
            MockDeveloper(
                id="dev_005",
                name="Diana Kim",
                email="diana.kim@company.com",
                team="security",
                skills=["security_analysis", "incident_response", "forensics", "compliance"],
                on_call_priority=1,
                response_time_minutes=8,
                expertise_level="senior"
            ),
            
            # Application Team  
            MockDeveloper(
                id="dev_006",
                name="Carlos Martinez",
                email="carlos.martinez@company.com",
                team="application",
                skills=["python", "api_development", "microservices", "debugging"],
                on_call_priority=1,
                response_time_minutes=15,
                expertise_level="senior"
            ),
            MockDeveloper(
                id="dev_007",
                name="Emily Foster",
                email="emily.foster@company.com",
                team="application", 
                skills=["javascript", "react", "frontend", "user_experience"],
                on_call_priority=2,
                response_time_minutes=20,
                expertise_level="mid"
            ),
            
            # On-call Rotation
            MockDeveloper(
                id="dev_008", 
                name="David Park",
                email="david.park@company.com",
                team="oncall",
                skills=["general_troubleshooting", "escalation", "coordination"],
                on_call_priority=1,
                response_time_minutes=10,
                expertise_level="senior"
            )
        ]
    
    def _create_mock_services(self) -> List[MockService]:
        """Create realistic service mappings"""
        return [
            MockService(
                name="user-service-db",
                team="database", 
                primary_developer_id="dev_001",
                backup_developer_id="dev_002",
                technologies=["postgresql", "redis"],
                business_criticality="critical"
            ),
            MockService(
                name="api-gateway",
                team="infrastructure",
                primary_developer_id="dev_003", 
                backup_developer_id="dev_004",
                technologies=["nginx", "kubernetes", "load_balancer"],
                business_criticality="critical"
            ),
            MockService(
                name="payment-service",
                team="application",
                primary_developer_id="dev_006",
                backup_developer_id="dev_007", 
                technologies=["python", "fastapi", "postgresql"],
                business_criticality="critical"
            ),
            MockService(
                name="auth-service",
                team="security",
                primary_developer_id="dev_005",
                backup_developer_id="dev_008",
                technologies=["oauth", "jwt", "security_monitoring"],
                business_criticality="high"
            ),
            MockService(
                name="storage-cluster",
                team="infrastructure", 
                primary_developer_id="dev_004",
                backup_developer_id="dev_003",
                technologies=["aws_ebs", "storage_monitoring"],
                business_criticality="high"
            )
        ]
    
    def _create_alert_templates(self) -> Dict[AlertCategory, List[Dict[str, Any]]]:
        """Create realistic alert templates by category"""
        return {
            AlertCategory.DATABASE: [
                {
                    "title": "Database Connection Pool Exhausted",
                    "description": "PostgreSQL connection pool at {utilization}% utilization, max connections reached",
                    "severity_options": [AlertSeverity.CRITICAL, AlertSeverity.HIGH],
                    "components": ["postgresql-primary", "postgresql-replica", "redis-cluster"],
                    "systems": ["user-service-db", "analytics-db", "cache-cluster"],
                    "metrics": {
                        "connection_pool_usage": lambda: random.uniform(90, 100),
                        "query_response_time_ms": lambda: random.uniform(1000, 5000),
                        "active_connections": lambda: random.randint(95, 100)
                    }
                },
                {
                    "title": "Database Query Performance Degradation", 
                    "description": "Average query response time increased to {response_time}ms (normal <100ms)",
                    "severity_options": [AlertSeverity.HIGH, AlertSeverity.MEDIUM],
                    "components": ["postgresql-primary", "mysql-master"],
                    "systems": ["user-service-db", "order-db"],
                    "metrics": {
                        "avg_query_time_ms": lambda: random.uniform(500, 3000),
                        "slow_query_count": lambda: random.randint(50, 200),
                        "cpu_utilization": lambda: random.uniform(70, 95)
                    }
                },
                {
                    "title": "Database Replication Lag Critical",
                    "description": "Replica database lagging {lag_seconds} seconds behind primary", 
                    "severity_options": [AlertSeverity.CRITICAL, AlertSeverity.HIGH],
                    "components": ["postgresql-replica", "mysql-replica"],
                    "systems": ["user-service-db", "analytics-db"],
                    "metrics": {
                        "replication_lag_seconds": lambda: random.uniform(30, 300),
                        "replica_status": lambda: "lagging",
                        "primary_write_rate": lambda: random.uniform(100, 500)
                    }
                }
            ],
            
            AlertCategory.INFRASTRUCTURE: [
                {
                    "title": "Kubernetes Node High Resource Usage",
                    "description": "K8s worker node {node_name} showing {cpu_usage}% CPU and {memory_usage}% memory utilization",
                    "severity_options": [AlertSeverity.HIGH, AlertSeverity.MEDIUM],
                    "components": ["worker-node-1", "worker-node-2", "master-node"],
                    "systems": ["kubernetes-cluster", "k8s-monitoring"],
                    "metrics": {
                        "cpu_utilization": lambda: random.uniform(85, 98),
                        "memory_utilization": lambda: random.uniform(80, 95),
                        "pod_count": lambda: random.randint(50, 100)
                    }
                },
                {
                    "title": "Load Balancer High Error Rate",
                    "description": "API Gateway showing {error_rate}% error rate (normal <1%)",
                    "severity_options": [AlertSeverity.CRITICAL, AlertSeverity.HIGH],
                    "components": ["nginx-ingress", "aws-alb", "haproxy"],
                    "systems": ["api-gateway", "load-balancer"],
                    "metrics": {
                        "error_rate_percent": lambda: random.uniform(5, 25),
                        "response_time_ms": lambda: random.uniform(200, 1000),
                        "active_connections": lambda: random.randint(1000, 5000)
                    }
                },
                {
                    "title": "Container Restart Loop Detected",
                    "description": "Pod {pod_name} restarting continuously, {restart_count} restarts in last hour",
                    "severity_options": [AlertSeverity.HIGH, AlertSeverity.MEDIUM],
                    "components": ["application-pod", "database-pod", "worker-pod"],
                    "systems": ["kubernetes-cluster", "container-monitoring"], 
                    "metrics": {
                        "restart_count": lambda: random.randint(5, 20),
                        "exit_code": lambda: random.choice([1, 137, 139, 255]),
                        "cpu_limit_hit": lambda: random.choice([True, False])
                    }
                }
            ],
            
            AlertCategory.SECURITY: [
                {
                    "title": "Suspicious Login Activity Detected",
                    "description": "Multiple failed login attempts from {ip_count} unique IP addresses",
                    "severity_options": [AlertSeverity.HIGH, AlertSeverity.MEDIUM],
                    "components": ["auth-service", "login-handler", "security-monitoring"],
                    "systems": ["authentication", "security-system"],
                    "metrics": {
                        "failed_attempts": lambda: random.randint(50, 200),
                        "unique_ips": lambda: random.randint(10, 50), 
                        "countries": lambda: random.randint(3, 10)
                    }
                },
                {
                    "title": "Potential DDoS Attack Detected", 
                    "description": "Unusual traffic pattern detected: {rps} requests/second from {source_count} sources",
                    "severity_options": [AlertSeverity.CRITICAL, AlertSeverity.HIGH],
                    "components": ["waf", "load-balancer", "cdn"],
                    "systems": ["security-system", "traffic-monitoring"],
                    "metrics": {
                        "requests_per_second": lambda: random.uniform(1000, 10000),
                        "source_ip_count": lambda: random.randint(100, 1000),
                        "blocked_requests": lambda: random.randint(500, 5000)
                    }
                }
            ],
            
            AlertCategory.APPLICATION: [
                {
                    "title": "API Response Time Degradation",
                    "description": "API endpoint /api/v1/{endpoint} response time increased to {response_time}ms", 
                    "severity_options": [AlertSeverity.HIGH, AlertSeverity.MEDIUM],
                    "components": ["api-server", "application-backend"],
                    "systems": ["payment-service", "user-service", "order-service"],
                    "metrics": {
                        "response_time_ms": lambda: random.uniform(500, 2000),
                        "error_rate": lambda: random.uniform(2, 10),
                        "throughput_rps": lambda: random.uniform(50, 200)
                    }
                },
                {
                    "title": "Application Memory Leak Detected",
                    "description": "Application {service_name} memory usage continuously increasing: {memory_usage}MB",
                    "severity_options": [AlertSeverity.HIGH, AlertSeverity.MEDIUM], 
                    "components": ["application-pod", "microservice"],
                    "systems": ["payment-service", "user-service"],
                    "metrics": {
                        "memory_usage_mb": lambda: random.uniform(1024, 4096),
                        "memory_growth_rate": lambda: random.uniform(10, 50),
                        "gc_frequency": lambda: random.uniform(0.1, 2)
                    }
                }
            ],
            
            AlertCategory.STORAGE: [
                {
                    "title": "Storage Volume Capacity Warning",
                    "description": "Storage volume at {usage_percent}% capacity, projected full in {days_remaining} days",
                    "severity_options": [AlertSeverity.MEDIUM, AlertSeverity.LOW],
                    "components": ["ebs-volume", "storage-cluster", "filesystem"],
                    "systems": ["storage-cluster", "backup-system"],
                    "metrics": {
                        "usage_percent": lambda: random.uniform(80, 95),
                        "growth_rate_daily": lambda: random.uniform(1, 5),
                        "available_gb": lambda: random.uniform(10, 100)
                    }
                }
            ],
            
            AlertCategory.NETWORK: [
                {
                    "title": "Network Latency Spike Detected",
                    "description": "Network latency increased to {latency_ms}ms between {source} and {destination}",
                    "severity_options": [AlertSeverity.HIGH, AlertSeverity.MEDIUM],
                    "components": ["router", "switch", "firewall"],
                    "systems": ["network-monitoring", "vpc-network"],
                    "metrics": {
                        "latency_ms": lambda: random.uniform(100, 500),
                        "packet_loss_percent": lambda: random.uniform(1, 10),
                        "bandwidth_usage": lambda: random.uniform(80, 95)
                    }
                }
            ],
            
            AlertCategory.PERFORMANCE: [
                {
                    "title": "System Performance Degradation",
                    "description": "Overall system performance degraded: {cpu_usage}% CPU, {memory_usage}% memory",
                    "severity_options": [AlertSeverity.MEDIUM, AlertSeverity.LOW],
                    "components": ["application-server", "web-server", "worker-node"],
                    "systems": ["performance-monitoring", "system-metrics"],
                    "metrics": {
                        "cpu_usage": lambda: random.uniform(70, 90),
                        "memory_usage": lambda: random.uniform(75, 88),
                        "load_average": lambda: random.uniform(2.0, 8.0)
                    }
                }
            ]
        }
    
    def generate_realistic_alert(self, category: Optional[AlertCategory] = None) -> Alert:
        """Generate a realistic alert based on templates"""
        
        # Select random category if not specified
        if not category:
            category = random.choice(list(AlertCategory))
        
        templates = self.alert_templates[category]
        template = random.choice(templates)
        
        # Generate dynamic values
        severity = random.choice(template["severity_options"])
        component = random.choice(template["components"])
        system = random.choice(template["systems"])
        
        # Generate metrics for this alert
        metrics = {}
        for key, generator in template["metrics"].items():
            metrics[key] = generator()
        
        # Format description with generated metrics
        try:
            description = template["description"].format(**metrics)
        except KeyError:
            # Fallback if format keys don't match
            description = template["description"] 
        
        # Create alert with realistic labels
        labels = {
            "category": category.value,
            "team": self._get_team_for_category(category),
            "environment": "production",
            "severity": severity.value,
            "auto_generated": "true"
        }
        
        # Add service-specific labels
        if system in ["user-service-db", "analytics-db"]:
            labels["service"] = "database"
        elif system in ["api-gateway", "load-balancer"]:
            labels["service"] = "infrastructure"
        elif system in ["payment-service", "user-service"]:
            labels["service"] = "application"
        elif system in ["security-system", "authentication"]:
            labels["service"] = "security"
        
        return Alert(
            title=template["title"],
            description=description,
            severity=severity,
            source=AlertSource(
                system=system,
                component=component,
                environment="production"
            ),
            labels=labels,
            raw_data={"metrics": metrics, "template": template["title"]}
        )
    
    def _get_team_for_category(self, category: AlertCategory) -> str:
        """Map alert category to responsible team"""
        mapping = {
            AlertCategory.DATABASE: "database",
            AlertCategory.INFRASTRUCTURE: "infrastructure", 
            AlertCategory.APPLICATION: "application",
            AlertCategory.SECURITY: "security",
            AlertCategory.NETWORK: "infrastructure",
            AlertCategory.STORAGE: "infrastructure",
            AlertCategory.PERFORMANCE: "application"
        }
        return mapping.get(category, "oncall")
    
    def generate_historical_incidents(self, count: int = 20) -> List[Dict[str, Any]]:
        """Generate realistic historical incident data for Weaviate"""
        
        incidents = []
        base_time = datetime.now() - timedelta(days=90)
        
        for i in range(count):
            category = random.choice(list(AlertCategory))
            template = random.choice(self.alert_templates[category])
            
            # Generate incident timeline
            occurred_at = base_time + timedelta(days=random.randint(0, 90))
            duration_minutes = random.randint(15, 480)  # 15 minutes to 8 hours
            resolved_at = occurred_at + timedelta(minutes=duration_minutes)
            
            # Select assignee based on category
            team_name = self._get_team_for_category(category)
            assignee = self._get_developer_by_team(team_name)
            
            incident = {
                "incident_id": f"INC-{2024000 + i}",
                "title": template["title"],
                "description": template["description"][:200] + "...",
                "symptoms": self._generate_symptoms(category),
                "resolution_summary": self._generate_resolution(category),
                "affected_systems": random.sample(template["systems"], random.randint(1, len(template["systems"]))),
                "error_patterns": self._generate_error_patterns(category),
                "business_impact": self._generate_business_impact(),
                "severity": random.choice(template["severity_options"]).value,
                "category": category.value,
                "occurred_at": occurred_at.isoformat(),
                "resolved_at": resolved_at.isoformat(), 
                "duration_minutes": duration_minutes,
                "post_mortem_url": f"https://company.com/postmortem/{2024000 + i}",
                "metrics_at_time": self._generate_metrics_snapshot(template),
                "tags": self._generate_tags(category),
                "assigned_to": [assignee.name] if assignee else [],
                "escalation_path": self._generate_escalation_path(category)
            }
            
            incidents.append(incident)
        
        return incidents
    
    def _get_developer_by_team(self, team_name: str) -> Optional[MockDeveloper]:
        """Get primary developer for team"""
        team_devs = [dev for dev in self.developers if dev.team == team_name]
        if team_devs:
            return min(team_devs, key=lambda d: d.on_call_priority)
        return None
    
    def _generate_symptoms(self, category: AlertCategory) -> str:
        """Generate realistic symptoms based on category"""
        symptoms = {
            AlertCategory.DATABASE: [
                "Slow query performance",
                "Connection timeouts", 
                "High CPU utilization",
                "Memory consumption spikes",
                "Replication lag"
            ],
            AlertCategory.INFRASTRUCTURE: [
                "Pod restarts",
                "High resource usage",
                "Network connectivity issues",
                "Load balancer errors",
                "Service unavailability"
            ],
            AlertCategory.APPLICATION: [
                "API response timeouts",
                "Memory leaks",
                "Error rate increases",
                "Performance degradation",
                "Service crashes"
            ],
            AlertCategory.SECURITY: [
                "Suspicious login patterns", 
                "Unusual traffic spikes",
                "Failed authentication attempts",
                "Potential intrusion indicators",
                "Security policy violations"
            ]
        }
        
        category_symptoms = symptoms.get(category, ["General system issues"])
        return "; ".join(random.sample(category_symptoms, random.randint(2, 4)))
    
    def _generate_resolution(self, category: AlertCategory) -> str:
        """Generate realistic resolution steps"""
        resolutions = {
            AlertCategory.DATABASE: [
                "Optimized slow queries and added indexes",
                "Increased connection pool size",
                "Restarted replica to fix replication lag", 
                "Added database monitoring alerts",
                "Scaled up database instance"
            ],
            AlertCategory.INFRASTRUCTURE: [
                "Restarted affected pods",
                "Scaled up cluster nodes",
                "Fixed network configuration",
                "Updated load balancer rules",
                "Applied infrastructure patches"
            ],
            AlertCategory.APPLICATION: [
                "Fixed memory leak in application code",
                "Optimized API response handling", 
                "Increased resource limits",
                "Deployed application hotfix",
                "Rolled back problematic deployment"
            ],
            AlertCategory.SECURITY: [
                "Blocked suspicious IP addresses",
                "Updated security policies",
                "Investigated and cleared security alerts",
                "Enhanced monitoring rules",
                "Coordinated with security team"
            ]
        }
        
        category_resolutions = resolutions.get(category, ["Applied general fixes"])
        return "; ".join(random.sample(category_resolutions, random.randint(1, 3)))
    
    def _generate_business_impact(self) -> str:
        """Generate realistic business impact description"""
        impacts = [
            "No customer impact",
            "Minor performance degradation",
            "Some users experienced slow responses", 
            "Payment processing delays",
            "User login issues",
            "Service temporarily unavailable",
            "Major customer-facing outage"
        ]
        return random.choice(impacts)
    
    def _generate_error_patterns(self, category: AlertCategory) -> str:
        """Generate realistic error patterns"""
        patterns = {
            AlertCategory.DATABASE: [
                "FATAL: remaining connection slots are reserved",
                "ERROR: deadlock detected",
                "WARNING: could not receive data from client",
                "CRITICAL: WAL archival is failing"
            ],
            AlertCategory.INFRASTRUCTURE: [
                "OOMKilled",
                "CrashLoopBackOff", 
                "ImagePullBackOff",
                "NodeNotReady",
                "PodEvicted"
            ],
            AlertCategory.APPLICATION: [
                "HTTP 500 Internal Server Error",
                "ConnectionTimeout",
                "OutOfMemoryError",
                "NullPointerException",
                "RequestTimeout"
            ]
        }
        
        category_patterns = patterns.get(category, ["GenericError"])
        return random.choice(category_patterns)
    
    def _generate_metrics_snapshot(self, template: Dict[str, Any]) -> Dict[str, Any]:
        """Generate metrics snapshot at incident time"""
        metrics = {}
        for key, generator in template["metrics"].items():
            metrics[key] = generator()
        return metrics
    
    def _generate_tags(self, category: AlertCategory) -> List[str]:
        """Generate realistic tags"""
        base_tags = [category.value, "production", "automated"]
        additional = random.sample([
            "high-priority", "customer-facing", "critical-path", 
            "weekend", "after-hours", "escalated", "resolved"
        ], random.randint(1, 3))
        return base_tags + additional
    
    def _generate_escalation_path(self, category: AlertCategory) -> List[str]:
        """Generate escalation path for incident"""
        team = self._get_team_for_category(category)
        base_path = [f"{team}-oncall", f"{team}-lead"]
        
        if category in [AlertCategory.SECURITY, AlertCategory.DATABASE]:
            base_path.append("engineering-manager")
        
        return base_path
    
    def generate_grafana_webhook_payload(self, alert: Alert) -> Dict[str, Any]:
        """Generate realistic Grafana webhook payload"""
        
        return {
            "receiver": "noc-agent-webhook",
            "status": "firing",
            "alerts": [
                {
                    "status": "firing",
                    "labels": {
                        "alertname": alert.title,
                        "instance": alert.source.component,
                        "job": alert.source.system,
                        "severity": alert.severity.value,
                        **alert.labels
                    },
                    "annotations": {
                        "title": alert.title,
                        "description": alert.description,
                        "runbook_url": "https://company.com/runbooks/alerts",
                        "dashboard_url": f"https://grafana.company.com/d/alerts/{alert.id}"
                    },
                    "startsAt": datetime.now().isoformat() + "Z",
                    "endsAt": "0001-01-01T00:00:00Z",
                    "generatorURL": f"https://prometheus.company.com/graph?g0.expr={alert.source.system}",
                    "fingerprint": f"abc{hash(alert.title) % 10000:04d}"
                }
            ],
            "groupLabels": {
                "alertname": alert.title
            },
            "commonLabels": {
                "alertname": alert.title,
                "severity": alert.severity.value
            },
            "commonAnnotations": {
                "description": alert.description
            },
            "externalURL": "https://grafana.company.com",
            "version": "4",
            "groupKey": f"{{alertname=\"{alert.title}\"}}"
        }
    
    def generate_pagerduty_webhook_payload(self, alert: Alert) -> Dict[str, Any]:
        """Generate realistic PagerDuty webhook payload"""
        
        return {
            "messages": [
                {
                    "id": f"pd_{hash(alert.title) % 1000000:06d}",
                    "event": "incident.trigger",
                    "created_on": datetime.now().isoformat() + "Z",
                    "incident": {
                        "incident_number": random.randint(1000, 9999),
                        "title": alert.title,
                        "description": alert.description,
                        "created_at": datetime.now().isoformat() + "Z",
                        "status": "triggered",
                        "incident_key": f"incident_{hash(alert.title) % 1000000:06d}",
                        "service": {
                            "id": f"service_{alert.source.system}",
                            "name": alert.source.system,
                            "html_url": f"https://company.pagerduty.com/services/{alert.source.system}"
                        },
                        "escalation_policy": {
                            "id": "policy_123",
                            "name": f"{alert.labels.get('team', 'default')}-escalation"
                        },
                        "assignments": [],
                        "urgency": "high" if alert.severity in [AlertSeverity.CRITICAL, AlertSeverity.HIGH] else "low"
                    }
                }
            ]
        }
    
    def get_developer_by_id(self, dev_id: str) -> Optional[MockDeveloper]:
        """Get developer by ID"""
        return next((dev for dev in self.developers if dev.id == dev_id), None)
    
    def get_service_by_name(self, service_name: str) -> Optional[MockService]:
        """Get service by name"""
        return next((svc for svc in self.services if svc.name == service_name), None)
    
    def get_developers_by_team(self, team_name: str) -> List[MockDeveloper]:
        """Get all developers in a team"""
        return [dev for dev in self.developers if dev.team == team_name]


# Example usage and testing
if __name__ == "__main__":
    generator = MockDataGenerator()
    
    # Generate sample alerts
    print("=== SAMPLE ALERTS ===")
    for category in AlertCategory:
        alert = generator.generate_realistic_alert(category)
        print(f"\n{category.value.upper()}: {alert.title}")
        print(f"Severity: {alert.severity.value}")
        print(f"Description: {alert.description[:100]}...")
        print(f"Team: {alert.labels.get('team')}")
    
    # Generate sample webhook payloads
    print("\n=== SAMPLE WEBHOOK PAYLOADS ===")
    sample_alert = generator.generate_realistic_alert(AlertCategory.DATABASE)
    
    print("\nGrafana Webhook:")
    grafana_payload = generator.generate_grafana_webhook_payload(sample_alert)
    print(json.dumps(grafana_payload, indent=2)[:500] + "...")
    
    print("\nPagerDuty Webhook:")
    pd_payload = generator.generate_pagerduty_webhook_payload(sample_alert)
    print(json.dumps(pd_payload, indent=2)[:500] + "...")
    
    # Generate historical incidents
    print("\n=== SAMPLE HISTORICAL INCIDENTS ===")
    incidents = generator.generate_historical_incidents(3)
    for incident in incidents:
        print(f"\n{incident['incident_id']}: {incident['title']}")
        print(f"Duration: {incident['duration_minutes']} minutes")
        print(f"Assigned to: {incident['assigned_to']}")
        print(f"Symptoms: {incident['symptoms'][:100]}...")