"""
Test suite cho API module
"""

import pytest
import asyncio
from fastapi.testclient import TestClient
from unittest.mock import Mock, patch, AsyncMock
import json
from datetime import datetime, timedelta
import tempfile
import os

# Import các components cần test
from src.api.main import app
from src.api.middleware import BackgroundTaskManager, APIMetrics, CacheMiddleware
from src.api.auth import APIKeyAuth, JWTAuth, UserManager
from src.api.config import get_settings, validate_settings, TestSettings
from src.api.models import CrawlRequest, ProcessRequest, PredictRequest


class TestAPIConfiguration:
    """Test API configuration"""
    
    def test_test_settings(self):
        """Test test environment settings"""
        settings = TestSettings()
        
        assert settings.debug == True
        assert "test.db" in settings.database_url
        assert settings.log_level == "WARNING"
        assert settings.enable_cache == False
        assert settings.rate_limit_calls == 1000
    
    def test_settings_validation(self):
        """Test settings validation"""
        settings = TestSettings()
        warnings = validate_settings(settings)
        
        # Should have warnings about default JWT key
        assert len(warnings) > 0
        assert any("JWT_SECRET_KEY" in warning for warning in warnings)
    
    def test_environment_loading(self):
        """Test environment-based settings loading"""
        with patch.dict(os.environ, {"ENVIRONMENT": "test"}):
            settings = get_settings()
            assert isinstance(settings, TestSettings)


class TestAuthentication:
    """Test authentication components"""
    
    def setup_method(self):
        """Setup test data"""
        self.api_key_auth = APIKeyAuth()
        self.jwt_auth = JWTAuth()
        self.user_manager = UserManager()
    
    def test_api_key_validation(self):
        """Test API key validation"""
        # Test valid API key
        valid_key = "demo_key_123"
        result = self.api_key_auth.validate_api_key(valid_key)
        
        assert result is not None
        assert result["name"] == "Demo User"
        assert "read" in result["permissions"]
        assert "write" in result["permissions"]
        
        # Test invalid API key
        invalid_key = "invalid_key"
        result = self.api_key_auth.validate_api_key(invalid_key)
        assert result is None
    
    def test_api_key_generation(self):
        """Test API key generation"""
        api_key = self.api_key_auth.generate_api_key(
            name="Test User",
            permissions=["read"],
            rate_limit=500
        )
        
        assert api_key.startswith("sk_")
        assert len(api_key) > 20
        
        # Verify generated key works
        result = self.api_key_auth.validate_api_key(api_key)
        assert result["name"] == "Test User"
        assert result["permissions"] == ["read"]
        assert result["rate_limit"] == 500
    
    def test_jwt_token_creation(self):
        """Test JWT token creation and verification"""
        # Create access token
        data = {"sub": "testuser", "permissions": ["read"]}
        token = self.jwt_auth.create_access_token(data)
        
        assert isinstance(token, str)
        assert len(token) > 50
        
        # Verify token
        payload = self.jwt_auth.verify_token(token)
        assert payload["sub"] == "testuser"
        assert payload["type"] == "access"
        assert "exp" in payload
    
    def test_jwt_refresh_token(self):
        """Test JWT refresh token"""
        data = {"sub": "testuser"}
        refresh_token = self.jwt_auth.create_refresh_token(data)
        
        payload = self.jwt_auth.verify_token(refresh_token)
        assert payload["sub"] == "testuser"
        assert payload["type"] == "refresh"
    
    def test_user_authentication(self):
        """Test user authentication"""
        # Test valid credentials
        user = self.user_manager.authenticate_user("admin", "admin123")
        assert user is not None
        assert user.username == "admin"
        assert "admin" in user.permissions
        
        # Test invalid password
        user = self.user_manager.authenticate_user("admin", "wrongpassword")
        assert user is None
        
        # Test non-existent user
        user = self.user_manager.authenticate_user("nonexistent", "password")
        assert user is None
    
    def test_user_creation(self):
        """Test user creation"""
        user = self.user_manager.create_user(
            username="newuser",
            email="new@test.com",
            password="newpass123",
            permissions=["read"]
        )
        
        assert user.username == "newuser"
        assert user.email == "new@test.com"
        assert user.permissions == ["read"]
        
        # Verify user can authenticate
        auth_user = self.user_manager.authenticate_user("newuser", "newpass123")
        assert auth_user is not None
        assert auth_user.username == "newuser"


