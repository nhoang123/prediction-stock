"""
FastAPI API module - REST API cho Vietnamese Stock Analysis
"""

from .main import app
from .models import *
from .middleware import (
    RateLimitMiddleware,
    RequestLoggingMiddleware, 
    CacheMiddleware,
    ErrorHandlerMiddleware,
    BackgroundTaskManager,
    APIMetrics,
    task_manager,
    metrics,
    get_task_manager,
    get_metrics
)
from .auth import (
    APIKeyAuth,
    JWTAuth,
    User,
    UserManager,
    api_key_auth,
    jwt_auth,
    user_manager,
    get_api_key,
    get_current_user,
    get_optional_user,
    require_permission,
    check_auth_rate_limit
)

__all__ = [
    # Main app
    "app",
    
    # Models
    "CrawlRequest",
    "CrawlResponse", 
    "ProcessRequest",
    "ProcessResponse",
    "PredictRequest",
    "PredictResponse",
    "SymbolsResponse",
    "StockDataResponse",
    "HealthResponse",
    "ErrorResponse",
    "TaskResponse",
    "MetricsResponse",
    "AuthRequest",
    "AuthResponse",
    "UserResponse",
    
    # Middleware
    "RateLimitMiddleware",
    "RequestLoggingMiddleware",
    "CacheMiddleware", 
    "ErrorHandlerMiddleware",
    "BackgroundTaskManager",
    "APIMetrics",
    "task_manager",
    "metrics",
    "get_task_manager",
    "get_metrics",
    
    # Authentication
    "APIKeyAuth",
    "JWTAuth",
    "User",
    "UserManager",
    "api_key_auth",
    "jwt_auth", 
    "user_manager",
    "get_api_key",
    "get_current_user",
    "get_optional_user",
    "require_permission",
    "check_auth_rate_limit"
]

# Version info
__version__ = "1.0.0"
__author__ = "Vietnamese Stock Analysis Team"
__description__ = "REST API for Vietnamese Stock Market Analysis with AI Prediction"