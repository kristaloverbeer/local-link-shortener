import os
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

    SHORT_CODE_LENGTH: int = 8
    BASE_URL: str = "http://localhost:8000"

    # Redis configuration
    redis_url: str = "redis://localhost:6379"

    # Additional Postgres settings (for reference/future use)
    postgres_user: str | None = None
    postgres_password: str | None = None
    postgres_db: str | None = None

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",  # Ignore extra environment variables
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

        # Replace 'database' host with 'localhost' only for local development outside container
        # When running in Docker, keep the service name 'database'
        if "database" in url and not os.environ.get("DOCKER_CONTAINER"):
            url = url.replace("database", "localhost", 1)

        return url

    @property
    def local_redis_url(self) -> str:
        """Get Redis URL, adjusting for local development vs container."""
        url = self.redis_url
        
        # Replace service name with localhost for local development
        if "queue:" in url and not os.environ.get("DOCKER_CONTAINER"):
            url = url.replace("queue:", "localhost:")
        
        return url


# Global settings instance
settings = Settings()  # type: ignore
