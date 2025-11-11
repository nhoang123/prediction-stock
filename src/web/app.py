"""
Flask Web Application for Vietnamese Stock Prediction System
Trang web chứng khoán Việt Nam với tính năng dự đoán giá
"""

from flask import Flask, render_template, jsonify, request, redirect, url_for, flash
from flask_apscheduler import APScheduler
from flask_login import LoginManager, login_user, logout_user, login_required, current_user
import pandas as pd
from sqlalchemy import create_engine, text
import os
import sys
from datetime import datetime, timedelta
import subprocess
import json

# Load environment variables
from dotenv import load_dotenv
load_dotenv()

# Add project root to path
project_root = os.path.dirname(os.path.dirname(os.path.dirname(__file__)))
sys.path.append(project_root)

# Import modules
from src.crawl.stock_crawler import crawl_and_save
from src.processing.data_processor import StockDataProcessor
from src.prediction.gemini_predictor import GeminiStockPredictor, create_prediction_request_from_data
from src.auth.models import (User, Watchlist, PriceAlert, ViewingHistory,
                              get_user_session, init_user_db, 
                              add_viewing_history, get_user_viewing_history, get_most_viewed_stocks,
                              add_to_watchlist, remove_from_watchlist, get_user_watchlist, is_in_watchlist,
                              create_price_alert, get_user_alerts, delete_price_alert)

# Initialize Flask app
app = Flask(__name__)
app.config['SECRET_KEY'] = 'btlchuyendoiso_secret_key_2025'

# Initialize Flask-Login
login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'login'
login_manager.login_message = 'Vui lòng đăng nhập để truy cập trang này.'
login_manager.login_message_category = 'warning'

@login_manager.user_loader
def load_user(user_id):
    """Load user by ID"""
    session = get_user_session()
    user = session.query(User).get(int(user_id))
    session.close()
    return user

# Admin required decorator
def admin_required(f):
    """Decorator để yêu cầu user phải là admin"""
    from functools import wraps
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not current_user.is_authenticated:
            flash('Vui lòng đăng nhập để truy cập trang này.', 'warning')
            return redirect(url_for('login'))
        if not current_user.is_admin:
            flash('Chỉ admin mới có quyền truy cập trang này!', 'error')
            return redirect(url_for('index'))
        return f(*args, **kwargs)
    return decorated_function

# Initialize user database
try:
    init_user_db()
    print("✅ User database initialized")
except Exception as e:
    print(f"⚠️ User database initialization error: {e}")

# Database connection
DB_PATH = os.path.join(os.path.dirname(__file__), '..', '..', 'data', 'stock_data.db')
DB_URL = f'sqlite:///{os.path.abspath(DB_PATH)}'

def get_db_engine():
    """Get database engine"""
    return create_engine(DB_URL, echo=False)


# ==================== SCHEDULED TASKS ====================

class Config:
    """APScheduler configuration"""
    SCHEDULER_API_ENABLED = True
    SCHEDULER_TIMEZONE = 'Asia/Ho_Chi_Minh'


app.config.from_object(Config())
scheduler = APScheduler()
scheduler.init_app(app)


@scheduler.task('interval', id='realtime_pipeline', minutes=2, misfire_grace_time=120)
def realtime_data_pipeline():
    """
    Chạy AUTO PIPELINE mỗi 2 phút: Crawl → Process → Predict
    Tự động dự đoán khi đủ dữ liệu 1 ngày
    """
    try:
        print(f"\n{'='*80}")
        print(f"⚡ AUTO PIPELINE: {datetime.now()}")
        print(f"{'='*80}")
        
        # Import Auto Pipeline
        from src.pipeline.auto_pipeline import AutoPipeline
        
        # Chạy pipeline tự động
        pipeline = AutoPipeline()
        results = pipeline.run_full_pipeline()
        
        if results['success']:
            print(f"✅ Pipeline completed in {results['elapsed_time']:.2f}s")
            
            # Log predictions if any
            if results['steps'].get('predict', {}).get('predicted_count', 0) > 0:
                pred_count = results['steps']['predict']['predicted_count']
                print(f"🤖 Predictions: {pred_count} symbols predicted automatically")
        else:
            print(f"⚠️ Pipeline completed with errors")
        
        print(f"{'='*80}\n")
        
    except Exception as e:
        print(f"❌ Pipeline error: {e}")
        import traceback
        traceback.print_exc()


@scheduler.task('interval', id='daily_full_crawl', hours=24, misfire_grace_time=900)
def daily_full_crawl():
    """Crawl đầy đủ dữ liệu lịch sử mỗi ngày (1 lần/ngày)"""
    try:
        print(f"\n{'='*60}")
        print(f"🤖 DAILY FULL CRAWL: {datetime.now()}")
        print(f"{'='*60}")
        
        # Crawl data
        df = crawl_and_save(symbols=None, days=7, save_to_db=True)
        
        # Process data
        engine = get_db_engine()
        df_raw = pd.read_sql("SELECT * FROM stock_raw", engine)
        
        processor = StockDataProcessor()
        df_processed, stats = processor.process_complete(df_raw)
        
        # Save processed data
        df_processed.to_sql('stock_clean', engine, if_exists='replace', index=False)
        
        print(f"✅ Auto crawl completed: {len(df)} records")
        print(f"✅ Processed: {stats.output_records} records")
        print(f"{'='*60}\n")
        
    except Exception as e:
        print(f"❌ Auto crawl error: {e}")


