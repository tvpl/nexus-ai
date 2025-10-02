"""
Nexus AI Engine 2.0 Configuration Management

This module handles all configuration aspects of the Nexus system,
including environment variables, YAML configs, and runtime settings.
"""

import os
from pathlib import Path
from typing import Any, Dict, List, Optional, Union
from enum import Enum

from pydantic import BaseModel, Field, validator
from pydantic_settings import BaseSettings


class LogLevel(str, Enum):
    """Logging levels."""
    DEBUG = "DEBUG"
    INFO = "INFO"
    WARNING = "WARNING"
    ERROR = "ERROR"
    CRITICAL = "CRITICAL"


class DatabaseConfig(BaseModel):
    """Database configuration."""
    host: str = Field(default="localhost", description="Database host")
    port: int = Field(default=5432, description="Database port")
    database: str = Field(default="nexus", description="Database name")
    username: str = Field(default="nexus", description="Database username")
    password: str = Field(default="", description="Database password")
    pool_size: int = Field(default=10, description="Connection pool size")
    max_overflow: int = Field(default=20, description="Max pool overflow")
    
    @property
    def url(self) -> str:
        """Get database URL."""
        return f"postgresql+asyncpg://{self.username}:{self.password}@{self.host}:{self.port}/{self.database}"


class RedisConfig(BaseModel):
    """Redis configuration."""
    host: str = Field(default="localhost", description="Redis host")
    port: int = Field(default=6379, description="Redis port")
    database: int = Field(default=0, description="Redis database number")
    password: Optional[str] = Field(default=None, description="Redis password")
    max_connections: int = Field(default=100, description="Max connections")
    
    @property
    def url(self) -> str:
        """Get Redis URL."""
        auth = f":{self.password}@" if self.password else ""
        return f"redis://{auth}{self.host}:{self.port}/{self.database}"


class ChromaDBConfig(BaseModel):
    """ChromaDB configuration."""
    host: str = Field(default="localhost", description="ChromaDB host")
    port: int = Field(default=8000, description="ChromaDB port")
    collection_name: str = Field(default="nexus_memory", description="Collection name")
    
    @property
    def url(self) -> str:
        """Get ChromaDB URL."""
        return f"http://{self.host}:{self.port}"


class LLMConfig(BaseModel):
    """LLM provider configuration."""
    provider: str = Field(description="LLM provider (openai, anthropic, etc.)")
    model: str = Field(description="Model name")
    api_key: str = Field(description="API key")
    base_url: Optional[str] = Field(default=None, description="Custom base URL")
    max_tokens: int = Field(default=4000, description="Max tokens per request")
    temperature: float = Field(default=0.7, description="Temperature setting")
    timeout: int = Field(default=60, description="Request timeout in seconds")


class A2AConfig(BaseModel):
    """Agent-to-Agent communication configuration."""
    enabled: bool = Field(default=True, description="Enable A2A communication")
    broker_type: str = Field(default="redis", description="Message broker type")
    max_retries: int = Field(default=3, description="Max message retries")
    retry_delay: float = Field(default=1.0, description="Retry delay in seconds")
    message_ttl: int = Field(default=3600, description="Message TTL in seconds")
    batch_size: int = Field(default=100, description="Message batch size")


class MCPConfig(BaseModel):
    """Model Context Protocol configuration."""
    enabled: bool = Field(default=True, description="Enable MCP")
    timeout: int = Field(default=30, description="MCP request timeout")
    max_concurrent: int = Field(default=10, description="Max concurrent MCP requests")
    retry_attempts: int = Field(default=3, description="Retry attempts")


class MemoryConfig(BaseModel):
    """Memory service configuration."""
    enabled: bool = Field(default=True, description="Enable memory service")
    provider: str = Field(default="chromadb", description="Memory provider")
    max_entries: int = Field(default=10000, description="Max memory entries")
    compression_threshold: int = Field(default=1000, description="Context compression threshold")
    embedding_model: str = Field(default="text-embedding-ada-002", description="Embedding model")


class ObservabilityConfig(BaseModel):
    """Observability configuration."""
    metrics_enabled: bool = Field(default=True, description="Enable metrics")
    tracing_enabled: bool = Field(default=True, description="Enable tracing")
    logging_enabled: bool = Field(default=True, description="Enable structured logging")
    
    # Prometheus
    prometheus_port: int = Field(default=8090, description="Prometheus metrics port")
    
    # Jaeger
    jaeger_endpoint: str = Field(default="http://localhost:14268/api/traces", description="Jaeger endpoint")
    
    # OTEL
    otel_endpoint: str = Field(default="http://localhost:4317", description="OTEL collector endpoint")


