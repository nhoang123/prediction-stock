"""
FastAPI REST API cho Vietnam Stock Prediction System
Cung cấp endpoints để crawl, process và predict stock data
"""

from fastapi import FastAPI, HTTPException, BackgroundTasks, Depends, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any
from datetime import datetime, timedelta
import logging
import os
import sys

# Add project root to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(__file__))))

from src.crawl import StockCrawlManager
from src.processing import StockProcessingManager
from .middleware import (
    RateLimitMiddleware, 
    RequestLoggingMiddleware,
    CacheMiddleware,
    ErrorHandlerMiddleware,
    MetricsMiddleware,
    task_manager,
    metrics,
    get_task_manager,
    get_metrics
)
from .auth import (
    get_api_key,
    get_current_user,
    get_optional_user,
    check_auth_rate_limit,
    api_key_auth,
    jwt_auth,
    user_manager,
    add_security_headers
)
from .config import get_settings, setup_logging
from src.prediction import StockPredictionManager
from src.database import get_database_manager, create_tables

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Initialize FastAPI app
app = FastAPI(
    title="Vietnam Stock Prediction API",
    description="REST API cho hệ thống dự đoán chứng khoán Việt Nam sử dụng Gemini AI",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc"
)

# Add CORS middleware
# Load settings
settings = get_settings()

# Setup logging
setup_logging(settings)
logger = logging.getLogger(__name__)

# Add middleware (order matters!)
app.add_middleware(ErrorHandlerMiddleware)
app.add_middleware(MetricsMiddleware) 
app.add_middleware(RequestLoggingMiddleware)
app.add_middleware(CacheMiddleware, ttl=settings.cache_ttl)
app.add_middleware(RateLimitMiddleware, calls=settings.rate_limit_calls, period=settings.rate_limit_period)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.allowed_origins,
    allow_credentials=settings.allow_credentials,
    allow_methods=settings.allowed_methods,
    allow_headers=settings.allowed_headers,
)

# Initialize managers (will be done on startup)
crawl_manager = None
processing_manager = None
prediction_manager = None
db_manager = None


# Pydantic models for request/response
class StockSymbolsRequest(BaseModel):
    symbols: List[str] = Field(..., description="List mã chứng khoán", example=["VCB", "VIC", "VHM"])
    days: Optional[int] = Field(30, description="Số ngày crawl dữ liệu", ge=1, le=365)


class PredictionRequest(BaseModel):
    symbols: Optional[List[str]] = Field(None, description="List mã chứng khoán (None = all)")
    prediction_period: str = Field("1week", description="Kỳ hạn dự đoán", regex="^(1day|1week|1month)$")
    days_of_data: Optional[int] = Field(30, description="Số ngày dữ liệu để phân tích", ge=7, le=365)


class StatusResponse(BaseModel):
    status: str
    message: str
    timestamp: datetime = Field(default_factory=datetime.now)


class CrawlResponse(BaseModel):
    status: str
    message: str
    records_saved: int
    symbols_processed: int
    date_range: Optional[Dict[str, Any]] = None
    symbols: Optional[List[str]] = None


class ProcessingResponse(BaseModel):
    status: str
    message: str
    records_processed: int
    symbols_processed: int
    features_created: int
    date_range: Optional[Dict[str, Any]] = None


class PredictionResponse(BaseModel):
    status: str
    message: str
    predictions_saved: int
    symbols_processed: int
    prediction_period: str
    summary_stats: Optional[Dict[str, Any]] = None
    top_predictions: Optional[List[Dict[str, Any]]] = None


# Startup event
@app.on_event("startup")
async def startup_event():
    """Initialize managers and database on startup"""
    global crawl_manager, processing_manager, prediction_manager, db_manager
    
    try:
        logger.info("🚀 Starting Vietnam Stock API...")
        
        # Create database tables
        create_tables()
        
        # Initialize managers
        crawl_manager = StockCrawlManager()
        processing_manager = StockProcessingManager()
        db_manager = get_database_manager()
        
        # Initialize prediction manager (may fail if no API key)
        try:
            gemini_api_key = os.getenv('GEMINI_API_KEY')
            if gemini_api_key:
                prediction_manager = StockPredictionManager(gemini_api_key)
                logger.info("✅ Gemini AI prediction enabled")
            else:
                logger.warning("⚠️ Gemini AI prediction disabled (no API key)")
        except Exception as e:
            logger.error(f"❌ Failed to initialize prediction manager: {e}")
        
        logger.info("✅ Vietnam Stock API started successfully")
        
    except Exception as e:
        logger.error(f"❌ Startup failed: {e}")
        raise


