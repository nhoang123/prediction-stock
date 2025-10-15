"""
Prediction utilities và helper functions
"""

import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from typing import Dict, List, Tuple, Optional
import logging

logger = logging.getLogger(__name__)


class PredictionValidator:
    """
    Class để validate và analyze prediction results
    """
    
    @staticmethod
    def validate_prediction_result(predicted_price: float, current_price: float, 
                                 confidence_score: float) -> Dict[str, any]:
        """
        Validate prediction result có hợp lý không
        Args:
            predicted_price: Giá dự đoán
            current_price: Giá hiện tại
            confidence_score: Độ tin cậy
        Returns:
            Dict với validation results
        """
        validation = {
            'is_valid': True,
            'warnings': [],
            'risk_level': 'low'
        }
        
        # Check price reasonableness
        price_change_pct = abs((predicted_price - current_price) / current_price * 100)
        
        if price_change_pct > 20:  # >20% change
            validation['warnings'].append('Biến động giá dự đoán rất lớn (>20%)')
            validation['risk_level'] = 'high'
        elif price_change_pct > 10:  # >10% change
            validation['warnings'].append('Biến động giá dự đoán lớn (>10%)')
            validation['risk_level'] = 'medium'
        
        # Check confidence score
        if confidence_score < 0.3:
            validation['warnings'].append('Độ tin cậy thấp (<30%)')
            validation['risk_level'] = 'high'
        elif confidence_score < 0.5:
            validation['warnings'].append('Độ tin cậy trung bình (<50%)')
            if validation['risk_level'] == 'low':
                validation['risk_level'] = 'medium'
        
        # Check for negative prices
        if predicted_price <= 0:
            validation['is_valid'] = False
            validation['warnings'].append('Giá dự đoán không hợp lệ (<=0)')
            validation['risk_level'] = 'high'
        
        return validation
    
    @staticmethod
    def analyze_prediction_accuracy(predictions_df: pd.DataFrame, actual_prices_df: pd.DataFrame) -> Dict:
        """
        Phân tích độ chính xác của predictions so với giá thực tế
        Args:
            predictions_df: DataFrame chứa predictions
            actual_prices_df: DataFrame chứa giá thực tế
        Returns:
            Dict với accuracy metrics
        """
        try:
            # Merge predictions với actual prices
            merged = predictions_df.merge(
                actual_prices_df,
                on=['symbol', 'date'],
                how='inner',
                suffixes=('_pred', '_actual')
            )
            
            if merged.empty:
                return {'error': 'No matching data for accuracy analysis'}
            
            # Calculate accuracy metrics
            merged['price_error'] = merged['predicted_price'] - merged['actual_price']
            merged['price_error_pct'] = (merged['price_error'] / merged['actual_price']) * 100
            merged['abs_error_pct'] = abs(merged['price_error_pct'])
            
            # Direction accuracy (did we predict up/down correctly?)
            merged['pred_direction'] = np.sign(merged['predicted_price'] - merged['current_price'])
            merged['actual_direction'] = np.sign(merged['actual_price'] - merged['current_price'])
            merged['direction_correct'] = merged['pred_direction'] == merged['actual_direction']
            
            accuracy_metrics = {
                'total_predictions': len(merged),
                'mean_absolute_error_pct': round(merged['abs_error_pct'].mean(), 2),
                'median_absolute_error_pct': round(merged['abs_error_pct'].median(), 2),
                'direction_accuracy': round(merged['direction_correct'].mean() * 100, 1),
                'predictions_within_5pct': round((merged['abs_error_pct'] <= 5).mean() * 100, 1),
                'predictions_within_10pct': round((merged['abs_error_pct'] <= 10).mean() * 100, 1)
            }
            
            return accuracy_metrics
            
        except Exception as e:
            logger.error(f"Error analyzing prediction accuracy: {e}")
            return {'error': str(e)}