class APIConfig(BaseModel):
    """API server configuration."""
    host: str = Field(default="0.0.0.0", description="API host")
    port: int = Field(default=8080, description="API port")
    workers: int = Field(default=1, description="Number of workers")
    reload: bool = Field(default=False, description="Auto-reload on changes")
    cors_enabled: bool = Field(default=True, description="Enable CORS")
    cors_origins: List[str] = Field(default=["*"], description="CORS origins")


class SecurityConfig(BaseModel):
    """Security configuration."""
    secret_key: str = Field(description="Secret key for JWT")
    algorithm: str = Field(default="HS256", description="JWT algorithm")
    access_token_expire_minutes: int = Field(default=30, description="Access token expiry")
    encryption_key: Optional[str] = Field(default=None, description="Encryption key")


class NexusConfig(BaseSettings):
    """Main Nexus configuration."""
    
    # Environment
    environment: str = Field(default="development", description="Environment")
    debug: bool = Field(default=False, description="Debug mode")
    log_level: LogLevel = Field(default=LogLevel.INFO, description="Log level")
    
    # Core services
    database: DatabaseConfig = Field(default_factory=DatabaseConfig)
    redis: RedisConfig = Field(default_factory=RedisConfig)
    chromadb: ChromaDBConfig = Field(default_factory=ChromaDBConfig)
    
    # LLM providers
    llm_providers: Dict[str, LLMConfig] = Field(default_factory=dict)
    default_llm: str = Field(default="openai", description="Default LLM provider")
    
    # Communication
    a2a: A2AConfig = Field(default_factory=A2AConfig)
    mcp: MCPConfig = Field(default_factory=MCPConfig)
    
    # Memory
    memory: MemoryConfig = Field(default_factory=MemoryConfig)
    
    # Observability
    observability: ObservabilityConfig = Field(default_factory=ObservabilityConfig)
    
    # API
    api: APIConfig = Field(default_factory=APIConfig)
    
    # Security
    security: SecurityConfig = Field(default_factory=lambda: SecurityConfig(secret_key="dev-secret-key"))
    
    # Paths
    config_dir: Path = Field(default_factory=lambda: Path("configs"))
    tools_dir: Path = Field(default_factory=lambda: Path("tools"))
    logs_dir: Path = Field(default_factory=lambda: Path("logs"))
    
    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        env_nested_delimiter = "__"
        case_sensitive = False
    
    @validator("llm_providers", pre=True)
    def parse_llm_providers(cls, v):
        """Parse LLM providers from environment."""
        if isinstance(v, dict):
            return v
        
        providers = {}
        
        # OpenAI
        if openai_key := os.getenv("OPENAI_API_KEY"):
            providers["openai"] = LLMConfig(
                provider="openai",
                model="gpt-4-turbo-preview",
                api_key=openai_key
            )
        
        # Anthropic
        if anthropic_key := os.getenv("ANTHROPIC_API_KEY"):
            providers["anthropic"] = LLMConfig(
                provider="anthropic",
                model="claude-3-sonnet-20240229",
                api_key=anthropic_key
            )
        
        return providers
    
    @validator("database", pre=True)
    def parse_database_config(cls, v):
        """Parse database config from environment."""
        if isinstance(v, DatabaseConfig):
            return v
        
        return DatabaseConfig(
            host=os.getenv("DB_HOST", "localhost"),
            port=int(os.getenv("DB_PORT", "5432")),
            database=os.getenv("DB_NAME", "nexus"),
            username=os.getenv("DB_USER", "nexus"),
            password=os.getenv("DB_PASSWORD", "nexus_dev_password")
        )
    
    @validator("redis", pre=True)
    def parse_redis_config(cls, v):
        """Parse Redis config from environment."""
        if isinstance(v, RedisConfig):
            return v
        
        return RedisConfig(
            host=os.getenv("REDIS_HOST", "localhost"),
            port=int(os.getenv("REDIS_PORT", "6379")),
            database=int(os.getenv("REDIS_DB", "0")),
            password=os.getenv("REDIS_PASSWORD")
        )
    
    def get_llm_config(self, provider: Optional[str] = None) -> LLMConfig:
        """Get LLM configuration for provider."""
        provider = provider or self.default_llm
        
        if provider not in self.llm_providers:
            raise ValueError(f"LLM provider '{provider}' not configured")
        
        return self.llm_providers[provider]
    
    @property
    def is_development(self) -> bool:
        """Check if running in development mode."""
        return self.environment.lower() in ("development", "dev")
    
    @property
    def is_production(self) -> bool:
        """Check if running in production mode."""
        return self.environment.lower() in ("production", "prod")


# Global config instance
config = NexusConfig()


def get_config() -> NexusConfig:
    """Get global configuration instance."""
    return config


def reload_config() -> NexusConfig:
    """Reload configuration from environment."""
    global config
    config = NexusConfig()
    return config