# ==================== ROUTES ====================

@app.route('/')
@login_required
def index():
    """Trang chủ - Danh sách cổ phiếu"""
    try:
        engine = get_db_engine()
        
        # Get UNIQUE latest stock prices - One record per symbol
        query = """
        WITH RankedStocks AS (
            SELECT 
                symbol,
                close_price as current_price,
                date,
                volume,
                daily_return,
                ROW_NUMBER() OVER (PARTITION BY symbol ORDER BY date DESC, ROWID DESC) as rn
            FROM stock_clean
        )
        SELECT 
            symbol,
            current_price,
            date,
            volume,
            daily_return
        FROM RankedStocks
        WHERE rn = 1
        ORDER BY symbol
        """
        
        df_stocks = pd.read_sql(query, engine)
        
        # Remove any remaining duplicates (just in case)
        df_stocks = df_stocks.drop_duplicates(subset=['symbol'], keep='last')
        
        # Convert to list of dicts
        stocks = df_stocks.to_dict('records')
        
        # Format data
        for stock in stocks:
            # Giá từ API vnstock3 đơn vị nghìn đồng → nhân 1000 để hiển thị đầy đủ
            stock['current_price'] = f"{stock['current_price']*1000:,.0f}"
            stock['volume'] = f"{stock['volume']:,}"
            stock['daily_return'] = f"{stock['daily_return']:+.2f}%" if stock['daily_return'] else "0.00%"
            stock['trend'] = 'up' if stock['daily_return'] and float(stock['daily_return'].rstrip('%')) > 0 else 'down'
        
        return render_template('index.html', stocks=stocks, total_stocks=len(stocks))
        
    except Exception as e:
        return render_template('error.html', error=str(e))


@app.route('/stock/<symbol>')
@login_required
def stock_detail(symbol):
    """Trang chi tiết cổ phiếu với biểu đồ"""
    try:
        engine = get_db_engine()
        
        # Get stock data for chart - Aggregate by date to get proper OHLC
        # Each day should have ONE candle with: 
        # - Open: first price of the day
        # - High: highest price of the day
        # - Low: lowest price of the day
        # - Close: last price of the day
        # - Volume: total volume of the day
        query = f"""
        SELECT 
            DATE(date) as trade_date,
            MIN(date) as first_time,
            MAX(date) as last_time,
            (SELECT open_price FROM stock_clean 
             WHERE symbol = '{symbol}' AND DATE(date) = DATE(sc.date) 
             ORDER BY date ASC LIMIT 1) as open_price,
            MAX(high_price) as high_price,
            MIN(low_price) as low_price,
            (SELECT close_price FROM stock_clean 
             WHERE symbol = '{symbol}' AND DATE(date) = DATE(sc.date) 
             ORDER BY date DESC LIMIT 1) as close_price,
            SUM(volume) as volume,
            AVG(ma_5) as ma_5,
            AVG(ma_20) as ma_20,
            AVG(rsi) as rsi
        FROM stock_clean sc
        WHERE symbol = '{symbol}'
        GROUP BY DATE(date)
        ORDER BY DATE(date) DESC
        LIMIT 30
        """
        
        df_stock = pd.read_sql(query, engine)
        df_stock = df_stock.sort_values('trade_date')  # Sort ascending for chart
        
        if df_stock.empty:
            return render_template('error.html', error_code=404, error_message=f"Không tìm thấy dữ liệu cho {symbol}")
        
        # Get latest info
        latest = df_stock.iloc[-1]
        
        # Calculate price change
        if len(df_stock) > 1:
            previous = df_stock.iloc[-2]
            price_change = ((latest['close_price'] - previous['close_price']) / previous['close_price']) * 100
        else:
            price_change = 0
        
        # Giá từ DB đơn vị nghìn đồng → nhân 1000 để hiển thị đúng
        stock_info = {
            'symbol': symbol,
            'current_price': f"{latest['close_price']*1000:,.0f}",
            'open': f"{latest['open_price']*1000:,.0f}",
            'high': f"{latest['high_price']*1000:,.0f}",
            'low': f"{latest['low_price']*1000:,.0f}",
            'volume': f"{latest['volume']:,}",
            'rsi': f"{latest['rsi']:.1f}" if pd.notna(latest['rsi']) else "N/A",
            'ma_5': f"{latest['ma_5']*1000:,.0f}" if pd.notna(latest['ma_5']) else "N/A",
            'ma_20': f"{latest['ma_20']*1000:,.0f}" if pd.notna(latest['ma_20']) else "N/A",
        }
        
        # 🔥 LOG VIEWING HISTORY (Giá đơn vị nghìn đồng, nhân 1000)
        add_viewing_history(
            user_id=current_user.id,
            symbol=symbol,
            stock_name=symbol,  # You can add full name later
            current_price=float(latest['close_price']) * 1000,
            price_change=float(price_change)
        )
        
        # Prepare chart data - Format for TradingView Lightweight Charts
        # Chart needs: time (YYYY-MM-DD), open, high, low, close, volume
        # Giá đơn vị nghìn đồng → nhân 1000 cho biểu đồ
        chart_data = []
        for _, row in df_stock.iterrows():
            chart_data.append({
                'date': row['trade_date'],  # Already in YYYY-MM-DD format
                'open': float(row['open_price']) * 1000,
                'high': float(row['high_price']) * 1000,
                'low': float(row['low_price']) * 1000,
                'close': float(row['close_price']) * 1000,
                'volume': int(row['volume'])
            })
        
        chart_data_json = json.dumps(chart_data)
        
        return render_template('stock_detail.html', 
                             stock_info=stock_info, 
                             chart_data_json=chart_data_json)
        
    except Exception as e:
        return render_template('error.html', error=str(e))


