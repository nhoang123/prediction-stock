"""
Flask Web Application for Vietnamese Stock Prediction System
Trang web chứng khoán Việt Nam với tính năng dự đoán giá
"""

from flask import Flask, render_template, jsonify, request
from flask_apscheduler import APScheduler
import pandas as pd
from sqlalchemy import create_engine, text
import os
import sys
from datetime import datetime, timedelta
import subprocess

# Add project root to path
project_root = os.path.dirname(os.path.dirname(os.path.dirname(__file__)))
sys.path.append(project_root)

# Import modules (will use subprocess if import fails)
try:
    from src.crawl.stock_crawler import crawl_and_save
    from src.processing.data_processor import StockDataProcessor
    from test_prediction_all import SimplePricePredictor
    from src.prediction.gemini_predictor import create_prediction_request_from_data
except ImportError as e:
    print(f"⚠️ Warning: Could not import module: {e}")
    print("🔄 Will use subprocess to run modules instead")

# Initialize Flask app
app = Flask(__name__)
app.config['SECRET_KEY'] = 'your-secret-key-here'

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


@scheduler.task('interval', id='auto_crawl', hours=6, misfire_grace_time=900)
def auto_crawl_stocks():
    """Tự động crawl dữ liệu mỗi 6 tiếng"""
    try:
        print(f"\n{'='*60}")
        print(f"🤖 AUTO CRAWL STARTED: {datetime.now()}")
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
def index():
    """Trang chủ - Danh sách cổ phiếu"""
    try:
        engine = get_db_engine()
        
        # Get latest stock prices
        query = """
        SELECT 
            symbol,
            close_price as current_price,
            date,
            volume,
            daily_return
        FROM stock_clean
        WHERE date IN (
            SELECT MAX(date) FROM stock_clean WHERE symbol = stock_clean.symbol
        )
        ORDER BY symbol
        """
        
        df_stocks = pd.read_sql(query, engine)
        
        # Convert to list of dicts
        stocks = df_stocks.to_dict('records')
        
        # Format data
        for stock in stocks:
            stock['current_price'] = f"{stock['current_price']:,.0f}"
            stock['volume'] = f"{stock['volume']:,}"
            stock['daily_return'] = f"{stock['daily_return']:+.2f}%" if stock['daily_return'] else "0.00%"
            stock['trend'] = 'up' if stock['daily_return'] and float(stock['daily_return'].rstrip('%')) > 0 else 'down'
        
        return render_template('index.html', stocks=stocks, total_stocks=len(stocks))
        
    except Exception as e:
        return render_template('error.html', error=str(e))


@app.route('/stock/<symbol>')
def stock_detail(symbol):
    """Trang chi tiết cổ phiếu với biểu đồ"""
    try:
        engine = get_db_engine()
        
        # Get stock data for chart (last 30 days)
        query = f"""
        SELECT 
            date,
            open_price,
            high_price,
            low_price,
            close_price,
            volume,
            ma_5,
            ma_20,
            rsi
        FROM stock_clean
        WHERE symbol = '{symbol}'
        ORDER BY date DESC
        LIMIT 30
        """
        
        df_stock = pd.read_sql(query, engine)
        df_stock = df_stock.sort_values('date')  # Sort ascending for chart
        
        if df_stock.empty:
            return render_template('error.html', error=f"Không tìm thấy dữ liệu cho {symbol}")
        
        # Get latest info
        latest = df_stock.iloc[-1]
        
        stock_info = {
            'symbol': symbol,
            'current_price': f"{latest['close_price']:,.0f}",
            'open': f"{latest['open_price']:,.0f}",
            'high': f"{latest['high_price']:,.0f}",
            'low': f"{latest['low_price']:,.0f}",
            'volume': f"{latest['volume']:,}",
            'rsi': f"{latest['rsi']:.1f}" if pd.notna(latest['rsi']) else "N/A",
            'ma_5': f"{latest['ma_5']:,.0f}" if pd.notna(latest['ma_5']) else "N/A",
            'ma_20': f"{latest['ma_20']:,.0f}" if pd.notna(latest['ma_20']) else "N/A",
        }
        
        # Prepare chart data
        chart_data = df_stock[['date', 'open_price', 'high_price', 'low_price', 'close_price', 'volume']].to_dict('records')
        
        return render_template('stock_detail.html', 
                             stock_info=stock_info, 
                             chart_data=chart_data)
        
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
        
        # Make prediction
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
            'prediction_date': result.prediction_date.strftime('%Y-%m-%d %H:%M')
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


@app.route('/dashboard')
def dashboard():
    """Dashboard tổng quan thị trường"""
    try:
        engine = get_db_engine()
        
        # Get market statistics
        query = """
        SELECT 
            COUNT(DISTINCT symbol) as total_stocks,
            AVG(daily_return) as avg_return,
            SUM(volume) as total_volume,
            AVG(close_price) as avg_price
        FROM stock_clean
        WHERE date = (SELECT MAX(date) FROM stock_clean)
        """
        
        stats = pd.read_sql(query, engine).iloc[0]
        
        # Get top gainers and losers
        top_query = """
        SELECT symbol, close_price, daily_return
        FROM stock_clean
        WHERE date = (SELECT MAX(date) FROM stock_clean)
        ORDER BY daily_return DESC
        LIMIT 5
        """
        
        bottom_query = """
        SELECT symbol, close_price, daily_return
        FROM stock_clean
        WHERE date = (SELECT MAX(date) FROM stock_clean)
        ORDER BY daily_return ASC
        LIMIT 5
        """
        
        top_gainers = pd.read_sql(top_query, engine).to_dict('records')
        top_losers = pd.read_sql(bottom_query, engine).to_dict('records')
        
        return render_template('dashboard.html',
                             total_stocks=int(stats['total_stocks']),
                             avg_return=f"{stats['avg_return']:+.2f}%",
                             total_volume=f"{stats['total_volume']:,.0f}",
                             avg_price=f"{stats['avg_price']:,.0f}",
                             top_gainers=top_gainers,
                             top_losers=top_losers)
        
    except Exception as e:
        return render_template('error.html', error=str(e))


@app.route('/predictions')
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
        
        predictions_list = df_predictions.to_dict('records')
        
        return render_template('predictions.html', predictions=predictions_list)
        
    except Exception as e:
        return render_template('error.html', error_code=500, error_message=str(e))


@app.route('/about')
def about():
    """Trang giới thiệu"""
    return render_template('about.html')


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
    print("🤖 Auto Crawl: Every 6 hours")
    print("=" * 60)
    
    # Run Flask app
    app.run(debug=True, host='0.0.0.0', port=5000)
