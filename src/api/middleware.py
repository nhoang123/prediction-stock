"""
Middleware và utilities cho FastAPI
"""

from fastapi import Request, HTTPException
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import Response
import time
import logging
from typing import Dict, List
import json
from datetime import datetime, timedelta
import asyncio

logger = logging.getLogger(__name__)


class RateLimitMiddleware(BaseHTTPMiddleware):
    """
    Rate limiting middleware để giới hạn số requests per IP
    """
    
    def __init__(self, app, calls: int = 100, period: int = 3600):
        super().__init__(app)
        self.calls = calls  # Số calls tối đa
        self.period = period  # Trong khoảng thời gian (seconds)
        self.clients: Dict[str, List[float]] = {}
    
    async def dispatch(self, request: Request, call_next):
        # Get client IP
        client_ip = request.client.host
        
        # Get current time
        now = time.time()
        
        # Initialize client if not exists
        if client_ip not in self.clients:
            self.clients[client_ip] = []
        
        # Remove old requests outside the time window
        self.clients[client_ip] = [
            req_time for req_time in self.clients[client_ip]
            if now - req_time < self.period
        ]
        
        # Check rate limit
        if len(self.clients[client_ip]) >= self.calls:
            return JSONResponse(
                status_code=429,
                content={
                    "status": "error",
                    "message": f"Rate limit exceeded. Max {self.calls} requests per {self.period} seconds.",
                    "retry_after": self.period
                }
            )
        
        # Add current request
        self.clients[client_ip].append(now)
        
        # Process request
        response = await call_next(request)
        return response


class RequestLoggingMiddleware(BaseHTTPMiddleware):
    """
    Middleware để log tất cả requests
    """
    
    async def dispatch(self, request: Request, call_next):
        start_time = time.time()
        
        # Log incoming request
        logger.info(f"📥 {request.method} {request.url.path} - IP: {request.client.host}")
        
        # Process request
        response = await call_next(request)
        
        # Calculate processing time
        process_time = time.time() - start_time
        
        # Log response
        logger.info(f"📤 {request.method} {request.url.path} - Status: {response.status_code} - Time: {process_time:.2f}s")
        
        # Add processing time to response headers
        response.headers["X-Process-Time"] = str(process_time)
        
        return response


class CacheMiddleware(BaseHTTPMiddleware):
    """
    Simple in-memory cache middleware cho GET requests
    """
    
    def __init__(self, app, ttl: int = 300):
        super().__init__(app)
        self.ttl = ttl  # Time to live in seconds
        self.cache: Dict[str, Dict] = {}
    
    def _get_cache_key(self, request: Request) -> str:
        """Generate cache key từ request"""
        return f"{request.method}:{request.url.path}:{str(request.query_params)}"
    
    def _is_cacheable(self, request: Request) -> bool:
        """Check if request có thể cache được"""
        # Only cache GET requests to specific endpoints
        cacheable_paths = ["/data/symbols", "/crawl/summary", "/process/summary"]
        return (
            request.method == "GET" and 
            any(request.url.path.startswith(path) for path in cacheable_paths)
        )
    
    async def dispatch(self, request: Request, call_next):
        # Check if request is cacheable
        if not self._is_cacheable(request):
            return await call_next(request)
        
        cache_key = self._get_cache_key(request)
        now = time.time()
        
        # Check cache hit
        if cache_key in self.cache:
            cache_entry = self.cache[cache_key]
            if now - cache_entry["timestamp"] < self.ttl:
                logger.info(f"🎯 Cache HIT: {cache_key}")
                return JSONResponse(
                    content=cache_entry["content"],
                    headers={"X-Cache": "HIT"}
                )
        
        # Cache miss - process request
        response = await call_next(request)
        
        # Cache successful responses
        if response.status_code == 200:
            try:
                # Read response content
                response_body = b""
                async for chunk in response.body_iterator:
                    response_body += chunk
                
                content = json.loads(response_body.decode())
                
                # Store in cache
                self.cache[cache_key] = {
                    "content": content,
                    "timestamp": now
                }
                
                logger.info(f"💾 Cache MISS: {cache_key} - Cached")
                
                # Return response with cache header
                return JSONResponse(
                    content=content,
                    headers={"X-Cache": "MISS"}
                )
                
            except Exception as e:
                logger.warning(f"⚠️ Cache error: {e}")
        
        return response


class ErrorHandlerMiddleware(BaseHTTPMiddleware):
    """
    Global error handling middleware
    """
    
    async def dispatch(self, request: Request, call_next):
        try:
            response = await call_next(request)
            return response
        except HTTPException:
            # Re-raise HTTP exceptions to be handled by FastAPI
            raise
        except Exception as e:
            # Log unexpected errors
            logger.error(f"❌ Unexpected error in {request.method} {request.url.path}: {e}")
            
            # Return generic error response
            return JSONResponse(
                status_code=500,
                content={
                    "status": "error",
                    "message": "Internal server error",
                    "timestamp": datetime.now().isoformat()
                }
            )