@app.route('/api/predict/<symbol>')
def predict_stock(symbol):
    """API endpoint để dự đoán giá cổ phiếu"""
    try:
        engine = get_db_engine()
        
        # Load clean data
        df_clean = pd.read_sql("SELECT * FROM stock_clean", engine)
        
        # Create prediction request
        request = create_prediction_request_from_data(
            symbol=symbol,
            clean_data=df_clean,
            prediction_period='1week'
        )
        
        # Check if Gemini API key is available
        gemini_api_key = os.getenv('GEMINI_API_KEY')
        
        if gemini_api_key:
            # Use Gemini AI Predictor
            print(f"🤖 Using Gemini AI for {symbol} prediction")
            try:
                predictor = GeminiStockPredictor(gemini_api_key)
                result = predictor.predict(request)
                print(f"✅ Gemini prediction successful for {symbol}")
            except Exception as gemini_error:
                # Fallback to simple predictor if Gemini fails
                print(f"⚠️ Gemini failed: {gemini_error}, using SimplePricePredictor")
                predictor = SimplePricePredictor()
                result = predictor.predict_simple(request)
        else:
            # Use Simple Price Predictor (rule-based)
            print(f"📊 Using SimplePricePredictor for {symbol} (no Gemini API key)")
            predictor = SimplePricePredictor()
            result = predictor.predict_simple(request)
        
        # Return prediction
        return jsonify({
            'success': True,
            'symbol': result.symbol,
            'current_price': result.current_price,
            'predicted_price': result.predicted_price,
            'price_change': result.price_change_percent,
            'confidence': result.confidence_score,
            'analysis': result.analysis,
            'risk_factors': result.risk_factors,
            'prediction_date': result.prediction_date.strftime('%Y-%m-%d %H:%M'),
            'predictor_type': 'Gemini AI' if gemini_api_key else 'Technical Analysis'
        })
        
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        })


@app.route('/api/chart-data/<symbol>')
def get_chart_data(symbol):
    """API endpoint để lấy dữ liệu biểu đồ"""
    try:
        engine = get_db_engine()
        days = request.args.get('days', 30, type=int)
        
        query = f"""
        SELECT 
            date,
            open_price as open,
            high_price as high,
            low_price as low,
            close_price as close,
            volume,
            ma_5,
            ma_20
        FROM stock_clean
        WHERE symbol = '{symbol}'
        ORDER BY date DESC
        LIMIT {days}
        """
        
        df = pd.read_sql(query, engine)
        df = df.sort_values('date')
        
        return jsonify({
            'success': True,
            'data': df.to_dict('records')
        })
        
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        })


@app.route('/api/realtime/<symbol>')
def get_realtime_data(symbol):
    """API lấy dữ liệu real-time của 1 mã cổ phiếu"""
    try:
        engine = get_db_engine()
        
        # Lấy dữ liệu real-time mới nhất
        query = f"""
        SELECT 
            symbol,
            timestamp,
            current_price,
            change_percent,
            change_value,
            volume,
            high_price,
            low_price,
            open_price,
            ceiling_price,
            floor_price,
            reference_price
        FROM stock_realtime
        WHERE symbol = '{symbol}'
        ORDER BY timestamp DESC
        LIMIT 1
        """
        
        df = pd.read_sql(query, engine)
        
        if df.empty:
            return jsonify({
                'success': False,
                'error': 'No realtime data available'
            })
        
        data = df.iloc[0].to_dict()
        
        return jsonify({
            'success': True,
            'data': data
        })
        
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        })


@app.route('/api/realtime/all')
def get_all_realtime():
    """API lấy dữ liệu real-time của TẤT CẢ symbols"""
    try:
        engine = get_db_engine()
        
        # Lấy latest data cho mỗi symbol
        query = """
        SELECT 
            symbol,
            timestamp,
            current_price,
            change_percent,
            change_value,
            volume
        FROM stock_realtime
        WHERE (symbol, timestamp) IN (
            SELECT symbol, MAX(timestamp)
            FROM stock_realtime
            GROUP BY symbol
        )
        ORDER BY symbol
        """
        
        df = pd.read_sql(query, engine)
        
        return jsonify({
            'success': True,
            'count': len(df),
            'data': df.to_dict('records'),
            'timestamp': datetime.now().isoformat()
        })
        
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        })


