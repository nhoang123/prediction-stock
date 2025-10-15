"""
Test script cho prediction module
Chạy file này để test Gemini AI prediction functionality
"""

import sys
import os
from datetime import datetime, timedelta
import pandas as pd
import numpy as np

# Add project root to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(__file__))))

from src.prediction.gemini_predictor import GeminiStockPredictor, PredictionRequest, create_prediction_request_from_data
from src.prediction.utils import PredictionValidator, MarketSentimentAnalyzer, PredictionReportGenerator


def create_sample_clean_data() -> pd.DataFrame:
    """Tạo sample clean data để test prediction"""
    dates = pd.date_range('2024-08-01', '2024-09-23', freq='D')  # 2 months
    symbols = ['VCB', 'VIC']
    
    data = []
    for symbol in symbols:
        base_price = 85000 if symbol == 'VCB' else 45000
        
        for i, date in enumerate(dates):
            # Simulate realistic price movements
            price_change = np.random.normal(0, 0.015)  # 1.5% daily volatility
            if i == 0:
                close_price = base_price
            else:
                prev_price = data[-1]['close_price'] if data[-1]['symbol'] == symbol else base_price
                close_price = prev_price * (1 + price_change)
            
            # Generate technical indicators
            ma_5 = close_price * np.random.uniform(0.98, 1.02)
            ma_20 = close_price * np.random.uniform(0.95, 1.05)
            rsi = np.random.uniform(30, 70)
            volatility = abs(np.random.normal(15, 5))
            
            data.append({
                'symbol': symbol,
                'date': date,
                'close_price': round(close_price, 0),
                'open_price': round(close_price * np.random.uniform(0.99, 1.01), 0),
                'high_price': round(close_price * np.random.uniform(1.0, 1.02), 0),
                'low_price': round(close_price * np.random.uniform(0.98, 1.0), 0),
                'volume': np.random.randint(1000000, 10000000),
                'daily_return': price_change * 100,
                'ma_5': ma_5,
                'ma_20': ma_20,
                'rsi': rsi,
                'volatility': volatility,
                'macd': np.random.normal(0, 100),
                'bb_position': np.random.uniform(-1, 1),
                'trend_regime': np.random.choice([-1, 0, 1]),
                'relative_performance': np.random.normal(0, 2),
                'volatility_regime': np.random.choice([0, 1])
            })
    
    return pd.DataFrame(data)


def test_gemini_api_connection():
    """Test kết nối Gemini API"""
    print("🧪 Testing Gemini API connection...")
    
    # Check API key
    api_key = os.getenv('GEMINI_API_KEY')
    if not api_key:
        print("❌ GEMINI_API_KEY not found in environment variables")
        print("⚠️ Skipping API tests. Please set GEMINI_API_KEY to run full tests.")
        return False
    
    try:
        # Initialize predictor
        predictor = GeminiStockPredictor(api_key)
        print("✅ Gemini predictor initialized successfully")
        return True
        
    except Exception as e:
        print(f"❌ Error initializing Gemini predictor: {e}")
        return False


def test_prediction_request_creation():
    """Test tạo prediction request từ data"""
    print("\n🧪 Testing prediction request creation...")
    
    try:
        # Create sample data
        clean_data = create_sample_clean_data()
        
        # Test creating prediction request
        request = create_prediction_request_from_data(
            symbol='VCB',
            clean_data=clean_data,
            prediction_period='1week'
        )
        
        print(f"✅ Created prediction request for {request.symbol}")
        print(f"📊 Current price: {request.current_price:,.0f} VND")
        print(f"📈 Historical data: {len(request.historical_data)} fields")
        print(f"🔧 Technical indicators: {len(request.technical_indicators)} indicators")
        print(f"🏛️ Market context: {len(request.market_context)} fields")
        
        return True
        
    except Exception as e:
        print(f"❌ Error creating prediction request: {e}")
        return False


def test_mock_prediction():
    """Test prediction với mock data (không cần API key)"""
    print("\n🧪 Testing mock prediction functionality...")
    
    try:
        # Create mock prediction result
        from src.prediction.gemini_predictor import PredictionResult
        
        mock_result = PredictionResult(
            symbol='VCB',
            prediction_date=datetime.now(),
            current_price=85000,
            predicted_price=88000,
            prediction_period='1week',
            confidence_score=0.75,
            price_change_percent=3.53,
            analysis="Dự đoán tích cực dựa trên technical indicators mạnh và xu hướng thị trường tốt.",
            risk_factors=['Biến động thị trường chung', 'Yếu tố kinh tế vĩ mô'],
            gemini_response='{"predicted_price": 88000, "confidence_score": 0.75}'
        )
        
        print(f"✅ Mock prediction created for {mock_result.symbol}")
        print(f"📊 Predicted price: {mock_result.predicted_price:,.0f} VND")
        print(f"📈 Price change: {mock_result.price_change_percent:+.2f}%")
        print(f"🎯 Confidence: {mock_result.confidence_score:.2f}")
        
        return True
        
    except Exception as e:
        print(f"❌ Error in mock prediction: {e}")
        return False