class BackgroundTaskManager:
    """
    Manager cho background tasks
    """
    
    def __init__(self):
        self.tasks: Dict[str, Dict] = {}
        self.max_concurrent_tasks = 5
        self.running_tasks = 0
    
    def create_task_id(self) -> str:
        """Generate unique task ID"""
        return f"task_{int(time.time())}_{len(self.tasks)}"
    
    def add_task(self, task_type: str, task_func, *args, **kwargs) -> str:
        """
        Add background task
        Args:
            task_type: Type of task
            task_func: Function to execute
            *args, **kwargs: Arguments for function
        Returns:
            Task ID
        """
        if self.running_tasks >= self.max_concurrent_tasks:
            raise HTTPException(
                status_code=429,
                detail="Too many concurrent tasks. Please try again later."
            )
        
        task_id = self.create_task_id()
        
        # Create task info
        task_info = {
            "task_id": task_id,
            "task_type": task_type,
            "status": "pending",
            "created_at": datetime.now(),
            "started_at": None,
            "completed_at": None,
            "progress": 0.0,
            "result": None,
            "error": None
        }
        
        self.tasks[task_id] = task_info
        
        # Start task
        asyncio.create_task(self._execute_task(task_id, task_func, *args, **kwargs))
        
        return task_id
    
    async def _execute_task(self, task_id: str, task_func, *args, **kwargs):
        """Execute background task"""
        try:
            self.running_tasks += 1
            self.tasks[task_id]["status"] = "running"
            self.tasks[task_id]["started_at"] = datetime.now()
            
            logger.info(f"🚀 Starting background task: {task_id}")
            
            # Execute task
            result = await task_func(*args, **kwargs) if asyncio.iscoroutinefunction(task_func) else task_func(*args, **kwargs)
            
            # Update task status
            self.tasks[task_id]["status"] = "completed"
            self.tasks[task_id]["completed_at"] = datetime.now()
            self.tasks[task_id]["progress"] = 1.0
            self.tasks[task_id]["result"] = result
            
            logger.info(f"✅ Background task completed: {task_id}")
            
        except Exception as e:
            # Handle task error
            self.tasks[task_id]["status"] = "failed"
            self.tasks[task_id]["completed_at"] = datetime.now()
            self.tasks[task_id]["error"] = str(e)
            
            logger.error(f"❌ Background task failed: {task_id} - {e}")
            
        finally:
            self.running_tasks -= 1
    
    def get_task_status(self, task_id: str) -> Dict:
        """Get task status"""
        if task_id not in self.tasks:
            raise HTTPException(status_code=404, detail="Task not found")
        
        return self.tasks[task_id]
    
    def cleanup_old_tasks(self, max_age_hours: int = 24):
        """Clean up old completed tasks"""
        cutoff_time = datetime.now() - timedelta(hours=max_age_hours)
        
        old_tasks = [
            task_id for task_id, task_info in self.tasks.items()
            if task_info["created_at"] < cutoff_time and task_info["status"] in ["completed", "failed"]
        ]
        
        for task_id in old_tasks:
            del self.tasks[task_id]
        
        logger.info(f"🧹 Cleaned up {len(old_tasks)} old tasks")


class APIMetrics:
    """
    Simple metrics collector
    """
    
    def __init__(self):
        self.request_count = 0
        self.error_count = 0
        self.response_times: List[float] = []
        self.endpoint_stats: Dict[str, Dict] = {}
        self.reset_time = datetime.now()
    
    def record_request(self, endpoint: str, method: str, status_code: int, response_time: float):
        """Record request metrics"""
        self.request_count += 1
        
        if status_code >= 400:
            self.error_count += 1
        
        self.response_times.append(response_time)
        
        # Keep only last 1000 response times
        if len(self.response_times) > 1000:
            self.response_times = self.response_times[-1000:]
        
        # Update endpoint stats
        key = f"{method} {endpoint}"
        if key not in self.endpoint_stats:
            self.endpoint_stats[key] = {
                "count": 0,
                "errors": 0,
                "avg_response_time": 0.0
            }
        
        stats = self.endpoint_stats[key]
        stats["count"] += 1
        if status_code >= 400:
            stats["errors"] += 1
        
        # Update average response time
        stats["avg_response_time"] = (
            (stats["avg_response_time"] * (stats["count"] - 1) + response_time) / stats["count"]
        )
    
    def get_metrics(self) -> Dict:
        """Get current metrics"""
        avg_response_time = sum(self.response_times) / len(self.response_times) if self.response_times else 0
        error_rate = (self.error_count / self.request_count * 100) if self.request_count > 0 else 0
        
        return {
            "total_requests": self.request_count,
            "total_errors": self.error_count,
            "error_rate_percent": round(error_rate, 2),
            "avg_response_time_ms": round(avg_response_time * 1000, 2),
            "uptime_hours": round((datetime.now() - self.reset_time).total_seconds() / 3600, 2),
            "endpoint_stats": dict(list(self.endpoint_stats.items())[:10])  # Top 10 endpoints
        }
    
    def reset(self):
        """Reset metrics"""
        self.request_count = 0
        self.error_count = 0
        self.response_times = []
        self.endpoint_stats = {}
        self.reset_time = datetime.now()


# Global instances
task_manager = BackgroundTaskManager()
metrics = APIMetrics()


def get_task_manager() -> BackgroundTaskManager:
    """Dependency để lấy task manager"""
    return task_manager


def get_metrics() -> APIMetrics:
    """Dependency để lấy metrics"""
    return metrics


class MetricsMiddleware(BaseHTTPMiddleware):
    """
    Middleware để collect metrics
    """
    
    async def dispatch(self, request: Request, call_next):
        start_time = time.time()
        
        # Process request
        response = await call_next(request)
        
        # Calculate response time
        response_time = time.time() - start_time
        
        # Record metrics
        metrics.record_request(
            endpoint=request.url.path,
            method=request.method,
            status_code=response.status_code,
            response_time=response_time
        )
        
        return response


if __name__ == "__main__":
    # Test utilities
    print("🧪 Testing API utilities...")
    
    # Test task manager
    task_manager = BackgroundTaskManager()
    print(f"✅ Task manager initialized: {task_manager.max_concurrent_tasks} max tasks")
    
    # Test metrics
    metrics = APIMetrics()
    metrics.record_request("/test", "GET", 200, 0.1)
    print(f"✅ Metrics recorded: {metrics.get_metrics()}")
    
    print("🎉 API utilities test completed!")