# Health check endpoint
@app.get("/", response_model=StatusResponse, tags=["Health"])
async def root():
    """Health check endpoint"""
    return StatusResponse(
        status="healthy",
        message="Vietnam Stock Prediction API is running"
    )


@app.get("/health", response_model=StatusResponse, tags=["Health"])
async def health_check():
    """Detailed health check with component status"""
    components = {
        "database": "✅ Connected" if db_manager else "❌ Not connected",
        "crawler": "✅ Ready" if crawl_manager else "❌ Not ready",
        "processor": "✅ Ready" if processing_manager else "❌ Not ready",
        "predictor": "✅ Ready" if prediction_manager else "⚠️ No API key"
    }
    
    return StatusResponse(
        status="healthy",
        message=f"Components status: {components}"
    )


# Crawling endpoints
@app.post("/crawl", response_model=CrawlResponse, tags=["Data Crawling"])
async def crawl_stock_data(
    background_tasks: BackgroundTasks,
    symbols: Optional[List[str]] = Query(None, description="List mã chứng khoán"),
    days: int = Query(30, description="Số ngày crawl", ge=1, le=365),
    run_async: bool = Query(False, description="Chạy background task")
):
    """
    Crawl dữ liệu chứng khoán từ internet
    """
    if not crawl_manager:
        raise HTTPException(status_code=500, detail="Crawl manager not initialized")
    
    try:
        if run_async:
            # Run as background task
            background_tasks.add_task(crawl_manager.crawl_and_save, symbols, days)
            return CrawlResponse(
                status="accepted",
                message="Crawling task started in background",
                records_saved=0,
                symbols_processed=0
            )
        else:
            # Run synchronously
            result = crawl_manager.crawl_and_save(symbols, days)
            
            return CrawlResponse(
                status=result["status"],
                message=result["message"],
                records_saved=result["records_saved"],
                symbols_processed=result["symbols_processed"],
                date_range=result.get("date_range"),
                symbols=result.get("symbols")
            )
            
    except Exception as e:
        logger.error(f"❌ Crawl error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/crawl/summary", tags=["Data Crawling"])
