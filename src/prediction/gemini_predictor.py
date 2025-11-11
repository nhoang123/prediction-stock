"""
Gemini AI integration cho dự đoán giá chứng khoán
Sử dụng Google Generative AI để phân tích và dự đoán
"""

import google.generativeai as genai
import pandas as pd
import numpy as np
import json
import os
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple
import logging
from dataclasses import dataclass, asdict
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


@dataclass
class PredictionRequest:
    """Dataclass cho prediction request"""
    symbol: str
    current_price: float
    prediction_period: str  # '1day', '1week', '1month'
    historical_data: Dict
    technical_indicators: Dict
    market_context: Dict


@dataclass
class PredictionResult:
    """Dataclass cho prediction result"""
    symbol: str
    prediction_date: datetime
    current_price: float
    predicted_price: float
    prediction_period: str
    confidence_score: float
    price_change_percent: float
    analysis: str
    risk_factors: List[str]
    gemini_response: str


class GeminiStockPredictor:
    """
    Class chính để dự đoán giá chứng khoán sử dụng Gemini AI
    """
    
    def __init__(self, api_key: str = None):
        """
        Initialize Gemini AI client
        Args:
            api_key: Gemini API key (nếu None sẽ lấy từ environment)
        """
        if api_key is None:
            api_key = os.getenv('GEMINI_API_KEY')
        
        if not api_key:
            raise ValueError("Gemini API key is required. Set GEMINI_API_KEY environment variable.")
        
        # Configure Gemini API
        genai.configure(api_key=api_key)
        
        # Initialize model - using gemini-2.0-flash (latest stable free model)
        self.model = genai.GenerativeModel('gemini-2.0-flash')
        
        # Generation config
        self.generation_config = {
            'temperature': 0.3,  # Lower temperature for more consistent predictions
            'top_p': 0.8,
            'top_k': 40,
            'max_output_tokens': 2048,
        }
        
        logger.info("✅ Gemini AI predictor initialized successfully")
    
    def prepare_prediction_prompt(self, request: PredictionRequest) -> str:
        """
        Tạo prompt cho Gemini AI dựa trên dữ liệu stock
        Args:
            request: PredictionRequest object
        Returns:
            Formatted prompt string
        """
        
        # Extract key data points
        hist_data = request.historical_data
        tech_indicators = request.technical_indicators
        market_data = request.market_context
        
        prompt = f"""
Bạn là chuyên gia phân tích chứng khoán Việt Nam. Hãy phân tích và dự đoán giá cho mã {request.symbol}.

## THÔNG TIN CƠ BẢN
- Mã chứng khoán: {request.symbol}
- Giá hiện tại: {request.current_price:,.0f} VND
- Kỳ hạn dự đoán: {request.prediction_period}
- Ngày phân tích: {datetime.now().strftime('%Y-%m-%d')}

## DỮ LIỆU LỊCH SỬ (30 ngày gần nhất)
- Giá cao nhất: {hist_data.get('max_price', 'N/A'):,.0f} VND
- Giá thấp nhất: {hist_data.get('min_price', 'N/A'):,.0f} VND
- Biến động trung bình: {hist_data.get('avg_return', 0):.2f}%
- Khối lượng trung bình: {hist_data.get('avg_volume', 0):,.0f}

## CHỈ SỐ KỸ THUẬT
- MA5: {tech_indicators.get('ma_5', 'N/A'):,.0f} VND
- MA20: {tech_indicators.get('ma_20', 'N/A'):,.0f} VND
- RSI: {tech_indicators.get('rsi', 'N/A'):.1f}
- Volatility: {tech_indicators.get('volatility', 'N/A'):.2f}%
- MACD: {tech_indicators.get('macd', 'N/A'):.2f}
- Bollinger Position: {tech_indicators.get('bb_position', 'N/A'):.2f}

## BỐI CẢNH THỊ TRƯỜNG
- Xu hướng thị trường: {market_data.get('market_trend', 'Sideway')}
- So sánh với thị trường: {market_data.get('relative_performance', 0):.2f}%
- Chế độ volatility: {'Cao' if market_data.get('volatility_regime', 0) == 1 else 'Bình thường'}

## YÊU CẦU PHÂN TÍCH
Hãy phân tích kỹ lưỡng và trả về JSON với format sau:

```json
{{
    "predicted_price": [số dự đoán chính xác],
    "confidence_score": [0.0-1.0],
    "price_change_percent": [% thay đổi so với giá hiện tại],
    "analysis": "[Phân tích chi tiết 200-300 từ về lý do dự đoán]",
    "risk_factors": ["Yếu tố rủi ro 1", "Yếu tố rủi ro 2", "..."],
    "technical_signals": {{
        "trend": "bullish/bearish/neutral",
        "momentum": "strong/weak/neutral", 
        "support_level": [mức hỗ trợ],
        "resistance_level": [mức kháng cự]
    }}
}}
```

## HƯỚNG DẪN PHÂN TÍCH
1. Phân tích xu hướng giá dựa trên MA và MACD
2. Đánh giá momentum qua RSI và Bollinger Bands
3. Xem xét volatility và volume patterns
4. So sánh performance với thị trường chung
5. Đưa ra dự đoán có căn cứ với confidence score thực tế
6. Nêu rõ các risk factors có thể ảnh hưởng

Lưu ý: Đây là phân tích kỹ thuật, không phải lời khuyên đầu tư.
"""
        
        return prompt.strip()
    
    def call_gemini_api(self, prompt: str) -> str:
        """
        Gọi Gemini API với prompt
        Args:
            prompt: Input prompt
        Returns:
            Raw response từ Gemini
        """
        try:
            logger.info("🤖 Calling Gemini AI API...")
            
            response = self.model.generate_content(
                prompt,
                generation_config=self.generation_config
            )
            
            if response.text:
                logger.info("✅ Received response from Gemini AI")
                return response.text
            else:
                logger.error("❌ Empty response from Gemini AI")
                return ""
                
        except Exception as e:
            logger.error(f"❌ Error calling Gemini API: {e}")
            raise
    
    def parse_gemini_response(self, response_text: str) -> Dict:
        """
        Parse JSON response từ Gemini
        Args:
            response_text: Raw response text
        Returns:
            Parsed dictionary
        """
        try:
            # Try to extract JSON from response
            start_idx = response_text.find('{')
            end_idx = response_text.rfind('}') + 1
            
            if start_idx != -1 and end_idx != 0:
                json_str = response_text[start_idx:end_idx]
                parsed_data = json.loads(json_str)
                
                # Validate required fields
                required_fields = ['predicted_price', 'confidence_score', 'analysis']
                for field in required_fields:
                    if field not in parsed_data:
                        raise ValueError(f"Missing required field: {field}")
                
                return parsed_data
            else:
                raise ValueError("No valid JSON found in response")
                
        except json.JSONDecodeError as e:
            logger.error(f"❌ JSON parsing error: {e}")
            # Return fallback response
            return self._create_fallback_response(response_text)
        except Exception as e:
            logger.error(f"❌ Error parsing response: {e}")
            return self._create_fallback_response(response_text)
    
    def _create_fallback_response(self, response_text: str) -> Dict:
        """Tạo fallback response khi không parse được JSON"""
        return {
            'predicted_price': 0,
            'confidence_score': 0.1,
            'price_change_percent': 0,
            'analysis': f"Không thể parse response từ Gemini. Raw response: {response_text[:200]}...",
            'risk_factors': ['Lỗi parsing response', 'Độ tin cậy thấp'],
            'technical_signals': {
                'trend': 'neutral',
                'momentum': 'neutral',
                'support_level': 0,
                'resistance_level': 0
            }
        }
    
    def predict(self, request: PredictionRequest) -> PredictionResult:
        """
        Thực hiện dự đoán hoàn chỉnh
        Args:
            request: PredictionRequest object
        Returns:
            PredictionResult object
        """
        try:
            logger.info(f"🔮 Starting prediction for {request.symbol}")
            
            # Prepare prompt
            prompt = self.prepare_prediction_prompt(request)
            
            # Call Gemini API
            raw_response = self.call_gemini_api(prompt)
            
            # Parse response
            parsed_data = self.parse_gemini_response(raw_response)
            
            # Calculate price change percentage
            predicted_price = float(parsed_data.get('predicted_price', request.current_price))
            if predicted_price > 0:
                price_change_pct = ((predicted_price - request.current_price) / request.current_price) * 100
            else:
                price_change_pct = 0
                predicted_price = request.current_price  # Fallback
            
            # Create result object
            result = PredictionResult(
                symbol=request.symbol,
                prediction_date=datetime.now(),
                current_price=request.current_price,
                predicted_price=predicted_price,
                prediction_period=request.prediction_period,
                confidence_score=min(1.0, max(0.0, float(parsed_data.get('confidence_score', 0.5)))),
                price_change_percent=price_change_pct,
                analysis=parsed_data.get('analysis', 'Không có phân tích'),
                risk_factors=parsed_data.get('risk_factors', ['Chưa xác định']),
                gemini_response=raw_response
            )
            
            logger.info(f"✅ Prediction completed for {request.symbol}: {predicted_price:,.0f} VND ({price_change_pct:+.2f}%)")
            
            return result
            
        except Exception as e:
            logger.error(f"❌ Error in prediction for {request.symbol}: {e}")
            
            # Return fallback result
            return PredictionResult(
                symbol=request.symbol,
                prediction_date=datetime.now(),
                current_price=request.current_price,
                predicted_price=request.current_price,
                prediction_period=request.prediction_period,
                confidence_score=0.1,
                price_change_percent=0.0,
                analysis=f"Lỗi trong quá trình dự đoán: {str(e)}",
                risk_factors=['Lỗi hệ thống', 'Độ tin cậy rất thấp'],
                gemini_response=f"Error: {str(e)}"
            )
    
    def batch_predict(self, requests: List[PredictionRequest], delay: float = 2.0) -> List[PredictionResult]:
        """
        Dự đoán cho nhiều mã chứng khoán
        Args:
            requests: List PredictionRequest objects
            delay: Delay giữa các API calls (seconds)
        Returns:
            List PredictionResult objects  
        """
        results = []
        
        for i, request in enumerate(requests):
            logger.info(f"📊 Processing {request.symbol} ({i+1}/{len(requests)})")
            
            result = self.predict(request)
            results.append(result)
            
            # Delay to avoid rate limiting
            if i < len(requests) - 1:
                import time
                time.sleep(delay)
        
        logger.info(f"🎉 Batch prediction completed: {len(results)} results")
        return results


