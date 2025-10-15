"""
Pydantic models cho API requests và responses
"""

from pydantic import BaseModel, Field, validator
from typing import List, Optional, Dict, Any, Union
from datetime import datetime
from enum import Enum


class PredictionPeriod(str, Enum):
    """Enum cho prediction periods"""
    ONE_DAY = "1day" 
    ONE_WEEK = "1week"
    ONE_MONTH = "1month"


class TaskStatus(str, Enum):
    """Enum cho task status"""
    SUCCESS = "success"
    ERROR = "error"
    WARNING = "warning"
    ACCEPTED = "accepted"
    PROCESSING = "processing"


# Base response models
class BaseResponse(BaseModel):
    """Base response model"""
    status: TaskStatus
    message: str
    timestamp: datetime = Field(default_factory=datetime.now)


class ErrorResponse(BaseResponse):
    """Error response model"""
    error_code: Optional[str] = None
    details: Optional[Dict[str, Any]] = None


# Request models
class CrawlRequest(BaseModel):
    """Request model cho crawling"""
    symbols: Optional[List[str]] = Field(
        None, 
        description="List mã chứng khoán. Nếu None sẽ crawl all popular stocks",
        example=["VCB", "VIC", "VHM"]
    )
    days: int = Field(
        30, 
        description="Số ngày crawl dữ liệu", 
        ge=1, 
        le=365,
        example=30
    )
    
    @validator('symbols')
    def validate_symbols(cls, v):
        if v is not None:
            # Convert to uppercase and validate format
            validated = []
            for symbol in v:
                symbol = symbol.upper().strip()
                if len(symbol) < 2 or len(symbol) > 10:
                    raise ValueError(f"Invalid symbol length: {symbol}")
                validated.append(symbol)
            return validated
        return v


class ProcessingRequest(BaseModel):
    """Request model cho data processing"""
    symbols: Optional[List[str]] = Field(
        None,
        description="List mã chứng khoán cần xử lý. Nếu None sẽ xử lý all available symbols"
    )
    days: Optional[int] = Field(
        None,
        description="Số ngày dữ liệu gần nhất cần xử lý. Nếu None sẽ xử lý tất cả",
        ge=1,
        le=365
    )
    include_advanced_features: bool = Field(
        True,
        description="Có tạo advanced technical features không"
    )
    
    @validator('symbols')
    def validate_symbols(cls, v):
        if v is not None:
            return [symbol.upper().strip() for symbol in v]
        return v


class PredictionRequest(BaseModel):
    """Request model cho prediction"""
    symbols: Optional[List[str]] = Field(
        None,
        description="List mã chứng khoán cần dự đoán. Nếu None sẽ predict all available symbols"
    )
    prediction_period: PredictionPeriod = Field(
        PredictionPeriod.ONE_WEEK,
        description="Kỳ hạn dự đoán"
    )
    days_of_data: int = Field(
        30,
        description="Số ngày dữ liệu để phân tích",
        ge=7,
        le=365
    )
    confidence_threshold: float = Field(
        0.3,
        description="Ngưỡng confidence tối thiểu",
        ge=0.0,
        le=1.0
    )
    
    @validator('symbols')
    def validate_symbols(cls, v):
        if v is not None:
            return [symbol.upper().strip() for symbol in v]
        return v


# Response models
class CrawlResponse(BaseResponse):
    """Response model cho crawling"""
    records_saved: int = Field(description="Số records đã lưu")
    symbols_processed: int = Field(description="Số symbols đã xử lý")
    date_range: Optional[Dict[str, str]] = Field(description="Khoảng thời gian dữ liệu")
    symbols: Optional[List[str]] = Field(description="List symbols đã crawl")
    
    class Config:
        schema_extra = {
            "example": {
                "status": "success",
                "message": "Successfully crawled 150 records",
                "records_saved": 150,
                "symbols_processed": 5,
                "date_range": {
                    "start": "2024-08-01",
                    "end": "2024-09-23"
                },
                "symbols": ["VCB", "VIC", "VHM", "BID", "CTG"],
                "timestamp": "2024-09-23T10:30:00"
            }
        }


class ProcessingResponse(BaseResponse):
    """Response model cho processing"""
    records_processed: int = Field(description="Số records đã xử lý")
    symbols_processed: int = Field(description="Số symbols đã xử lý")
    features_created: int = Field(description="Số features đã tạo")
    date_range: Optional[Dict[str, str]] = Field(description="Khoảng thời gian dữ liệu")
    data_quality: Optional[Dict[str, Any]] = Field(description="Thống kê chất lượng dữ liệu")


class PredictionSummaryStats(BaseModel):
    """Model cho prediction summary statistics"""
    avg_confidence: float = Field(description="Độ tin cậy trung bình")
    bullish_predictions: int = Field(description="Số dự đoán tích cực")
    bearish_predictions: int = Field(description="Số dự đoán tiêu cực") 
    neutral_predictions: int = Field(description="Số dự đoán trung lập")


class TopPrediction(BaseModel):
    """Model cho top prediction"""
    symbol: str
    current_price: float
    predicted_price: float
    price_change_percent: float
    confidence_score: float


