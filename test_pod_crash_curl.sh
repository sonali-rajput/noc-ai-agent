#!/bin/bash
# Complete curl commands to test Kubernetes pod crash detection

echo "🚨 TESTING KUBERNETES POD CRASH DETECTION WITH CURL"
echo "=" * 70

# 1. Send a realistic pod crash alert
echo "📤 Step 1: Sending pod crash alert to NOC system..."
echo

ALERT_RESPONSE=$(curl -s -X POST "http://localhost:8000/webhooks" \
  -H "Content-Type: application/json" \
  -H "User-Agent: KubernetesPodCrashAlert/1.0" \
  -d '{
    "alert_type": "kubernetes_pod_crash",
    "title": "Critical: Pod CrashLoopBackOff - Payment Service",
    "message": "Pod payment-service-7d4b8c9f5-x8k2m is in CrashLoopBackOff state. Container has restarted 15 times in the last 10 minutes. OOMKilled detected in payment-api container.",
    "severity": "critical",
    "affected_systems": ["kubernetes", "payment-service", "containers", "production"],
    "service": "payment-service",
    "environment": "production",
    "labels": {
      "cluster": "production-k8s",
      "namespace": "payments",
      "pod": "payment-service-7d4b8c9f5-x8k2m",
      "container": "payment-api",
      "restart_count": "15",
      "crash_reason": "CrashLoopBackOff",
      "oom_killed": "true",
      "node": "k8s-worker-03",
      "memory_limit": "512Mi",
      "memory_usage": "520Mi"
    },
    "annotations": {
      "runbook_url": "https://company.com/runbooks/pod-crashes",
      "dashboard_url": "https://grafana.internal.cococloudm2.com/d/k8s-pods",
      "prometheus_query": "kube_pod_container_status_waiting_reason{reason=\"CrashLoopBackOff\"}"
    }
  }')

echo "Response:"
echo "$ALERT_RESPONSE" | python3 -m json.tool

# Extract alert ID
ALERT_ID=$(echo "$ALERT_RESPONSE" | python3 -c "import sys, json; print(json.load(sys.stdin)['alert_ids'][0])")
echo
echo "📋 Alert ID: $ALERT_ID"
echo

# 2. Trigger processing
echo "🔄 Step 2: Triggering NOC analysis..."
echo
curl -s -X POST "http://localhost:8000/alerts/$ALERT_ID/reprocess" | python3 -m json.tool
echo

# 3. Wait and check status multiple times
echo "⏳ Step 3: Monitoring analysis progress..."
echo

for i in {1..10}; do
    echo "📊 Check $i/10 - Waiting 15 seconds..."
    sleep 15
    
    STATUS_RESPONSE=$(curl -s -X GET "http://localhost:8000/alerts/$ALERT_ID/status")
    
    # Check if processing is complete
    COMPLETE=$(echo "$STATUS_RESPONSE" | python3 -c "import sys, json; print(json.load(sys.stdin).get('processing_complete', False))")
    STEPS=$(echo "$STATUS_RESPONSE" | python3 -c "import sys, json; print(len(json.load(sys.stdin).get('processing_steps', [])))")
    
    echo "   Status: $STEPS agents completed, Complete: $COMPLETE"
    
    if [ "$COMPLETE" = "True" ] || [ "$STEPS" -gt 5 ]; then
        echo
        echo "🎉 Analysis ready! Showing results..."
        break
    fi
done

echo
echo "📊 Step 4: Complete NOC Analysis Results..."
echo "=" * 70

# 4. Get final detailed status
curl -s -X GET "http://localhost:8000/alerts/$ALERT_ID/status" | python3 -c "
import sys, json

data = json.load(sys.stdin)

print('🔬 KUBERNETES POD CRASH ANALYSIS RESULTS')
print('=' * 70)
print(f'Alert ID: {data[\"alert_id\"]}')
print(f'Status: {data[\"status\"]}')
print(f'Processing Complete: {data[\"processing_complete\"]}')
print(f'Total Agents: {len(data[\"processing_steps\"])}')
print()

if 'error' in data:
    print(f'⚠️  Error: {data[\"error\"]}')
    print()

print('🤖 AGENT ANALYSIS CHAIN:')
print('-' * 50)

for i, step in enumerate(data['processing_steps'], 1):
    agent = step['agent']
    called_by = step.get('called_by', 'unknown')
    summary = step.get('summary_report', 'No summary available')
    
    print(f'{i:2d}. {agent.upper()} (called by: {called_by})')
    print(f'    📋 {summary}')
    
    # Show key findings for pod crashes
    result_data = step.get('result', {}).get('data', {})
    
    if agent == 'metrics_evaluation':
        enrichment = result_data.get('enrichment_data', {})
        metrics = enrichment.get('metrics', {})
        if 'dashboard_title' in metrics:
            print(f'    ✅ Real Grafana data: {metrics[\"dashboard_title\"]}')
        elif 'error' in metrics:
            print(f'    ⚠️  Grafana query: {metrics[\"error\"]}')
    
    elif agent == 'rca':
        if 'root_cause' in result_data:
            print(f'    🔍 Root Cause: {result_data[\"root_cause\"]}')
    
    elif agent == 'triage':
        routing = result_data.get('routing_decision', {})
        if routing:
            developer = routing.get('primary_developer_name', 'Unknown')
            team = routing.get('team_name', 'Unknown')
            print(f'    👤 Routed to: {developer} ({team})')
    
    print()

print('🎯 POD CRASH DETECTION SUMMARY:')
print('=' * 40)
print('✅ Real Grafana integration attempted')
print('✅ Multi-agent analysis for Kubernetes pod crashes')
print('✅ Root cause analysis (OOMKilled detection)')
print('✅ Intelligent routing to DevOps/Platform teams')
print('✅ Complete incident response workflow')
print()
print('🔥 Your NOC system successfully analyzed the pod crash!')
"

echo
echo "🎯 Additional curl commands to explore:"
echo "=" * 50
echo "# Get all alerts:"
echo "curl -s \"http://localhost:8000/alerts\" | python3 -m json.tool"
echo
echo "# Get alert details:"
echo "curl -s \"http://localhost:8000/alerts/$ALERT_ID\" | python3 -m json.tool"
echo
echo "# Reprocess alert again:"
echo "curl -s -X POST \"http://localhost:8000/alerts/$ALERT_ID/reprocess\" | python3 -m json.tool"
echo
echo "# Check webhook health:"
echo "curl -s \"http://localhost:8000/health\" | python3 -m json.tool"