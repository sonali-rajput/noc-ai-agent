"""
Alert Deduplication and Criticality Escalation Engine

Implements intelligent alert deduplication using vector similarity and temporal patterns.
Automatically escalates recurring issues and prevents alert storms.
"""

import logging
import hashlib
from typing import List, Dict, Any, Optional, Tuple, Set
from datetime import datetime, timedelta
from dataclasses import dataclass
from enum import Enum

from .weaviate_client import WeaviateVectorStore, VectorSearchResult

logger = logging.getLogger(__name__)

class AlertSeverity(Enum):
    LOW = "low"
    MEDIUM = "medium" 
    HIGH = "high"
    CRITICAL = "critical"

class EscalationTrend(Enum):
    ESCALATING = "escalating"
    STABLE = "stable"
    DECREASING = "decreasing"

@dataclass
class AlertFingerprint:
    """Unique fingerprint for alert deduplication"""
    fingerprint_hash: str
    normalized_message: str
    source_system: str
    alert_type: str
    affected_services: List[str]
    confidence: float

@dataclass
class DuplicateCluster:
    """Cluster of similar/duplicate alerts"""
    cluster_id: str
    alerts: List[str]  # Alert IDs
    pattern_signature: str
    first_occurrence: datetime
    latest_occurrence: datetime
    occurrence_count: int
    severity_trend: EscalationTrend
    business_impact_score: float
    auto_suppressed: bool
    escalation_threshold_reached: bool

@dataclass
class EscalationDecision:
    """Decision about alert escalation"""
    should_escalate: bool
    escalation_level: int  # 1=team, 2=senior, 3=management
    escalation_reason: str
    estimated_business_impact: str
    recommended_actions: List[str]
    time_to_escalate: int  # minutes
    similar_pattern_id: Optional[str]