@app.route('/api/pipeline/status')
def get_pipeline_status():
    """API kiểm tra trạng thái Auto Pipeline"""
    try:
        from src.pipeline.auto_pipeline import AutoPipeline
        pipeline = AutoPipeline()
        status = pipeline.get_pipeline_status()
        
        return jsonify({
            'success': True,
            'status': status
        })
        
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        })


@app.route('/api/pipeline/trigger', methods=['POST'])
@login_required
@admin_required
def trigger_pipeline():
    """API để admin trigger Auto Pipeline manually"""
    try:
        from src.pipeline.auto_pipeline import AutoPipeline
        pipeline = AutoPipeline()
        results = pipeline.run_full_pipeline()
        
        return jsonify({
            'success': True,
            'results': results,
            'message': 'Auto Pipeline executed successfully'
        })
        
    except Exception as e:
        import traceback
        return jsonify({
            'success': False,
            'error': str(e),
            'traceback': traceback.format_exc()
        })


@app.route('/api/predictions/latest')
def get_latest_predictions():
    """API lấy predictions mới nhất"""
    try:
        engine = get_db_engine()
        
        query = """
        SELECT 
            symbol,
            prediction_date,
            current_price,
            predicted_price,
            confidence_score,
            analysis,
            created_at,
            ((predicted_price - current_price) / current_price * 100) as change_percent
        FROM predictions
        WHERE DATE(prediction_date) = DATE('now')
        ORDER BY created_at DESC
        """
        
        df = pd.read_sql(query, engine)
        
        return jsonify({
            'success': True,
            'count': len(df),
            'predictions': df.to_dict('records'),
            'timestamp': datetime.now().isoformat()
        })
        
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        })


@app.route('/api/dashboard/stats')
def get_dashboard_stats():
    """API lấy thống kê dashboard real-time"""
    try:
        engine = get_db_engine()
        
        # Market statistics
        stats_query = """
        SELECT 
            COUNT(DISTINCT sc.symbol) as total_stocks,
            AVG(sc.daily_return) as avg_return,
            SUM(sc.volume) as total_volume,
            AVG(sc.close_price) as avg_price
        FROM stock_clean sc
        INNER JOIN (
            SELECT symbol, MAX(date) as max_date 
            FROM stock_clean 
            GROUP BY symbol
        ) latest 
        ON sc.symbol = latest.symbol AND sc.date = latest.max_date
        """
        
        stats = pd.read_sql(stats_query, engine).iloc[0]
        
        # Top gainers
        gainers_query = """
        SELECT symbol, close_price, daily_return
        FROM stock_clean sc
        INNER JOIN (
            SELECT symbol, MAX(date) as max_date 
            FROM stock_clean 
            GROUP BY symbol
        ) latest 
        ON sc.symbol = latest.symbol AND sc.date = latest.max_date
        WHERE daily_return IS NOT NULL
        ORDER BY daily_return DESC
        LIMIT 5
        """
        
        gainers = pd.read_sql(gainers_query, engine)
        
        # Top losers
        losers_query = """
        SELECT symbol, close_price, daily_return
        FROM stock_clean sc
        INNER JOIN (
            SELECT symbol, MAX(date) as max_date 
            FROM stock_clean 
            GROUP BY symbol
        ) latest 
        ON sc.symbol = latest.symbol AND sc.date = latest.max_date
        WHERE daily_return IS NOT NULL
        ORDER BY daily_return ASC
        LIMIT 5
        """
        
        losers = pd.read_sql(losers_query, engine)
        
        # Multiply prices by 1000 for correct display (vnstock3 returns prices in thousands)
        gainers_list = gainers.to_dict('records')
        losers_list = losers.to_dict('records')
        
        for gainer in gainers_list:
            gainer['close_price'] = gainer['close_price'] * 1000
        for loser in losers_list:
            loser['close_price'] = loser['close_price'] * 1000
        
        return jsonify({
            'success': True,
            'stats': {
                'total_stocks': int(stats['total_stocks']),
                'avg_return': f"{stats['avg_return']:.2f}%" if pd.notna(stats['avg_return']) else "0.00%",
                'total_volume': f"{int(stats['total_volume']):,}" if pd.notna(stats['total_volume']) else "0",
                'avg_price': f"{int(stats['avg_price'] * 1000):,}" if pd.notna(stats['avg_price']) else "0"
            },
            'top_gainers': gainers_list,
            'top_losers': losers_list,
            'timestamp': datetime.now().isoformat()
        })
        
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        })


