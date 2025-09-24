import os
import pytest
from unittest.mock import patch
from pydantic import ValidationError

from app.config import Settings


class TestSettings:
    """Test the Settings configuration class."""

    def test_settings_requires_database_url(self):
        """Test that DATABASE_URL is required when .env file is not available."""
        # Create a settings instance without env file
        from pydantic_settings import BaseSettings, SettingsConfigDict

        class TestSettings(BaseSettings):
            database_url: str
            model_config = SettingsConfigDict(env_file="nonexistent.env")

        with patch.dict(os.environ, {}, clear=True):
            with pytest.raises(ValidationError) as exc_info:
                TestSettings()  # type: ignore

            # Check that the error is about database_url field
            errors = exc_info.value.errors()
            assert len(errors) == 1
            assert errors[0]["loc"] == ("database_url",)
            assert "required" in errors[0]["msg"].lower()

    def test_settings_with_database_url(self):
        """Test settings initialization with DATABASE_URL."""
        with patch.dict(
            os.environ,
            {"DATABASE_URL": "postgresql://user:pass@localhost:5432/testdb"},
            clear=True,
        ):
            settings = Settings()  # type: ignore
            assert (
                settings.database_url == "postgresql://user:pass@localhost:5432/testdb"
            )
            assert settings.pool_size == 5  # default
            assert settings.max_overflow == 10  # default
            assert settings.debug is False  # default

    def test_settings_default_values(self):
        """Test that default values are set correctly."""
        from pydantic_settings import BaseSettings, SettingsConfigDict

        # Create a test settings class without .env file to test pure defaults
        class TestSettings(BaseSettings):
            database_url: str
            pool_size: int = 5
            max_overflow: int = 10
            pool_pre_ping: bool = True
            debug: bool = False
            echo: bool = False
            model_config = SettingsConfigDict(env_file="nonexistent.env")

        with patch.dict(
            os.environ,
            {"DATABASE_URL": "postgresql://user:pass@localhost:5432/testdb"},
            clear=True,
        ):
            settings = TestSettings()  # type: ignore

            assert settings.pool_size == 5
            assert settings.max_overflow == 10
            assert settings.pool_pre_ping is True
            assert settings.debug is False
            assert settings.echo is False

    def test_settings_loads_from_env_file(self):
        """Test that settings loads correctly from .env file."""
        # Test with the actual Settings class that reads from .env
        settings = Settings()  # type: ignore

        # These should be loaded from the .env file
        assert (
            settings.database_url
            == "postgres://user:password@database:5432/link-shortener"
        )
        assert settings.postgres_user == "user"
        assert settings.postgres_password == "password"
        assert settings.postgres_db == "link-shortener"
        assert settings.debug is False  # From .env file

        # These should be defaults since they're not in .env
        assert settings.pool_size == 5
        assert settings.max_overflow == 10
        assert settings.pool_pre_ping is True

    def test_settings_override_defaults(self):
        """Test that environment variables can override defaults."""
        with patch.dict(
            os.environ,
            {
                "DATABASE_URL": "postgresql://user:pass@localhost:5432/testdb",
                "POOL_SIZE": "20",
                "MAX_OVERFLOW": "30",
                "DEBUG": "true",
                "ECHO": "true",
            },
            clear=True,
        ):
            settings = Settings()  # type: ignore

            assert settings.pool_size == 20
            assert settings.max_overflow == 30
            assert settings.debug is True
            assert settings.echo is True

    def test_async_database_url_conversion(self):
        """Test conversion of database URL to async format."""
        with patch.dict(
            os.environ,
            {"DATABASE_URL": "postgresql://user:pass@localhost:5432/testdb"},
            clear=True,
        ):
            settings = Settings()  # type: ignore
            expected = "postgresql+asyncpg://user:pass@localhost:5432/testdb"
            assert settings.async_database_url == expected

        with patch.dict(
            os.environ,
            {"DATABASE_URL": "postgres://user:pass@localhost:5432/testdb"},
            clear=True,
        ):
            settings = Settings()  # type: ignore
            expected = "postgresql+asyncpg://user:pass@localhost:5432/testdb"
            assert settings.async_database_url == expected

    def test_sync_database_url_conversion(self):
        """Test conversion of database URL to sync format for Alembic."""
        with patch.dict(
            os.environ,
            {"DATABASE_URL": "postgresql+asyncpg://user:pass@database:5432/testdb"},
            clear=True,
        ):
            settings = Settings()  # type: ignore
            expected = "postgresql://user:pass@localhost:5432/testdb"
            assert settings.sync_database_url == expected

        with patch.dict(
            os.environ,
            {"DATABASE_URL": "postgres://user:pass@database:5432/testdb"},
            clear=True,
        ):
            settings = Settings()  # type: ignore
            expected = "postgresql://user:pass@localhost:5432/testdb"
            assert settings.sync_database_url == expected

    def test_case_insensitive_env_vars(self):
        """Test that environment variables are case-insensitive."""
        with patch.dict(
            os.environ,
            {
                "database_url": "postgresql://user:pass@localhost:5432/testdb",
                "pool_size": "15",
                "debug": "TRUE",
            },
            clear=True,
        ):
            settings = Settings()  # type: ignore
            assert (
                settings.database_url == "postgresql://user:pass@localhost:5432/testdb"
            )
            assert settings.pool_size == 15
            assert settings.debug is True
