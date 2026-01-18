"""
Security utilities and middleware for the Financial Document Analyzer
"""
import os
import time
import hashlib
import secrets
from typing import Dict, Optional, List
from datetime import datetime, timedelta
from collections import defaultdict, deque
import asyncio
import logging

from fastapi import Request, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import Response
import redis.asyncio as redis

logger = logging.getLogger(__name__)

# Rate limiting configuration
RATE_LIMIT_WINDOW = 60  # seconds
RATE_LIMIT_MAX_REQUESTS = 100  # requests per window
RATE_LIMIT_STRICT_WINDOW = 300  # seconds for strict endpoints
RATE_LIMIT_STRICT_MAX_REQUESTS = 10  # requests per strict window

# File upload security
ALLOWED_FILE_TYPES = [
    'application/pdf',
    'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',  # .xlsx
    'application/vnd.ms-excel',  # .xls
    'text/csv',  # .csv
    'application/vnd.openxmlformats-officedocument.wordprocessingml.document',  # .docx
    'application/msword',  # .doc
    'text/plain',  # .txt
    'application/rtf'  # .rtf
]
MAX_FILE_SIZE = 100 * 1024 * 1024  # 100MB
MAX_FILENAME_LENGTH = 255
DANGEROUS_EXTENSIONS = ['.exe', '.bat', '.cmd', '.com', '.pif', '.scr', '.vbs', '.js', '.jar']

# Input validation
MAX_QUERY_LENGTH = 5000  # Reduced from 10000 for better performance
MIN_QUERY_LENGTH = 10    # Minimum meaningful query length
MAX_USERNAME_LENGTH = 50
MAX_EMAIL_LENGTH = 255
MIN_PASSWORD_LENGTH = 8
MAX_PASSWORD_LENGTH = 128
MAX_ANALYSIS_TYPE_LENGTH = 50

class RateLimiter:
    """In-memory rate limiter with Redis support"""
    
    def __init__(self, redis_url: Optional[str] = None):
        self.redis_url = redis_url
        self.redis_client = None
        self.memory_store: Dict[str, deque] = defaultdict(lambda: deque())
        
    async def initialize(self):
        """Initialize Redis connection if available"""
        if self.redis_url:
            try:
                self.redis_client = redis.from_url(self.redis_url)
                await self.redis_client.ping()
                logger.info("Redis rate limiter initialized")
            except Exception as e:
                logger.warning(f"Failed to connect to Redis: {e}. Using in-memory rate limiting.")
                self.redis_client = None
    
    async def is_allowed(self, key: str, max_requests: int, window: int) -> bool:
        """Check if request is allowed based on rate limit"""
        if self.redis_client:
            return await self._redis_check(key, max_requests, window)
        else:
            return self._memory_check(key, max_requests, window)
    
    async def _redis_check(self, key: str, max_requests: int, window: int) -> bool:
        """Redis-based rate limiting"""
        try:
            current_time = int(time.time())
            pipe = self.redis_client.pipeline()
            
            # Remove expired entries
            pipe.zremrangebyscore(key, 0, current_time - window)
            
            # Count current requests
            pipe.zcard(key)
            
            # Add current request
            pipe.zadd(key, {str(current_time): current_time})
            
            # Set expiration
            pipe.expire(key, window)
            
            results = await pipe.execute()
            current_requests = results[1]
            
            return current_requests < max_requests
            
        except Exception as e:
            logger.error(f"Redis rate limiting error: {e}")
            return True  # Allow request if Redis fails
    
    def _memory_check(self, key: str, max_requests: int, window: int) -> bool:
        """In-memory rate limiting"""
        current_time = time.time()
        request_times = self.memory_store[key]
        
        # Remove expired entries
        while request_times and request_times[0] < current_time - window:
            request_times.popleft()
        
        # Check if under limit
        if len(request_times) >= max_requests:
            return False
        
        # Add current request
        request_times.append(current_time)
        return True