@app.route('/api/watchlist/prices')
@login_required
def get_watchlist_prices():
    """API lấy giá real-time cho watchlist"""
    try:
        engine = get_db_engine()
        
        # Get user's watchlist symbols
        watchlist = get_user_watchlist(current_user.id)
        
        if not watchlist:
            return jsonify({
                'success': True,
                'prices': [],
                'timestamp': datetime.now().isoformat()
            })
        
        symbols = [item['symbol'] for item in watchlist]
        placeholders = ','.join(['?' for _ in symbols])
        
        # Get latest prices from realtime table
        query = f"""
        SELECT 
            symbol,
            current_price,
            change_percent,
            volume,
            timestamp
        FROM stock_realtime
        WHERE symbol IN ({placeholders})
        AND (symbol, timestamp) IN (
            SELECT symbol, MAX(timestamp)
            FROM stock_realtime
            WHERE symbol IN ({placeholders})
            GROUP BY symbol
        )
        """
        
        conn = engine.raw_connection()
        df = pd.read_sql(query, conn, params=symbols + symbols)
        conn.close()
        
        # Multiply prices by 1000 for correct display
        prices_list = df.to_dict('records')
        for price in prices_list:
            if 'current_price' in price and price['current_price'] is not None:
                price['current_price'] = price['current_price'] * 1000
        
        return jsonify({
            'success': True,
            'prices': prices_list,
            'timestamp': datetime.now().isoformat()
        })
        
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        })


@app.route('/api/stock/<symbol>/realtime')
def get_stock_realtime(symbol):
    """API lấy dữ liệu real-time cho một mã cổ phiếu"""
    try:
        engine = get_db_engine()
        
        # Get latest data from realtime table
        query = """
        SELECT 
            symbol,
            current_price,
            open_price,
            high_price,
            low_price,
            volume,
            change_percent,
            rsi_14,
            ma_5,
            ma_20,
            timestamp
        FROM stock_realtime
        WHERE symbol = ?
        ORDER BY timestamp DESC
        LIMIT 1
        """
        
        conn = engine.raw_connection()
        df = pd.read_sql(query, conn, params=[symbol])
        conn.close()
        
        if df.empty:
            return jsonify({
                'success': False,
                'error': 'No data found for this symbol'
            })
        
        stock_data = df.iloc[0].to_dict()
        
        return jsonify({
            'success': True,
            'data': stock_data,
            'timestamp': datetime.now().isoformat()
        })
        
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        })


@app.route('/dashboard')
@login_required
def dashboard():
    """Dashboard tổng quan thị trường"""
    try:
        engine = get_db_engine()
        
        # Get market statistics - Fixed to use latest data for each stock
        query = """
        SELECT 
            COUNT(DISTINCT sc.symbol) as total_stocks,
            AVG(sc.daily_return) as avg_return,
            SUM(sc.volume) as total_volume,
            AVG(sc.close_price) as avg_price
        FROM stock_clean sc
        INNER JOIN (
            SELECT symbol, MAX(date) as max_date 
            FROM stock_clean 
            GROUP BY symbol
        ) latest 
        ON sc.symbol = latest.symbol AND sc.date = latest.max_date
        """
        
        stats = pd.read_sql(query, engine).iloc[0]
        
        # Get top gainers and losers - Fixed to use latest data for each stock
        top_query = """
        SELECT sc.symbol, sc.close_price, sc.daily_return
        FROM stock_clean sc
        INNER JOIN (
            SELECT symbol, MAX(date) as max_date 
            FROM stock_clean 
            GROUP BY symbol
        ) latest 
        ON sc.symbol = latest.symbol AND sc.date = latest.max_date
        ORDER BY sc.daily_return DESC
        LIMIT 5
        """
        
        bottom_query = """
        SELECT sc.symbol, sc.close_price, sc.daily_return
        FROM stock_clean sc
        INNER JOIN (
            SELECT symbol, MAX(date) as max_date 
            FROM stock_clean 
            GROUP BY symbol
        ) latest 
        ON sc.symbol = latest.symbol AND sc.date = latest.max_date
        ORDER BY sc.daily_return ASC
        LIMIT 5
        """
        
        top_gainers = pd.read_sql(top_query, engine).to_dict('records')
        top_losers = pd.read_sql(bottom_query, engine).to_dict('records')
        
        # Multiply prices by 1000 for correct display (vnstock3 returns prices in thousands)
        for gainer in top_gainers:
            gainer['close_price'] = gainer['close_price'] * 1000
        for loser in top_losers:
            loser['close_price'] = loser['close_price'] * 1000
        
        return render_template('dashboard.html',
                             total_stocks=int(stats['total_stocks']),
                             avg_return=f"{stats['avg_return']:+.2f}%",
                             total_volume=f"{stats['total_volume']:,.0f}",
                             avg_price=f"{stats['avg_price'] * 1000:,.0f}",
                             top_gainers=top_gainers,
                             top_losers=top_losers)
        
    except Exception as e:
        return render_template('error.html', error=str(e))