class MarketSentimentAnalyzer:
    """
    Class phân tích market sentiment từ predictions
    """
    
    @staticmethod
    def analyze_market_sentiment(predictions: List[Dict]) -> Dict:
        """
        Phân tích sentiment của thị trường từ predictions
        Args:
            predictions: List prediction dictionaries
        Returns:
            Dict với sentiment analysis
        """
        if not predictions:
            return {'error': 'No predictions provided'}
        
        # Calculate sentiment scores
        bullish_count = 0
        bearish_count = 0
        neutral_count = 0
        
        total_confidence = 0
        price_changes = []
        
        for pred in predictions:
            price_change_pct = pred.get('price_change_percent', 0)
            confidence = pred.get('confidence_score', 0)
            
            price_changes.append(price_change_pct)
            total_confidence += confidence
            
            if price_change_pct > 2:  # >2% increase
                bullish_count += 1
            elif price_change_pct < -2:  # <-2% decrease
                bearish_count += 1
            else:
                neutral_count += 1
        
        total_predictions = len(predictions)
        avg_confidence = total_confidence / total_predictions if total_predictions > 0 else 0
        avg_price_change = sum(price_changes) / len(price_changes) if price_changes else 0
        
        # Determine overall sentiment
        if bullish_count > bearish_count * 1.5:
            overall_sentiment = 'Bullish'
        elif bearish_count > bullish_count * 1.5:
            overall_sentiment = 'Bearish'
        else:
            overall_sentiment = 'Mixed/Neutral'
        
        return {
            'overall_sentiment': overall_sentiment,
            'bullish_count': bullish_count,
            'bearish_count': bearish_count,
            'neutral_count': neutral_count,
            'bullish_percentage': round((bullish_count / total_predictions) * 100, 1),
            'bearish_percentage': round((bearish_count / total_predictions) * 100, 1),
            'neutral_percentage': round((neutral_count / total_predictions) * 100, 1),
            'average_confidence': round(avg_confidence, 2),
            'average_price_change': round(avg_price_change, 2),
            'total_predictions': total_predictions
        }


class PredictionReportGenerator:
    """
    Class tạo reports từ prediction results
    """
    
    @staticmethod
    def generate_summary_report(predictions: List[Dict], include_details: bool = True) -> str:
        """
        Tạo summary report cho predictions
        Args:
            predictions: List prediction results
            include_details: Include detailed predictions
        Returns:
            Formatted report string
        """
        if not predictions:
            return "Không có dữ liệu dự đoán để tạo báo cáo."
        
        # Analyze sentiment
        sentiment_analyzer = MarketSentimentAnalyzer()
        sentiment = sentiment_analyzer.analyze_market_sentiment(predictions)
        
        # Generate report
        report = f"""
📊 BÁO CÁO DỰ ĐOÁN CHỨNG KHOÁN
{'=' * 50}

🎯 TỔNG QUAN
- Tổng số dự đoán: {sentiment['total_predictions']}
- Sentiment tổng thể: {sentiment['overall_sentiment']}
- Độ tin cậy trung bình: {sentiment['average_confidence']}
- Biến động giá trung bình: {sentiment['average_price_change']:+.2f}%

📈 PHÂN BỔ SENTIMENT
- Tích cực (Bullish): {sentiment['bullish_percentage']}%
- Tiêu cực (Bearish): {sentiment['bearish_percentage']}%  
- Trung lập: {sentiment['neutral_percentage']}%

"""
        
        if include_details:
            report += "🔍 CHI TIẾT DỰ ĐOÁN\n"
            report += "-" * 50 + "\n"
            
            # Sort predictions by confidence score
            sorted_predictions = sorted(predictions, key=lambda x: x.get('confidence_score', 0), reverse=True)
            
            for i, pred in enumerate(sorted_predictions[:10], 1):  # Top 10
                symbol = pred.get('symbol', 'N/A')
                current_price = pred.get('current_price', 0)
                predicted_price = pred.get('predicted_price', 0) 
                price_change = pred.get('price_change_percent', 0)
                confidence = pred.get('confidence_score', 0)
                
                report += f"{i:2d}. {symbol:4s}: {current_price:8,.0f} → {predicted_price:8,.0f} VND "
                report += f"({price_change:+6.2f}%) - Tin cậy: {confidence:.2f}\n"
        
        report += f"\n⚠️ LƯU Ý: Đây chỉ là dự đoán kỹ thuật, không phải lời khuyên đầu tư.\n"
        report += f"Ngày tạo báo cáo: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n"
        
        return report
    
    @staticmethod
    def generate_risk_report(predictions: List[Dict]) -> str:
        """
        Tạo risk assessment report
        Args:
            predictions: List prediction results
        Returns:
            Risk report string
        """
        if not predictions:
            return "Không có dữ liệu để đánh giá rủi ro."
        
        validator = PredictionValidator()
        
        high_risk_count = 0
        medium_risk_count = 0
        low_risk_count = 0
        total_warnings = []
        
        for pred in predictions:
            predicted_price = pred.get('predicted_price', 0)
            current_price = pred.get('current_price', 1)
            confidence = pred.get('confidence_score', 0)
            
            validation = validator.validate_prediction_result(predicted_price, current_price, confidence)
            
            if validation['risk_level'] == 'high':
                high_risk_count += 1
            elif validation['risk_level'] == 'medium':
                medium_risk_count += 1
            else:
                low_risk_count += 1
            
            total_warnings.extend(validation['warnings'])
        
        # Count warning types
        warning_counts = {}
        for warning in total_warnings:
            warning_counts[warning] = warning_counts.get(warning, 0) + 1
        
        total_predictions = len(predictions)
        
        report = f"""
⚠️ BÁO CÁO ĐÁNH GIÁ RỦI RO
{'=' * 50}

📊 PHÂN BỔ RỦI RO
- Rủi ro cao: {high_risk_count} ({high_risk_count/total_predictions*100:.1f}%)
- Rủi ro trung bình: {medium_risk_count} ({medium_risk_count/total_predictions*100:.1f}%)
- Rủi ro thấp: {low_risk_count} ({low_risk_count/total_predictions*100:.1f}%)

🚨 CẢNH BÁO PHỔ BIẾN
"""
        
        for warning, count in sorted(warning_counts.items(), key=lambda x: x[1], reverse=True):
            report += f"- {warning}: {count} trường hợp\n"
        
        # Risk recommendations
        if high_risk_count > total_predictions * 0.3:
            report += "\n🔴 KHUYẾN CÁO: Tỷ lệ dự đoán rủi ro cao (>30%), cần thận trọng khi đầu tư.\n"
        elif high_risk_count > total_predictions * 0.1:
            report += "\n🟡 LƯU Ý: Một số dự đoán có rủi ro cao, cần xem xét kỹ trước khi quyết định.\n"
        else:
            report += "\n🟢 TÍCH CỰC: Đa số dự đoán có mức rủi ro chấp nhận được.\n"
        
        return report