class SecurityMiddleware(BaseHTTPMiddleware):
    """Security middleware for request validation and rate limiting"""
    
    def __init__(self, app, rate_limiter: RateLimiter):
        super().__init__(app)
        self.rate_limiter = rate_limiter
        
    async def dispatch(self, request: Request, call_next):
        # Get client IP
        client_ip = self._get_client_ip(request)
        
        # Rate limiting
        if not await self._check_rate_limit(request, client_ip):
            return Response(
                content="Rate limit exceeded",
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                headers={"Retry-After": "60"}
            )
        
        # Security headers
        response = await call_next(request)
        self._add_security_headers(response)
        
        return response
    
    def _get_client_ip(self, request: Request) -> str:
        """Extract client IP address"""
        # Check for forwarded headers
        forwarded_for = request.headers.get("X-Forwarded-For")
        if forwarded_for:
            return forwarded_for.split(",")[0].strip()
        
        real_ip = request.headers.get("X-Real-IP")
        if real_ip:
            return real_ip
        
        return request.client.host if request.client else "unknown"
    
    async def _check_rate_limit(self, request: Request, client_ip: str) -> bool:
        """Check rate limit for request"""
        # Different limits for different endpoints
        if request.url.path.startswith("/analyze"):
            max_requests = RATE_LIMIT_STRICT_MAX_REQUESTS
            window = RATE_LIMIT_STRICT_WINDOW
        else:
            max_requests = RATE_LIMIT_MAX_REQUESTS
            window = RATE_LIMIT_WINDOW
        
        # Use IP + endpoint as key
        key = f"rate_limit:{client_ip}:{request.url.path}"
        
        return await self.rate_limiter.is_allowed(key, max_requests, window)
    
    def _add_security_headers(self, response: Response):
        """Add security headers to response"""
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["X-XSS-Protection"] = "1; mode=block"
        response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        response.headers["Content-Security-Policy"] = "default-src 'self'"

class FileUploadSecurity:
    """File upload security utilities"""
    
    @staticmethod
    def validate_file_type(filename: str, content_type: str) -> bool:
        """Validate file type"""
        if not filename or not content_type:
            return False
        
        # Check content type
        if content_type not in ALLOWED_FILE_TYPES:
            return False
        
        # Check file extension
        file_ext = os.path.splitext(filename.lower())[1]
        if file_ext in DANGEROUS_EXTENSIONS:
            return False
        
        # Check if it's a supported file extension
        supported_extensions = ['.pdf', '.xlsx', '.xls', '.csv', '.docx', '.doc', '.txt', '.rtf']
        if file_ext not in supported_extensions:
            return False
        
        # Check filename length
        if len(filename) > MAX_FILENAME_LENGTH:
            return False
        
        # Check for suspicious filename patterns
        suspicious_patterns = ['..', '/', '\\', ':', '*', '?', '"', '<', '>', '|']
        for pattern in suspicious_patterns:
            if pattern in filename:
                return False
        
        return True
    
    @staticmethod
    def validate_file_size(file_size: int) -> bool:
        """Validate file size"""
        return 0 < file_size <= MAX_FILE_SIZE
    
    @staticmethod
    def sanitize_filename(filename: str) -> str:
        """Sanitize filename for security"""
        # Remove path components
        filename = os.path.basename(filename)
        
        # Remove dangerous characters
        dangerous_chars = ['..', '/', '\\', ':', '*', '?', '"', '<', '>', '|']
        for char in dangerous_chars:
            filename = filename.replace(char, '_')
        
        # Limit length
        if len(filename) > MAX_FILENAME_LENGTH:
            name, ext = os.path.splitext(filename)
            filename = name[:MAX_FILENAME_LENGTH - len(ext)] + ext
        
        return filename
    
    @staticmethod
    def generate_secure_filename(original_filename: str) -> str:
        """Generate a secure filename"""
        # Get file extension
        _, ext = os.path.splitext(original_filename)
        
        # Generate random filename
        random_part = secrets.token_urlsafe(16)
        timestamp = int(time.time())
        
        return f"{timestamp}_{random_part}{ext}"
    
    @staticmethod
    def validate_file(file) -> bool:
        """Comprehensive file validation combining type and size checks"""
        if not file or not hasattr(file, 'filename') or not hasattr(file, 'content_type'):
            return False
        
        # Validate file type
        if not FileUploadSecurity.validate_file_type(file.filename, file.content_type):
            return False
        
        # Validate file size
        file_size = getattr(file, 'size', 0) or 0
        if not FileUploadSecurity.validate_file_size(file_size):
            return False
        
        return True