@app.route('/predictions')
@login_required
def predictions():
    """Trang danh sách các dự đoán"""
    try:
        engine = get_db_engine()
        
        query = """
        SELECT 
            symbol,
            current_price,
            predicted_price,
            price_change_percent as predicted_change,
            confidence_score as confidence,
            prediction_date
        FROM stock_predictions
        ORDER BY confidence_score DESC, ABS(price_change_percent) DESC
        """
        
        df_predictions = pd.read_sql(query, engine)
        
        if df_predictions.empty:
            return render_template('predictions.html', predictions=[])
        
        # Pre-calculate confidence percentage and color for template
        predictions_list = []
        for _, row in df_predictions.iterrows():
            pred = row.to_dict()
            confidence_pct = pred['confidence'] * 100
            pred['confidence_pct'] = confidence_pct
            pred['confidence_pct_str'] = f"{confidence_pct:.1f}"
            
            # Determine progress bar color
            if confidence_pct >= 80:
                pred['bar_color'] = 'bg-success'
            elif confidence_pct >= 60:
                pred['bar_color'] = 'bg-warning'
            else:
                pred['bar_color'] = 'bg-danger'
            
            # Pre-render inline style to avoid linter issues with Jinja2
            pred['progress_style'] = f"width: {confidence_pct}%"
            
            predictions_list.append(pred)
        
        return render_template('predictions.html', predictions=predictions_list)
        
    except Exception as e:
        return render_template('error.html', error_code=500, error_message=str(e))


@app.route('/test-chart')
def test_chart():
    """Test page for TradingView chart library"""
    return render_template('test_chart.html')


# ==================== AUTHENTICATION ROUTES ====================

@app.route('/login', methods=['GET', 'POST'])
def login():
    """Login page"""
    # Redirect if already logged in
    if current_user.is_authenticated:
        return redirect(url_for('index'))
    
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '')
        remember = request.form.get('remember_me', False)
        
        if not username or not password:
            flash('Vui lòng nhập đầy đủ thông tin!', 'error')
            return render_template('login.html')
        
        # Query user from database
        session = get_user_session()
        try:
            user = session.query(User).filter_by(username=username).first()
            
            if user and user.check_password(password):
                if not user.is_active:
                    flash('Tài khoản của bạn đã bị vô hiệu hóa!', 'error')
                    return render_template('login.html')
                
                # Update last login
                user.last_login = datetime.utcnow()
                session.commit()
                
                # Login user
                login_user(user, remember=remember)
                flash(f'Chào mừng trở lại, {user.username}!', 'success')
                
                # Redirect to next page or home
                next_page = request.args.get('next')
                return redirect(next_page) if next_page else redirect(url_for('index'))
            else:
                flash('Tên đăng nhập hoặc mật khẩu không đúng!', 'error')
        except Exception as e:
            flash(f'Lỗi đăng nhập: {str(e)}', 'error')
        finally:
            session.close()
    
    return render_template('login.html')


@app.route('/register', methods=['GET', 'POST'])
def register():
    """Register page"""
    # Redirect if already logged in
    if current_user.is_authenticated:
        return redirect(url_for('index'))
    
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        email = request.form.get('email', '').strip()
        password = request.form.get('password', '')
        confirm_password = request.form.get('confirm_password', '')
        full_name = request.form.get('full_name', '').strip()
        
        # Validation
        if not username or not email or not password:
            flash('Vui lòng nhập đầy đủ thông tin bắt buộc!', 'error')
            return render_template('register.html')
        
        if len(username) < 3 or len(username) > 80:
            flash('Tên đăng nhập phải có 3-80 ký tự!', 'error')
            return render_template('register.html')
        
        if len(password) < 6:
            flash('Mật khẩu phải có ít nhất 6 ký tự!', 'error')
            return render_template('register.html')
        
        if password != confirm_password:
            flash('Mật khẩu xác nhận không khớp!', 'error')
            return render_template('register.html')
        
        # Check if user exists
        session = get_user_session()
        try:
            existing_user = session.query(User).filter(
                (User.username == username) | (User.email == email)
            ).first()
            
            if existing_user:
                if existing_user.username == username:
                    flash('Tên đăng nhập đã tồn tại!', 'error')
                else:
                    flash('Email đã được sử dụng!', 'error')
                return render_template('register.html')
            
            # Create new user
            new_user = User(
                username=username,
                email=email,
                full_name=full_name if full_name else None
            )
            new_user.set_password(password)
            
            session.add(new_user)
            session.commit()
            
            flash('Đăng ký thành công! Vui lòng đăng nhập.', 'success')
            return redirect(url_for('login'))
            
        except Exception as e:
            session.rollback()
            flash(f'Lỗi đăng ký: {str(e)}', 'error')
        finally:
            session.close()
    
    return render_template('register.html')


@app.route('/logout')
@login_required
def logout():
    """Logout"""
    username = current_user.username
    logout_user()
    flash(f'Đã đăng xuất. Hẹn gặp lại, {username}!', 'info')
    return redirect(url_for('login'))


