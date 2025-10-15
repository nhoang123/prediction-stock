"""
Main crawler script - kết nối crawling với SQLite database
Chạy script này để crawl dữ liệu và lưu vào database
"""

import sys
import os
from datetime import datetime
from typing import List

# Add project root to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(__file__))))

from src.database import create_tables, get_database_manager
from src.crawl.stock_crawler import VietStockCrawler, crawl_to_dataframe
import logging

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class StockCrawlManager:
    """
    Manager class kết hợp crawler và database operations
    """
    
    def __init__(self):
        # Ensure database tables exist
        create_tables()
        self.db_manager = get_database_manager()
        self.crawler = VietStockCrawler()
    
    def crawl_and_save(self, symbols: List[str] = None, days: int = 30) -> dict:
        """
        Crawl dữ liệu và lưu vào SQLite database
        Args:
            symbols: List mã chứng khoán (None = auto get popular stocks)
            days: Số ngày crawl
        Returns:
            Dict chứa thống kê kết quả
        """
        try:
            logger.info("🚀 Starting crawl and save process...")
            
            # Get symbols to crawl
            if symbols is None:
                symbols = self.crawler.get_stock_symbols()
            
            logger.info(f"📋 Will crawl {len(symbols)} symbols: {', '.join(symbols)}")
            
            # Crawl data
            logger.info("🔍 Starting data crawling...")
            records = self.crawler.crawl_multiple_stocks(symbols, days)
            
            if not records:
                logger.warning("⚠️ No data crawled!")
                return {
                    'status': 'warning',
                    'message': 'No data was crawled',
                    'records_saved': 0,
                    'symbols_processed': 0
                }
            
            # Convert to database format
            logger.info("💾 Converting data for database...")
            db_records = []
            for record in records:
                db_record = {
                    'symbol': record.symbol,
                    'date': record.date,
                    'open_price': record.open_price,
                    'high_price': record.high_price,
                    'low_price': record.low_price,
                    'close_price': record.close_price,
                    'volume': record.volume
                }
                db_records.append(db_record)
            
            # Save to database
            logger.info("🗄️ Saving to database...")
            saved_count = self.db_manager.insert_raw_data(db_records)
            
            # Get statistics
            unique_symbols = len(set(record.symbol for record in records))
            date_range = {
                'start': min(record.date for record in records).date(),
                'end': max(record.date for record in records).date()
            }
            
            result = {
                'status': 'success',
                'message': f'Successfully crawled and saved {saved_count} records',
                'records_saved': saved_count,
                'symbols_processed': unique_symbols,
                'date_range': date_range,
                'symbols': list(set(record.symbol for record in records))
            }
            
            logger.info(f"✅ Crawl complete: {saved_count} records saved")
            return result
            
        except Exception as e:
            logger.error(f"❌ Error in crawl_and_save: {e}")
            return {
                'status': 'error',
                'message': f'Error during crawling: {str(e)}',
                'records_saved': 0,
                'symbols_processed': 0
            }
    
    def get_crawl_summary(self) -> dict:
        """
        Lấy thống kê dữ liệu đã crawl trong database
        Returns:
            Dict chứa thống kê
        """
        try:
            # Get available symbols
            symbols = self.db_manager.get_available_symbols()
            
            # Get latest data for each symbol
            summary = {
                'total_symbols': len(symbols),
                'symbols': symbols,
                'last_crawl_data': {}
            }
            
            for symbol in symbols[:5]:  # Show details for first 5 symbols
                latest_records = self.db_manager.get_raw_data(symbol=symbol, limit=1)
                if latest_records:
                    latest = latest_records[0]
                    summary['last_crawl_data'][symbol] = {
                        'latest_date': latest.date.date(),
                        'close_price': latest.close_price,
                        'volume': latest.volume,
                        'crawled_at': latest.created_at
                    }
            
            return summary
            
        except Exception as e:
            logger.error(f"❌ Error getting crawl summary: {e}")
            return {'error': str(e)}
    
    def update_daily_data(self):
        """
        Cập nhật dữ liệu hàng ngày (chạy daily job)
        Chỉ crawl dữ liệu của ngày hôm nay
        """
        logger.info("📅 Running daily data update...")
        return self.crawl_and_save(days=1)


def main():
    """Main function để chạy crawling"""
    print("=" * 60)
    print("🏛️  VIETNAM STOCK DATA CRAWLER")
    print("=" * 60)
    
    manager = StockCrawlManager()
    
    # Option 1: Crawl all popular stocks (30 days)
    print("\n1. Crawling popular Vietnamese stocks (30 days)...")
    result = manager.crawl_and_save(days=30)
    
    print(f"\n📊 Results:")
    print(f"Status: {result['status']}")
    print(f"Message: {result['message']}")
    if result['status'] == 'success':
        print(f"Records saved: {result['records_saved']}")
        print(f"Symbols processed: {result['symbols_processed']}")
        print(f"Date range: {result['date_range']['start']} to {result['date_range']['end']}")
        print(f"Symbols: {', '.join(result['symbols'])}")
    
    # Show database summary
    print("\n" + "=" * 60)
    print("📈 DATABASE SUMMARY")
    print("=" * 60)
    summary = manager.get_crawl_summary()
    
    if 'error' not in summary:
        print(f"Total symbols in DB: {summary['total_symbols']}")
        print(f"Available symbols: {', '.join(summary['symbols'])}")
        
        if summary['last_crawl_data']:
            print("\nLatest data samples:")
            for symbol, data in summary['last_crawl_data'].items():
                print(f"  {symbol}: {data['close_price']:,.0f} VND on {data['latest_date']}")
    else:
        print(f"Error: {summary['error']}")
    
    print("\n✅ Crawling process completed!")


if __name__ == "__main__":
    main()