def test_prediction_utilities():
    """Test prediction utilities"""
    print("\n🧪 Testing prediction utilities...")
    
    try:
        # Test validation
        validator = PredictionValidator()
        validation = validator.validate_prediction_result(88000, 85000, 0.75)
        
        print(f"✅ Prediction validation: {'Valid' if validation['is_valid'] else 'Invalid'}")
        print(f"🎯 Risk level: {validation['risk_level']}")
        if validation['warnings']:
            print(f"⚠️ Warnings: {', '.join(validation['warnings'])}")
        
        # Test sentiment analysis
        sample_predictions = [
            {'symbol': 'VCB', 'price_change_percent': 3.5, 'confidence_score': 0.75},
            {'symbol': 'VIC', 'price_change_percent': -2.1, 'confidence_score': 0.65},
            {'symbol': 'VHM', 'price_change_percent': 1.2, 'confidence_score': 0.55}
        ]
        
        sentiment_analyzer = MarketSentimentAnalyzer()
        sentiment = sentiment_analyzer.analyze_market_sentiment(sample_predictions)
        
        print(f"📊 Market sentiment: {sentiment['overall_sentiment']}")
        print(f"📈 Bullish: {sentiment['bullish_percentage']}%")
        print(f"📉 Bearish: {sentiment['bearish_percentage']}%")
        
        # Test report generation
        report_generator = PredictionReportGenerator()
        summary_report = report_generator.generate_summary_report(sample_predictions, include_details=False)
        
        print(f"📄 Summary report generated ({len(summary_report)} characters)")
        
        return True
        
    except Exception as e:
        print(f"❌ Error testing utilities: {e}")
        return False


def test_real_prediction():
    """Test thực hiện prediction với Gemini API (nếu có API key)"""
    print("\n🧪 Testing real Gemini AI prediction...")
    
    api_key = os.getenv('GEMINI_API_KEY')
    if not api_key:
        print("⚠️ Skipping real prediction test (no API key)")
        return True  # Not a failure, just skipped
    
    try:
        # Initialize predictor
        predictor = GeminiStockPredictor(api_key)
        
        # Create sample clean data
        clean_data = create_sample_clean_data()
        
        # Create prediction request
        request = create_prediction_request_from_data(
            symbol='VCB',
            clean_data=clean_data,
            prediction_period='1week'
        )
        
        print("🤖 Calling Gemini AI (this may take 10-30 seconds)...")
        
        # Make prediction
        result = predictor.predict(request)
        
        print(f"✅ Real prediction completed for {result.symbol}")
        print(f"📊 Current: {result.current_price:,.0f} → Predicted: {result.predicted_price:,.0f} VND")
        print(f"📈 Change: {result.price_change_percent:+.2f}%")
        print(f"🎯 Confidence: {result.confidence_score:.2f}")
        print(f"📝 Analysis preview: {result.analysis[:100]}...")
        
        return True
        
    except Exception as e:
        print(f"❌ Error in real prediction test: {e}")
        return False


if __name__ == "__main__":
    print("=" * 60)
    print("🚀 PREDICTION MODULE TESTING")
    print("=" * 60)
    
    # Run all tests
    tests = [
        ("Gemini API Connection", test_gemini_api_connection),
        ("Prediction Request Creation", test_prediction_request_creation),
        ("Mock Prediction", test_mock_prediction),
        ("Prediction Utilities", test_prediction_utilities),
        ("Real Gemini Prediction", test_real_prediction)
    ]
    
    results = {}
    
    for test_name, test_func in tests:
        print(f"\n{'='*20} {test_name} {'='*20}")
        results[test_name] = test_func()
    
    # Summary
    print("\n" + "=" * 60)
    print("📊 TEST RESULTS SUMMARY")
    print("=" * 60)
    
    passed = sum(results.values())
    total = len(results)
    
    for test_name, result in results.items():
        status = "✅ PASSED" if result else "❌ FAILED"
        print(f"{test_name:30}: {status}")
    
    print(f"\nOverall: {passed}/{total} tests passed")
    
    if passed == total:
        print("\n🎉 All tests passed! Prediction module is ready to use.")
        if not os.getenv('GEMINI_API_KEY'):
            print("💡 Tip: Set GEMINI_API_KEY to test real AI predictions!")
    else:
        print(f"\n⚠️ {total - passed} test(s) failed. Please check the errors above.")
        if not os.getenv('GEMINI_API_KEY'):
            print("💡 Note: Some tests require GEMINI_API_KEY environment variable.")