@app.route('/profile')
@login_required
def profile():
    """User profile page"""
    try:
        # Get user statistics
        session = get_user_session()
        
        # Count watchlist items
        watchlist_count = session.query(Watchlist).filter_by(user_id=current_user.id).count()
        
        # Count active alerts
        alerts_count = session.query(PriceAlert).filter_by(
            user_id=current_user.id, 
            is_active=True
        ).count()
        
        # Count viewing history
        history_count = session.query(ViewingHistory).filter_by(user_id=current_user.id).count()
        
        # Get recent activity (last 5 viewed stocks)
        recent_views = get_user_viewing_history(current_user.id, limit=5)
        
        session.close()
        
        user_info = {
            'username': current_user.username,
            'email': current_user.email,
            'full_name': current_user.full_name or 'Chưa cập nhật',
            'created_at': current_user.created_at,
            'last_login': current_user.last_login,
            'is_admin': current_user.is_admin,
            'watchlist_count': watchlist_count,
            'alerts_count': alerts_count,
            'history_count': history_count
        }
        
        return render_template('profile.html', user=user_info, recent_views=recent_views)
        
    except Exception as e:
        flash(f'Lỗi: {str(e)}', 'error')
        return redirect(url_for('index'))


@app.route('/history')
@login_required
def viewing_history():
    """Viewing history page"""
    try:
        # Get user's viewing history
        history = get_user_viewing_history(current_user.id, limit=50)
        
        # Get most viewed stocks
        most_viewed = get_most_viewed_stocks(current_user.id, limit=5)
        
        return render_template('history.html', 
                             history=history, 
                             most_viewed=most_viewed)
    except Exception as e:
        return render_template('error.html', error_code=500, error_message=str(e))


# ==================== WATCHLIST ROUTES ====================

@app.route('/watchlist')
@login_required
def watchlist():
    """Watchlist page"""
    try:
        # Get user's watchlist
        watchlist_items = get_user_watchlist(current_user.id)
        print(f"DEBUG: Watchlist items: {watchlist_items}")
        
        # Get current prices for watchlist items
        if watchlist_items:
            engine = get_db_engine()
            symbols = [item['symbol'] for item in watchlist_items]
            placeholders = ','.join(['?' for _ in symbols])
            
            query = f"""
            SELECT 
                sc.symbol,
                sc.close_price as current_price,
                sc.daily_return,
                sc.volume,
                sc.ma_20,
                sc.date
            FROM stock_clean sc
            INNER JOIN (
                SELECT symbol, MAX(date) as max_date 
                FROM stock_clean 
                WHERE symbol IN ({placeholders})
                GROUP BY symbol
            ) latest 
            ON sc.symbol = latest.symbol AND sc.date = latest.max_date
            """
            
            df_prices = pd.read_sql(query, engine, params=tuple(symbols))
            print(f"DEBUG: Price data shape: {df_prices.shape}")
            
            # Merge with watchlist and multiply prices by 1000 for correct display
            for item in watchlist_items:
                price_data = df_prices[df_prices['symbol'] == item['symbol']]
                if not price_data.empty:
                    item['current_price'] = float(price_data.iloc[0]['current_price']) * 1000
                    item['daily_return'] = float(price_data.iloc[0]['daily_return']) if pd.notna(price_data.iloc[0]['daily_return']) else 0
                    item['volume'] = int(price_data.iloc[0]['volume'])
                    item['ma_20'] = float(price_data.iloc[0]['ma_20']) * 1000 if pd.notna(price_data.iloc[0]['ma_20']) else None
                else:
                    item['current_price'] = None
                    item['daily_return'] = 0
                    item['volume'] = 0
                    item['ma_20'] = None
        
        print(f"DEBUG: Rendering template with {len(watchlist_items)} items")
        return render_template('watchlist.html', watchlist=watchlist_items)
    except Exception as e:
        print(f"ERROR in watchlist route: {e}")
        import traceback
        traceback.print_exc()
        flash(f'Lỗi: {str(e)}', 'error')
        return redirect(url_for('index'))


@app.route('/watchlist/add', methods=['POST'])
@login_required
def add_watchlist():
    """Add stock to watchlist"""
    try:
        symbol = request.form.get('symbol', '').upper().strip()
        if not symbol:
            flash('Vui lòng nhập mã cổ phiếu!', 'error')
            return redirect(request.referrer or url_for('index'))
        
        result = add_to_watchlist(current_user.id, symbol, stock_name=symbol)
        
        if result['success']:
            flash(result['message'], 'success')
        else:
            flash(result['message'], 'warning')
        
        return redirect(request.referrer or url_for('watchlist'))
    except Exception as e:
        flash(f'Lỗi: {str(e)}', 'error')
        return redirect(request.referrer or url_for('index'))


@app.route('/watchlist/remove', methods=['POST'])
@login_required
def remove_watchlist():
    """Remove stock from watchlist"""
    try:
        symbol = request.form.get('symbol', '').upper().strip()
        if not symbol:
            flash('Mã cổ phiếu không hợp lệ!', 'error')
            return redirect(request.referrer or url_for('watchlist'))
        
        result = remove_from_watchlist(current_user.id, symbol)
        
        if result['success']:
            flash(result['message'], 'success')
        else:
            flash(result['message'], 'error')
        
        return redirect(request.referrer or url_for('watchlist'))
    except Exception as e:
        flash(f'Lỗi: {str(e)}', 'error')
        return redirect(request.referrer or url_for('watchlist'))


# ==================== PRICE ALERTS ROUTES ====================