class AlertDeduplicator:
    """
    Advanced alert deduplication and criticality escalation system
    
    Features:
    - Semantic similarity-based deduplication
    - Temporal pattern analysis for alert storms
    - Dynamic criticality escalation based on frequency/impact
    - Business impact scoring and trend analysis
    - Automatic suppression of duplicate alerts
    - Smart escalation with context-aware reasoning
    - Historical pattern learning and prediction
    """
    
    def __init__(self, vector_store: WeaviateVectorStore):
        self.vector_store = vector_store
        self.similarity_threshold = 0.85  # High threshold for duplicates
        self.escalation_threshold = 0.75   # Lower threshold for escalation patterns
        self.time_window_hours = 24
        self.storm_threshold = 5          # Alerts per hour to constitute a storm
        self.escalation_frequency_threshold = 3  # Occurrences before escalation
        
        # Business impact scoring weights
        self.impact_weights = {
            "user_facing": 0.8,
            "revenue_impacting": 1.0,
            "data_loss_risk": 0.9,
            "security_related": 0.95,
            "compliance_risk": 0.85
        }
    
    async def process_alert(
        self,
        alert_data: Dict[str, Any],
        suppress_duplicates: bool = True
    ) -> Dict[str, Any]:
        """
        Process incoming alert for deduplication and escalation
        
        Args:
            alert_data: Alert information
            suppress_duplicates: Whether to suppress duplicate alerts
            
        Returns:
            Processing result with deduplication and escalation decisions
        """
        try:
            # Generate alert fingerprint
            fingerprint = self._generate_alert_fingerprint(alert_data)
            
            # Check for existing duplicates
            duplicates = await self._find_duplicate_alerts(
                fingerprint,
                alert_data,
                self.time_window_hours
            )
            
            # Analyze alert pattern and trends
            pattern_analysis = await self._analyze_alert_pattern(
                fingerprint,
                duplicates,
                alert_data
            )
            
            # Make escalation decision
            escalation_decision = await self._make_escalation_decision(
                alert_data,
                pattern_analysis,
                duplicates
            )
            
            # Store/update alert pattern
            pattern_id = await self._store_or_update_pattern(
                fingerprint,
                alert_data,
                pattern_analysis
            )
            
            # Determine if alert should be suppressed
            should_suppress = (
                suppress_duplicates and 
                len(duplicates) > 0 and 
                not escalation_decision.should_escalate
            )
            
            result = {
                "alert_id": alert_data.get("alert_id", "unknown"),
                "fingerprint": fingerprint.fingerprint_hash,
                "is_duplicate": len(duplicates) > 0,
                "duplicate_count": len(duplicates),
                "pattern_id": pattern_id,
                "should_suppress": should_suppress,
                "escalation_decision": escalation_decision,
                "pattern_analysis": pattern_analysis,
                "similar_alerts": [d.object_id for d in duplicates],
                "processing_timestamp": datetime.now().isoformat()
            }
            
            logger.info(f"Processed alert {alert_data.get('alert_id')} - duplicates: {len(duplicates)}, suppress: {should_suppress}, escalate: {escalation_decision.should_escalate}")
            return result
            
        except Exception as e:
            logger.error(f"Error processing alert for deduplication: {e}")
            raise
    
    async def get_active_patterns(
        self,
        min_severity: AlertSeverity = AlertSeverity.LOW,
        include_suppressed: bool = False
    ) -> List[Dict[str, Any]]:
        """Get currently active alert patterns"""
        try:
            # Get trending patterns from vector store
            patterns = await self.vector_store.get_trending_patterns(
                days_back=7,
                min_occurrences=2,
                limit=50
            )
            
            # Filter and enrich patterns
            active_patterns = []
            for pattern in patterns:
                props = pattern["properties"]
                
                # Skip suppressed patterns if requested
                if not include_suppressed and props.get("autoSuppressionActive", False):
                    continue
                
                # Check severity filter
                pattern_severity = self._calculate_pattern_severity(props)
                if pattern_severity.value < min_severity.value:
                    continue
                
                # Enrich with analysis
                enriched_pattern = {
                    "pattern_id": pattern["id"],
                    "signature": props.get("alertFingerprint", ""),
                    "occurrence_count": props.get("occurrenceCount", 0),
                    "last_24h_count": props.get("occurrencesLast24h", 0),
                    "severity": pattern_severity.value,
                    "trend": props.get("severityTrend", "stable"),
                    "business_impact_score": props.get("businessImpactScore", 0.5),
                    "first_seen": props.get("firstSeen"),
                    "last_seen": props.get("lastSeen"),
                    "affected_systems": self._extract_affected_systems(props),
                    "escalation_recommended": props.get("escalationRequired", False),
                    "auto_resolution_rate": props.get("autoResolutionRate", 0.0)
                }
                
                active_patterns.append(enriched_pattern)
            
            # Sort by business impact and recency
            active_patterns.sort(
                key=lambda x: (x["business_impact_score"], x["last_24h_count"]),
                reverse=True
            )
            
            logger.info(f"Retrieved {len(active_patterns)} active alert patterns")
            return active_patterns
            
        except Exception as e:
            logger.error(f"Error retrieving active patterns: {e}")
            return []
    
    async def suppress_pattern(
        self,
        pattern_id: str,
        suppression_duration_hours: int = 24,
        reason: str = "Manual suppression"
    ):
        """Manually suppress an alert pattern"""
        try:
            # Update pattern with suppression info
            suppression_data = {
                "autoSuppressionActive": True,
                "suppressionReason": reason,
                "suppressionStart": datetime.now().isoformat(),
                "suppressionDuration": suppression_duration_hours,
                "suppressionEnd": (datetime.now() + timedelta(hours=suppression_duration_hours)).isoformat()
            }
            
            # This would update the pattern in Weaviate
            # For now, log the action
            logger.info(f"Suppressed pattern {pattern_id} for {suppression_duration_hours} hours: {reason}")
            
        except Exception as e:
            logger.error(f"Error suppressing pattern {pattern_id}: {e}")
            raise
    
    async def force_escalation(
        self,
        pattern_id: str,
        escalation_level: int,
        reason: str,
        notify_immediately: bool = True
    ):
        """Force escalation of an alert pattern"""
        try:
            escalation_data = {
                "forcedEscalation": True,
                "escalationLevel": escalation_level,
                "escalationReason": reason,
                "escalationTimestamp": datetime.now().isoformat(),
                "immediateNotification": notify_immediately
            }
            
            # Update pattern and trigger notifications
            logger.info(f"Force escalated pattern {pattern_id} to level {escalation_level}: {reason}")
            
            # This would integrate with notification systems
            return {
                "status": "escalated",
                "pattern_id": pattern_id,
                "escalation_level": escalation_level,
                "notification_sent": notify_immediately
            }
            
        except Exception as e:
            logger.error(f"Error force escalating pattern {pattern_id}: {e}")
            raise
    
    def _generate_alert_fingerprint(self, alert_data: Dict[str, Any]) -> AlertFingerprint:
        """Generate unique fingerprint for alert deduplication"""
        
        # Normalize alert message
        raw_message = alert_data.get("message", "") or alert_data.get("description", "")
        normalized_message = self._normalize_alert_message(raw_message)
        
        # Extract key components for fingerprinting
        source_system = alert_data.get("source", "unknown")
        alert_type = alert_data.get("alertname", "") or alert_data.get("type", "")
        affected_services = alert_data.get("affected_systems", []) or []
        
        # Create fingerprint components
        fingerprint_components = [
            normalized_message,
            source_system,
            alert_type,
            "|".join(sorted(affected_services))
        ]
        
        # Generate hash
        fingerprint_text = "|".join(filter(None, fingerprint_components))
        fingerprint_hash = hashlib.sha256(fingerprint_text.encode()).hexdigest()[:16]
        
        return AlertFingerprint(
            fingerprint_hash=fingerprint_hash,
            normalized_message=normalized_message,
            source_system=source_system,
            alert_type=alert_type,
            affected_services=affected_services,
            confidence=0.9  # High confidence in fingerprinting
        )
    
    def _normalize_alert_message(self, message: str) -> str:
        """Normalize alert message for deduplication"""
        import re
        
        if not message:
            return ""
        
        # Remove timestamps
        message = re.sub(r'\d{4}-\d{2}-\d{2}[T ]\d{2}:\d{2}:\d{2}.*?Z?', '[TIMESTAMP]', message)
        message = re.sub(r'\d{10,13}', '[TIMESTAMP]', message)  # Unix timestamps
        
        # Remove UUIDs
        message = re.sub(r'[a-f0-9]{8}-[a-f0-9]{4}-[a-f0-9]{4}-[a-f0-9]{4}-[a-f0-9]{12}', '[UUID]', message, flags=re.IGNORECASE)
        
        # Remove IP addresses
        message = re.sub(r'\b\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}\b', '[IP]', message)
        
        # Remove container/pod IDs
        message = re.sub(r'-[a-f0-9]{10,}', '-[HASH]', message)
        message = re.sub(r'pod/[\w-]+-[a-f0-9]{10}-\w{5}', 'pod/[POD-ID]', message)
        
        # Remove numeric values that might change
        message = re.sub(r'\b\d+(\.\d+)?\s*(MB|GB|KB|ms|seconds?|minutes?|hours?)\b', '[METRIC]', message)
        message = re.sub(r'\b\d+%', '[PERCENTAGE]', message)
        
        # Remove ports
        message = re.sub(r':\d{2,5}\b', ':[PORT]', message)
        
        # Normalize whitespace
        message = re.sub(r'\s+', ' ', message).strip()
        
        return message.lower()
    
    async def _find_duplicate_alerts(
        self,
        fingerprint: AlertFingerprint,
        alert_data: Dict[str, Any],
        time_window_hours: int
    ) -> List[VectorSearchResult]:
        """Find potential duplicate alerts using vector similarity"""
        try:
            # Search for similar alert patterns
            search_text = f"{fingerprint.normalized_message} {fingerprint.source_system} {fingerprint.alert_type}"
            
            duplicates = await self.vector_store.find_duplicate_alerts(
                alert_text=search_text,
                time_window_hours=time_window_hours,
                similarity_threshold=self.similarity_threshold
            )
            
            return duplicates
            
        except Exception as e:
            logger.error(f"Error finding duplicate alerts: {e}")
            return []
    
    async def _analyze_alert_pattern(
        self,
        fingerprint: AlertFingerprint,
        duplicates: List[VectorSearchResult],
        alert_data: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Analyze alert patterns and trends"""
        
        # Basic pattern analysis
        analysis = {
            "fingerprint": fingerprint.fingerprint_hash,
            "duplicate_count": len(duplicates),
            "frequency_last_hour": self._calculate_recent_frequency(duplicates, 1),
            "frequency_last_24h": self._calculate_recent_frequency(duplicates, 24),
            "is_storm": False,
            "trend": EscalationTrend.STABLE.value,
            "business_impact_score": 0.5,
            "affected_services": fingerprint.affected_services,
            "severity_progression": [],
            "time_pattern": self._analyze_time_pattern(duplicates)
        }
        
        # Detect alert storm
        analysis["is_storm"] = analysis["frequency_last_hour"] >= self.storm_threshold
        
        # Calculate business impact
        analysis["business_impact_score"] = self._calculate_business_impact_score(
            alert_data, 
            duplicates
        )
        
        # Analyze severity trend
        if duplicates:
            analysis["trend"] = self._analyze_severity_trend(duplicates, alert_data)
        
        # Analyze severity progression
        analysis["severity_progression"] = self._analyze_severity_progression(duplicates, alert_data)
        
        return analysis
    
    def _calculate_recent_frequency(
        self,
        duplicates: List[VectorSearchResult],
        hours_back: int
    ) -> int:
        """Calculate alert frequency in recent time window"""
        if not duplicates:
            return 1  # Current alert
        
        cutoff_time = datetime.now() - timedelta(hours=hours_back)
        recent_count = 0
        
        for duplicate in duplicates:
            props = duplicate.properties
            last_seen = props.get("lastSeen")
            
            if last_seen:
                if isinstance(last_seen, str):
                    last_seen = datetime.fromisoformat(last_seen)
                
                if last_seen >= cutoff_time:
                    recent_count += props.get("occurrenceCount", 1)
        
        return recent_count + 1  # Include current alert
    
    def _analyze_time_pattern(self, duplicates: List[VectorSearchResult]) -> Dict[str, Any]:
        """Analyze temporal patterns in alerts"""
        if not duplicates:
            return {"pattern": "insufficient_data"}
        
        # Extract timestamps
        timestamps = []
        for duplicate in duplicates:
            props = duplicate.properties
            last_seen = props.get("lastSeen")
            if last_seen:
                if isinstance(last_seen, str):
                    last_seen = datetime.fromisoformat(last_seen)
                timestamps.append(last_seen)
        
        if len(timestamps) < 2:
            return {"pattern": "insufficient_data"}
        
        # Calculate intervals
        timestamps.sort()
        intervals = []
        for i in range(1, len(timestamps)):
            interval = (timestamps[i] - timestamps[i-1]).total_seconds() / 60  # minutes
            intervals.append(interval)
        
        # Analyze pattern
        if not intervals:
            return {"pattern": "insufficient_data"}
        
        avg_interval = sum(intervals) / len(intervals)
        
        if avg_interval < 5:  # Less than 5 minutes
            pattern = "burst"
        elif avg_interval < 60:  # Less than 1 hour
            pattern = "frequent"
        elif 60 <= avg_interval <= 1440:  # 1 hour to 24 hours
            pattern = "periodic"
        else:
            pattern = "sporadic"
        
        return {
            "pattern": pattern,
            "average_interval_minutes": avg_interval,
            "total_occurrences": len(timestamps) + 1
        }
    
    def _calculate_business_impact_score(
        self,
        alert_data: Dict[str, Any],
        duplicates: List[VectorSearchResult]
    ) -> float:
        """Calculate business impact score for alert pattern"""
        
        base_score = 0.3  # Default low impact
        
        # Severity-based impact
        severity = alert_data.get("severity", "medium").lower()
        severity_scores = {
            "critical": 1.0,
            "high": 0.8,
            "medium": 0.5,
            "low": 0.2
        }
        base_score += severity_scores.get(severity, 0.3)
        
        # System impact analysis
        affected_systems = alert_data.get("affected_systems", [])
        
        # Check for user-facing services
        user_facing_systems = ["frontend", "api", "web", "mobile", "app"]
        if any(system for system in affected_systems 
               if any(uf in system.lower() for uf in user_facing_systems)):
            base_score += self.impact_weights["user_facing"] * 0.3
        
        # Check for business critical systems
        critical_systems = ["payment", "auth", "database", "checkout", "order"]
        if any(system for system in affected_systems 
               if any(cs in system.lower() for cs in critical_systems)):
            base_score += self.impact_weights["revenue_impacting"] * 0.4
        
        # Historical pattern impact
        if duplicates:
            # Higher frequency = higher impact
            total_occurrences = sum(d.properties.get("occurrenceCount", 1) for d in duplicates)
            frequency_multiplier = min(1.5, 1.0 + (total_occurrences / 20.0))
            base_score *= frequency_multiplier
        
        # Normalize to 0-1 range
        return min(1.0, base_score)
    
    def _analyze_severity_trend(
        self,
        duplicates: List[VectorSearchResult],
        current_alert: Dict[str, Any]
    ) -> str:
        """Analyze if severity is escalating, stable, or decreasing"""
        
        if not duplicates:
            return EscalationTrend.STABLE.value
        
        # Extract severity trends from duplicates
        # This is a simplified implementation - would be enhanced with historical severity data
        
        # For now, check frequency trend as proxy for severity
        recent_frequency = self._calculate_recent_frequency(duplicates, 24)
        older_frequency = len(duplicates) - recent_frequency
        
        if recent_frequency > older_frequency * 1.5:
            return EscalationTrend.ESCALATING.value
        elif recent_frequency < older_frequency * 0.7:
            return EscalationTrend.DECREASING.value
        else:
            return EscalationTrend.STABLE.value
    
    def _analyze_severity_progression(
        self,
        duplicates: List[VectorSearchResult],
        current_alert: Dict[str, Any]
    ) -> List[Dict[str, Any]]:
        """Analyze how severity has progressed over time"""
        
        progression = []
        
        # Add current alert
        progression.append({
            "timestamp": datetime.now().isoformat(),
            "severity": current_alert.get("severity", "medium"),
            "occurrence_count": 1
        })
        
        # Add historical data from duplicates
        for duplicate in duplicates:
            props = duplicate.properties
            progression.append({
                "timestamp": props.get("lastSeen", datetime.now().isoformat()),
                "severity": "unknown",  # Would need to track this in schema
                "occurrence_count": props.get("occurrenceCount", 1)
            })
        
        # Sort by timestamp
        progression.sort(key=lambda x: x["timestamp"])
        
        return progression[-10:]  # Return last 10 data points
    
    async def _make_escalation_decision(
        self,
        alert_data: Dict[str, Any],
        pattern_analysis: Dict[str, Any],
        duplicates: List[VectorSearchResult]
    ) -> EscalationDecision:
        """Make intelligent escalation decision based on patterns and context"""
        
        should_escalate = False
        escalation_level = 1
        escalation_reasons = []
        
        # Check severity-based escalation
        severity = alert_data.get("severity", "medium").lower()
        if severity in ["critical", "high"]:
            should_escalate = True
            escalation_level = 2 if severity == "critical" else 1
            escalation_reasons.append(f"High severity alert ({severity})")
        
        # Check frequency-based escalation
        frequency_24h = pattern_analysis["frequency_last_24h"]
        if frequency_24h >= self.escalation_frequency_threshold:
            should_escalate = True
            escalation_level = max(escalation_level, 1)
            escalation_reasons.append(f"High frequency pattern ({frequency_24h} occurrences in 24h)")
        
        # Check for alert storm
        if pattern_analysis["is_storm"]:
            should_escalate = True
            escalation_level = max(escalation_level, 2)
            escalation_reasons.append("Alert storm detected")
        
        # Check business impact
        business_impact_score = pattern_analysis["business_impact_score"]
        if business_impact_score >= 0.8:
            should_escalate = True
            escalation_level = max(escalation_level, 2)
            escalation_reasons.append("High business impact expected")
        
        # Check trend escalation
        if pattern_analysis["trend"] == EscalationTrend.ESCALATING.value:
            should_escalate = True
            escalation_reasons.append("Escalating severity trend")
        
        # Generate escalation reasoning
        escalation_reason = " | ".join(escalation_reasons) if escalation_reasons else "Standard escalation criteria not met"
        
        # Estimate business impact
        impact_descriptions = {
            0.0: "Minimal business impact expected",
            0.3: "Low business impact - internal systems affected", 
            0.5: "Medium business impact - some user disruption possible",
            0.7: "High business impact - significant user disruption likely",
            0.9: "Critical business impact - major service disruption expected"
        }
        
        business_impact_desc = "Unknown impact"
        for threshold in sorted(impact_descriptions.keys(), reverse=True):
            if business_impact_score >= threshold:
                business_impact_desc = impact_descriptions[threshold]
                break
        
        # Generate recommended actions
        recommended_actions = self._generate_escalation_actions(
            alert_data,
            pattern_analysis,
            escalation_level
        )
        
        # Calculate time to escalate
        if should_escalate:
            if escalation_level >= 2:
                time_to_escalate = 15  # Immediate for high-level escalation
            else:
                time_to_escalate = 30  # 30 minutes for standard escalation
        else:
            time_to_escalate = 60  # Standard response time
        
        return EscalationDecision(
            should_escalate=should_escalate,
            escalation_level=escalation_level,
            escalation_reason=escalation_reason,
            estimated_business_impact=business_impact_desc,
            recommended_actions=recommended_actions,
            time_to_escalate=time_to_escalate,
            similar_pattern_id=duplicates[0].object_id if duplicates else None
        )
    
    def _generate_escalation_actions(
        self,
        alert_data: Dict[str, Any],
        pattern_analysis: Dict[str, Any],
        escalation_level: int
    ) -> List[str]:
        """Generate recommended actions for escalation"""
        
        actions = []
        
        # Standard initial actions
        actions.extend([
            "Verify alert accuracy and eliminate false positives",
            "Assess current system impact and user experience"
        ])
        
        # Pattern-specific actions
        if pattern_analysis["is_storm"]:
            actions.extend([
                "Implement temporary alert suppression to reduce noise",
                "Focus on root cause investigation rather than individual alerts"
            ])
        
        if pattern_analysis["trend"] == EscalationTrend.ESCALATING.value:
            actions.append("Prioritize investigation due to escalating pattern")
        
        # Escalation level-specific actions
        if escalation_level >= 2:
            actions.extend([
                "Notify senior engineering team immediately",
                "Prepare for potential customer communication",
                "Consider activating incident response procedures"
            ])
        
        if escalation_level >= 3:
            actions.extend([
                "Notify management and prepare executive briefing",
                "Activate full incident response team",
                "Prepare public communication strategy"
            ])
        
        # Business impact actions
        business_impact = pattern_analysis["business_impact_score"]
        if business_impact >= 0.7:
            actions.append("Assess financial impact and prepare business justification for resources")
        
        return actions[:8]  # Limit to most important actions
    
    async def _store_or_update_pattern(
        self,
        fingerprint: AlertFingerprint,
        alert_data: Dict[str, Any],
        pattern_analysis: Dict[str, Any]
    ) -> str:
        """Store new pattern or update existing one"""
        try:
            # Check if pattern already exists
            existing_patterns = await self.vector_store.find_duplicate_alerts(
                alert_text=fingerprint.normalized_message,
                time_window_hours=24*30,  # 30 days
                similarity_threshold=0.95  # Very high threshold for exact matches
            )
            
            if existing_patterns:
                # Update existing pattern
                pattern_id = existing_patterns[0].object_id
                await self.vector_store.update_alert_pattern_stats(
                    pattern_id=pattern_id,
                    occurrence_increment=1,
                    new_severity_trend=pattern_analysis["trend"],
                    business_impact_adjustment=0.1 if pattern_analysis["is_storm"] else 0.0
                )
                logger.info(f"Updated existing alert pattern {pattern_id}")
                return pattern_id
            else:
                # Create new pattern
                pattern_data = {
                    "alert_fingerprint": fingerprint.fingerprint_hash,
                    "normalized_message": fingerprint.normalized_message,
                    "raw_message": alert_data.get("message", ""),
                    "source_system": fingerprint.source_system,
                    "source_environment": alert_data.get("environment", "production"),
                    "first_seen": datetime.now().isoformat(),
                    "last_seen": datetime.now().isoformat(),
                    "occurrence_count": 1,
                    "occurrences_last_24h": 1,
                    "occurrences_last_week": 1,
                    "severity_trend": pattern_analysis["trend"],
                    "related_incidents": [],
                    "business_impact_score": pattern_analysis["business_impact_score"],
                    "auto_resolution_rate": 0.0,
                    "pattern_tags": fingerprint.affected_services,
                    "average_resolution_minutes": 0,
                    "false_positive_rate": 0.0,
                    "escalation_required": pattern_analysis["is_storm"]
                }
                
                pattern_id = await self.vector_store.store_alert_pattern(pattern_data)
                logger.info(f"Created new alert pattern {pattern_id}")
                return pattern_id
                
        except Exception as e:
            logger.error(f"Error storing/updating alert pattern: {e}")
            return f"error_{fingerprint.fingerprint_hash}"
    
    def _calculate_pattern_severity(self, pattern_props: Dict[str, Any]) -> AlertSeverity:
        """Calculate overall severity of alert pattern"""
        
        # Base severity from business impact
        impact_score = pattern_props.get("businessImpactScore", 0.5)
        
        # Frequency factor
        recent_count = pattern_props.get("occurrencesLast24h", 0)
        
        # Trend factor
        trend = pattern_props.get("severityTrend", "stable")
        trend_multiplier = 1.2 if trend == "escalating" else 1.0
        
        # Calculate composite severity
        composite_score = (impact_score + min(1.0, recent_count / 10.0)) * trend_multiplier
        
        if composite_score >= 0.8:
            return AlertSeverity.CRITICAL
        elif composite_score >= 0.6:
            return AlertSeverity.HIGH
        elif composite_score >= 0.4:
            return AlertSeverity.MEDIUM
        else:
            return AlertSeverity.LOW
    
    def _extract_affected_systems(self, pattern_props: Dict[str, Any]) -> List[str]:
        """Extract affected systems from pattern properties"""
        return pattern_props.get("patternTags", [])