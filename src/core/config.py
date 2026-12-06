"""
Core configuration module
"""
from typing import List

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Application settings loaded from environment variables"""
    
    # Application
    APP_NAME: str = "AutomationWhatsapp"
    APP_VERSION: str = "1.0.0"
    ENVIRONMENT: str = "development"  # development, staging, production
    DEBUG: bool = False
    LOG_LEVEL: str = "INFO"
    TIMEZONE: str = "America/Sao_Paulo"
    
    # WhatsApp API
    WHATSAPP_VERIFY_TOKEN: str
    WHATSAPP_APP_SECRET: str
    WHATSAPP_ACCESS_TOKEN: str
    WHATSAPP_PHONE_NUMBER_ID: str
    WHATSAPP_BUSINESS_ACCOUNT_ID: str = ""
    
    # Redis
    REDIS_URL: str = "redis://localhost:6379"
    REDIS_PASSWORD: str = ""
    REDIS_DB: int = 0
    
    # PostgreSQL
    DATABASE_URL: str = "postgresql://user:password@localhost:5432/whatsapp_db"
    DB_POOL_SIZE: int = 20
    DB_MAX_OVERFLOW: int = 10
    
    # Celery
    CELERY_BROKER_URL: str = "redis://localhost:6379/0"
    CELERY_RESULT_BACKEND: str = "redis://localhost:6379/1"
    CELERY_TASK_TIME_LIMIT: int = 300
    CELERY_TASK_SOFT_TIME_LIMIT: int = 250
    
    # OpenAI
    OPENAI_API_KEY: str = ""
    OPENAI_MODEL: str = "gpt-4-turbo-preview"
    OPENAI_TEMPERATURE: float = 0.7
    OPENAI_MAX_TOKENS: int = 1000
    
    # LangChain
    LANGCHAIN_API_KEY: str = ""
    LANGCHAIN_TRACING_V2: bool = False
    
    # Vector Store
    VECTOR_STORE_TYPE: str = "pinecone"  # pinecone, weaviate, redis
    PINECONE_API_KEY: str = ""
    PINECONE_ENVIRONMENT: str = "production"
    PINECONE_INDEX_NAME: str = "whatsapp-faq"
    
    # AWS (optional)
    AWS_REGION: str = "us-east-1"
    AWS_ACCESS_KEY_ID: str = ""
    AWS_SECRET_ACCESS_KEY: str = ""
    AWS_S3_BUCKET: str = ""
    
    # Monitoring
    JAEGER_ENDPOINT: str = "http://localhost:6831"
    PROMETHEUS_PORT: int = 9090
    
    # API Keys (internal)
    INTERNAL_API_BASE_URL: str = "https://api.internal.example.com"
    INTERNAL_API_KEY: str = ""
    CRM_API_URL: str = "https://crm.example.com"
    CRM_API_KEY: str = ""
    
    # Email
    SMTP_HOST: str = "smtp.gmail.com"
    SMTP_PORT: int = 587
    SMTP_USER: str = ""
    SMTP_PASSWORD: str = ""
    SMTP_FROM: str = "noreply@example.com"
    
    # Security
    SECRET_KEY: str = "change-me-in-production"
    JWT_SECRET_KEY: str = "change-me-in-production"
    OTP_EXPIRY_MINUTES: int = 10
    OTP_LENGTH: int = 6
    
    # Rate Limiting
    RATE_LIMIT_ENABLED: bool = True
    RATE_LIMIT_REQUESTS: int = 10
    RATE_LIMIT_WINDOW: int = 60
    
    # CORS
    ALLOWED_ORIGINS: List[str] = ["http://localhost:3000", "http://localhost:8000"]
    CORS_ALLOW_CREDENTIALS: bool = True
    CORS_ALLOW_METHODS: List[str] = ["GET", "POST", "PUT", "DELETE"]
    CORS_ALLOW_HEADERS: List[str] = ["Content-Type", "Authorization"]
    
    # Features
    FEATURE_FLAG_LLM_ENABLED: bool = True
    FEATURE_FLAG_RAG_ENABLED: bool = True
    FEATURE_FLAG_OTP_ENABLED: bool = True
    
    # Logging
    LOG_FORMAT: str = "json"  # json or text
    LOG_FILE_PATH: str = "logs/app.log"
    LOG_BACKUP_COUNT: int = 10
    LOG_MAX_BYTES: int = 10485760  # 10MB
    
    class Config:
        env_file = ".env"
        case_sensitive = True
        extra = "ignore"


# Global settings instance
settings = Settings()
