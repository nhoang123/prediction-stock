"""
API Demo Script - Test và demo các chức năng API
"""

import requests
import json
import time
from datetime import datetime, timedelta
import asyncio

# Configuration
BASE_URL = "http://localhost:8000"
API_KEY = "demo_key_123"  # API key từ auth.py

class APIDemo:
    """Demo class để test API endpoints"""
    
    def __init__(self, base_url: str, api_key: str = None):
        self.base_url = base_url
        self.headers = {}
        
        if api_key:
            self.headers["Authorization"] = f"Bearer {api_key}"
    
    def test_health(self):
        """Test health endpoint"""
        print("🏥 Testing Health Endpoint...")
        
        try:
            response = requests.get(f"{self.base_url}/health")
            
            if response.status_code == 200:
                data = response.json()
                print(f"✅ API is {data['status']}")
                print(f"📊 Version: {data['version']}")
                print(f"⏱️ Uptime: {data['uptime']}")
            else:
                print(f"❌ Health check failed: {response.status_code}")
                
        except Exception as e:
            print(f"❌ Connection error: {e}")
    
    def test_metrics(self):
        """Test metrics endpoint"""
        print("\n📈 Testing Metrics Endpoint...")
        
        try:
            response = requests.get(f"{self.base_url}/metrics")
            
            if response.status_code == 200:
                data = response.json()
                print(f"✅ Total requests: {data.get('total_requests', 0)}")
                print(f"🚨 Total errors: {data.get('total_errors', 0)}")
                print(f"📊 Error rate: {data.get('error_rate_percent', 0)}%")
                print(f"⚡ Avg response time: {data.get('avg_response_time_ms', 0)}ms")
            else:
                print(f"❌ Metrics failed: {response.status_code}")
                
        except Exception as e:
            print(f"❌ Metrics error: {e}")
    
    def test_authentication(self):
        """Test authentication endpoints"""
        print("\n🔐 Testing Authentication...")
        
        # Test login
        try:
            login_data = {
                "username": "admin",
                "password": "admin123"
            }
            
            response = requests.post(
                f"{self.base_url}/auth/login",
                json=login_data
            )
            
            if response.status_code == 200:
                data = response.json() 
                print("✅ Login successful")
                print(f"🎫 Access token: {data['access_token'][:20]}...")
                
                # Test với JWT token
                jwt_headers = {"Authorization": f"Bearer {data['access_token']}"}
                
                # Test protected endpoint
                profile_response = requests.get(
                    f"{self.base_url}/auth/profile",
                    headers=jwt_headers
                )
                
                if profile_response.status_code == 200:
                    profile_data = profile_response.json()
                    print(f"👤 User profile: {profile_data['username']}")
                else:
                    print(f"❌ Profile request failed: {profile_response.status_code}")
                    
            else:
                print(f"❌ Login failed: {response.status_code}")
                
        except Exception as e:
            print(f"❌ Auth error: {e}")
    
    def test_data_endpoints(self):
        """Test data retrieval endpoints"""
        print("\n📊 Testing Data Endpoints...")
        
        # Test symbols endpoint
        try:
            response = requests.get(f"{self.base_url}/data/symbols")
            
            if response.status_code == 200:
                data = response.json()
                symbols = data.get('symbols', [])
                print(f"✅ Available symbols: {len(symbols)}")
                if symbols:
                    print(f"📋 First 5 symbols: {symbols[:5]}")
            else:
                print(f"❌ Symbols request failed: {response.status_code}")
                
        except Exception as e:
            print(f"❌ Symbols error: {e}")
        
        # Test stock data endpoint
        try:
            response = requests.get(f"{self.base_url}/data/stocks/VNM")
            
            if response.status_code == 200:
                data = response.json()
                print(f"✅ VNM data retrieved: {len(data.get('data', []))} records")
            elif response.status_code == 404:
                print("ℹ️ VNM data not found (expected if no data crawled yet)")
            else:
                print(f"❌ Stock data request failed: {response.status_code}")
                
        except Exception as e:
            print(f"❌ Stock data error: {e}")
    
    def test_crawl_endpoint(self):
        """Test crawl endpoint"""
        print("\n🕷️ Testing Crawl Endpoint...")
        
        crawl_data = {
            "symbols": ["VNM", "VCB"],
            "start_date": "2024-01-01",
            "end_date": "2024-01-05"
        }
        
        try:
            response = requests.post(
                f"{self.base_url}/crawl",
                json=crawl_data,
                headers=self.headers
            )
            
            if response.status_code == 200:
                data = response.json()
                print(f"✅ Crawl started: {data['status']}")
                
                if data.get('task_id'):
                    task_id = data['task_id']
                    print(f"📋 Task ID: {task_id}")
                    
                    # Check task status
                    self.check_task_status(task_id)
                else:
                    print(f"📊 Crawled: {data.get('crawled_count', 0)} records")
                    
            elif response.status_code == 401:
                print("❌ Authentication required for crawl endpoint")
            else:
                print(f"❌ Crawl failed: {response.status_code}")
                print(f"Response: {response.text}")
                
        except Exception as e:
            print(f"❌ Crawl error: {e}")
    
    def test_process_endpoint(self):
        """Test process endpoint"""
        print("\n⚙️ Testing Process Endpoint...")
        
        process_data = {
            "symbols": ["VNM"],
            "indicators": ["sma_5", "rsi_14", "macd"]
        }
        
        try:
            response = requests.post(
                f"{self.base_url}/process",
                json=process_data,
                headers=self.headers
            )
            
            if response.status_code == 200:
                data = response.json()
                print(f"✅ Processing started: {data['status']}")
                print(f"📊 Processed: {data.get('processed_count', 0)} records")
            elif response.status_code == 401:
                print("❌ Authentication required for process endpoint")
            else:
                print(f"❌ Process failed: {response.status_code}")
                
        except Exception as e:
            print(f"❌ Process error: {e}")
    
    def test_predict_endpoint(self):
        """Test predict endpoint"""
        print("\n🔮 Testing Predict Endpoint...")
        
        predict_data = {
            "symbols": ["VNM"],
            "days": 5
        }
        
        try:
            response = requests.post(
                f"{self.base_url}/predict",
                json=predict_data,
                headers=self.headers
            )
            
            if response.status_code == 200:
                data = response.json()
                print(f"✅ Prediction completed: {data['status']}")
                
                predictions = data.get('predictions', [])
                if predictions:
                    print(f"🔮 Predictions: {len(predictions)} symbols")
                    for pred in predictions[:2]:  # Show first 2
                        symbol = pred.get('symbol')
                        pred_data = pred.get('predictions', [])
                        print(f"   📈 {symbol}: {len(pred_data)} predictions")
                        
            elif response.status_code == 401:
                print("❌ Authentication required for predict endpoint")
            else:
                print(f"❌ Predict failed: {response.status_code}")
                
        except Exception as e:
            print(f"❌ Predict error: {e}")
    
    def test_pipeline_endpoint(self):
        """Test full pipeline endpoint"""
        print("\n🔄 Testing Pipeline Endpoint...")
        
        pipeline_data = {
            "symbols": ["VNM"],
            "start_date": "2024-01-01",
            "end_date": "2024-01-05",
            "indicators": ["sma_5", "rsi_14"],
            "prediction_days": 3
        }
        
        try:
            response = requests.post(
                f"{self.base_url}/pipeline",
                json=pipeline_data,
                headers=self.headers
            )
            
            if response.status_code == 200:
                data = response.json()
                print(f"✅ Pipeline started: {data['status']}")
                
                if data.get('task_id'):
                    task_id = data['task_id']
                    print(f"📋 Task ID: {task_id}")
                    self.check_task_status(task_id)
                    
            elif response.status_code == 401:
                print("❌ Authentication required for pipeline endpoint")
            else:
                print(f"❌ Pipeline failed: {response.status_code}")
                
        except Exception as e:
            print(f"❌ Pipeline error: {e}")
    
    def check_task_status(self, task_id: str, max_checks: int = 10):
        """Check background task status"""
        print(f"\n⏱️ Checking task status: {task_id}")
        
        for i in range(max_checks):
            try:
                response = requests.get(
                    f"{self.base_url}/tasks/{task_id}",
                    headers=self.headers
                )
                
                if response.status_code == 200:
                    data = response.json()
                    status = data.get('status')
                    progress = data.get('progress', 0)
                    
                    print(f"   Status: {status} - Progress: {progress*100:.1f}%")
                    
                    if status in ['completed', 'failed']:
                        if status == 'completed':
                            result = data.get('result')
                            print(f"   ✅ Task completed: {result}")
                        else:
                            error = data.get('error')
                            print(f"   ❌ Task failed: {error}")
                        break
                        
                elif response.status_code == 404:
                    print("   ❌ Task not found")
                    break
                    
                # Wait before next check
                time.sleep(2)
                
            except Exception as e:
                print(f"   ❌ Status check error: {e}")
                break
    
    def run_full_demo(self):
        """Run complete API demo"""
        print("🚀 Starting Vietnamese Stock Analysis API Demo")
        print("=" * 60)
        
        # Basic endpoints
        self.test_health()
        self.test_metrics()
        
        # Authentication
        self.test_authentication()
        
        # Data endpoints
        self.test_data_endpoints()
        
        # Main functionality (requires auth)
        if self.headers.get("Authorization"):
            self.test_crawl_endpoint()
            time.sleep(1)  # Brief pause
            
            self.test_process_endpoint()
            time.sleep(1)
            
            self.test_predict_endpoint()
            time.sleep(1)
            
            self.test_pipeline_endpoint()
        else:
            print("\n⚠️ Skipping authenticated endpoints (no API key provided)")
        
        print("\n🎉 API Demo completed!")
        print("=" * 60)


def main():
    """Main demo function"""
    print("Vietnamese Stock Analysis API - Demo Script")
    print("Make sure the API server is running on localhost:8000")
    print()
    
    # Wait for user confirmation
    input("Press Enter to start the demo... ")
    
    # Create demo instance
    demo = APIDemo(BASE_URL, API_KEY)
    
    # Run demo
    demo.run_full_demo()


if __name__ == "__main__":
    main()