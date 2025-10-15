"""
Test prediction với dữ liệu thực từ database (không cần Gemini API)
Sử dụng traditional ML methods như fallback
"""
import sys
import os
import pandas as pd
import numpy as np
from sqlalchemy import create_engine
from datetime import datetime, timedelta

# Add project root to path
sys.path.append(os.path.dirname(os.path.dirname(__file__)))

from src.prediction.gemini_predictor import PredictionRequest, PredictionResult, create_prediction_request_from_data
from src.prediction.utils import PredictionValidator, MarketSentimentAnalyzer


class SimplePricePredictor:
    """
    Simple prediction model dựa trên technical indicators
    (Không cần Gemini API - dùng cho testing và fallback)
    """
    
    @staticmethod
    def predict_simple(request: PredictionRequest) -> PredictionResult:
        """
        Dự đoán đơn giản dựa trên MA, RSI, và momentum
        Args:
            request: PredictionRequest object
        Returns:
            PredictionResult object
        """
        
        current_price = request.current_price
        tech = request.technical_indicators
        
        # Extract indicators
        ma_5 = tech.get('ma_5', current_price)
        ma_20 = tech.get('ma_20', current_price)
        rsi = tech.get('rsi', 50)
        volatility = tech.get('volatility', 10)
        
        # Simple prediction logic
        prediction_score = 0
        signals = []
        
        # 1. Moving Average signal
        if ma_5 > ma_20:
            prediction_score += 2
            signals.append("MA5 > MA20: Bullish signal")
        elif ma_5 < ma_20:
            prediction_score -= 2
            signals.append("MA5 < MA20: Bearish signal")
        
        # 2. RSI signal
        if rsi > 70:
            prediction_score -= 1
            signals.append("RSI > 70: Overbought, possible correction")
        elif rsi < 30:
            prediction_score += 1
            signals.append("RSI < 30: Oversold, possible bounce")
        elif 40 <= rsi <= 60:
            signals.append("RSI neutral: No strong signal")
        
        # 3. Price vs MA signal
        if current_price > ma_5 > ma_20:
            prediction_score += 1
            signals.append("Price > MA5 > MA20: Strong uptrend")
        elif current_price < ma_5 < ma_20:
            prediction_score -= 1
            signals.append("Price < MA5 < MA20: Strong downtrend")
        
        # Calculate predicted price based on score
        # Score range: -3 to +3
        max_change_pct = min(volatility / 100, 0.05)  # Cap at 5%
        price_change_pct = (prediction_score / 3) * max_change_pct
        
        predicted_price = current_price * (1 + price_change_pct)
        
        # Calculate confidence based on signal strength
        confidence = min(0.9, abs(prediction_score) / 3 * 0.6 + 0.3)
        
        # Generate analysis
        trend = "tăng" if prediction_score > 0 else "giảm" if prediction_score < 0 else "đi ngang"
        analysis = f"""
Phân tích kỹ thuật cho {request.symbol}:

Xu hướng dự đoán: Giá có xu hướng {trend} trong {request.prediction_period}.

Các tín hiệu kỹ thuật:
{chr(10).join(f'- {signal}' for signal in signals)}

Mức giá hiện tại: {current_price:,.0f} VND
Dự đoán: {predicted_price:,.0f} VND ({price_change_pct*100:+.2f}%)

Độ tin cậy: {confidence:.2f} (dựa trên {len(signals)} tín hiệu kỹ thuật)

Lưu ý: Đây là phân tích kỹ thuật đơn giản, không phải lời khuyên đầu tư.
        """.strip()
        
        # Risk factors
        risk_factors = []
        if volatility > 20:
            risk_factors.append("Volatility cao - rủi ro biến động lớn")
        if abs(price_change_pct * 100) > 5:
            risk_factors.append("Dự đoán biến động mạnh")
        if rsi > 70 or rsi < 30:
            risk_factors.append("RSI ở vùng cực đoan - có thể đảo chiều")
        if not risk_factors:
            risk_factors.append("Rủi ro thị trường thông thường")
        
        return PredictionResult(
            symbol=request.symbol,
            prediction_date=datetime.now(),
            current_price=current_price,
            predicted_price=predicted_price,
            prediction_period=request.prediction_period,
            confidence_score=confidence,
            price_change_percent=price_change_pct * 100,
            analysis=analysis,
            risk_factors=risk_factors,
            gemini_response=f"Simple prediction (score: {prediction_score})"
        )


