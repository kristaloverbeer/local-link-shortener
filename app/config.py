from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables and .env file."""
    
    # Database configuration
    database_url: str
    
    # Database connection pool settings
    pool_size: int = 5
    max_overflow: int = 10
    pool_pre_ping: bool = True
    
    # Debug and logging
    debug: bool = False
    
    # SQLAlchemy settings
    echo: bool = False  # Enable SQL logging when debug=True
    
    # Additional Postgres settings (for reference/future use)
    postgres_user: str | None = None
    postgres_password: str | None = None
    postgres_db: str | None = None
    
    model_config = SettingsConfigDict(
        env_file=".env", 
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore"  # Ignore extra environment variables
    )
    
    @property
    def async_database_url(self) -> str:
        """Convert database URL to async format for SQLAlchemy with asyncpg."""
        url = self.database_url
        
        # Convert PostgreSQL URL to async format if needed
        if url.startswith("postgresql://"):
            url = url.replace("postgresql://", "postgresql+asyncpg://", 1)
        elif url.startswith("postgres://"):
            url = url.replace("postgres://", "postgresql+asyncpg://", 1)
        
        return url
    
    @property
    def sync_database_url(self) -> str:
        """Convert database URL to sync format for Alembic migrations."""
        url = self.database_url
        
        # Convert async PostgreSQL URL to sync for Alembic migrations
        if url.startswith("postgresql+asyncpg://"):
            url = url.replace("postgresql+asyncpg://", "postgresql://", 1)
        elif url.startswith("postgres://"):
            # postgres:// is an older format, convert to postgresql://
            url = url.replace("postgres://", "postgresql://", 1)
        
        # Replace 'database' host with 'localhost' for local development
        if "database" in url:
            url = url.replace("database", "localhost", 1)
            
        return url
    
    
# Global settings instance
settings = Settings() # type: ignore
