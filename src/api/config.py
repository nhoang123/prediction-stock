"""
Configuration management cho API
"""

import os
from typing import List, Optional
from pydantic import BaseSettings, validator
from functools import lru_cache
import logging

class APISettings(BaseSettings):
    """
    API Configuration settings
    """
    
    # API Basic Settings
    api_title: str = "Vietnamese Stock Analysis API"
    api_description: str = "REST API for Vietnamese Stock Market Analysis with AI Prediction"
    api_version: str = "1.0.0"
    api_prefix: str = "/api/v1"
    
    # Server Settings
    host: str = "0.0.0.0"
    port: int = 8000
    debug: bool = False
    reload: bool = False
    workers: int = 1
    
    # Database Settings
    database_url: str = "sqlite:///./data/vietnamese_stocks.db"
    database_echo: bool = False
    
    # CORS Settings
    allowed_origins: List[str] = ["*"]
    allowed_methods: List[str] = ["*"]
    allowed_headers: List[str] = ["*"]
    allow_credentials: bool = True
    
    # Authentication Settings
    jwt_secret_key: str = "your-secret-key-change-this-in-production"
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 30
    refresh_token_expire_days: int = 7
    
    # Rate Limiting
    rate_limit_calls: int = 100
    rate_limit_period: int = 3600  # seconds
    
    # Cache Settings
    cache_ttl: int = 300  # 5 minutes
    enable_cache: bool = True
    
    # Background Tasks
    max_concurrent_tasks: int = 5
    task_cleanup_hours: int = 24
    
    # External APIs
    gemini_api_key: Optional[str] = None
    vietstock_api_key: Optional[str] = None
    
    # Crawling Settings
    crawl_delay: float = 1.0
    crawl_timeout: int = 30
    crawl_retries: int = 3
    
    # Processing Settings
    technical_indicators: List[str] = [
        "sma_5", "sma_10", "sma_20", "sma_50", "sma_200",
        "ema_12", "ema_26", "ema_50",
        "rsi_14", "macd", "macd_signal", "macd_histogram",
        "bb_upper", "bb_middle", "bb_lower", "bb_width",
        "volume_sma", "price_change", "volume_change"
    ]
    
    # Prediction Settings
    prediction_days: int = 5
    prediction_confidence_threshold: float = 0.7
    
    # Logging Settings
    log_level: str = "INFO"
    log_format: str = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
    log_file: Optional[str] = "logs/api.log"
    
    # Security Settings
    enable_https: bool = False
    ssl_certfile: Optional[str] = None
    ssl_keyfile: Optional[str] = None
    
    # Metrics Settings
    enable_metrics: bool = True
    metrics_endpoint: str = "/metrics"
    
    @validator("allowed_origins", pre=True)
    def parse_cors_origins(cls, v):
        if isinstance(v, str):
            return [origin.strip() for origin in v.split(",")]
        return v
    
    @validator("technical_indicators", pre=True) 
    def parse_indicators(cls, v):
        if isinstance(v, str):
            return [indicator.strip() for indicator in v.split(",")]
        return v
    
    @validator("gemini_api_key")
    def validate_gemini_key(cls, v):
        if not v:
            logging.warning("⚠️ GEMINI_API_KEY not set - prediction features will be disabled")
        return v
    
    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        case_sensitive = False
        # Map environment variables
        fields = {
            "jwt_secret_key": {"env": "JWT_SECRET_KEY"},
            "gemini_api_key": {"env": "GEMINI_API_KEY"},
            "vietstock_api_key": {"env": "VIETSTOCK_API_KEY"},
            "database_url": {"env": "DATABASE_URL"},
            "allowed_origins": {"env": "ALLOWED_ORIGINS"},
            "log_level": {"env": "LOG_LEVEL"},
        }


class DevelopmentSettings(APISettings):
    """Development environment settings"""
    debug: bool = True
    reload: bool = True
    log_level: str = "DEBUG" 
    database_echo: bool = True
    enable_cache: bool = False


class ProductionSettings(APISettings):
    """Production environment settings"""
    debug: bool = False
    reload: bool = False
    workers: int = 4
    log_level: str = "INFO"
    database_echo: bool = False
    enable_cache: bool = True
    enable_https: bool = True
    
    # Stricter rate limiting in production
    rate_limit_calls: int = 50
    
    # More secure CORS in production
    allowed_origins: List[str] = []  # Should be set via env var
    allow_credentials: bool = True