async def get_crawl_summary():
    """Lấy thống kê dữ liệu đã crawl"""
    if not crawl_manager:
        raise HTTPException(status_code=500, detail="Crawl manager not initialized")
    
    try:
        summary = crawl_manager.get_crawl_summary()
        return summary
    except Exception as e:
        logger.error(f"❌ Get crawl summary error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# Processing endpoints
@app.post("/process", response_model=ProcessingResponse, tags=["Data Processing"])
async def process_stock_data(
    background_tasks: BackgroundTasks,
    symbols: Optional[List[str]] = Query(None, description="List mã chứng khoán"),
    days: Optional[int] = Query(None, description="Số ngày dữ liệu xử lý"),
    run_async: bool = Query(False, description="Chạy background task")
):
    """
    Xử lý dữ liệu thô thành clean data với features
    """
    if not processing_manager:
        raise HTTPException(status_code=500, detail="Processing manager not initialized")
    
    try:
        if run_async:
            # Run as background task
            background_tasks.add_task(processing_manager.process_raw_to_clean, symbols, days)
            return ProcessingResponse(
                status="accepted",
                message="Processing task started in background",
                records_processed=0,
                symbols_processed=0,
                features_created=0
            )
        else:
            # Run synchronously
            result = processing_manager.process_raw_to_clean(symbols, days)
            
            return ProcessingResponse(
                status=result["status"],
                message=result["message"],
                records_processed=result["records_processed"],
                symbols_processed=result["symbols_processed"],
                features_created=result.get("features_created", 0),
                date_range=result.get("date_range")
            )
            
    except Exception as e:
        logger.error(f"❌ Processing error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/process/summary", tags=["Data Processing"])
async def get_processing_summary():
    """Lấy thống kê dữ liệu đã xử lý"""
    if not processing_manager:
        raise HTTPException(status_code=500, detail="Processing manager not initialized")
    
    try:
        summary = processing_manager.get_processing_summary()
        return summary
    except Exception as e:
        logger.error(f"❌ Get processing summary error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# Prediction endpoints
@app.post("/predict", response_model=PredictionResponse, tags=["AI Prediction"])
async def predict_stock_prices(
    request: PredictionRequest,
    background_tasks: BackgroundTasks,
    run_async: bool = Query(False, description="Chạy background task")
):
    """
    Dự đoán giá chứng khoán sử dụng Gemini AI
    """
    if not prediction_manager:
        raise HTTPException(
            status_code=503, 
            detail="Prediction service unavailable. Please check GEMINI_API_KEY configuration."
        )
    
    try:
        if run_async:
            # Run as background task
            background_tasks.add_task(
                prediction_manager.predict_and_save,
                request.symbols,
                request.prediction_period,
                request.days_of_data
            )
            return PredictionResponse(
                status="accepted",
                message="Prediction task started in background",
                predictions_saved=0,
                symbols_processed=0,
                prediction_period=request.prediction_period
            )
        else:
            # Run synchronously
            result = prediction_manager.predict_and_save(
                symbols=request.symbols,
                prediction_period=request.prediction_period,
                days_of_data=request.days_of_data
            )
            
            return PredictionResponse(
                status=result["status"],
                message=result["message"],
                predictions_saved=result["predictions_saved"],
                symbols_processed=result["symbols_processed"],
                prediction_period=result["prediction_period"],
                summary_stats=result.get("summary_stats"),
                top_predictions=result.get("top_predictions")
            )
            
    except Exception as e:
        logger.error(f"❌ Prediction error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/predict/latest", tags=["AI Prediction"])
async def get_latest_predictions(
    symbol: Optional[str] = Query(None, description="Mã chứng khoán"),
    limit: int = Query(10, description="Số lượng predictions", ge=1, le=100)
):
    """Lấy các dự đoán gần nhất"""
    if not prediction_manager:
        raise HTTPException(status_code=503, detail="Prediction service unavailable")
    
    try:
        result = prediction_manager.get_latest_predictions(symbol=symbol, limit=limit)
        return result
    except Exception as e:
        logger.error(f"❌ Get latest predictions error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/predict/summary", tags=["AI Prediction"])
async def get_prediction_summary():
    """Lấy thống kê tổng quan về predictions"""
    if not prediction_manager:
        raise HTTPException(status_code=503, detail="Prediction service unavailable")
    
    try:
        summary = prediction_manager.get_prediction_summary()
        return summary
    except Exception as e:
        logger.error(f"❌ Get prediction summary error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/predict/single/{symbol}", tags=["AI Prediction"])
async def predict_single_stock(
    symbol: str,
    prediction_period: str = Query("1week", description="Kỳ hạn dự đoán", regex="^(1day|1week|1month)$")
):
    """Dự đoán cho một mã chứng khoán cụ thể"""
    if not prediction_manager:
        raise HTTPException(status_code=503, detail="Prediction service unavailable")
    
    try:
        result = prediction_manager.predict_single_symbol(symbol.upper(), prediction_period)
        return result
    except Exception as e:
        logger.error(f"❌ Single prediction error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# Data query endpoints
@app.get("/data/symbols", tags=["Data Query"])
async def get_available_symbols():
    """Lấy danh sách mã chứng khoán có sẵn"""
    if not db_manager:
        raise HTTPException(status_code=500, detail="Database manager not initialized")
    
    try:
        symbols = db_manager.get_available_symbols()
        return {
            "status": "success",
            "symbols": symbols,
            "count": len(symbols)
        }
    except Exception as e:
        logger.error(f"❌ Get symbols error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/data/clean/{symbol}", tags=["Data Query"])
async def get_clean_data(
    symbol: str,
    days: int = Query(30, description="Số ngày gần nhất", ge=1, le=365)
):
    """Lấy clean data cho một mã chứng khoán"""
    if not db_manager:
        raise HTTPException(status_code=500, detail="Database manager not initialized")
    
    try:
        clean_df = db_manager.get_clean_data(symbol=symbol.upper(), days=days)
        
        if clean_df.empty:
            raise HTTPException(status_code=404, detail=f"No clean data found for {symbol}")
        
        # Convert DataFrame to dict for JSON response
        data = clean_df.to_dict('records')
        
        return {
            "status": "success",
            "symbol": symbol.upper(),
            "records": len(data),
            "data": data
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"❌ Get clean data error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# Pipeline endpoints
@app.post("/pipeline/full", tags=["Pipeline"])
async def run_full_pipeline(
    background_tasks: BackgroundTasks,
    symbols: Optional[List[str]] = Query(None, description="List mã chứng khoán"),
    days: int = Query(30, description="Số ngày crawl", ge=1, le=365),
    prediction_period: str = Query("1week", description="Kỳ hạn dự đoán"),
    run_async: bool = Query(True, description="Chạy background task")
):
    """
    Chạy toàn bộ pipeline: Crawl → Process → Predict
    """
    if not all([crawl_manager, processing_manager]):
        raise HTTPException(status_code=500, detail="Pipeline managers not initialized")
    
    async def full_pipeline_task(symbols, days, prediction_period):
        """Background task cho full pipeline"""
        try:
            logger.info("🚀 Starting full pipeline...")
            
            # Step 1: Crawl data
            logger.info("📡 Step 1: Crawling data...")
            crawl_result = crawl_manager.crawl_and_save(symbols, days)
            
            if crawl_result["status"] != "success":
                logger.error(f"❌ Crawl failed: {crawl_result['message']}")
                return
            
            # Step 2: Process data
            logger.info("⚙️ Step 2: Processing data...")
            process_result = processing_manager.process_raw_to_clean(symbols)
            
            if process_result["status"] != "success":
                logger.error(f"❌ Processing failed: {process_result['message']}")
                return
            
            # Step 3: Predict (if available)
            if prediction_manager:
                logger.info("🔮 Step 3: Making predictions...")
                predict_result = prediction_manager.predict_and_save(
                    symbols=symbols,
                    prediction_period=prediction_period
                )
                
                if predict_result["status"] == "success":
                    logger.info("✅ Full pipeline completed successfully")
                else:
                    logger.error(f"❌ Prediction failed: {predict_result['message']}")
            else:
                logger.info("⚠️ Skipping prediction (no Gemini API key)")
            
            logger.info("🎉 Pipeline finished!")
            
        except Exception as e:
            logger.error(f"❌ Pipeline error: {e}")
    
    try:
        if run_async:
            # Run as background task
            background_tasks.add_task(full_pipeline_task, symbols, days, prediction_period)
            return {
                "status": "accepted",
                "message": "Full pipeline started in background",
                "estimated_time": "5-15 minutes"
            }
        else:
            # Run synchronously (not recommended for production)
            await full_pipeline_task(symbols, days, prediction_period)
            return {
                "status": "completed",
                "message": "Full pipeline completed successfully"
            }
            
    except Exception as e:
        logger.error(f"❌ Full pipeline error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# Error handlers
@app.exception_handler(HTTPException)
async def http_exception_handler(request, exc):
    """Custom HTTP exception handler"""
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "status": "error",
            "message": exc.detail,
            "timestamp": datetime.now().isoformat()
        }
    )


@app.exception_handler(500)
async def internal_server_error_handler(request, exc):
    """Handle internal server errors"""
    logger.error(f"Internal server error: {exc}")
    return JSONResponse(
        status_code=500,
        content={
            "status": "error",
            "message": "Internal server error",
            "timestamp": datetime.now().isoformat()
        }
    )


if __name__ == "__main__":
    import uvicorn
    
    # Run the API server
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info"
    )