def create_prediction_request_from_data(symbol: str, historical_df: pd.DataFrame = None,
                                       clean_data: pd.DataFrame = None, 
                                       prediction_period: str = '1week',
                                       period: str = None) -> PredictionRequest:
    """
    Tạo PredictionRequest từ DataFrame
    Args:
        symbol: Stock symbol
        historical_df: DataFrame với dữ liệu lịch sử (ưu tiên)
        clean_data: DataFrame từ stock_clean table (backward compatibility)
        prediction_period: Prediction timeframe (deprecated, use 'period')
        period: Prediction timeframe ('1day', '1week', '1month')
    Returns:
        PredictionRequest object
    """
    
    # Use 'period' if provided, otherwise use 'prediction_period'
    if period is not None:
        prediction_period = period
    
    # Use historical_df if provided, otherwise use clean_data
    if historical_df is not None:
        symbol_data = historical_df.copy()
        # If symbol column exists, filter by it
        if 'symbol' in symbol_data.columns:
            symbol_data = symbol_data[symbol_data['symbol'] == symbol]
    elif clean_data is not None:
        symbol_data = clean_data[clean_data['symbol'] == symbol].sort_values('date')
    else:
        raise ValueError("Either historical_df or clean_data must be provided")
    
    if symbol_data.empty:
        raise ValueError(f"No data found for symbol: {symbol}")
    
    # Sort by date
    if 'date' in symbol_data.columns:
        symbol_data = symbol_data.sort_values('date')
    
    if symbol_data.empty:
        raise ValueError(f"No data found for symbol: {symbol}")
    
    # Get latest record
    latest = symbol_data.iloc[-1]
    
    # Prepare historical data summary
    historical_data = {
        'max_price': symbol_data['high_price'].max(),
        'min_price': symbol_data['low_price'].min(),
        'avg_return': symbol_data['daily_return'].mean(),
        'avg_volume': symbol_data['volume'].mean(),
        'records_count': len(symbol_data)
    }
    
    # Prepare technical indicators
    technical_indicators = {
        'ma_5': latest.get('ma_5', 0),
        'ma_20': latest.get('ma_20', 0),
        'rsi': latest.get('rsi', 50),
        'volatility': latest.get('volatility', 0),
        'macd': latest.get('macd', 0),
        'bb_position': latest.get('bb_position', 0)
    }
    
    # Prepare market context
    market_context = {
        'market_trend': 'Bullish' if latest.get('trend_regime', 0) == 1 else 'Bearish' if latest.get('trend_regime', 0) == -1 else 'Sideway',
        'relative_performance': latest.get('relative_performance', 0),
        'volatility_regime': latest.get('volatility_regime', 0)
    }
    
    return PredictionRequest(
        symbol=symbol,
        current_price=latest['close_price'],
        prediction_period=prediction_period,
        historical_data=historical_data,
        technical_indicators=technical_indicators,
        market_context=market_context
    )


