"""
Main prediction script - kết nối Gemini AI với SQLite database
Chạy script này để thực hiện dự đoán và lưu kết quả vào database
"""

import sys
import os
from datetime import datetime, timedelta
from typing import List, Optional

# Add project root to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(__file__))))

from src.database import get_database_manager, create_tables
from src.prediction.gemini_predictor import GeminiStockPredictor, create_prediction_request_from_data, PredictionResult
import logging

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class StockPredictionManager:
    """
    Manager class kết hợp Gemini AI prediction và database operations
    """
    
    def __init__(self, gemini_api_key: str = None):
        # Ensure database tables exist
        create_tables()
        self.db_manager = get_database_manager()
        
        # Initialize Gemini predictor
        try:
            self.predictor = GeminiStockPredictor(gemini_api_key)
            logger.info("✅ Gemini predictor initialized")
        except Exception as e:
            logger.error(f"❌ Failed to initialize Gemini predictor: {e}")
            raise
    
    def predict_and_save(self, symbols: Optional[List[str]] = None, 
                        prediction_period: str = '1week',
                        days_of_data: int = 30) -> dict:
        """
        Thực hiện dự đoán và lưu kết quả vào database
        Args:
            symbols: List mã chứng khoán (None = all available)
            prediction_period: Kỳ hạn dự đoán ('1day', '1week', '1month')
            days_of_data: Số ngày dữ liệu để phân tích
        Returns:
            Dict chứa kết quả
        """
        try:
            logger.info("🔮 Starting prediction and save process...")
            
            # Get available symbols if not specified
            if symbols is None:
                symbols = self.db_manager.get_available_symbols()
                if not symbols:
                    return {
                        'status': 'warning',
                        'message': 'No symbols found in clean data',
                        'predictions_saved': 0
                    }
            
            logger.info(f"📋 Will predict for {len(symbols)} symbols: {', '.join(symbols)}")
            
            # Get clean data for analysis
            logger.info("📖 Loading clean data from database...")
            clean_data = self.db_manager.get_clean_data(days=days_of_data)
            
            if clean_data.empty:
                return {
                    'status': 'error',
                    'message': 'No clean data available for prediction',
                    'predictions_saved': 0
                }
            
            logger.info(f"📊 Loaded {len(clean_data)} clean records")
            
            # Create prediction requests
            prediction_requests = []
            valid_symbols = []
            
            for symbol in symbols:
                try:
                    request = create_prediction_request_from_data(
                        symbol=symbol,
                        clean_data=clean_data,
                        prediction_period=prediction_period
                    )
                    prediction_requests.append(request)
                    valid_symbols.append(symbol)
                    
                except Exception as e:
                    logger.warning(f"⚠️ Cannot create prediction request for {symbol}: {e}")
                    continue
            
            if not prediction_requests:
                return {
                    'status': 'error',
                    'message': 'No valid prediction requests could be created',
                    'predictions_saved': 0
                }
            
            # Perform predictions
            logger.info(f"🤖 Starting Gemini AI predictions for {len(prediction_requests)} symbols...")
            prediction_results = self.predictor.batch_predict(prediction_requests, delay=2.0)
            
            # Save predictions to database
            logger.info("💾 Saving predictions to database...")
            saved_count = 0
            
            for result in prediction_results:
                try:
                    prediction_data = {
                        'symbol': result.symbol,
                        'prediction_date': result.prediction_date,
                        'current_price': result.current_price,
                        'predicted_price': result.predicted_price,
                        'prediction_period': result.prediction_period,
                        'confidence_score': result.confidence_score,
                        'gemini_response': result.gemini_response
                    }
                    
                    prediction_id = self.db_manager.save_prediction(prediction_data)
                    saved_count += 1
                    
                    logger.info(f"💾 Saved prediction for {result.symbol}: {result.predicted_price:,.0f} VND ({result.price_change_percent:+.2f}%)")
                    
                except Exception as e:
                    logger.error(f"❌ Error saving prediction for {result.symbol}: {e}")
                    continue
            
            # Prepare result summary
            successful_predictions = [r for r in prediction_results if r.confidence_score > 0.1]
            
            result_summary = {
                'status': 'success',
                'message': f'Successfully completed {saved_count} predictions',
                'predictions_saved': saved_count,
                'symbols_processed': len(valid_symbols),
                'prediction_period': prediction_period,
                'summary_stats': {
                    'avg_confidence': round(sum(r.confidence_score for r in successful_predictions) / len(successful_predictions), 2) if successful_predictions else 0,
                    'bullish_predictions': len([r for r in successful_predictions if r.price_change_percent > 0]),
                    'bearish_predictions': len([r for r in successful_predictions if r.price_change_percent < 0]),
                    'neutral_predictions': len([r for r in successful_predictions if r.price_change_percent == 0])
                },
                'top_predictions': []
            }
            
            # Add top predictions (by confidence)
            top_predictions = sorted(successful_predictions, key=lambda x: x.confidence_score, reverse=True)[:5]
            
            for pred in top_predictions:
                result_summary['top_predictions'].append({
                    'symbol': pred.symbol,
                    'current_price': pred.current_price,
                    'predicted_price': pred.predicted_price,
                    'price_change_percent': round(pred.price_change_percent, 2),
                    'confidence_score': round(pred.confidence_score, 2)
                })
            
            logger.info(f"✅ Prediction process completed: {saved_count} predictions saved")
            return result_summary
            
        except Exception as e:
            logger.error(f"❌ Error in predict_and_save: {e}")
            return {
                'status': 'error',
                'message': f'Error during prediction process: {str(e)}',
                'predictions_saved': 0
            }
    
    def get_latest_predictions(self, symbol: str = None, limit: int = 10) -> dict:
        """
        Lấy các dự đoán gần nhất từ database
        Args:
            symbol: Mã chứng khoán (None = all)
            limit: Số lượng predictions
        Returns:
            Dict chứa predictions
        """
        try:
            predictions = self.db_manager.get_latest_predictions(symbol=symbol, limit=limit)
            
            if not predictions:
                return {
                    'status': 'warning',
                    'message': 'No predictions found',
                    'predictions': []
                }
            
            # Format predictions for display
            formatted_predictions = []
            
            for pred in predictions:
                price_change_pct = ((pred.predicted_price - pred.current_price) / pred.current_price) * 100
                
                formatted_predictions.append({
                    'symbol': pred.symbol,
                    'prediction_date': pred.prediction_date.strftime('%Y-%m-%d %H:%M'),
                    'prediction_period': pred.prediction_period,
                    'current_price': f"{pred.current_price:,.0f} VND",
                    'predicted_price': f"{pred.predicted_price:,.0f} VND",
                    'price_change_percent': f"{price_change_pct:+.2f}%",
                    'confidence_score': f"{pred.confidence_score:.2f}",
                    'analysis_preview': pred.gemini_response[:100] + "..." if len(pred.gemini_response) > 100 else pred.gemini_response
                })
            
            return {
                'status': 'success',
                'message': f'Found {len(predictions)} predictions',
                'predictions': formatted_predictions
            }
            
        except Exception as e:
            logger.error(f"❌ Error getting predictions: {e}")
            return {
                'status': 'error',
                'message': str(e),
                'predictions': []
            }
    
    def get_prediction_summary(self) -> dict:
        """
        Lấy thống kê tổng quan về predictions
        Returns:
            Dict chứa summary statistics
        """
        try:
            # Get recent predictions (last 7 days)
            all_predictions = self.db_manager.get_latest_predictions(limit=100)
            
            if not all_predictions:
                return {
                    'status': 'warning',
                    'message': 'No predictions found',
                    'total_predictions': 0
                }
            
            # Calculate statistics
            recent_predictions = [
                p for p in all_predictions 
                if (datetime.now() - p.prediction_date).days <= 7
            ]
            
            symbols_predicted = len(set(p.symbol for p in recent_predictions))
            avg_confidence = sum(p.confidence_score for p in recent_predictions) / len(recent_predictions) if recent_predictions else 0
            
            # Count prediction sentiments
            bullish_count = 0
            bearish_count = 0
            neutral_count = 0
            
            for pred in recent_predictions:
                price_change = ((pred.predicted_price - pred.current_price) / pred.current_price) * 100
                if price_change > 1:
                    bullish_count += 1
                elif price_change < -1:
                    bearish_count += 1
                else:
                    neutral_count += 1
            
            return {
                'status': 'success',
                'total_predictions': len(all_predictions),
                'recent_predictions': len(recent_predictions),
                'symbols_predicted': symbols_predicted,
                'avg_confidence': round(avg_confidence, 2),
                'sentiment_breakdown': {
                    'bullish': bullish_count,
                    'bearish': bearish_count,
                    'neutral': neutral_count
                },
                'last_prediction_date': max(p.prediction_date for p in recent_predictions).strftime('%Y-%m-%d %H:%M') if recent_predictions else None
            }
            
        except Exception as e:
            logger.error(f"❌ Error getting prediction summary: {e}")
            return {
                'status': 'error',
                'message': str(e)
            }
    
    def predict_single_symbol(self, symbol: str, prediction_period: str = '1week') -> dict:
        """
        Dự đoán cho một mã chứng khoán cụ thể
        Args:
            symbol: Mã chứng khoán
            prediction_period: Kỳ hạn dự đoán
        Returns:
            Dict chứa kết quả dự đoán
        """
        logger.info(f"🎯 Single symbol prediction for {symbol}")
        
        result = self.predict_and_save(
            symbols=[symbol],
            prediction_period=prediction_period
        )
        
        if result['status'] == 'success' and result['predictions_saved'] > 0:
            # Get the latest prediction for this symbol
            latest = self.get_latest_predictions(symbol=symbol, limit=1)
            if latest['status'] == 'success' and latest['predictions']:
                result['prediction_details'] = latest['predictions'][0]
        
        return result


