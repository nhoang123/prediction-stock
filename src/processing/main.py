"""
Main processing script - kết nối data processing với SQLite database
Chạy script này để xử lý dữ liệu từ stock_raw → stock_clean
"""

import sys
import os
from datetime import datetime
from typing import Optional, List

# Add project root to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(__file__))))

from src.database import get_database_manager, create_tables
from src.processing.data_processor import StockDataProcessor, validate_processed_data
import pandas as pd
import logging

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class StockProcessingManager:
    """
    Manager class kết hợp data processing và database operations
    """
    
    def __init__(self):
        # Ensure database tables exist
        create_tables()
        self.db_manager = get_database_manager()
        self.processor = StockDataProcessor()
    
    def process_raw_to_clean(self, symbols: Optional[List[str]] = None, days: Optional[int] = None) -> dict:
        """
        Xử lý dữ liệu từ stock_raw → tạo features → lưu vào stock_clean
        Args:
            symbols: List mã chứng khoán cần xử lý (None = all)
            days: Số ngày gần nhất cần xử lý (None = all)
        Returns:
            Dict chứa kết quả processing
        """
        try:
            logger.info("🚀 Starting raw data processing...")
            
            # Get raw data from database
            logger.info("📖 Loading raw data from database...")
            raw_data_list = []
            
            if symbols is None:
                # Get all available symbols
                symbols = self.db_manager.get_available_symbols()
                if not symbols:
                    return {
                        'status': 'warning',
                        'message': 'No raw data found in database',
                        'records_processed': 0
                    }
            
            logger.info(f"📋 Processing symbols: {', '.join(symbols)}")
            
            # Fetch raw data for each symbol
            for symbol in symbols:
                symbol_data = self.db_manager.get_raw_data(symbol=symbol, limit=days)
                
                for record in symbol_data:
                    raw_data_list.append({
                        'symbol': record.symbol,
                        'date': record.date,
                        'open_price': record.open_price,
                        'high_price': record.high_price,
                        'low_price': record.low_price,
                        'close_price': record.close_price,
                        'volume': record.volume
                    })
            
            if not raw_data_list:
                return {
                    'status': 'warning',
                    'message': 'No raw data found for specified symbols',
                    'records_processed': 0
                }
            
            # Convert to DataFrame
            df_raw = pd.DataFrame(raw_data_list)
            logger.info(f"📊 Loaded {len(df_raw)} raw records")
            
            # Process data
            logger.info("⚙️ Processing data and creating features...")
            df_processed, stats = self.processor.process_complete(df_raw)
            
            if df_processed.empty:
                return {
                    'status': 'error',
                    'message': 'Processing resulted in empty dataset',
                    'records_processed': 0
                }
            
            # Validate processed data
            logger.info("✅ Validating processed data...")
            validation = validate_processed_data(df_processed)
            
            if validation['status'] != 'success':
                return {
                    'status': 'error',
                    'message': f"Data validation failed: {validation.get('message', 'Unknown error')}",
                    'records_processed': 0
                }
            
            # Prepare data for database insertion
            logger.info("💾 Preparing data for database...")
            clean_records = []
            
            for _, row in df_processed.iterrows():
                record = {
                    'symbol': row['symbol'],
                    'date': row['date'],
                    'open_price': row['open_price'],
                    'high_price': row['high_price'],
                    'low_price': row['low_price'],
                    'close_price': row['close_price'],
                    'volume': row['volume'],
                    'daily_return': row.get('daily_return'),
                    'ma_5': row.get('ma_5'),
                    'ma_20': row.get('ma_20'),
                    'volatility': row.get('volatility')
                }
                clean_records.append(record)
            
            # Clear existing clean data for these symbols and date range
            logger.info("🗑️ Clearing existing clean data...")
            self._clear_existing_clean_data(symbols, df_processed['date'].min(), df_processed['date'].max())
            
            # Save to database
            logger.info("🗄️ Saving processed data to database...")
            saved_count = self.db_manager.insert_clean_data(clean_records)
            
            # Prepare result
            result = {
                'status': 'success',
                'message': f'Successfully processed and saved {saved_count} clean records',
                'records_processed': saved_count,
                'symbols_processed': stats.symbols_processed,
                'features_created': len(stats.features_created),
                'processing_stats': {
                    'input_records': stats.input_records,
                    'output_records': stats.output_records,
                    'removed_duplicates': stats.removed_duplicates,
                    'features': stats.features_created[:10]  # Show first 10 features
                },
                'data_quality': validation['data_quality'],
                'date_range': validation['date_range']
            }
            
            logger.info(f"✅ Processing complete: {saved_count} records saved")
            return result
            
        except Exception as e:
            logger.error(f"❌ Error in process_raw_to_clean: {e}")
            return {
                'status': 'error',
                'message': f'Error during processing: {str(e)}',
                'records_processed': 0
            }
    
    def _clear_existing_clean_data(self, symbols: List[str], start_date, end_date):
        """Clear existing clean data for specified symbols and date range"""
        try:
            # This is a simplified version - in production you'd want more sophisticated logic
            from src.database.models import StockClean, SessionLocal
            
            db = SessionLocal()
            try:
                deleted = db.query(StockClean).filter(
                    StockClean.symbol.in_(symbols),
                    StockClean.date >= start_date,
                    StockClean.date <= end_date
                ).delete(synchronize_session=False)
                
                db.commit()
                logger.info(f"🗑️ Cleared {deleted} existing clean records")
                
            finally:
                db.close()
                
        except Exception as e:
            logger.warning(f"⚠️ Error clearing existing data: {e}")
    
    def get_processing_summary(self) -> dict:
        """
        Lấy thống kê dữ liệu đã xử lý trong database
        Returns:
            Dict chứa thống kê
        """
        try:
            # Get clean data summary
            clean_df = self.db_manager.get_clean_data()
            
            if clean_df.empty:
                return {
                    'status': 'warning',
                    'message': 'No processed data found in database',
                    'total_records': 0
                }
            
            summary = {
                'status': 'success',
                'total_records': len(clean_df),
                'total_symbols': clean_df['symbol'].nunique(),
                'date_range': {
                    'start': clean_df['date'].min().date(),
                    'end': clean_df['date'].max().date()
                },
                'symbols': sorted(clean_df['symbol'].unique().tolist()),
                'features_available': [col for col in clean_df.columns if col not in ['symbol', 'date']],
                'sample_data': {}
            }
            
            # Add sample data for first few symbols
            for symbol in summary['symbols'][:3]:
                symbol_data = clean_df[clean_df['symbol'] == symbol].iloc[-1]  # Latest record
                summary['sample_data'][symbol] = {
                    'latest_date': symbol_data['date'].date(),
                    'close_price': round(symbol_data['close_price'], 0),
                    'daily_return': round(symbol_data.get('daily_return', 0), 2),
                    'ma_5': round(symbol_data.get('ma_5', 0), 0),
                    'volatility': round(symbol_data.get('volatility', 0), 2)
                }
            
            return summary
            
        except Exception as e:
            logger.error(f"❌ Error getting processing summary: {e}")
            return {'status': 'error', 'message': str(e)}
    
    def reprocess_all_data(self) -> dict:
        """
        Reprocess toàn bộ dữ liệu raw thành clean
        Sử dụng khi cần update features hoặc fix data issues
        """
        logger.info("🔄 Starting full data reprocessing...")
        return self.process_raw_to_clean()
    
    def process_recent_data(self, days: int = 7) -> dict:
        """
        Chỉ xử lý dữ liệu gần đây (daily processing job)
        Args:
            days: Số ngày gần nhất cần reprocess
        """
        logger.info(f"📅 Processing recent data ({days} days)...")
        return self.process_raw_to_clean(days=days)


