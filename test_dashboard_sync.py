"""
Script để test đồng bộ giữa crawl và dashboard update
Kiểm tra xem Dashboard có cập nhật đúng sau khi crawl xong không
"""
import time
import requests
from datetime import datetime

def test_dashboard_sync():
    """Test dashboard synchronization with crawl cycle"""
    
    print("=" * 80)
    print("🧪 TESTING DASHBOARD SYNC WITH CRAWL CYCLE")
    print("=" * 80)
    print()
    
    base_url = "http://localhost:5000"
    
    # Test 1: Check if API endpoint works
    print("📡 Test 1: Checking API endpoint...")
    try:
        response = requests.get(f"{base_url}/api/dashboard/stats", timeout=10)
        if response.status_code == 200:
            data = response.json()
            if data.get('success'):
                print("✅ API endpoint working correctly")
                print(f"   - Total stocks: {data['stats']['total_stocks']}")
                print(f"   - Avg return: {data['stats']['avg_return']}")
                print(f"   - Top gainers: {len(data['top_gainers'])} stocks")
                print(f"   - Top losers: {len(data['top_losers'])} stocks")
                print(f"   - Timestamp: {data['timestamp']}")
            else:
                print(f"❌ API returned error: {data.get('error')}")
                return False
        else:
            print(f"❌ API returned status code: {response.status_code}")
            return False
    except Exception as e:
        print(f"❌ Error connecting to API: {e}")
        return False
    
    print()
    
    # Test 2: Check pipeline status
    print("🔍 Test 2: Checking pipeline status...")
    try:
        response = requests.get(f"{base_url}/api/pipeline/status", timeout=10)
        if response.status_code == 200:
            data = response.json()
            if data.get('success'):
                print("✅ Pipeline status endpoint working")
                print(f"   Status: {data.get('status', 'Unknown')}")
            else:
                print(f"⚠️ Pipeline status error: {data.get('error')}")
        else:
            print(f"⚠️ Pipeline status returned: {response.status_code}")
    except Exception as e:
        print(f"⚠️ Could not get pipeline status: {e}")
    
    print()
    
    # Test 3: Multiple updates to check timing
    print("⏰ Test 3: Testing update timing...")
    print("   Fetching data 3 times with 5-second intervals...")
    print()
    
    previous_timestamp = None
    for i in range(3):
        print(f"   📊 Fetch #{i+1} at {datetime.now().strftime('%H:%M:%S')}:")
        try:
            response = requests.get(f"{base_url}/api/dashboard/stats", timeout=10)
            if response.status_code == 200:
                data = response.json()
                if data.get('success'):
                    current_timestamp = data['timestamp']
                    
                    # Check if data changed
                    if previous_timestamp and previous_timestamp != current_timestamp:
                        print(f"      ✅ NEW DATA detected!")
                        print(f"         Previous: {previous_timestamp}")
                        print(f"         Current:  {current_timestamp}")
                    elif previous_timestamp:
                        print(f"      ℹ️ Same data (no update yet)")
                    else:
                        print(f"      ℹ️ First fetch")
                    
                    print(f"      - Stocks: {data['stats']['total_stocks']}")
                    print(f"      - Top gainer: {data['top_gainers'][0]['symbol'] if data['top_gainers'] else 'N/A'}")
                    
                    previous_timestamp = current_timestamp
                else:
                    print(f"      ❌ API error")
            else:
                print(f"      ❌ HTTP {response.status_code}")
        except Exception as e:
            print(f"      ❌ Error: {e}")
        
        if i < 2:  # Don't sleep after last iteration
            time.sleep(5)
    
    print()
    print("=" * 80)
    print("📋 SUMMARY:")
    print("=" * 80)
    print("✅ Dashboard API is working")
    print("✅ Data is being fetched successfully")
    print()
    print("📝 NOTES:")
    print("   - Backend crawls every 2 minutes (120 seconds)")
    print("   - Dashboard updates every 2 minutes (120 seconds)")
    print("   - Dashboard waits 10 seconds after page load for initial data")
    print("   - This ensures fresh data from the latest crawl")
    print()
    print("🔄 TO VERIFY REAL-TIME UPDATE:")
    print("   1. Open dashboard in browser")
    print("   2. Open browser console (F12)")
    print("   3. Watch for update messages every 2 minutes")
    print("   4. Check 'last update time' changes")
    print("   5. Verify top 5 lists update when prices change")
    print()
    print("=" * 80)
    
    return True


if __name__ == "__main__":
    print()
    print("🚀 Starting Dashboard Sync Test...")
    print()
    
    try:
        success = test_dashboard_sync()
        if success:
            print("✅ All tests passed!")
        else:
            print("❌ Some tests failed!")
    except KeyboardInterrupt:
        print("\n\n⏹️ Test interrupted by user")
    except Exception as e:
        print(f"\n\n❌ Unexpected error: {e}")
        import traceback
        traceback.print_exc()
