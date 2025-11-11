"""
Data Pipeline Manager - Quản lý luồng dữ liệu tự động
Crawl → Process → Store → Predict
"""

import logging
import time
from datetime import datetime
from typing import Dict, Any
import pandas as pd
import sqlite3

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - [%(levelname)s] %(message)s',
    handlers=[
        logging.FileHandler('logs/pipeline.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)


class DataPipeline:
    """
    Tự động hóa pipeline xử lý dữ liệu:
    1. Crawl realtime data (5 phút/lần)
    2. Process & clean data
    3. Update stock_clean table
    4. Trigger prediction (nếu cần)
    """
    
    def __init__(self, db_path='data/stock_data.db'):
        self.db_path = db_path
        self.last_process_time = None
    
    def run_pipeline(self) -> Dict[str, Any]:
        """
        Chạy toàn bộ pipeline
        Returns: dict với status và metrics
        """
        start_time = time.time()
        logger.info("=" * 60)
        logger.info("🚀 STARTING DATA PIPELINE")
        logger.info("=" * 60)
        
        results = {
            'success': True,
            'timestamp': datetime.now(),
            'steps': {}
        }
        
        # STEP 1: Crawl realtime data
        logger.info("📡 STEP 1: Crawling realtime data...")
        try:
            from src.crawl.realtime_crawler import RealtimeStockCrawler
            crawler = RealtimeStockCrawler(db_path=self.db_path)
            crawl_count = crawler.crawl_all_symbols()
            results['steps']['crawl'] = {'success': True, 'count': crawl_count}
            logger.info(f"✅ Crawled {crawl_count} symbols")
        except Exception as e:
            logger.error(f"❌ Crawl failed: {e}")
            results['steps']['crawl'] = {'success': False, 'error': str(e)}
            results['success'] = False
        
        # STEP 2: Process & update stock_clean
        logger.info("🔄 STEP 2: Processing data...")
        try:
            process_count = self._process_realtime_to_clean()
            results['steps']['process'] = {'success': True, 'count': process_count}
            logger.info(f"✅ Processed {process_count} records")
        except Exception as e:
            logger.error(f"❌ Process failed: {e}")
            results['steps']['process'] = {'success': False, 'error': str(e)}
            results['success'] = False
        
        # STEP 3: Update technical indicators (MA, RSI, etc.)
        logger.info("📊 STEP 3: Calculating technical indicators...")
        try:
            indicator_count = self._update_technical_indicators()
            results['steps']['indicators'] = {'success': True, 'count': indicator_count}
            logger.info(f"✅ Updated indicators for {indicator_count} records")
        except Exception as e:
            logger.error(f"❌ Indicators update failed: {e}")
            results['steps']['indicators'] = {'success': False, 'error': str(e)}
        
        # STEP 4: Cleanup old data
        logger.info("🗑️ STEP 4: Cleaning up old data...")
        try:
            from src.crawl.realtime_crawler import RealtimeStockCrawler
            crawler = RealtimeStockCrawler(db_path=self.db_path)
            crawler.cleanup_old_data(days_to_keep=7)
            results['steps']['cleanup'] = {'success': True}
            logger.info("✅ Cleanup completed")
        except Exception as e:
            logger.error(f"⚠️ Cleanup warning: {e}")
        
        elapsed_time = time.time() - start_time
        results['elapsed_time'] = elapsed_time
        
        logger.info("=" * 60)
        logger.info(f"✅ PIPELINE COMPLETED in {elapsed_time:.2f}s")
        logger.info("=" * 60)
        
        self.last_process_time = datetime.now()
        return results
    
    def _process_realtime_to_clean(self) -> int:
        """
        Chuyển dữ liệu từ stock_realtime sang stock_clean
        Tính toán các chỉ số cơ bản: daily_return, high-low range, etc.
        """
        conn = sqlite3.connect(self.db_path)
        
        # Lấy dữ liệu realtime mới nhất (trong 10 phút gần nhất)
        query = """
        SELECT 
            symbol,
            MAX(timestamp) as date,
            AVG(current_price) as close_price,
            MAX(high_price) as high_price,
            MIN(low_price) as low_price,
            AVG(open_price) as open_price,
            SUM(volume) as volume,
            AVG(change_percent) as daily_return
        FROM stock_realtime
        WHERE timestamp >= datetime('now', '-10 minutes')
        GROUP BY symbol
        """
        
        df_realtime = pd.read_sql(query, conn)
        
        if df_realtime.empty:
            conn.close()
            return 0
        
        # Insert/Update vào stock_clean
        count = 0
        for _, row in df_realtime.iterrows():
            try:
                cursor = conn.cursor()
                cursor.execute("""
                INSERT OR REPLACE INTO stock_clean (
                    symbol, date, close_price, high_price, low_price, 
                    open_price, volume, daily_return
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    row['symbol'],
                    row['date'],
                    row['close_price'],
                    row['high_price'],
                    row['low_price'],
                    row['open_price'],
                    row['volume'],
                    row['daily_return']
                ))
                count += 1
            except Exception as e:
                logger.error(f"Error inserting {row['symbol']}: {e}")
        
        conn.commit()
        conn.close()
        
        return count
    
    def _update_technical_indicators(self) -> int:
        """
        Cập nhật các chỉ số kỹ thuật: MA20, MA50, RSI, MACD, etc.
        """
        conn = sqlite3.connect(self.db_path)
        
        symbols_query = "SELECT DISTINCT symbol FROM stock_clean"
        symbols_df = pd.read_sql(symbols_query, conn)
        symbols = symbols_df['symbol'].tolist()
        
        count = 0
        for symbol in symbols:
            try:
                # Lấy 60 ngày gần nhất để tính MA50
                data_query = f"""
                SELECT date, close_price, volume
                FROM stock_clean
                WHERE symbol = '{symbol}'
                ORDER BY date DESC
                LIMIT 60
                """
                
                df = pd.read_sql(data_query, conn)
                
                if len(df) < 20:
                    continue
                
                # Sắp xếp theo thời gian tăng dần
                df = df.sort_values('date')
                
                # Tính MA20, MA50
                df['ma_20'] = df['close_price'].rolling(window=20).mean()
                df['ma_50'] = df['close_price'].rolling(window=50).mean()
                
                # Update lại vào DB (chỉ update record mới nhất)
                latest = df.iloc[-1]
                
                cursor = conn.cursor()
                cursor.execute("""
                UPDATE stock_clean 
                SET ma_20 = ?, ma_50 = ?
                WHERE symbol = ? AND date = ?
                """, (
                    float(latest['ma_20']) if pd.notna(latest['ma_20']) else None,
                    float(latest['ma_50']) if pd.notna(latest['ma_50']) else None,
                    symbol,
                    latest['date']
                ))
                
                count += 1
                
            except Exception as e:
                logger.error(f"Error updating indicators for {symbol}: {e}")
        
        conn.commit()
        conn.close()
        
        return count
    
    def get_pipeline_status(self) -> Dict:
        """Lấy trạng thái pipeline"""
        conn = sqlite3.connect(self.db_path)
        
        # Count records in realtime table
        cursor = conn.cursor()
        cursor.execute("SELECT COUNT(*) FROM stock_realtime")
        realtime_count = cursor.fetchone()[0]
        
        # Count records in stock_clean
        cursor.execute("SELECT COUNT(*) FROM stock_clean")
        clean_count = cursor.fetchone()[0]
        
        # Latest timestamp in realtime
        cursor.execute("SELECT MAX(timestamp) FROM stock_realtime")
        latest_realtime = cursor.fetchone()[0]
        
        conn.close()
        
        return {
            'realtime_records': realtime_count,
            'clean_records': clean_count,
            'latest_data': latest_realtime,
            'last_process_time': self.last_process_time
        }


def run_pipeline_once():
    """Chạy pipeline 1 lần (dùng cho testing)"""
    import os
    os.makedirs('logs', exist_ok=True)
    
    pipeline = DataPipeline()
    results = pipeline.run_pipeline()
    
    print("\n" + "=" * 60)
    print("📋 PIPELINE RESULTS:")
    print("=" * 60)
    for step, data in results['steps'].items():
        status = "✅" if data.get('success') else "❌"
        print(f"{status} {step.upper()}: {data}")
    print("=" * 60)
    
    return results


if __name__ == '__main__':
    run_pipeline_once()