class TestSettings(APISettings):
    """Test environment settings"""
    debug: bool = True
    database_url: str = "sqlite:///./test.db"
    database_echo: bool = False
    log_level: str = "WARNING"
    enable_cache: bool = False
    rate_limit_calls: int = 1000  # High limit for testing


@lru_cache()
def get_settings() -> APISettings:
    """
    Get settings based on environment
    Cached for performance
    """
    env = os.getenv("ENVIRONMENT", "development").lower()
    
    if env == "production":
        return ProductionSettings()
    elif env == "test":
        return TestSettings()
    else:
        return DevelopmentSettings()


def setup_logging(settings: APISettings):
    """Setup logging configuration"""
    import logging.config
    
    # Create logs directory if it doesn't exist
    if settings.log_file:
        os.makedirs(os.path.dirname(settings.log_file), exist_ok=True)
    
    logging_config = {
        "version": 1,
        "disable_existing_loggers": False,
        "formatters": {
            "default": {
                "format": settings.log_format,
                "datefmt": "%Y-%m-%d %H:%M:%S"
            },
            "detailed": {
                "format": "%(asctime)s - %(name)s - %(levelname)s - %(module)s - %(funcName)s - %(message)s",
                "datefmt": "%Y-%m-%d %H:%M:%S"
            }
        },
        "handlers": {
            "console": {
                "class": "logging.StreamHandler",
                "level": settings.log_level,
                "formatter": "default",
                "stream": "ext://sys.stdout"
            }
        },
        "loggers": {
            "": {  # Root logger
                "level": settings.log_level,
                "handlers": ["console"],
                "propagate": False
            },
            "uvicorn": {
                "level": "INFO",
                "handlers": ["console"],
                "propagate": False
            },
            "fastapi": {
                "level": "INFO", 
                "handlers": ["console"],
                "propagate": False
            }
        }
    }
    
    # Add file handler if log file is specified
    if settings.log_file:
        logging_config["handlers"]["file"] = {
            "class": "logging.handlers.RotatingFileHandler",
            "level": settings.log_level,
            "formatter": "detailed",
            "filename": settings.log_file,
            "maxBytes": 10485760,  # 10MB
            "backupCount": 5
        }
        
        # Add file handler to all loggers
        for logger_config in logging_config["loggers"].values():
            logger_config["handlers"].append("file")
    
    logging.config.dictConfig(logging_config)


def validate_settings(settings: APISettings) -> List[str]:
    """
    Validate settings and return list of warnings/errors
    """
    warnings = []
    
    # Check required API keys
    if not settings.gemini_api_key:
        warnings.append("GEMINI_API_KEY not set - prediction features will be disabled")
    
    # Check security settings
    if settings.jwt_secret_key == "your-secret-key-change-this-in-production":
        warnings.append("JWT_SECRET_KEY is using default value - change this in production!")
    
    # Check CORS settings
    if "*" in settings.allowed_origins and not settings.debug:
        warnings.append("CORS is set to allow all origins - restrict this in production!")
    
    # Check HTTPS settings
    if not settings.enable_https and not settings.debug:
        warnings.append("HTTPS is disabled - enable this in production!")
    
    # Check database URL
    if "sqlite" in settings.database_url and not settings.debug:
        warnings.append("Using SQLite in production - consider PostgreSQL for better performance")
    
    return warnings


if __name__ == "__main__":
    # Test configuration
    print("🧪 Testing API configuration...")
    
    # Test different environments
    for env in ["development", "production", "test"]:
        os.environ["ENVIRONMENT"] = env
        
        # Clear cache
        get_settings.cache_clear()
        
        settings = get_settings()
        print(f"✅ {env.title()} settings loaded:")
        print(f"   - Debug: {settings.debug}")
        print(f"   - Database: {settings.database_url}")
        print(f"   - Log level: {settings.log_level}")
        
        # Validate settings
        warnings = validate_settings(settings)
        if warnings:
            print(f"   ⚠️ Warnings: {len(warnings)}")
            for warning in warnings:
                print(f"     - {warning}")
        else:
            print("   ✅ No warnings")
    
    print("🎉 Configuration test completed!")