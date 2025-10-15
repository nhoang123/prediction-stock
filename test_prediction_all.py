"""
Test prediction cho TẤT CẢ các mã chứng khoán trong database
và tạo báo cáo chi tiết
"""
import sys
import os
import pandas as pd
from sqlalchemy import create_engine
from datetime import datetime

sys.path.append(os.path.dirname(os.path.dirname(__file__)))

from src.prediction.gemini_predictor import PredictionRequest, PredictionResult, create_prediction_request_from_data
from src.prediction.utils import PredictionValidator, MarketSentimentAnalyzer, PredictionReportGenerator


class SimplePricePredictor:
    """Simple prediction model for testing"""
    
    @staticmethod
    def predict_simple(request: PredictionRequest) -> PredictionResult:
        """Simple technical analysis based prediction"""
        
        current_price = request.current_price
        tech = request.technical_indicators
        
        ma_5 = tech.get('ma_5', current_price)
        ma_20 = tech.get('ma_20', current_price)
        rsi = tech.get('rsi', 50)
        volatility = tech.get('volatility', 10)
        
        # Prediction logic
        prediction_score = 0
        signals = []
        
        if ma_5 > ma_20:
            prediction_score += 2
            signals.append("MA5 > MA20: Bullish")
        elif ma_5 < ma_20:
            prediction_score -= 2
            signals.append("MA5 < MA20: Bearish")
        
        if rsi > 70:
            prediction_score -= 1
            signals.append("RSI > 70: Overbought")
        elif rsi < 30:
            prediction_score += 1
            signals.append("RSI < 30: Oversold")
        
        if current_price > ma_5 > ma_20:
            prediction_score += 1
            signals.append("Strong uptrend")
        elif current_price < ma_5 < ma_20:
            prediction_score -= 1
            signals.append("Strong downtrend")
        
        # Calculate predicted price
        max_change_pct = min(volatility / 100, 0.05)
        price_change_pct = (prediction_score / 3) * max_change_pct
        predicted_price = current_price * (1 + price_change_pct)
        confidence = min(0.9, abs(prediction_score) / 3 * 0.6 + 0.3)
        
        trend = "tăng" if prediction_score > 0 else "giảm" if prediction_score < 0 else "đi ngang"
        analysis = f"Xu hướng {trend} dựa trên {len(signals)} tín hiệu kỹ thuật. " + "; ".join(signals[:2])
        
        risk_factors = []
        if volatility > 20:
            risk_factors.append("Volatility cao")
        if abs(price_change_pct * 100) > 5:
            risk_factors.append("Biến động mạnh")
        if rsi > 70 or rsi < 30:
            risk_factors.append("RSI cực đoan")
        if not risk_factors:
            risk_factors.append("Rủi ro bình thường")
        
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