@app.route('/alerts')
@login_required
def price_alerts():
    """Price alerts page"""
    try:
        # Get active alerts
        active_alerts = get_user_alerts(current_user.id, active_only=True)
        
        # Get triggered alerts
        all_alerts = get_user_alerts(current_user.id, active_only=False)
        triggered_alerts = [a for a in all_alerts if not a['is_active'] and a['triggered_at']]
        
        # Fetch current prices for active alerts
        if active_alerts:
            engine = get_db_engine()
            symbols = list(set([alert['symbol'] for alert in active_alerts]))
            
            if symbols:
                placeholders = ','.join(['?' for _ in symbols])
                query = f"""
                SELECT 
                    sc.symbol,
                    sc.close_price as current_price
                FROM stock_clean sc
                INNER JOIN (
                    SELECT symbol, MAX(date) as max_date 
                    FROM stock_clean 
                    WHERE symbol IN ({placeholders})
                    GROUP BY symbol
                ) latest 
                ON sc.symbol = latest.symbol AND sc.date = latest.max_date
                """
                
                df_prices = pd.read_sql(query, engine, params=tuple(symbols))
                
                # Update current prices in alerts
                for alert in active_alerts:
                    price_data = df_prices[df_prices['symbol'] == alert['symbol']]
                    if not price_data.empty:
                        alert['current_price'] = float(price_data.iloc[0]['current_price'])
        
        return render_template('alerts.html', 
                             active_alerts=active_alerts,
                             triggered_alerts=triggered_alerts)
    except Exception as e:
        flash(f'Lỗi: {str(e)}', 'error')
        return redirect(url_for('index'))


@app.route('/alerts/create', methods=['POST'])
@login_required
def create_alert():
    """Create a new price alert"""
    try:
        symbol = request.form.get('symbol', '').upper().strip()
        alert_type = request.form.get('alert_type', '').strip()
        target_price = request.form.get('target_price', '').strip()
        
        if not symbol or not alert_type or not target_price:
            flash('Vui lòng nhập đầy đủ thông tin!', 'error')
            return redirect(request.referrer or url_for('price_alerts'))
        
        try:
            target_price = float(target_price)
        except ValueError:
            flash('Giá mục tiêu không hợp lệ!', 'error')
            return redirect(request.referrer or url_for('price_alerts'))
        
        if alert_type not in ['above', 'below']:
            flash('Loại cảnh báo không hợp lệ!', 'error')
            return redirect(request.referrer or url_for('price_alerts'))
        
        # Get current price
        engine = get_db_engine()
        query = f"""
        SELECT close_price 
        FROM stock_clean 
        WHERE symbol = '{symbol}' 
        ORDER BY date DESC 
        LIMIT 1
        """
        df = pd.read_sql(query, engine)
        current_price = float(df.iloc[0]['close_price']) if not df.empty else None
        
        result = create_price_alert(
            user_id=current_user.id,
            symbol=symbol,
            alert_type=alert_type,
            target_price=target_price,
            stock_name=symbol,
            current_price=current_price
        )
        
        if result['success']:
            flash(result['message'], 'success')
        else:
            flash(result['message'], 'error')
        
        return redirect(url_for('price_alerts'))
    except Exception as e:
        flash(f'Lỗi: {str(e)}', 'error')
        return redirect(request.referrer or url_for('price_alerts'))


@app.route('/alerts/delete', methods=['POST'])
@login_required
def delete_alert():
    """Delete a price alert"""
    try:
        alert_id = request.form.get('alert_id', '').strip()
        if not alert_id:
            flash('ID cảnh báo không hợp lệ!', 'error')
            return redirect(request.referrer or url_for('price_alerts'))
        
        result = delete_price_alert(current_user.id, int(alert_id))
        
        if result['success']:
            flash(result['message'], 'success')
        else:
            flash(result['message'], 'error')
        
        return redirect(request.referrer or url_for('price_alerts'))
    except Exception as e:
        flash(f'Lỗi: {str(e)}', 'error')
        return redirect(request.referrer or url_for('price_alerts'))


# ==================== PIPELINE DASHBOARD ====================

@app.route('/pipeline')
@login_required
@admin_required
def pipeline_dashboard():
    """Pipeline monitoring dashboard - Chỉ admin"""
    return render_template('pipeline_dashboard.html')


# ==================== ERROR HANDLERS ====================

@app.errorhandler(404)
def not_found(error):
    return render_template('error.html', error_code=404, error_message='Không tìm thấy trang'), 404


@app.errorhandler(500)
def internal_error(error):
    return render_template('error.html', error_code=500, error_message='Lỗi server nội bộ'), 500


# ==================== MAIN ====================

if __name__ == '__main__':
    # Start scheduler
    scheduler.start()
    
    print("=" * 60)
    print("🚀 Vietnamese Stock Prediction System")
    print("=" * 60)
    print("📊 Web Server: http://localhost:5000")
    print("⚡ Real-time Crawl: Every 2 minutes")
    print("📅 Daily Full Crawl: Every 24 hours")
    print("=" * 60)
    
    # Run Flask app
    app.run(debug=True, host='0.0.0.0', port=5000)