class InputValidator:
    """Input validation utilities"""
    
    @staticmethod
    def validate_query(query: str) -> bool:
        """Validate analysis query"""
        if not query or not isinstance(query, str):
            return False
        
        # Check minimum and maximum length
        if len(query) < MIN_QUERY_LENGTH or len(query) > MAX_QUERY_LENGTH:
            return False
        
        # Check for potentially dangerous content
        dangerous_patterns = [
            '<script', 'javascript:', 'data:', 'vbscript:',
            'onload=', 'onerror=', 'onclick=', 'onmouseover='
        ]
        
        query_lower = query.lower()
        for pattern in dangerous_patterns:
            if pattern in query_lower:
                return False
        
        # Check for excessive repetition (potential spam/attack)
        words = query.split()
        if len(words) > 0:
            word_counts = {}
            for word in words:
                word_counts[word] = word_counts.get(word, 0) + 1
            max_repetition = max(word_counts.values())
            if max_repetition > len(words) * 0.3:  # More than 30% repetition
                return False
        
        return True
    
    @staticmethod
    def validate_username(username: str) -> bool:
        """Validate username"""
        if not username or not isinstance(username, str):
            return False
        
        if len(username) < 3 or len(username) > MAX_USERNAME_LENGTH:
            return False
        
        # Only allow alphanumeric, underscore, and hyphen
        if not username.replace('_', '').replace('-', '').isalnum():
            return False
        
        return True
    
    @staticmethod
    def validate_email(email: str) -> bool:
        """Validate email address"""
        if not email or not isinstance(email, str):
            return False
        
        if len(email) > MAX_EMAIL_LENGTH:
            return False
        
        # Basic email validation
        import re
        email_pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
        return bool(re.match(email_pattern, email))
    
    @staticmethod
    def validate_password(password: str) -> bool:
        """Validate password strength"""
        if not password or not isinstance(password, str):
            return False
        
        if len(password) < MIN_PASSWORD_LENGTH or len(password) > MAX_PASSWORD_LENGTH:
            return False
        
        # Check for at least one uppercase, lowercase, digit, and special character
        has_upper = any(c.isupper() for c in password)
        has_lower = any(c.islower() for c in password)
        has_digit = any(c.isdigit() for c in password)
        has_special = any(c in "!@#$%^&*()_+-=[]{}|;:,.<>?" for c in password)
        
        return has_upper and has_lower and has_digit and has_special
    
    @staticmethod
    def validate_analysis_type(analysis_type: str) -> bool:
        """Validate analysis type"""
        if not analysis_type or not isinstance(analysis_type, str):
            return False
        
        if len(analysis_type) > MAX_ANALYSIS_TYPE_LENGTH:
            return False
        
        # Only allow predefined analysis types
        valid_types = ["comprehensive", "investment", "risk", "verification"]
        return analysis_type.lower() in valid_types

class SecurityAudit:
    """Security audit and logging"""
    
    @staticmethod
    async def log_security_event(
        event_type: str,
        user_id: Optional[str],
        ip_address: str,
        details: Dict,
        severity: str = "info"
    ):
        """Log security-related events"""
        log_entry = {
            "timestamp": datetime.utcnow().isoformat(),
            "event_type": event_type,
            "user_id": user_id,
            "ip_address": ip_address,
            "details": details,
            "severity": severity
        }
        
        # Log to application logger
        if severity == "error":
            logger.error(f"Security event: {log_entry}")
        elif severity == "warning":
            logger.warning(f"Security event: {log_entry}")
        else:
            logger.info(f"Security event: {log_entry}")
        
        # In a production system, you would also send this to a security monitoring system

# Global rate limiter instance
rate_limiter = RateLimiter(os.getenv("REDIS_URL"))

async def initialize_security():
    """Initialize security components"""
    await rate_limiter.initialize()
    logger.info("Security components initialized")