def main():
    """Main function để chạy stock prediction"""
    print("=" * 60)
    print("🔮 VIETNAM STOCK PREDICTION WITH GEMINI AI")
    print("=" * 60)
    
    # Check API key
    api_key = os.getenv('GEMINI_API_KEY')
    if not api_key:
        print("❌ GEMINI_API_KEY not found in environment variables")
        print("Please set your Gemini API key in .env file")
        print("Example: GEMINI_API_KEY=your_api_key_here")
        return
    
    try:
        # Initialize prediction manager
        manager = StockPredictionManager(api_key)
        
        # Run predictions for popular stocks
        print("\n1. Running predictions for top Vietnamese stocks...")
        result = manager.predict_and_save(
            symbols=['VCB', 'VIC', 'VHM', 'BID', 'CTG'],  # Top 5 stocks
            prediction_period='1week'
        )
        
        print(f"\n📊 Prediction Results:")
        print(f"Status: {result['status']}")
        print(f"Message: {result['message']}")
        
        if result['status'] == 'success':
            print(f"Predictions saved: {result['predictions_saved']}")
            print(f"Symbols processed: {result['symbols_processed']}")
            
            if 'summary_stats' in result:
                stats = result['summary_stats']
                print(f"Average confidence: {stats['avg_confidence']}")
                print(f"Bullish predictions: {stats['bullish_predictions']}")
                print(f"Bearish predictions: {stats['bearish_predictions']}")
            
            if 'top_predictions' in result and result['top_predictions']:
                print("\nTop predictions:")
                for pred in result['top_predictions']:
                    print(f"  {pred['symbol']}: {pred['predicted_price']:,.0f} VND ({pred['price_change_percent']:+}%) - Confidence: {pred['confidence_score']}")
        
        # Show prediction summary
        print("\n" + "=" * 60)
        print("📈 PREDICTION SUMMARY")
        print("=" * 60)
        summary = manager.get_prediction_summary()
        
        if summary['status'] == 'success':
            print(f"Total predictions in DB: {summary['total_predictions']}")
            print(f"Recent predictions (7 days): {summary['recent_predictions']}")
            print(f"Symbols predicted: {summary['symbols_predicted']}")
            print(f"Average confidence: {summary['avg_confidence']}")
            
            sentiment = summary['sentiment_breakdown']
            print(f"Market sentiment: Bullish={sentiment['bullish']}, Bearish={sentiment['bearish']}, Neutral={sentiment['neutral']}")
            
            if summary['last_prediction_date']:
                print(f"Last prediction: {summary['last_prediction_date']}")
        else:
            print(f"Error: {summary.get('message', 'Unknown error')}")
        
        print("\n✅ Stock prediction process completed!")
        
    except Exception as e:
        print(f"❌ Error: {e}")
        print("Please check your API key and database connection.")


if __name__ == "__main__":
    main()