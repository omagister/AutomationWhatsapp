"""
Logging configuration
"""
import json
import logging
import sys
from pathlib import Path

import structlog


def setup_logging(log_level: str = "INFO") -> logging.Logger:
    """
    Setup structured logging with structlog
    """
    # Create logs directory if it doesn't exist
    log_dir = Path("logs")
    log_dir.mkdir(exist_ok=True)
    
    # Configure structlog
    structlog.configure(
        processors=[
            structlog.stdlib.filter_by_level,
            structlog.stdlib.add_logger_name,
            structlog.stdlib.add_log_level,
            structlog.stdlib.PositionalArgumentsFormatter(),
            structlog.processors.TimeStamper(fmt="iso"),
            structlog.processors.StackInfoRenderer(),
            structlog.processors.format_exc_info,
            structlog.processors.UnicodeDecoder(),
            structlog.processors.JSONRenderer(),
        ],
        context_class=dict,
        logger_factory=structlog.stdlib.LoggerFactory(),
        cache_logger_on_first_use=True,
    )
    
    # Setup root logger
    root_logger = logging.getLogger()
    root_logger.setLevel(log_level)
    
    # Console handler (JSON)
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(log_level)
    
    # File handler (JSON)
    file_handler = logging.FileHandler(f"logs/app.log")
    file_handler.setLevel(log_level)
    
    # Formatter
    formatter = logging.Formatter("%(message)s")
    console_handler.setFormatter(formatter)
    file_handler.setFormatter(formatter)
    
    root_logger.addHandler(console_handler)
    root_logger.addHandler(file_handler)
    
    # Get logger instance
    logger = structlog.get_logger(__name__)
    logger.info("Logging configured", log_level=log_level)
    
    return logger


class LoggingMiddleware:
    """ASGI middleware for request/response logging"""
    
    def __init__(self, app):
        self.app = app
        self.logger = structlog.get_logger(__name__)
    
    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return
        
        request_id = None
        
        async def send_wrapper(message):
            if message["type"] == "http.response.start":
                nonlocal request_id
                request_id = scope.get("headers", {}).get(b"x-request-id", b"").decode()
                
                self.logger.info(
                    "http_response",
                    method=scope["method"],
                    path=scope["path"],
                    status_code=message["status"],
                    request_id=request_id,
                )
            
            await send(message)
        
        await self.app(scope, receive, send_wrapper)
