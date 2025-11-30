#!/usr/bin/env python3
"""Simple demo to test the NOC agent system."""

import asyncio
import httpx
import json
import time

async def test_webhook_system():
    """Test the complete webhook system."""
    
    base_url = "http://localhost:8000"
    
    print("🧪 Testing NOC Agent Webhook System")
    print("=" * 50)
    
    # Test health first
    try:
        async with httpx.AsyncClient() as client:
            response = await client.get(f"{base_url}/health", timeout=5.0)
            if response.status_code == 200:
                print("✅ Server is healthy")
                print(f"   Response: {response.json()}")
            else:
                print(f"❌ Health check failed: {response.status_code}")
                return
    except Exception as e:
        print(f"❌ Cannot connect to server: {e}")
        print("Please start the server with: noc-agent serve")
        return
    
    print("\n🔥 Testing Webhook Processing")
    print("-" * 30)
    
    # Test webhook
    webhook_data = {
        "alert_type": "database_issue", 
        "title": "Database Response Time High",
        "message": "Database query response time exceeded 2 seconds",
        "severity": "critical",
        "service": "user-db",
        "environment": "production",
        "metrics": {
            "avg_response_time_ms": 2500,
            "normal_response_time_ms": 150,
            "affected_queries": 45
        }
    }
    
    try:
        async with httpx.AsyncClient() as client:
            print("📤 Sending webhook...")
            response = await client.post(
                f"{base_url}/webhooks",
                json=webhook_data,
                headers={
                    "Content-Type": "application/json",
                    "User-Agent": "TestBot/1.0"
                },
                timeout=30.0
            )
            
            if response.status_code == 200:
                result = response.json()
                print("✅ Webhook accepted!")
                print(f"   Source detected: {result.get('source')}")
                print(f"   Alerts created: {result.get('alerts_created')}")
                
                if result.get('alert_ids'):
                    alert_id = result['alert_ids'][0]
                    print(f"   Alert ID: {alert_id}")
                    
                    # Monitor processing
                    print("\n👀 Monitoring alert processing...")
                    await monitor_alert_processing(client, base_url, alert_id)
                else:
                    print("   No alert IDs returned")
            else:
                print(f"❌ Webhook failed: {response.status_code}")
                print(f"   Response: {response.text}")
    
    except Exception as e:
        print(f"❌ Error sending webhook: {e}")

async def monitor_alert_processing(client, base_url, alert_id, max_wait=60):
    """Monitor alert processing for a specified time."""
    
    start_time = time.time()
    last_status = None
    
    while (time.time() - start_time) < max_wait:
        try:
            response = await client.get(
                f"{base_url}/alerts/{alert_id}/status",
                timeout=10.0
            )
            
            if response.status_code == 200:
                status_data = response.json()
                current_status = status_data.get('status')
                current_agent = status_data.get('current_agent')
                processing_complete = status_data.get('processing_complete', False)
                error = status_data.get('error')
                steps = len(status_data.get('processing_steps', []))
                
                # Only print if status changed
                if current_status != last_status:
                    print(f"   📊 Status: {current_status} | Agent: {current_agent} | Steps: {steps}")
                    last_status = current_status
                
                if processing_complete:
                    print(f"✅ Processing completed! Final status: {current_status}")
                    if steps > 0:
                        print(f"   Total processing steps: {steps}")
                    break
                
                if error:
                    print(f"❌ Processing failed: {error}")
                    break
            
            else:
                print(f"⚠️  Status check failed: {response.status_code}")
        
        except Exception as e:
            print(f"⚠️  Error checking status: {e}")
        
        await asyncio.sleep(3)
    
    else:
        print(f"⏰ Timeout after {max_wait} seconds")
        
        # Get final status
        try:
            response = await client.get(f"{base_url}/alerts/{alert_id}/status", timeout=5.0)
            if response.status_code == 200:
                final_status = response.json()
                print(f"   Final status: {final_status.get('status')}")
                print(f"   Processing steps completed: {len(final_status.get('processing_steps', []))}")
        except:
            pass

if __name__ == "__main__":
    asyncio.run(test_webhook_system())