class TestMiddleware:
    """Test middleware components"""
    
    def setup_method(self):
        """Setup test data"""
        self.task_manager = BackgroundTaskManager()
        self.metrics = APIMetrics()
    
    def test_background_task_manager(self):
        """Test background task management"""
        # Test task creation
        def dummy_task(x, y):
            return x + y
        
        task_id = self.task_manager.add_task("test", dummy_task, 1, 2)
        
        assert task_id.startswith("task_")
        assert task_id in self.task_manager.tasks
        
        # Test task status
        task_status = self.task_manager.get_task_status(task_id)
        assert task_status["task_type"] == "test"
        assert task_status["status"] in ["pending", "running", "completed"]
    
    @pytest.mark.asyncio
    async def test_async_task_execution(self):
        """Test async task execution"""
        async def async_dummy_task(x, y):
            await asyncio.sleep(0.1)
            return x * y
        
        task_id = self.task_manager.add_task("async_test", async_dummy_task, 3, 4)
        
        # Wait for task completion
        await asyncio.sleep(0.2)
        
        task_status = self.task_manager.get_task_status(task_id)
        assert task_status["status"] == "completed"
        assert task_status["result"] == 12
    
    def test_metrics_collection(self):
        """Test metrics collection"""
        # Record some metrics
        self.metrics.record_request("/test", "GET", 200, 0.1)
        self.metrics.record_request("/test", "POST", 201, 0.2)
        self.metrics.record_request("/error", "GET", 500, 0.05)
        
        metrics_data = self.metrics.get_metrics()
        
        assert metrics_data["total_requests"] == 3
        assert metrics_data["total_errors"] == 1
        assert metrics_data["error_rate_percent"] == 33.33
        assert metrics_data["avg_response_time_ms"] > 0
        assert "endpoint_stats" in metrics_data
    
    def test_metrics_reset(self):
        """Test metrics reset"""
        # Record some data
        self.metrics.record_request("/test", "GET", 200, 0.1)
        assert self.metrics.request_count == 1
        
        # Reset metrics
        self.metrics.reset()
        assert self.metrics.request_count == 0
        assert len(self.metrics.response_times) == 0


class TestAPIEndpoints:
    """Test API endpoints"""
    
    def setup_method(self):
        """Setup test client"""
        self.client = TestClient(app)
    
    def test_health_endpoint(self):
        """Test health check endpoint"""
        response = self.client.get("/health")
        
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"
        assert "timestamp" in data
        assert "uptime" in data
        assert "version" in data
    
    def test_metrics_endpoint(self):
        """Test metrics endpoint"""
        response = self.client.get("/metrics")
        
        assert response.status_code == 200
        data = response.json()
        assert "total_requests" in data
        assert "total_errors" in data
        assert "error_rate_percent" in data
    
    @patch('src.crawl.VietStockCrawler')
    def test_crawl_endpoint(self, mock_crawler):
        """Test crawl endpoint"""
        # Mock crawler response
        mock_instance = Mock()
        mock_instance.crawl_stock.return_value = {
            "symbol": "VNM",
            "price": 85000,
            "change": 1000,
            "volume": 1000000
        }
        mock_crawler.return_value = mock_instance
        
        # Test crawl request
        response = self.client.post(
            "/crawl",
            json={
                "symbols": ["VNM"],
                "start_date": "2024-01-01",
                "end_date": "2024-01-31"
            }
        )
        
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "success"
        assert "crawled_count" in data
    
    def test_crawl_validation(self):
        """Test crawl request validation"""
        # Test invalid request
        response = self.client.post(
            "/crawl",
            json={
                "symbols": [],  # Empty symbols
                "start_date": "invalid-date"
            }
        )
        
        assert response.status_code == 422  # Validation error
    
    @patch('src.processing.StockDataProcessor')
    def test_process_endpoint(self, mock_processor):
        """Test process endpoint"""
        # Mock processor response
        mock_instance = Mock()
        mock_instance.process_stocks.return_value = {
            "processed_count": 10,
            "technical_indicators": ["sma_5", "rsi_14"]
        }
        mock_processor.return_value = mock_instance
        
        response = self.client.post(
            "/process",
            json={
                "symbols": ["VNM"],
                "indicators": ["sma_5", "rsi_14"]
            }
        )
        
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "success"
    
    @patch('src.prediction.GeminiStockPredictor')
    def test_predict_endpoint(self, mock_predictor):
        """Test predict endpoint"""
        # Mock predictor response
        mock_instance = Mock()
        mock_instance.predict_stock.return_value = {
            "symbol": "VNM",
            "predictions": [
                {"date": "2024-02-01", "price": 86000, "confidence": 0.8}
            ]
        }
        mock_predictor.return_value = mock_instance
        
        response = self.client.post(
            "/predict",
            json={
                "symbols": ["VNM"],
                "days": 5
            }
        )
        
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "success"
        assert "predictions" in data
    
    def test_data_endpoints(self):
        """Test data retrieval endpoints"""
        # Test symbols endpoint
        response = self.client.get("/data/symbols")
        assert response.status_code == 200
        
        # Test stock data endpoint (might be empty but should not error)
        response = self.client.get("/data/stocks/VNM")
        # Could be 200 or 404 depending on data availability
        assert response.status_code in [200, 404]
    
    def test_authentication_required_endpoints(self):
        """Test endpoints that require authentication"""
        # Test without authentication
        response = self.client.delete("/data/stocks/VNM")
        assert response.status_code == 401
        
        # Test with invalid API key
        headers = {"Authorization": "Bearer invalid_key"}
        response = self.client.delete("/data/stocks/VNM", headers=headers)
        assert response.status_code == 401