class PredictionResponse(BaseResponse):
    """Response model cho prediction"""
    predictions_saved: int = Field(description="Số predictions đã lưu")
    symbols_processed: int = Field(description="Số symbols đã xử lý")
    prediction_period: str = Field(description="Kỳ hạn dự đoán")
    summary_stats: Optional[PredictionSummaryStats] = Field(description="Thống kê tổng hợp")
    top_predictions: Optional[List[TopPrediction]] = Field(description="Top predictions")


class StockData(BaseModel):
    """Model cho stock data record"""
    symbol: str
    date: datetime
    open_price: Optional[float] = None
    high_price: Optional[float] = None
    low_price: Optional[float] = None
    close_price: float
    volume: Optional[int] = None
    # Technical indicators
    daily_return: Optional[float] = None
    ma_5: Optional[float] = None
    ma_20: Optional[float] = None
    volatility: Optional[float] = None
    rsi: Optional[float] = None


class DataQueryResponse(BaseResponse):
    """Response model cho data queries"""
    symbol: Optional[str] = Field(description="Mã chứng khoán")
    records: int = Field(description="Số records")
    data: List[Dict[str, Any]] = Field(description="Dữ liệu")
    metadata: Optional[Dict[str, Any]] = Field(description="Metadata bổ sung")


class SymbolsResponse(BaseResponse):
    """Response model cho available symbols"""
    symbols: List[str] = Field(description="List mã chứng khoán có sẵn")
    count: int = Field(description="Tổng số symbols")
    categories: Optional[Dict[str, List[str]]] = Field(description="Phân loại theo ngành")


class PredictionDetail(BaseModel):
    """Model cho chi tiết prediction"""
    symbol: str
    prediction_date: str
    prediction_period: str
    current_price: str
    predicted_price: str
    price_change_percent: str
    confidence_score: str
    analysis_preview: str


class LatestPredictionsResponse(BaseResponse):
    """Response model cho latest predictions"""
    predictions: List[PredictionDetail] = Field(description="List predictions")
    total_found: int = Field(description="Tổng số predictions tìm thấy")


class PredictionSummaryResponse(BaseResponse):
    """Response model cho prediction summary"""
    total_predictions: int = Field(description="Tổng số predictions")
    recent_predictions: int = Field(description="Predictions gần đây (7 ngày)")
    symbols_predicted: int = Field(description="Số symbols đã predict")
    avg_confidence: float = Field(description="Độ tin cậy trung bình")
    sentiment_breakdown: Dict[str, int] = Field(description="Phân bố sentiment")
    last_prediction_date: Optional[str] = Field(description="Ngày prediction cuối")


class PipelineResponse(BaseResponse):
    """Response model cho pipeline execution"""
    steps_completed: List[str] = Field(description="Các steps đã hoàn thành")
    estimated_time: Optional[str] = Field(description="Thời gian ước tính")
    pipeline_id: Optional[str] = Field(description="ID của pipeline task")


class HealthCheckResponse(BaseResponse):
    """Response model cho health check"""
    components: Dict[str, str] = Field(description="Trạng thái các components")
    uptime: Optional[str] = Field(description="Thời gian hoạt động")
    version: str = Field(description="Phiên bản API")


# Utility models
class BackgroundTask(BaseModel):
    """Model cho background task info"""
    task_id: str
    task_type: str
    status: str
    created_at: datetime
    estimated_completion: Optional[datetime] = None
    progress: Optional[float] = Field(None, ge=0.0, le=1.0)


class APIInfo(BaseModel):
    """Model cho API information"""
    name: str = "Vietnam Stock Prediction API"
    version: str = "1.0.0"
    description: str = "REST API cho hệ thống dự đoán chứng khoán Việt Nam"
    endpoints: Dict[str, str] = Field(description="Available endpoints")
    documentation: str = Field(description="Link to documentation")


# Configuration models
class APIConfig(BaseModel):
    """Configuration model cho API"""
    debug: bool = False
    cors_origins: List[str] = ["*"]
    rate_limit: Dict[str, int] = Field(default_factory=lambda: {"requests": 100, "window": 3600})
    cache_ttl: int = 300  # 5 minutes
    max_concurrent_tasks: int = 5
    gemini_api_enabled: bool = True
    
    class Config:
        env_prefix = "API_"


if __name__ == "__main__":
    # Test models
    print("🧪 Testing Pydantic models...")
    
    # Test CrawlRequest
    crawl_req = CrawlRequest(symbols=["vcb", "vic"], days=30)
    print(f"✅ CrawlRequest: {crawl_req.symbols}")
    
    # Test PredictionRequest
    pred_req = PredictionRequest(
        symbols=["VCB"],
        prediction_period=PredictionPeriod.ONE_WEEK,
        days_of_data=30
    )
    print(f"✅ PredictionRequest: {pred_req.dict()}")
    
    # Test response models
    crawl_resp = CrawlResponse(
        status=TaskStatus.SUCCESS,
        message="Test response",
        records_saved=100,
        symbols_processed=5
    )
    print(f"✅ CrawlResponse: {crawl_resp.status}")
    
    print("🎉 All models validated successfully!")