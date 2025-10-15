"""
Authentication và authorization cho API
"""

import jwt
from datetime import datetime, timedelta
from fastapi import HTTPException, Depends, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from passlib.context import CryptContext
from typing import Optional, Dict, List
import os
import logging
from functools import wraps
import hashlib
import secrets

logger = logging.getLogger(__name__)

# Security configuration
SECRET_KEY = os.getenv("JWT_SECRET_KEY", "your-secret-key-change-this-in-production")
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 30
REFRESH_TOKEN_EXPIRE_DAYS = 7

# Password hashing
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

# Bearer token scheme
security = HTTPBearer(auto_error=False)


class APIKeyAuth:
    """
    Simple API Key authentication
    """
    
    def __init__(self):
        # Hardcoded API keys for demo - use database in production
        self.api_keys = {
            "demo_key_123": {
                "name": "Demo User",
                "permissions": ["read", "write"],
                "rate_limit": 1000,
                "created_at": datetime.now()
            },
            "readonly_key_456": {
                "name": "Read Only User", 
                "permissions": ["read"],
                "rate_limit": 500,
                "created_at": datetime.now()
            }
        }
    
    def validate_api_key(self, api_key: str) -> Optional[Dict]:
        """Validate API key"""
        return self.api_keys.get(api_key)
    
    def generate_api_key(self, name: str, permissions: List[str], rate_limit: int = 1000) -> str:
        """Generate new API key"""
        api_key = f"sk_{secrets.token_urlsafe(32)}"
        
        self.api_keys[api_key] = {
            "name": name,
            "permissions": permissions,
            "rate_limit": rate_limit,
            "created_at": datetime.now()
        }
        
        return api_key


class JWTAuth:
    """
    JWT Token authentication
    """
    
    @staticmethod
    def create_access_token(data: dict, expires_delta: Optional[timedelta] = None):
        """Create JWT access token"""
        to_encode = data.copy()
        
        if expires_delta:
            expire = datetime.utcnow() + expires_delta
        else:
            expire = datetime.utcnow() + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
        
        to_encode.update({"exp": expire, "type": "access"})
        encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
        
        return encoded_jwt
    
    @staticmethod
    def create_refresh_token(data: dict):
        """Create JWT refresh token"""
        to_encode = data.copy()
        expire = datetime.utcnow() + timedelta(days=REFRESH_TOKEN_EXPIRE_DAYS)
        
        to_encode.update({"exp": expire, "type": "refresh"})
        encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
        
        return encoded_jwt
    
    @staticmethod
    def verify_token(token: str) -> Dict:
        """Verify and decode JWT token"""
        try:
            payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
            return payload
        except jwt.ExpiredSignatureError:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Token has expired"
            )
        except jwt.JWTError:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid token"
            )


class User:
    """
    Simple user model
    """
    
    def __init__(self, username: str, email: str, hashed_password: str, 
                 permissions: List[str] = None, is_active: bool = True):
        self.username = username
        self.email = email
        self.hashed_password = hashed_password
        self.permissions = permissions or ["read"]
        self.is_active = is_active
        self.created_at = datetime.now()


class UserManager:
    """
    Simple user management - use database in production
    """
    
    def __init__(self):
        # Demo users
        self.users = {
            "admin": User(
                username="admin",
                email="admin@example.com",
                hashed_password=pwd_context.hash("admin123"),
                permissions=["read", "write", "admin"],
                is_active=True
            ),
            "user": User(
                username="user",
                email="user@example.com", 
                hashed_password=pwd_context.hash("user123"),
                permissions=["read"],
                is_active=True
            )
        }
    
    def get_user(self, username: str) -> Optional[User]:
        """Get user by username"""
        return self.users.get(username)
    
    def verify_password(self, plain_password: str, hashed_password: str) -> bool:
        """Verify password"""
        return pwd_context.verify(plain_password, hashed_password)
    
    def authenticate_user(self, username: str, password: str) -> Optional[User]:
        """Authenticate user"""
        user = self.get_user(username)
        if not user:
            return None
        if not self.verify_password(password, user.hashed_password):
            return None
        if not user.is_active:
            return None
        return user
    
    def create_user(self, username: str, email: str, password: str, 
                   permissions: List[str] = None) -> User:
        """Create new user"""
        if username in self.users:
            raise ValueError("Username already exists")
        
        hashed_password = pwd_context.hash(password)
        user = User(username, email, hashed_password, permissions)
        self.users[username] = user
        
        return user


