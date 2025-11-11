"""
AUTO PIPELINE MANAGER - Tự động hóa quy trình: Crawl → Process → Predict
==========================================================================
Quy trình hoạt động:
1. Crawl realtime data mỗi 2 phút
2. Xử lý và lưu vào stock_clean
3. Kiểm tra xem đã đủ dữ liệu 1 ngày chưa
4. Nếu đủ → Tự động dự đoán giá
5. Lưu kết quả prediction vào database
"""

import logging
import time
import sqlite3
from datetime import datetime, timedelta
from typing import Dict, Any, List, Optional
import pandas as pd
import numpy as np
from pathlib import Path
import os

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - [%(levelname)s] %(message)s',
    handlers=[
        logging.FileHandler('logs/auto_pipeline.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)


class AutoPipeline:
    """
    Pipeline tự động hóa hoàn chỉnh
    Crawl → Process → Predict (khi đủ dữ liệu)
    """
    
    def __init__(self, db_path='data/stock_data.db'):
        self.db_path = db_path
        self.min_days_for_prediction = 1  # Tối thiểu 1 ngày dữ liệu để dự đoán
        self.last_prediction_time = {}  # Track last prediction per symbol
        
        # Ensure logs directory exists
        os.makedirs('logs', exist_ok=True)
        os.makedirs('data', exist_ok=True)
    
    def run_full_pipeline(self) -> Dict[str, Any]:
        """
        Chạy toàn bộ pipeline: Crawl → Process → Predict
        Returns: dict với kết quả từng bước
        """
        start_time = time.time()
        logger.info("=" * 80)
        logger.info("🚀 AUTO PIPELINE STARTED")
        logger.info("=" * 80)
        
        results = {
            'success': True,
            'timestamp': datetime.now().isoformat(),
            'steps': {},
            'predictions': []
        }
        
        # ========== STEP 1: CRAWL REALTIME DATA ==========
        logger.info("📡 STEP 1: Crawl realtime data from API...")
        try:
            crawl_result = self._crawl_realtime_data()
            results['steps']['crawl'] = crawl_result
            logger.info(f"✅ Crawl: {crawl_result['count']} symbols | {crawl_result['success_rate']:.1f}% success")
        except Exception as e:
            logger.error(f"❌ Crawl failed: {e}")
            results['steps']['crawl'] = {'success': False, 'error': str(e)}
            results['success'] = False
            return results
        
        # ========== STEP 2: PROCESS & AGGREGATE DATA ==========
        logger.info("🔄 STEP 2: Process and aggregate realtime data...")
        try:
            process_result = self._process_and_aggregate()
            results['steps']['process'] = process_result
            logger.info(f"✅ Process: {process_result['aggregated_count']} records aggregated")
        except Exception as e:
            logger.error(f"❌ Process failed: {e}")
            results['steps']['process'] = {'success': False, 'error': str(e)}
            results['success'] = False
            return results
        
        # ========== STEP 3: UPDATE TECHNICAL INDICATORS ==========
        logger.info("📊 STEP 3: Calculate technical indicators (MA, RSI, MACD)...")
        try:
            indicator_result = self._update_technical_indicators()
            results['steps']['indicators'] = indicator_result
            logger.info(f"✅ Indicators: Updated for {indicator_result['symbols_updated']} symbols")
        except Exception as e:
            logger.error(f"⚠️ Indicator update warning: {e}")
            results['steps']['indicators'] = {'success': False, 'error': str(e)}
        
        # ========== STEP 4: CHECK & RUN PREDICTIONS ==========
        logger.info("🤖 STEP 4: Check for symbols ready for prediction...")
        try:
            prediction_result = self._check_and_predict()
            results['steps']['predict'] = prediction_result
            results['predictions'] = prediction_result.get('predictions', [])
            
            if prediction_result['predicted_count'] > 0:
                logger.info(f"✅ Predictions: {prediction_result['predicted_count']} symbols predicted")
            else:
                logger.info(f"⏳ Predictions: No symbols ready yet (need {self.min_days_for_prediction} day of data)")
        except Exception as e:
            logger.error(f"⚠️ Prediction warning: {e}")
            results['steps']['predict'] = {'success': False, 'error': str(e)}
        
        # ========== STEP 5: CLEANUP OLD DATA ==========
        logger.info("🗑️ STEP 5: Cleanup old realtime data...")
        try:
            cleanup_result = self._cleanup_old_data()
            results['steps']['cleanup'] = cleanup_result
            logger.info(f"✅ Cleanup: Removed {cleanup_result['deleted_count']} old records")
        except Exception as e:
            logger.warning(f"⚠️ Cleanup warning: {e}")
        
        # ========== SUMMARY ==========
        elapsed_time = time.time() - start_time
        results['elapsed_time'] = elapsed_time
        
        logger.info("=" * 80)
        logger.info(f"✅ AUTO PIPELINE COMPLETED in {elapsed_time:.2f}s")
        logger.info(f"   📊 Crawled: {results['steps']['crawl'].get('count', 0)} symbols")
        logger.info(f"   🔄 Processed: {results['steps']['process'].get('aggregated_count', 0)} records")
        logger.info(f"   🤖 Predicted: {results['steps']['predict'].get('predicted_count', 0)} symbols")
        logger.info("=" * 80)
        
        return results
    
    def _crawl_realtime_data(self) -> Dict:
        """Crawl dữ liệu realtime từ API"""
        from src.crawl.realtime_crawler import RealtimeStockCrawler
        
        crawler = RealtimeStockCrawler(db_path=self.db_path)
        
        # Crawl all symbols
        symbols = crawler.symbols
        success_count = 0
        error_count = 0
        
        start_time = time.time()
        
        for symbol in symbols:
            try:
                # crawl_realtime_data trả về Dict, không phải DataFrame
                data_dict = crawler.crawl_realtime_data(symbol)
                if data_dict is not None and isinstance(data_dict, dict):
                    # Lưu vào database
                    crawler.save_realtime_data(data_dict)
                    success_count += 1
                else:
                    error_count += 1
            except Exception as e:
                logger.error(f"Error crawling {symbol}: {e}")
                error_count += 1
        
        elapsed = time.time() - start_time
        
        return {
            'success': True,
            'count': len(symbols),
            'success_count': success_count,
            'error_count': error_count,
            'success_rate': (success_count / len(symbols) * 100) if symbols else 0,
            'elapsed_time': elapsed
        }
    
    def _process_and_aggregate(self) -> Dict:
        """
        Xử lý và tổng hợp dữ liệu realtime thành candles theo ngày
        Mỗi ngày sẽ có 1 candle (OHLC) cho mỗi symbol
        """
        conn = sqlite3.connect(self.db_path)
        
        # Lấy dữ liệu realtime trong 24h gần nhất, aggregate theo ngày
        query = """
        SELECT 
            symbol,
            DATE(timestamp) as date,
            MIN(current_price) as low_price,
            MAX(current_price) as high_price,
            -- Open price = first record of the day
            (SELECT current_price FROM stock_realtime sr2 
             WHERE sr2.symbol = sr1.symbol 
             AND DATE(sr2.timestamp) = DATE(sr1.timestamp)
             ORDER BY sr2.timestamp ASC LIMIT 1) as open_price,
            -- Close price = last record of the day
            (SELECT current_price FROM stock_realtime sr3 
             WHERE sr3.symbol = sr1.symbol 
             AND DATE(sr3.timestamp) = DATE(sr1.timestamp)
             ORDER BY sr3.timestamp DESC LIMIT 1) as close_price,
            SUM(volume) as volume,
            AVG(change_percent) as daily_return,
            COUNT(*) as tick_count
        FROM stock_realtime sr1
        WHERE timestamp >= datetime('now', '-24 hours')
        GROUP BY symbol, DATE(timestamp)
        ORDER BY symbol, date DESC
        """
        
        df_aggregated = pd.read_sql(query, conn)
        
        if df_aggregated.empty:
            conn.close()
            return {'success': True, 'aggregated_count': 0}
        
        # Insert/Update vào stock_clean
        inserted_count = 0
        updated_count = 0
        
        for _, row in df_aggregated.iterrows():
            try:
                cursor = conn.cursor()
                
                # Check if record exists
                cursor.execute("""
                SELECT COUNT(*) FROM stock_clean 
                WHERE symbol = ? AND date = ?
                """, (row['symbol'], row['date']))
                
                exists = cursor.fetchone()[0] > 0
                
                if exists:
                    # Update existing record
                    cursor.execute("""
                    UPDATE stock_clean SET
                        close_price = ?,
                        high_price = ?,
                        low_price = ?,
                        open_price = ?,
                        volume = ?,
                        daily_return = ?
                    WHERE symbol = ? AND date = ?
                    """, (
                        row['close_price'],
                        row['high_price'],
                        row['low_price'],
                        row['open_price'],
                        row['volume'],
                        row['daily_return'],
                        row['symbol'],
                        row['date']
                    ))
                    updated_count += 1
                else:
                    # Insert new record
                    cursor.execute("""
                    INSERT INTO stock_clean (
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
                    inserted_count += 1
                    
            except Exception as e:
                logger.error(f"Error processing {row['symbol']} on {row['date']}: {e}")
        
        conn.commit()
        conn.close()
        
        return {
            'success': True,
            'aggregated_count': len(df_aggregated),
            'inserted': inserted_count,
            'updated': updated_count
        }
    
    def _update_technical_indicators(self) -> Dict:
        """Cập nhật các chỉ số kỹ thuật (MA, RSI, MACD)"""
        conn = sqlite3.connect(self.db_path)
        
        # Get all symbols
        symbols_df = pd.read_sql("SELECT DISTINCT symbol FROM stock_clean", conn)
        symbols = symbols_df['symbol'].tolist()
        
        updated_count = 0
        
        for symbol in symbols:
            try:
                # Lấy 60 ngày gần nhất (để tính MA50)
                query = f"""
                SELECT date, close_price, volume, high_price, low_price
                FROM stock_clean
                WHERE symbol = '{symbol}'
                ORDER BY date DESC
                LIMIT 60
                """
                
                df = pd.read_sql(query, conn)
                
                if len(df) < 5:  # Cần ít nhất 5 ngày
                    continue
                
                # Sort ascending for calculations
                df = df.sort_values('date')
                
                # Calculate technical indicators
                df['ma_5'] = df['close_price'].rolling(window=5).mean()
                df['ma_20'] = df['close_price'].rolling(window=20).mean()
                df['ma_50'] = df['close_price'].rolling(window=50).mean()
                
                # RSI calculation
                delta = df['close_price'].diff()
                gain = (delta.where(delta > 0, 0)).rolling(window=14).mean()
                loss = (-delta.where(delta < 0, 0)).rolling(window=14).mean()
                rs = gain / loss
                df['rsi'] = 100 - (100 / (1 + rs))
                
                # Update only latest record
                latest = df.iloc[-1]
                
                cursor = conn.cursor()
                cursor.execute("""
                UPDATE stock_clean 
                SET ma_5 = ?, ma_20 = ?, ma_50 = ?, rsi = ?
                WHERE symbol = ? AND date = ?
                """, (
                    float(latest['ma_5']) if pd.notna(latest['ma_5']) else None,
                    float(latest['ma_20']) if pd.notna(latest['ma_20']) else None,
                    float(latest['ma_50']) if pd.notna(latest['ma_50']) else None,
                    float(latest['rsi']) if pd.notna(latest['rsi']) else None,
                    symbol,
                    latest['date']
                ))
                
                updated_count += 1
                
            except Exception as e:
                logger.error(f"Error updating indicators for {symbol}: {e}")
        
        conn.commit()
        conn.close()
        
        return {
            'success': True,
            'symbols_updated': updated_count,
            'total_symbols': len(symbols)
        }
    
    def _check_and_predict(self) -> Dict:
        """
        Kiểm tra symbols nào đã đủ dữ liệu 1 ngày
        Nếu đủ → Chạy prediction
        """
        conn = sqlite3.connect(self.db_path)
        
        # Get symbols with at least 1 full day of data
        query = """
        SELECT symbol, COUNT(DISTINCT DATE(date)) as day_count
        FROM stock_clean
        WHERE date >= date('now', '-7 days')
        GROUP BY symbol
        HAVING day_count >= ?
        """
        
        df_ready = pd.read_sql(query, conn, params=(self.min_days_for_prediction,))
        
        if df_ready.empty:
            conn.close()
            return {
                'success': True,
                'predicted_count': 0,
                'predictions': [],
                'message': f'No symbols have {self.min_days_for_prediction} day of data yet'
            }
        
        ready_symbols = df_ready['symbol'].tolist()
        logger.info(f"Found {len(ready_symbols)} symbols ready for prediction: {ready_symbols}")
        
        predictions = []
        predicted_count = 0
        
        for symbol in ready_symbols:
            try:
                # Check if already predicted today
                if self._is_predicted_today(symbol, conn):
                    logger.debug(f"Skipping {symbol} - already predicted today")
                    continue
                
                # Run prediction
                prediction_result = self._predict_symbol(symbol, conn)
                
                if prediction_result and prediction_result.get('success'):
                    predictions.append(prediction_result)
                    predicted_count += 1
                    
                    # Update last prediction time
                    self.last_prediction_time[symbol] = datetime.now()
                    
            except Exception as e:
                logger.error(f"Error predicting {symbol}: {e}")
        
        conn.close()
        
        return {
            'success': True,
            'predicted_count': predicted_count,
            'ready_symbols': ready_symbols,
            'predictions': predictions
        }
    
    def _is_predicted_today(self, symbol: str, conn: sqlite3.Connection) -> bool:
        """Kiểm tra xem symbol đã được dự đoán hôm nay chưa"""
        cursor = conn.cursor()
        
        # Check predictions table
        cursor.execute("""
        SELECT COUNT(*) FROM predictions
        WHERE symbol = ? AND DATE(prediction_date) = DATE('now')
        """, (symbol,))
        
        count = cursor.fetchone()[0]
        return count > 0
    
    def _predict_symbol(self, symbol: str, conn: sqlite3.Connection) -> Optional[Dict]:
        """
        Chạy prediction cho 1 symbol
        Sử dụng Gemini AI hoặc fallback sang model đơn giản
        """
        try:
            # Get historical data
            query = f"""
            SELECT date, close_price, volume, high_price, low_price, 
                   open_price, daily_return, ma_5, ma_20, ma_50, rsi
            FROM stock_clean
            WHERE symbol = '{symbol}'
            ORDER BY date DESC
            LIMIT 30
            """
            
            df = pd.read_sql(query, conn)
            
            if len(df) < self.min_days_for_prediction:
                return None
            
            # Sort ascending
            df = df.sort_values('date')
            latest = df.iloc[-1]
            current_price = latest['close_price']
            
            # Try Gemini AI prediction first
            try:
                from src.prediction.gemini_predictor import GeminiStockPredictor, create_prediction_request_from_data
                
                gemini_api_key = os.getenv('GEMINI_API_KEY')
                
                if gemini_api_key:
                    predictor = GeminiStockPredictor(api_key=gemini_api_key)
                    
                    # Create prediction request
                    pred_request = create_prediction_request_from_data(
                        symbol=symbol,
                        historical_df=df,
                        period='1day'
                    )
                    
                    # Get prediction
                    pred_result = predictor.predict(pred_request)
                    
                    predicted_price = pred_result.predicted_price
                    confidence = pred_result.confidence_score
                    analysis = pred_result.analysis
                    
                    logger.info(f"✅ Gemini prediction for {symbol}: {predicted_price:.2f} (confidence: {confidence:.2f})")
                    
                else:
                    raise ValueError("No Gemini API key found")
                    
            except Exception as e:
                logger.warning(f"Gemini prediction failed for {symbol}: {e}. Using simple model...")
                
                # Fallback: Simple prediction (MA-based)
                predicted_price = self._simple_predict(df)
                confidence = 0.5
                analysis = "Simple MA-based prediction (Gemini unavailable)"
            
            # Save prediction to database
            cursor = conn.cursor()
            cursor.execute("""
            INSERT INTO predictions (
                symbol, prediction_date, current_price, predicted_price,
                confidence_score, analysis, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (
                symbol,
                datetime.now().isoformat(),
                current_price,
                predicted_price,
                confidence,
                analysis,
                datetime.now().isoformat()
            ))
            
            conn.commit()
            
            return {
                'success': True,
                'symbol': symbol,
                'current_price': current_price,
                'predicted_price': predicted_price,
                'confidence': confidence,
                'change_percent': ((predicted_price - current_price) / current_price) * 100
            }
            
        except Exception as e:
            logger.error(f"Error in _predict_symbol for {symbol}: {e}")
            return None
    
    def _simple_predict(self, df: pd.DataFrame) -> float:
        """
        Dự đoán đơn giản dựa trên MA và trend
        Fallback khi Gemini không khả dụng
        """
        latest = df.iloc[-1]
        current_price = latest['close_price']
        
        # Use MA20 trend if available
        if pd.notna(latest['ma_20']):
            ma_20 = latest['ma_20']
            # Simple momentum: if price > MA20 → predict +1%, else -1%
            if current_price > ma_20:
                return current_price * 1.01
            else:
                return current_price * 0.99
        
        # Fallback: use last 5 days average return
        if len(df) >= 5:
            avg_return = df.tail(5)['daily_return'].mean()
            if pd.notna(avg_return):
                return current_price * (1 + avg_return / 100)
        
        # Ultimate fallback: +0.5%
        return current_price * 1.005
    
    def _cleanup_old_data(self) -> Dict:
        """Xóa dữ liệu realtime cũ hơn 4 ngày"""
        from src.crawl.realtime_crawler import RealtimeStockCrawler
        
        crawler = RealtimeStockCrawler(db_path=self.db_path)
        
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Count before cleanup
        cursor.execute("SELECT COUNT(*) FROM stock_realtime WHERE timestamp < datetime('now', '-4 days')")
        before_count = cursor.fetchone()[0]
        
        # Cleanup
        crawler.cleanup_old_data(days_to_keep=4)
        
        # Count after cleanup
        cursor.execute("SELECT COUNT(*) FROM stock_realtime WHERE timestamp < datetime('now', '-4 days')")
        after_count = cursor.fetchone()[0]
        
        deleted_count = before_count - after_count
        
        conn.close()
        
        return {
            'success': True,
            'deleted_count': deleted_count
        }
    
    def get_pipeline_status(self) -> Dict:
        """Lấy trạng thái pipeline"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Realtime records
        cursor.execute("SELECT COUNT(*) FROM stock_realtime")
        realtime_count = cursor.fetchone()[0]
        
        # Clean records
        cursor.execute("SELECT COUNT(*) FROM stock_clean")
        clean_count = cursor.fetchone()[0]
        
        # Predictions today
        cursor.execute("SELECT COUNT(*) FROM predictions WHERE DATE(prediction_date) = DATE('now')")
        predictions_today = cursor.fetchone()[0]
        
        # Latest realtime timestamp
        cursor.execute("SELECT MAX(timestamp) FROM stock_realtime")
        latest_realtime = cursor.fetchone()[0]
        
        # Symbols ready for prediction
        cursor.execute("""
        SELECT COUNT(DISTINCT symbol) FROM stock_clean
        WHERE date >= date('now', '-7 days')
        GROUP BY symbol
        HAVING COUNT(DISTINCT DATE(date)) >= ?
        """, (self.min_days_for_prediction,))
        
        ready_for_prediction = len(cursor.fetchall())
        
        conn.close()
        
        return {
            'realtime_records': realtime_count,
            'clean_records': clean_count,
            'predictions_today': predictions_today,
            'latest_data': latest_realtime,
            'symbols_ready_for_prediction': ready_for_prediction,
            'last_prediction_times': self.last_prediction_time
        }


def run_auto_pipeline_once():
    """Chạy pipeline 1 lần (cho testing)"""
    pipeline = AutoPipeline()
    results = pipeline.run_full_pipeline()
    
    print("\n" + "=" * 80)
    print("📋 AUTO PIPELINE RESULTS:")
    print("=" * 80)
    
    for step, data in results['steps'].items():
        status = "✅" if data.get('success') else "❌"
        print(f"\n{status} {step.upper()}:")
        for key, value in data.items():
            if key != 'success':
                print(f"   {key}: {value}")
    
    if results.get('predictions'):
        print(f"\n🤖 PREDICTIONS ({len(results['predictions'])}):")
        for pred in results['predictions']:
            change = pred['change_percent']
            arrow = "📈" if change > 0 else "📉"
            print(f"   {arrow} {pred['symbol']}: {pred['current_price']:.0f} → {pred['predicted_price']:.0f} ({change:+.2f}%)")
    
    print("=" * 80)
    
    return results


if __name__ == '__main__':
    run_auto_pipeline_once()