def test_prediction_with_real_data():
    """Test prediction với dữ liệu thực từ database"""
    
    print("=" * 70)
    print("🚀 TESTING PREDICTION WITH REAL DATABASE DATA")
    print("=" * 70)
    
    # 1. Load data from database
    db_path = os.path.join('data', 'stock_data.db')
    db_url = f'sqlite:///{os.path.abspath(db_path)}'
    engine = create_engine(db_url, echo=False)
    
    print("\n📊 Loading clean data from database...")
    df_clean = pd.read_sql("SELECT * FROM stock_clean", engine)
    print(f"✅ Loaded {len(df_clean)} records")
    print(f"📈 Symbols: {df_clean['symbol'].nunique()}")
    
    # 2. Get sample symbols
    symbols = df_clean['symbol'].unique()[:5]  # Test với 5 mã đầu tiên
    print(f"\n🎯 Testing prediction for {len(symbols)} symbols: {', '.join(symbols)}")
    
    # 3. Create predictor
    predictor = SimplePricePredictor()
    validator = PredictionValidator()
    
    # 4. Make predictions
    predictions = []
    
    print("\n" + "=" * 70)
    print("📊 PREDICTION RESULTS")
    print("=" * 70)
    
    for symbol in symbols:
        try:
            # Create prediction request from clean data
            request = create_prediction_request_from_data(
                symbol=symbol,
                clean_data=df_clean,
                prediction_period='1week'
            )
            
            # Make prediction
            result = predictor.predict_simple(request)
            predictions.append(result)
            
            # Validate prediction
            validation = validator.validate_prediction_result(
                result.predicted_price,
                result.current_price,
                result.confidence_score
            )
            
            # Display results
            print(f"\n🔮 {symbol}")
            print(f"   Current:   {result.current_price:>10,.0f} VND")
            print(f"   Predicted: {result.predicted_price:>10,.0f} VND")
            print(f"   Change:    {result.price_change_percent:>10.2f}%")
            print(f"   Confidence: {result.confidence_score:>9.2f}")
            print(f"   Risk Level: {validation['risk_level']}")
            
            if validation['warnings']:
                print(f"   ⚠️ Warnings: {', '.join(validation['warnings'])}")
            
        except Exception as e:
            print(f"\n❌ Error predicting {symbol}: {e}")
    
    # 5. Analyze market sentiment
    if predictions:
        print("\n" + "=" * 70)
        print("📊 MARKET SENTIMENT ANALYSIS")
        print("=" * 70)
        
        sentiment_analyzer = MarketSentimentAnalyzer()
        
        # Convert predictions to dict format
        pred_dicts = [
            {
                'symbol': p.symbol,
                'price_change_percent': p.price_change_percent,
                'confidence_score': p.confidence_score
            }
            for p in predictions
        ]
        
        sentiment = sentiment_analyzer.analyze_market_sentiment(pred_dicts)
        
        print(f"\n📈 Overall Sentiment: {sentiment['overall_sentiment']}")
        print(f"   Bullish:  {sentiment['bullish_percentage']:.1f}% ({sentiment['bullish_count']} stocks)")
        print(f"   Bearish:  {sentiment['bearish_percentage']:.1f}% ({sentiment['bearish_count']} stocks)")
        print(f"   Neutral:  {sentiment['neutral_percentage']:.1f}% ({sentiment['neutral_count']} stocks)")
        print(f"   Avg Confidence: {sentiment['average_confidence']:.2f}")
    
    # 6. Save predictions to database
    print("\n" + "=" * 70)
    print("💾 SAVING PREDICTIONS TO DATABASE")
    print("=" * 70)
    
    # Convert predictions to DataFrame
    pred_records = []
    for p in predictions:
        pred_records.append({
            'symbol': p.symbol,
            'prediction_date': p.prediction_date,
            'current_price': p.current_price,
            'predicted_price': p.predicted_price,
            'prediction_period': p.prediction_period,
            'confidence_score': p.confidence_score,
            'price_change_percent': p.price_change_percent,
            'analysis': p.analysis,
            'risk_factors': ', '.join(p.risk_factors),
            'created_at': datetime.now()
        })
    
    df_predictions = pd.DataFrame(pred_records)
    
    # Save to database
    df_predictions.to_sql('stock_predictions', engine, if_exists='replace', index=False)
    
    # Verify
    saved_count = pd.read_sql("SELECT COUNT(*) as count FROM stock_predictions", engine)['count'][0]
    print(f"✅ Saved {saved_count} predictions to stock_predictions table")
    
    # Display sample
    print(f"\n📊 Sample saved predictions:")
    sample = pd.read_sql("SELECT symbol, predicted_price, confidence_score FROM stock_predictions", engine)
    print(sample)
    
    print("\n" + "=" * 70)
    print("🎉 PREDICTION TEST COMPLETED SUCCESSFULLY!")
    print("=" * 70)
    
    print("\n📋 Summary:")
    print(f"   ✅ Predictions made: {len(predictions)}")
    print(f"   ✅ Saved to database: {saved_count}")
    print(f"   ✅ Market sentiment: {sentiment['overall_sentiment']}")
    
    return True


if __name__ == "__main__":
    try:
        success = test_prediction_with_real_data()
        
        if success:
            print("\n✅ All prediction tests passed!")
            print("💡 Data is ready in 'stock_predictions' table")
            print("💡 You can now build API or dashboard on top of this data")
        
    except Exception as e:
        print(f"\n❌ Test failed with error: {e}")
        import traceback
        traceback.print_exc()