def format_prediction_for_display(prediction_result) -> Dict:
    """
    Format prediction result để hiển thị đẹp
    Args:
        prediction_result: PredictionResult object hoặc dict
    Returns:
        Formatted dictionary
    """
    try:
        # Handle both object and dict input
        if hasattr(prediction_result, '__dict__'):
            pred_dict = prediction_result.__dict__
        else:
            pred_dict = prediction_result
        
        # Calculate additional metrics
        current_price = pred_dict.get('current_price', 0)
        predicted_price = pred_dict.get('predicted_price', 0)
        
        price_change_pct = 0
        if current_price > 0:
            price_change_pct = ((predicted_price - current_price) / current_price) * 100
        
        # Determine trend arrow
        trend_arrow = "📈" if price_change_pct > 0 else "📉" if price_change_pct < 0 else "➡️"
        
        # Risk level based on confidence and price change
        confidence = pred_dict.get('confidence_score', 0)
        risk_level = "Thấp" if confidence > 0.7 else "Trung bình" if confidence > 0.4 else "Cao"
        
        return {
            'symbol': pred_dict.get('symbol', 'N/A'),
            'current_price_formatted': f"{current_price:,.0f} VND",
            'predicted_price_formatted': f"{predicted_price:,.0f} VND", 
            'price_change_formatted': f"{price_change_pct:+.2f}%",
            'trend_arrow': trend_arrow,
            'confidence_formatted': f"{confidence:.1%}",
            'risk_level': risk_level,
            'prediction_period': pred_dict.get('prediction_period', '1week'),
            'prediction_date': pred_dict.get('prediction_date', datetime.now()).strftime('%Y-%m-%d %H:%M') if isinstance(pred_dict.get('prediction_date'), datetime) else str(pred_dict.get('prediction_date', 'N/A'))
        }
        
    except Exception as e:
        logger.error(f"Error formatting prediction: {e}")
        return {'error': str(e)}


if __name__ == "__main__":
    # Test utilities
    print("🧪 Testing prediction utilities...")
    
    # Test sample predictions
    sample_predictions = [
        {
            'symbol': 'VCB',
            'current_price': 85000,
            'predicted_price': 88000,
            'confidence_score': 0.75,
            'price_change_percent': 3.53
        },
        {
            'symbol': 'VIC', 
            'current_price': 45000,
            'predicted_price': 43000,
            'confidence_score': 0.60,
            'price_change_percent': -4.44
        }
    ]
    
    # Test sentiment analysis
    sentiment_analyzer = MarketSentimentAnalyzer()
    sentiment = sentiment_analyzer.analyze_market_sentiment(sample_predictions)
    print(f"📊 Market sentiment: {sentiment['overall_sentiment']}")
    
    # Test report generation
    report_generator = PredictionReportGenerator()
    summary_report = report_generator.generate_summary_report(sample_predictions)
    print(f"📄 Generated summary report ({len(summary_report)} characters)")
    
    print("✅ Prediction utilities test completed!")