"""
Test script cho stock crawler
Chạy file này để test crawling functionality
"""

import sys
import os

# Add project root to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(__file__))))

from src.crawl.stock_crawler import VietStockCrawler, crawl_to_dataframe


def test_basic_crawling():
    """Test basic crawling functionality"""
    print("🧪 Testing basic crawling...")
    
    # Test với 2 mã chứng khoán, 5 ngày
    test_symbols = ['VCB', 'VIC']
    days = 5
    
    try:
        df = crawl_to_dataframe(test_symbols, days)
        
        if not df.empty:
            print(f"✅ Successfully crawled {len(df)} records")
            print(f"Symbols: {df['symbol'].unique()}")
            print(f"Date range: {df['date'].min().date()} to {df['date'].max().date()}")
            print("\nSample data:")
            print(df.head())
            return True
        else:
            print("❌ No data was crawled")
            return False
            
    except Exception as e:
        print(f"❌ Error during crawling: {e}")
        return False


def test_crawler_class():
    """Test VietStockCrawler class directly"""
    print("\n🧪 Testing VietStockCrawler class...")
    
    crawler = VietStockCrawler()
    
    try:
        # Test getting stock symbols
        symbols = crawler.get_stock_symbols()
        print(f"✅ Got {len(symbols)} stock symbols")
        
        # Test crawling one stock
        test_symbol = 'VCB'
        records = crawler.crawl_stock_data_vietstock(test_symbol, days=3)
        
        if records:
            print(f"✅ Crawled {len(records)} records for {test_symbol}")
            print(f"Latest record: {records[0].symbol} - {records[0].date.date()} - Close: {records[0].close_price}")
            return True
        else:
            print(f"❌ No records found for {test_symbol}")
            return False
            
    except Exception as e:
        print(f"❌ Error testing crawler class: {e}")
        return False


if __name__ == "__main__":
    print("=" * 50)
    print("🚀 STOCK CRAWLER TESTING")
    print("=" * 50)
    
    # Run tests
    test1_passed = test_basic_crawling()
    test2_passed = test_crawler_class()
    
    # Summary
    print("\n" + "=" * 50)
    print("📊 TEST RESULTS")
    print("=" * 50)
    print(f"Basic crawling: {'✅ PASSED' if test1_passed else '❌ FAILED'}")
    print(f"Crawler class: {'✅ PASSED' if test2_passed else '❌ FAILED'}")
    
    if test1_passed and test2_passed:
        print("\n🎉 All tests passed! Crawler is ready to use.")
    else:
        print("\n⚠️  Some tests failed. Check your internet connection and try again.")