def main():
    """Main function để chạy data processing"""
    print("=" * 60)
    print("⚙️  VIETNAM STOCK DATA PROCESSING")
    print("=" * 60)
    
    manager = StockProcessingManager()
    
    # Process all raw data
    print("\n1. Processing raw data to create clean dataset with features...")
    result = manager.process_raw_to_clean()
    
    print(f"\n📊 Processing Results:")
    print(f"Status: {result['status']}")
    print(f"Message: {result['message']}")
    
    if result['status'] == 'success':
        print(f"Records processed: {result['records_processed']}")
        print(f"Symbols processed: {result['symbols_processed']}")
        print(f"Features created: {result['features_created']}")
        print(f"Date range: {result['date_range']['start']} to {result['date_range']['end']}")
        
        if 'processing_stats' in result:
            stats = result['processing_stats']
            print(f"Input → Output: {stats['input_records']} → {stats['output_records']}")
            print(f"Sample features: {', '.join(stats['features'][:5])}...")
    
    # Show processing summary
    print("\n" + "=" * 60)
    print("📈 PROCESSED DATA SUMMARY")
    print("=" * 60)
    summary = manager.get_processing_summary()
    
    if summary['status'] == 'success':
        print(f"Total processed records: {summary['total_records']}")
        print(f"Total symbols: {summary['total_symbols']}")
        print(f"Available symbols: {', '.join(summary['symbols'])}")
        print(f"Features available: {len(summary['features_available'])}")
        
        if summary['sample_data']:
            print("\nLatest processed data samples:")
            for symbol, data in summary['sample_data'].items():
                print(f"  {symbol}: {data['close_price']:,.0f} VND, Return: {data['daily_return']}%, Vol: {data['volatility']}%")
    else:
        print(f"Error: {summary.get('message', 'Unknown error')}")
    
    print("\n✅ Data processing completed!")


if __name__ == "__main__":
    main()