# Global instances
api_key_auth = APIKeyAuth()
jwt_auth = JWTAuth()
user_manager = UserManager()


# Dependencies
async def get_api_key(credentials: Optional[HTTPAuthorizationCredentials] = Depends(security)):
    """
    Dependency để xác thực API key
    """
    if not credentials:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="API key required"
        )
    
    # Check if it's API key format
    if credentials.credentials.startswith("sk_"):
        api_key_info = api_key_auth.validate_api_key(credentials.credentials)
        if not api_key_info:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid API key"
            )
        return api_key_info
    
    raise HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Invalid authentication format"
    )


async def get_current_user(credentials: Optional[HTTPAuthorizationCredentials] = Depends(security)):
    """
    Dependency để lấy current user từ JWT token
    """
    if not credentials:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required"
        )
    
    # Check if it's JWT token
    if not credentials.credentials.startswith("sk_"):
        try:
            payload = jwt_auth.verify_token(credentials.credentials)
            username = payload.get("sub")
            
            if username is None:
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="Invalid token"
                )
            
            user = user_manager.get_user(username)
            if user is None:
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="User not found"
                )
            
            return user
            
        except HTTPException:
            raise
        except Exception as e:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid token"
            )
    
    raise HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Invalid authentication format"
    )


async def get_optional_user(credentials: Optional[HTTPAuthorizationCredentials] = Depends(security)):
    """
    Optional authentication - return None if no auth provided
    """
    if not credentials:
        return None
    
    try:
        return await get_current_user(credentials)
    except HTTPException:
        return None


def require_permission(permission: str):
    """
    Decorator để require specific permission
    """
    def decorator(func):
        @wraps(func)
        async def wrapper(*args, **kwargs):
            # Get user or api key info from kwargs
            auth_info = None
            
            # Check for user (JWT auth)
            if 'current_user' in kwargs:
                user = kwargs['current_user']
                if user and hasattr(user, 'permissions'):
                    auth_info = {"permissions": user.permissions}
            
            # Check for API key
            elif 'api_key_info' in kwargs:
                auth_info = kwargs['api_key_info']
            
            if not auth_info or permission not in auth_info.get("permissions", []):
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail=f"Permission '{permission}' required"
                )
            
            return await func(*args, **kwargs)
        return wrapper
    return decorator


# Rate limiting per user/API key
class AuthRateLimit:
    """
    Rate limiting based on authentication
    """
    
    def __init__(self):
        self.usage: Dict[str, List[float]] = {}
    
    def check_rate_limit(self, identifier: str, limit: int, window: int = 3600) -> bool:
        """
        Check if user/API key is within rate limit
        Args:
            identifier: User ID or API key
            limit: Max requests per window
            window: Time window in seconds (default 1 hour)
        """
        import time
        
        now = time.time()
        
        if identifier not in self.usage:
            self.usage[identifier] = []
        
        # Clean old requests
        self.usage[identifier] = [
            req_time for req_time in self.usage[identifier]
            if now - req_time < window
        ]
        
        # Check limit
        if len(self.usage[identifier]) >= limit:
            return False
        
        # Record current request
        self.usage[identifier].append(now)
        return True


auth_rate_limit = AuthRateLimit()


async def check_auth_rate_limit(
    api_key_info: Optional[Dict] = Depends(get_api_key)
):
    """
    Dependency để check rate limit based on authentication
    """
    if api_key_info:
        identifier = f"api_key_{hash(str(api_key_info))}"
        limit = api_key_info.get("rate_limit", 1000)
        
        if not auth_rate_limit.check_rate_limit(identifier, limit):
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail=f"Rate limit exceeded. Max {limit} requests per hour."
            )
    
    return api_key_info


# Security headers middleware
def add_security_headers(response):
    """Add security headers to response"""
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["X-XSS-Protection"] = "1; mode=block"
    response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
    return response


if __name__ == "__main__":
    # Test authentication
    print("🧪 Testing authentication...")
    
    # Test API key
    api_key = api_key_auth.generate_api_key("Test User", ["read", "write"])
    print(f"✅ Generated API key: {api_key[:20]}...")
    
    # Test user authentication
    user = user_manager.authenticate_user("admin", "admin123")
    print(f"✅ Authenticated user: {user.username if user else 'None'}")
    
    # Test JWT token
    token = jwt_auth.create_access_token({"sub": "admin"})
    payload = jwt_auth.verify_token(token)
    print(f"✅ JWT token verified: {payload.get('sub')}")
    
    print("🎉 Authentication test completed!")