if __name__ == "__main__":
    # Test Gemini predictor
    print("🧪 Testing Gemini Stock Predictor...")
    
    # Check API key
    api_key = os.getenv('GEMINI_API_KEY')
    if not api_key:
        print("❌ GEMINI_API_KEY not found in environment variables")
        print("Please set your Gemini API key in .env file")
        exit(1)
    
    try:
        # Initialize predictor
        predictor = GeminiStockPredictor(api_key)
        
        # Create test request
        test_request = PredictionRequest(
            symbol='VCB',
            current_price=85000,
            prediction_period='1week',
            historical_data={
                'max_price': 90000,
                'min_price': 80000,
                'avg_return': 0.5,
                'avg_volume': 5000000
            },
            technical_indicators={
                'ma_5': 84000,
                'ma_20': 82000,
                'rsi': 65,
                'volatility': 15,
                'macd': 500,
                'bb_position': 0.3
            },
            market_context={
                'market_trend': 'Bullish',
                'relative_performance': 2.1,
                'volatility_regime': 0
            }
        )
        
        # Make prediction
        result = predictor.predict(test_request)
        
        # Display results
        print(f"\n📊 Prediction Results for {result.symbol}:")
        print(f"Current Price: {result.current_price:,.0f} VND")
        print(f"Predicted Price: {result.predicted_price:,.0f} VND")
        print(f"Price Change: {result.price_change_percent:+.2f}%")
        print(f"Confidence: {result.confidence_score:.2f}")
        print(f"Analysis: {result.analysis[:100]}...")
        
        print("\n✅ Gemini predictor test completed successfully!")
        
    except Exception as e:
        print(f"❌ Test failed: {e}")
        print("Please check your API key and internet connection.")