class TestModels:
    """Test Pydantic models"""
    
    def test_crawl_request_validation(self):
        """Test CrawlRequest validation"""
        # Valid request
        request = CrawlRequest(
            symbols=["VNM", "VIC"],
            start_date="2024-01-01",
            end_date="2024-01-31"
        )
        
        assert len(request.symbols) == 2
        assert request.symbols[0] == "VNM"
        
        # Test validation errors
        with pytest.raises(ValueError):
            CrawlRequest(
                symbols=[],  # Empty list should fail
                start_date="2024-01-01",
                end_date="2024-01-31"
            )
    
    def test_process_request_validation(self):
        """Test ProcessRequest validation"""
        request = ProcessRequest(
            symbols=["VNM"],
            indicators=["sma_5", "rsi_14"]
        )
        
        assert request.symbols == ["VNM"]
        assert len(request.indicators) == 2
    
    def test_predict_request_validation(self):
        """Test PredictRequest validation"""
        request = PredictRequest(
            symbols=["VNM"],
            days=5
        )
        
        assert request.days == 5
        
        # Test days range validation
        with pytest.raises(ValueError):
            PredictRequest(
                symbols=["VNM"],
                days=50  # Should be max 30
            )


class TestIntegration:
    """Integration tests"""
    
    def setup_method(self):
        """Setup integration test environment"""
        self.client = TestClient(app)
        
        # Create temporary database
        self.temp_db = tempfile.NamedTemporaryFile(delete=False, suffix=".db")
        self.temp_db.close()
        
        # Patch database URL
        self.db_patcher = patch('src.database.get_database_url')
        mock_db_url = self.db_patcher.start()
        mock_db_url.return_value = f"sqlite:///{self.temp_db.name}"
    
    def teardown_method(self):
        """Cleanup integration test environment"""
        self.db_patcher.stop()
        os.unlink(self.temp_db.name)
    
    @patch('src.crawl.VietStockCrawler')
    @patch('src.processing.StockDataProcessor')
    def test_full_pipeline(self, mock_processor, mock_crawler):
        """Test full pipeline: crawl -> process -> predict"""
        # Mock responses
        mock_crawler_instance = Mock()
        mock_crawler_instance.crawl_stock.return_value = {"symbol": "VNM", "price": 85000}
        mock_crawler.return_value = mock_crawler_instance
        
        mock_processor_instance = Mock()
        mock_processor_instance.process_stocks.return_value = {"processed_count": 1}
        mock_processor.return_value = mock_processor_instance
        
        # Step 1: Crawl
        crawl_response = self.client.post(
            "/crawl",
            json={
                "symbols": ["VNM"],
                "start_date": "2024-01-01",
                "end_date": "2024-01-31"
            }
        )
        assert crawl_response.status_code == 200
        
        # Step 2: Process
        process_response = self.client.post(
            "/process",
            json={
                "symbols": ["VNM"],
                "indicators": ["sma_5"]
            }
        )
        assert process_response.status_code == 200
        
        # Step 3: Pipeline endpoint
        pipeline_response = self.client.post(
            "/pipeline",
            json={
                "symbols": ["VNM"],
                "start_date": "2024-01-01",
                "end_date": "2024-01-31",
                "indicators": ["sma_5"],
                "prediction_days": 5
            }
        )
        assert pipeline_response.status_code == 200


if __name__ == "__main__":
    # Run tests
    print("🧪 Running API tests...")
    
    # Run with pytest
    pytest.main([
        __file__,
        "-v",  # Verbose output
        "--tb=short",  # Short traceback format
        "--durations=10"  # Show 10 slowest tests
    ])
    
    print("🎉 API tests completed!")