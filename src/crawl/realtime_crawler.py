"""
Real-time Stock Data Crawler - Cào dữ liệu real-time mỗi 2 phút
Sử dụng vnstock3 để lấy giá intraday từ API các trang chứng khoán
"""

import pandas as pd
from datetime import datetime, timedelta
import time
import logging
from typing import List, Dict, Optional
import sqlite3
import os
import random

try:
    from vnstock3 import Vnstock
    VNSTOCK_AVAILABLE = True
except ImportError:
    VNSTOCK_AVAILABLE = False
    print("⚠️ Warning: vnstock3 not installed. Run: pip install vnstock3")

# User agents để tránh bị chặn
USER_AGENTS = [
    'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
    'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Edge/120.0.0.0 Safari/537.36',
    'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
]

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class RealtimeStockCrawler:
    """
    Crawler dữ liệu real-time mỗi 2 phút
    Lấy giá cổ phiếu từ API vnstock3 (VCI/TCBS)
    Lưu vào database và tự động xử lý
    """
    
    def __init__(self, db_path='data/stock_data.db'):
        self.db_path = db_path
        self.stock = Vnstock() if VNSTOCK_AVAILABLE else None
        
        # List các mã cổ phiếu cần theo dõi (VN30 + một số mã phổ biến)
        self.symbols = [
            'ACB', 'BID', 'CTG', 'FPT', 'GAS', 'HDB', 'HPG', 
            'KDH', 'MSN', 'MWG', 'PLX', 'POW', 'SAB', 'SSI', 
            'STB', 'TCB', 'TPB', 'VCB', 'VHM', 'VIC', 'VJC', 
            'VNM', 'VPI', 'VRE'
        ]
        
        self._init_realtime_table()
    
    def _init_realtime_table(self):
        """Tạo bảng lưu dữ liệu real-time (cập nhật mỗi 2 phút)"""
        os.makedirs(os.path.dirname(self.db_path), exist_ok=True)
        
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Bảng stock_realtime: Lưu dữ liệu 2 phút/lần trong ngày
        cursor.execute("""
        CREATE TABLE IF NOT EXISTS stock_realtime (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            symbol VARCHAR(10) NOT NULL,
            timestamp DATETIME NOT NULL,
            current_price FLOAT,
            open_price FLOAT,
            high_price FLOAT,
            low_price FLOAT,
            volume INTEGER,
            total_volume INTEGER,
            change_percent FLOAT,
            change_value FLOAT,
            matched_volume INTEGER,
            ceiling_price FLOAT,
            floor_price FLOAT,
            reference_price FLOAT,
            UNIQUE(symbol, timestamp)
        )
        """)
        
        # Index để query nhanh
        cursor.execute("""
        CREATE INDEX IF NOT EXISTS idx_realtime_symbol_time 
        ON stock_realtime(symbol, timestamp DESC)
        """)
        
        conn.commit()
        conn.close()
        logger.info(f"✅ Realtime table initialized at {self.db_path}")
    
    def crawl_realtime_data(self, symbol: str) -> Optional[Dict]:
        """
        Crawl dữ liệu real-time cho 1 mã cổ phiếu
        Thử nhiều sources: TCBS → VCI → SSI
        Fallback: Lấy từ database nếu API fail
        """
        if not VNSTOCK_AVAILABLE or not self.stock:
            logger.warning("vnstock3 not available")
            return self._get_fallback_data(symbol)
        
        # Thử nhiều sources
        sources = ['TCBS', 'VCI', 'SSI']
        
        for source in sources:
            try:
                # Random user agent
                user_agent = random.choice(USER_AGENTS)
                
                # Lấy dữ liệu từ source
                stock = self.stock.stock(symbol=symbol, source=source)
                
                # Lấy dữ liệu gần nhất (3 ngày trước đến hôm nay)
                today = datetime.now().strftime('%Y-%m-%d')
                start_date = (datetime.now() - timedelta(days=3)).strftime('%Y-%m-%d')
                
                # Lấy giá lịch sử
                quote_data = stock.quote.history(
                    start=start_date,
                    end=today,
                    interval='1D'
                )
                
                # Xử lý cả dict và DataFrame
                if isinstance(quote_data, dict):
                    # API trả về dict
                    if not quote_data or len(quote_data) == 0:
                        logger.debug(f"No data from {source} for {symbol}")
                        continue
                    # Convert dict to DataFrame
                    quote_data = pd.DataFrame([quote_data])
                elif isinstance(quote_data, pd.DataFrame):
                    # API trả về DataFrame
                    if quote_data.empty:
                        logger.debug(f"No data from {source} for {symbol}")
                        continue
                else:
                    logger.debug(f"Unknown data type from {source} for {symbol}")
                    continue
                
                # Lấy dòng cuối cùng (latest)
                latest = quote_data.iloc[-1]
                
                # Parse với xử lý linh hoạt
                def safe_get(row, col_names, default=None):
                    """Lấy giá trị từ nhiều tên cột"""
                    for col in col_names:
                        if col in row:
                            val = row[col]
                            if pd.notna(val):
                                return float(val) if default is None or isinstance(default, float) else int(val)
                    return default
                
                current_price = safe_get(latest, ['close', 'Close', 'CLOSE', 'closePrice'])
                open_price = safe_get(latest, ['open', 'Open', 'OPEN', 'openPrice'])
                high_price = safe_get(latest, ['high', 'High', 'HIGH', 'highPrice'])
                low_price = safe_get(latest, ['low', 'Low', 'LOW', 'lowPrice'])
                volume = safe_get(latest, ['volume', 'Volume', 'VOLUME', 'totalVolume'], 0)
                
                # Validate
                if not current_price or current_price <= 0:
                    logger.debug(f"Invalid price from {source} for {symbol}")
                    continue
                
                # Tính change
                if current_price and open_price and open_price > 0:
                    change_percent = ((current_price - open_price) / open_price) * 100
                    change_value = current_price - open_price
                else:
                    change_percent = 0
                    change_value = 0
                
                # Reference price
                reference_price = open_price if open_price else current_price
                
                # Ceiling/Floor (±7%)
                ceiling_price = round(reference_price * 1.07, 1) if reference_price else None
                floor_price = round(reference_price * 0.93, 1) if reference_price else None
                
                result = {
                    'symbol': symbol,
                    'timestamp': datetime.now().replace(second=0, microsecond=0),  # Làm tròn xuống phút
                    'current_price': round(current_price, 2),
                    'open_price': round(open_price, 2) if open_price else None,
                    'high_price': round(high_price, 2) if high_price else None,
                    'low_price': round(low_price, 2) if low_price else None,
                    'volume': int(volume),
                    'total_volume': int(volume),
                    'change_percent': round(change_percent, 2),
                    'change_value': round(change_value, 2),
                    'matched_volume': int(volume),
                    'ceiling_price': ceiling_price,
                    'floor_price': floor_price,
                    'reference_price': round(reference_price, 2) if reference_price else None
                }
                
                logger.debug(f"✅ {symbol} from {source}: {current_price:.0f} ({change_percent:+.2f}%)")
                return result
                
            except Exception as e:
                logger.debug(f"Failed {source} for {symbol}: {str(e)}")
                continue
        
        # Tất cả sources đều fail → Fallback to database
        logger.warning(f"All sources failed for {symbol}, using fallback")
        return self._get_fallback_data(symbol)
    
    def _get_fallback_data(self, symbol: str) -> Optional[Dict]:
        """
        Fallback: Lấy dữ liệu từ stock_clean table (dữ liệu cũ)
        Dùng khi API không khả dụng
        """
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            cursor.execute("""
            SELECT symbol, date, close_price, open_price, high_price, 
                   low_price, volume, daily_return
            FROM stock_clean 
            WHERE symbol = ? 
            ORDER BY date DESC 
            LIMIT 1
            """, (symbol,))
            
            result = cursor.fetchone()
            conn.close()
            
            if not result:
                return None
            
            # Parse result
            _, date, close_price, open_price, high_price, low_price, volume, daily_return = result
            
            # Tính reference price
            reference_price = open_price if open_price else close_price
            
            return {
                'symbol': symbol,
                'timestamp': datetime.now().replace(second=0, microsecond=0),  # Làm tròn xuống phút
                'current_price': close_price,
                'open_price': open_price,
                'high_price': high_price,
                'low_price': low_price,
                'volume': int(volume) if volume else 0,
                'total_volume': int(volume) if volume else 0,
                'change_percent': daily_return if daily_return else 0,
                'change_value': close_price - open_price if (close_price and open_price) else 0,
                'matched_volume': int(volume) if volume else 0,
                'ceiling_price': round(reference_price * 1.07, 1) if reference_price else None,
                'floor_price': round(reference_price * 0.93, 1) if reference_price else None,
                'reference_price': reference_price
            }
            
        except Exception as e:
            logger.error(f"Fallback failed for {symbol}: {e}")
            return None
    
    def save_realtime_data(self, data: Dict):
        """Lưu dữ liệu real-time vào DB"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        try:
            cursor.execute("""
            INSERT OR REPLACE INTO stock_realtime (
                symbol, timestamp, current_price, open_price, high_price, 
                low_price, volume, total_volume, change_percent, change_value,
                matched_volume, ceiling_price, floor_price, reference_price
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                data['symbol'],
                data['timestamp'],
                data['current_price'],
                data['open_price'],
                data['high_price'],
                data['low_price'],
                data['volume'],
                data['total_volume'],
                data['change_percent'],
                data['change_value'],
                data['matched_volume'],
                data['ceiling_price'],
                data['floor_price'],
                data['reference_price']
            ))
            
            conn.commit()
            logger.info(f"✅ Saved realtime data for {data['symbol']}: {data['current_price']:.0f} ({data['change_percent']:+.2f}%)")
            
        except Exception as e:
            conn.rollback()
            logger.error(f"Error saving {data['symbol']}: {e}")
        finally:
            conn.close()
    
    def crawl_all_symbols(self):
        """Crawl tất cả symbols trong list với tối ưu và error handling"""
        logger.info("=" * 70)
        logger.info(f"🚀 REALTIME CRAWL STARTED: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        logger.info(f"📊 Symbols to crawl: {len(self.symbols)}")
        logger.info(f"💡 Strategy: Try TCBS → VCI → SSI → Fallback to DB")
        logger.info("=" * 70)
        
        success_count = 0
        failed_symbols = []
        fallback_count = 0
        start_time = time.time()
        
        for i, symbol in enumerate(self.symbols, 1):
            try:
                logger.info(f"[{i}/{len(self.symbols)}] Crawling {symbol}...")
                data = self.crawl_realtime_data(symbol)
                
                if data:
                    self.save_realtime_data(data)
                    success_count += 1
                    logger.info(f"  ✅ {symbol}: {data['current_price']:.0f} ({data['change_percent']:+.2f}%)")
                else:
                    failed_symbols.append(symbol)
                    logger.warning(f"  ❌ {symbol}: No data available")
                
                # Delay giữa các requests (tránh rate limit)
                time.sleep(0.5)
                
            except Exception as e:
                failed_symbols.append(symbol)
                logger.error(f"  ❌ {symbol}: {str(e)}")
        
        elapsed = time.time() - start_time
        
        logger.info("=" * 70)
        logger.info(f"✅ CRAWL COMPLETED in {elapsed:.1f}s")
        logger.info(f"📈 Success: {success_count}/{len(self.symbols)} symbols")
        if failed_symbols:
            logger.warning(f"❌ Failed: {', '.join(failed_symbols)}")
        logger.info("=" * 70)
        
        return success_count
    
    def cleanup_old_data(self, days_to_keep=4):
        """Xóa dữ liệu realtime cũ hơn X ngày (tránh DB quá lớn) - Mặc định giữ 4 ngày"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cutoff_date = datetime.now() - timedelta(days=days_to_keep)
        
        cursor.execute("""
        DELETE FROM stock_realtime 
        WHERE timestamp < ?
        """, (cutoff_date,))
        
        deleted_rows = cursor.rowcount
        conn.commit()
        conn.close()
        
        if deleted_rows > 0:
            logger.info(f"🗑️ Cleaned up {deleted_rows} old realtime records")
    
    def get_latest_price(self, symbol: str) -> Optional[float]:
        """Lấy giá mới nhất của 1 mã"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute("""
        SELECT current_price 
        FROM stock_realtime 
        WHERE symbol = ? 
        ORDER BY timestamp DESC 
        LIMIT 1
        """, (symbol,))
        
        result = cursor.fetchone()
        conn.close()
        
        return result[0] if result else None
    
    def get_realtime_summary(self) -> pd.DataFrame:
        """Lấy tổng hợp dữ liệu realtime mới nhất của tất cả symbols"""
        conn = sqlite3.connect(self.db_path)
        
        query = """
        SELECT 
            symbol,
            timestamp,
            current_price,
            change_percent,
            volume,
            high_price,
            low_price
        FROM stock_realtime
        WHERE (symbol, timestamp) IN (
            SELECT symbol, MAX(timestamp)
            FROM stock_realtime
            GROUP BY symbol
        )
        ORDER BY symbol
        """
        
        df = pd.read_sql(query, conn)
        conn.close()
        
        return df


def run_realtime_crawl():
    """Entry point để chạy crawl real-time"""
    crawler = RealtimeStockCrawler()
    
    # Crawl tất cả symbols
    crawler.crawl_all_symbols()
    
    # Cleanup dữ liệu cũ hơn 4 ngày
    crawler.cleanup_old_data(days_to_keep=4)
    
    # Hiển thị summary
    summary = crawler.get_realtime_summary()
    print("\n📊 REALTIME SUMMARY:")
    print(summary.to_string(index=False))
    
    return True


if __name__ == '__main__':
    run_realtime_crawl()
