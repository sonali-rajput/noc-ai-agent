#!/bin/bash

echo "🚀 Testing NOC Agent Deployment"
echo "================================"

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Function to check if command succeeded
check_status() {
    if [ $? -eq 0 ]; then
        echo -e "${GREEN}✅ $1${NC}"
    else
        echo -e "${RED}❌ $1${NC}"
        exit 1
    fi
}

# Function to wait for pods to be ready
wait_for_pods() {
    echo -e "${YELLOW}⏳ Waiting for pods to be ready...${NC}"
    kubectl wait --for=condition=ready pod -l app.kubernetes.io/name=noc-agent --timeout=300s
    check_status "Pods are ready"
}

# Check if kubectl is available
command -v kubectl >/dev/null 2>&1
check_status "kubectl is installed"

# Check if helm is available
command -v helm >/dev/null 2>&1
check_status "helm is installed"

echo ""
echo "🔧 Deploying NOC Agent..."

# Add bitnami repo
helm repo add bitnami https://charts.bitnami.com/bitnami >/dev/null 2>&1
check_status "Added Bitnami repo"

# Update repos
helm repo update >/dev/null 2>&1
check_status "Updated Helm repos"

# Install dependencies
helm dependency update ./noc-agent >/dev/null 2>&1
check_status "Updated dependencies"

# Deploy the application
helm upgrade --install noc-agent ./noc-agent >/dev/null 2>&1
check_status "Deployed NOC Agent"

# Wait for pods
wait_for_pods

echo ""
echo "🧪 Testing Deployment..."

# Port forward in background
kubectl port-forward svc/noc-agent 8080:8000 >/dev/null 2>&1 &
PORT_FORWARD_PID=$!
sleep 5

# Test health endpoint
curl -s http://localhost:8080/health > /dev/null
check_status "Health check passed"

# Test metrics endpoint
curl -s http://localhost:8080/metrics > /dev/null
check_status "Metrics endpoint accessible"

# Test queue status
curl -s http://localhost:8080/queue/status > /dev/null
check_status "Queue status endpoint accessible"

echo ""
echo "📨 Testing Alert Creation..."

# Create test alert
ALERT_RESPONSE=$(curl -s -X POST http://localhost:8080/alerts \
  -H "Content-Type: application/json" \
  -d '{
    "title": "Deployment Test Alert",
    "description": "Testing NOC Agent deployment and Slack integration",
    "severity": "high",
    "source_system": "deployment-test",
    "source_component": "test-script",
    "labels": {"test": "deployment", "environment": "kubernetes"}
  }')

if echo "$ALERT_RESPONSE" | grep -q "id"; then
    echo -e "${GREEN}✅ Alert created successfully${NC}"
    
    # Extract alert ID
    ALERT_ID=$(echo "$ALERT_RESPONSE" | grep -o '"id":"[^"]*' | cut -d'"' -f4)
    echo "Alert ID: $ALERT_ID"
    
    # Check alert status
    sleep 2
    STATUS_RESPONSE=$(curl -s "http://localhost:8080/alerts/$ALERT_ID/status")
    if echo "$STATUS_RESPONSE" | grep -q "alert_id"; then
        echo -e "${GREEN}✅ Alert status check passed${NC}"
    else
        echo -e "${RED}❌ Alert status check failed${NC}"
    fi
else
    echo -e "${RED}❌ Alert creation failed${NC}"
    echo "Response: $ALERT_RESPONSE"
fi

echo ""
echo "📱 Testing Slack Integration..."

# Test Slack notification (if API keys are configured)
SLACK_RESPONSE=$(curl -s -X POST http://localhost:8080/test/slack)
if echo "$SLACK_RESPONSE" | grep -q "success"; then
    echo -e "${GREEN}✅ Slack test endpoint accessible${NC}"
else
    echo -e "${YELLOW}⚠️  Slack test needs API keys configured${NC}"
fi

# Kill port forward
kill $PORT_FORWARD_PID 2>/dev/null

echo ""
echo "📊 Deployment Summary"
echo "====================="

# Get pod status
echo "Pod Status:"
kubectl get pods -l app.kubernetes.io/name=noc-agent

echo ""
echo "Service Status:"
kubectl get svc -l app.kubernetes.io/name=noc-agent

echo ""
echo "🎉 NOC Agent Deployment Test Complete!"
echo ""
echo "Next Steps:"
echo "1. Add your OpenAI API key: helm upgrade noc-agent ./noc-agent --set apiKeys.openai=\"sk-your-key\""
echo "2. Add your Gemini API key: helm upgrade noc-agent ./noc-agent --set apiKeys.gemini=\"your-key\""
echo "3. Access via: kubectl port-forward svc/noc-agent 8080:8000"
echo "4. Test Slack: curl -X POST http://localhost:8080/test/slack"
echo ""
echo "Configuration:"
echo "- Docker Image: clashia/noc-agent:v0.1.0"
echo "- Grafana: https://happytakopi.grafana.net"
echo "- Slack Channel: #general"
echo "- Health Check: http://localhost:8080/health"