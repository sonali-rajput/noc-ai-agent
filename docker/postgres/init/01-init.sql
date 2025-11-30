-- NOC Agent Database Initialization

-- Create additional databases if needed
CREATE DATABASE noc_agent_test;

-- Create extensions
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "pg_stat_statements";

-- Grant permissions
GRANT ALL PRIVILEGES ON DATABASE noc_agent TO nocagent;
GRANT ALL PRIVILEGES ON DATABASE noc_agent_test TO nocagent;

-- Create schemas
\c noc_agent;
CREATE SCHEMA IF NOT EXISTS alerts AUTHORIZATION nocagent;
CREATE SCHEMA IF NOT EXISTS agents AUTHORIZATION nocagent;
CREATE SCHEMA IF NOT EXISTS metrics AUTHORIZATION nocagent;

-- Basic tables for NOC Agent (if not using Alembic)
CREATE TABLE IF NOT EXISTS alerts.alert_history (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    alert_id UUID NOT NULL,
    status VARCHAR(50) NOT NULL,
    agent_name VARCHAR(100),
    processing_step INTEGER,
    result JSONB,
    error_message TEXT,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    processing_time INTERVAL
);

CREATE TABLE IF NOT EXISTS agents.processing_stats (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    agent_name VARCHAR(100) NOT NULL,
    alert_count INTEGER DEFAULT 0,
    success_count INTEGER DEFAULT 0,
    error_count INTEGER DEFAULT 0,
    avg_processing_time INTERVAL,
    last_processed TIMESTAMP WITH TIME ZONE,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS metrics.system_metrics (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    metric_name VARCHAR(200) NOT NULL,
    metric_value DOUBLE PRECISION NOT NULL,
    labels JSONB,
    timestamp TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    source VARCHAR(100)
);

-- Create indexes
CREATE INDEX IF NOT EXISTS idx_alert_history_alert_id ON alerts.alert_history(alert_id);
CREATE INDEX IF NOT EXISTS idx_alert_history_created_at ON alerts.alert_history(created_at);
CREATE INDEX IF NOT EXISTS idx_processing_stats_agent_name ON agents.processing_stats(agent_name);
CREATE INDEX IF NOT EXISTS idx_system_metrics_timestamp ON metrics.system_metrics(timestamp);
CREATE INDEX IF NOT EXISTS idx_system_metrics_name ON metrics.system_metrics(metric_name);

-- Grant permissions on tables
GRANT ALL PRIVILEGES ON ALL TABLES IN SCHEMA alerts TO nocagent;
GRANT ALL PRIVILEGES ON ALL TABLES IN SCHEMA agents TO nocagent;
GRANT ALL PRIVILEGES ON ALL TABLES IN SCHEMA metrics TO nocagent;
GRANT ALL PRIVILEGES ON ALL SEQUENCES IN SCHEMA alerts TO nocagent;
GRANT ALL PRIVILEGES ON ALL SEQUENCES IN SCHEMA agents TO nocagent;
GRANT ALL PRIVILEGES ON ALL SEQUENCES IN SCHEMA metrics TO nocagent;