def predict_all_stocks():
    """Predict cho tất cả stocks trong database"""
    
    print("=" * 80)
    print("🚀 PREDICTION FOR ALL STOCKS IN DATABASE")
    print("=" * 80)
    
    # Load data
    db_path = os.path.join('data', 'stock_data.db')
    db_url = f'sqlite:///{os.path.abspath(db_path)}'
    engine = create_engine(db_url, echo=False)
    
    print("\n📊 Loading data from database...")
    df_clean = pd.read_sql("SELECT * FROM stock_clean", engine)
    
    symbols = df_clean['symbol'].unique()
    print(f"✅ Loaded data for {len(symbols)} stocks")
    print(f"📋 Stocks: {', '.join(symbols)}")
    
    # Initialize
    predictor = SimplePricePredictor()
    validator = PredictionValidator()
    
    # Make predictions
    predictions = []
    prediction_details = []
    
    print(f"\n🔮 Making predictions for {len(symbols)} stocks...")
    print("-" * 80)
    
    for i, symbol in enumerate(symbols, 1):
        try:
            request = create_prediction_request_from_data(
                symbol=symbol,
                clean_data=df_clean,
                prediction_period='1week'
            )
            
            result = predictor.predict_simple(request)
            predictions.append(result)
            
            validation = validator.validate_prediction_result(
                result.predicted_price,
                result.current_price,
                result.confidence_score
            )
            
            # Store detailed info
            prediction_details.append({
                'symbol': result.symbol,
                'current_price': result.current_price,
                'predicted_price': result.predicted_price,
                'price_change_percent': result.price_change_percent,
                'confidence_score': result.confidence_score,
                'risk_level': validation['risk_level']
            })
            
            # Print progress
            status = "📈" if result.price_change_percent > 0 else "📉"
            print(f"{i:2d}. {status} {symbol:4s}: {result.current_price:>10,.0f} → "
                  f"{result.predicted_price:>10,.0f} VND ({result.price_change_percent:>6.2f}%) "
                  f"[Conf: {result.confidence_score:.2f}]")
            
        except Exception as e:
            print(f"{i:2d}. ❌ {symbol}: Error - {e}")
    
    print("-" * 80)
    print(f"✅ Completed {len(predictions)} predictions")
    
    # Market sentiment analysis
    print("\n" + "=" * 80)
    print("📊 MARKET SENTIMENT ANALYSIS")
    print("=" * 80)
    
    sentiment_analyzer = MarketSentimentAnalyzer()
    pred_dicts = [
        {
            'symbol': p.symbol,
            'price_change_percent': p.price_change_percent,
            'confidence_score': p.confidence_score
        }
        for p in predictions
    ]
    
    sentiment = sentiment_analyzer.analyze_market_sentiment(pred_dicts)
    
    print(f"\n📈 Overall Market Sentiment: {sentiment['overall_sentiment']}")
    print(f"   🟢 Bullish:  {sentiment['bullish_percentage']:>5.1f}% ({sentiment['bullish_count']:2d} stocks)")
    print(f"   🔴 Bearish:  {sentiment['bearish_percentage']:>5.1f}% ({sentiment['bearish_count']:2d} stocks)")
    print(f"   ⚪ Neutral:  {sentiment['neutral_percentage']:>5.1f}% ({sentiment['neutral_count']:2d} stocks)")
    print(f"   🎯 Average Confidence: {sentiment['average_confidence']:.2f}")
    print(f"   📊 Average Price Change: {sentiment['average_price_change']:+.2f}%")
    
    # Top gainers and losers
    print("\n" + "=" * 80)
    print("🏆 TOP PREDICTIONS")
    print("=" * 80)
    
    df_pred = pd.DataFrame(prediction_details)
    
    print("\n📈 Top 5 Expected Gainers:")
    top_gainers = df_pred.nlargest(5, 'price_change_percent')
    for i, row in enumerate(top_gainers.itertuples(), 1):
        print(f"   {i}. {row.symbol:4s}: {row.current_price:>10,.0f} → {row.predicted_price:>10,.0f} "
              f"({row.price_change_percent:+6.2f}%) [Conf: {row.confidence_score:.2f}]")
    
    print("\n📉 Top 5 Expected Losers:")
    top_losers = df_pred.nsmallest(5, 'price_change_percent')
    for i, row in enumerate(top_losers.itertuples(), 1):
        print(f"   {i}. {row.symbol:4s}: {row.current_price:>10,.0f} → {row.predicted_price:>10,.0f} "
              f"({row.price_change_percent:+6.2f}%) [Conf: {row.confidence_score:.2f}]")
    
    print("\n🎯 Highest Confidence Predictions:")
    top_confidence = df_pred.nlargest(5, 'confidence_score')
    for i, row in enumerate(top_confidence.itertuples(), 1):
        print(f"   {i}. {row.symbol:4s}: Confidence {row.confidence_score:.2f}, "
              f"Change: {row.price_change_percent:+6.2f}%")
    
    # Save to database
    print("\n" + "=" * 80)
    print("💾 SAVING TO DATABASE")
    print("=" * 80)
    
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
    df_predictions.to_sql('stock_predictions', engine, if_exists='replace', index=False)
    
    saved_count = pd.read_sql("SELECT COUNT(*) as count FROM stock_predictions", engine)['count'][0]
    print(f"✅ Saved {saved_count} predictions to stock_predictions table")
    
    # Generate report
    print("\n" + "=" * 80)
    print("📄 GENERATING REPORT")
    print("=" * 80)
    
    report_generator = PredictionReportGenerator()
    
    # Convert to dict format for report
    report_pred_dicts = [
        {
            'symbol': p.symbol,
            'current_price': p.current_price,
            'predicted_price': p.predicted_price,
            'price_change_percent': p.price_change_percent,
            'confidence_score': p.confidence_score
        }
        for p in predictions
    ]
    
    summary_report = report_generator.generate_summary_report(report_pred_dicts, include_details=True)
    print(summary_report)
    
    # Save report to file
    report_file = 'prediction_report.txt'
    with open(report_file, 'w', encoding='utf-8') as f:
        f.write(summary_report)
    
    print(f"\n💾 Report saved to: {report_file}")
    
    print("\n" + "=" * 80)
    print("🎉 ALL PREDICTIONS COMPLETED SUCCESSFULLY!")
    print("=" * 80)
    
    return True


if __name__ == "__main__":
    try:
        success = predict_all_stocks()
        
        if success:
            print("\n✅ Prediction system is fully operational!")
            print("📊 Data available in 'stock_predictions' table")
            print("📄 Detailed report available in 'prediction_report.txt'")
            print("🚀 Ready for API or dashboard integration!")
        
    except Exception as e:
        print(f"\n❌ Error: {e}")
        import traceback
        traceback.print_exc()
