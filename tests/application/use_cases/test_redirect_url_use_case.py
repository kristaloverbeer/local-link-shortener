from datetime import datetime, timezone
from unittest.mock import AsyncMock
from uuid import uuid4

import pytest

from app.application.exceptions import (
    UnexpectedDatabaseError,
)
from app.application.use_cases.redirect_url_use_case import RedirectUrlUseCase
from app.domain.entities.url import Url
from app.domain.repositories.url_repository import UrlRepositoryInterface


class TestRedirectUrlUseCase:
    def setup_method(self):
        """Set up test fixtures before each test method"""
        # Mock dependencies
        self.mock_repository = AsyncMock(spec=UrlRepositoryInterface)

        # Create use case with mocked repository
        self.use_case = RedirectUrlUseCase(url_repository=self.mock_repository)

        # Test data
        self.test_short_code = "abc123XY"
        self.test_url = "https://example.com/test"
        self.test_url_entity = Url(
            id=uuid4(),
            url=self.test_url,
            short_code=self.test_short_code,
            created_at=datetime.now(timezone.utc),
            updated_at=datetime.now(timezone.utc),
            click_count=5,
        )

    @pytest.mark.asyncio
    async def test_execute_success_returns_url_and_true(self):
        """Test successful redirect returns URL entity and True"""
        # Arrange
        self.mock_repository.get_by_short_code.return_value = self.test_url_entity
        # Mock increment_click_count to return updated entity
        updated_entity = Url(
            id=self.test_url_entity.id,
            url=self.test_url_entity.url,
            short_code=self.test_url_entity.short_code,
            created_at=self.test_url_entity.created_at,
            updated_at=datetime.now(timezone.utc),
            click_count=self.test_url_entity.click_count + 1,
        )
        self.mock_repository.increment_click_count.return_value = updated_entity
        
        # Act
        result_url, success = await self.use_case.execute(self.test_short_code)
        
        # Assert
        assert success is True
        assert result_url == updated_entity  # Returns updated entity
        
        # Verify repository methods were called correctly
        self.mock_repository.get_by_short_code.assert_called_once_with(self.test_short_code)
        self.mock_repository.increment_click_count.assert_called_once_with(self.test_url_entity)

    @pytest.mark.asyncio
    async def test_execute_url_not_found_returns_none_and_false(self):
        """Test that non-existent short code returns None and False"""
        # Arrange
        nonexistent_short_code = "notfound"
        self.mock_repository.get_by_short_code.return_value = None

        # Act
        result_url, success = await self.use_case.execute(nonexistent_short_code)

        # Assert
        assert result_url is None
        assert success is False

        # Verify repository methods were called correctly
        self.mock_repository.get_by_short_code.assert_called_once_with(
            nonexistent_short_code
        )
        # increment_click_count should not be called when URL not found
        self.mock_repository.increment_click_count.assert_not_called()

    @pytest.mark.asyncio
    async def test_execute_increments_click_count_exactly_once(self):
        """Test that click count is incremented exactly once on successful redirect"""
        # Arrange
        initial_count = 10
        self.test_url_entity.click_count = initial_count
        
        self.mock_repository.get_by_short_code.return_value = self.test_url_entity
        # Mock increment to return updated entity
        updated_entity = Url(
            id=self.test_url_entity.id,
            url=self.test_url_entity.url,
            short_code=self.test_url_entity.short_code,
            created_at=self.test_url_entity.created_at,
            updated_at=datetime.now(timezone.utc),
            click_count=initial_count + 1,
        )
        self.mock_repository.increment_click_count.return_value = updated_entity
        
        # Act
        result_url, success = await self.use_case.execute(self.test_short_code)
        
        # Assert
        assert success is True
        assert result_url == updated_entity  # Returns updated entity
        assert result_url.click_count == initial_count + 1
        
        # Verify increment was called exactly once
        self.mock_repository.increment_click_count.assert_called_once_with(self.test_url_entity)

    @pytest.mark.asyncio
    async def test_execute_handles_database_error_during_lookup(self):
        """Test handling of database error during URL lookup"""
        # Arrange
        database_error = UnexpectedDatabaseError("Database connection failed")
        self.mock_repository.get_by_short_code.side_effect = database_error

        # Act & Assert
        with pytest.raises(UnexpectedDatabaseError) as exc_info:
            await self.use_case.execute(self.test_short_code)

        assert exc_info.value == database_error

        # Verify lookup was attempted but increment was not
        self.mock_repository.get_by_short_code.assert_called_once_with(
            self.test_short_code
        )
        self.mock_repository.increment_click_count.assert_not_called()

    @pytest.mark.asyncio
    async def test_execute_handles_database_error_during_increment(self):
        """Test handling of database error during click count increment"""
        # Arrange
        self.mock_repository.get_by_short_code.return_value = self.test_url_entity

        increment_error = UnexpectedDatabaseError("Failed to update click count")
        self.mock_repository.increment_click_count.side_effect = increment_error

        # Act & Assert
        with pytest.raises(UnexpectedDatabaseError) as exc_info:
            await self.use_case.execute(self.test_short_code)

        assert exc_info.value == increment_error

        # Verify both methods were called
        self.mock_repository.get_by_short_code.assert_called_once_with(
            self.test_short_code
        )
        self.mock_repository.increment_click_count.assert_called_once_with(
            self.test_url_entity
        )

    @pytest.mark.asyncio
    async def test_execute_handles_generic_exception_during_lookup(self):
        """Test handling of unexpected exception during URL lookup"""
        # Arrange
        generic_error = Exception("Unexpected system error")
        self.mock_repository.get_by_short_code.side_effect = generic_error

        # Act & Assert
        with pytest.raises(Exception) as exc_info:
            await self.use_case.execute(self.test_short_code)

        assert exc_info.value == generic_error

        # Verify lookup was attempted but increment was not
        self.mock_repository.get_by_short_code.assert_called_once_with(
            self.test_short_code
        )
        self.mock_repository.increment_click_count.assert_not_called()

    @pytest.mark.asyncio
    async def test_execute_handles_generic_exception_during_increment(self):
        """Test handling of unexpected exception during click count increment"""
        # Arrange
        self.mock_repository.get_by_short_code.return_value = self.test_url_entity

        generic_error = Exception("System failure during increment")
        self.mock_repository.increment_click_count.side_effect = generic_error

        # Act & Assert
        with pytest.raises(Exception) as exc_info:
            await self.use_case.execute(self.test_short_code)

        assert exc_info.value == generic_error

        # Verify both methods were called
        self.mock_repository.get_by_short_code.assert_called_once_with(
            self.test_short_code
        )
        self.mock_repository.increment_click_count.assert_called_once_with(
            self.test_url_entity
        )

    @pytest.mark.parametrize(
        "short_code",
        [
            "a1b2c3",
            "UPPER123",
            "mixed_Case",
            "12345678",
            "special-chars",
            "x" * 20,  # Long short code
        ],
    )
    @pytest.mark.asyncio
    async def test_execute_handles_various_short_code_formats(self, short_code):
        """Test that various short code formats are handled correctly"""
        # Arrange
        test_entity = Url(
            id=uuid4(),
            url="https://example.com/test",
            short_code=short_code,
            created_at=datetime.now(timezone.utc),
            updated_at=datetime.now(timezone.utc),
            click_count=0,
        )

        self.mock_repository.get_by_short_code.return_value = test_entity
        # Mock increment to return updated entity
        updated_entity = Url(
            id=test_entity.id,
            url=test_entity.url,
            short_code=test_entity.short_code,
            created_at=test_entity.created_at,
            updated_at=datetime.now(timezone.utc),
            click_count=1,
        )
        self.mock_repository.increment_click_count.return_value = updated_entity
        
        # Act
        result_url, success = await self.use_case.execute(short_code)
        
        # Assert
        assert success is True
        assert result_url == updated_entity  # Returns updated entity
        assert result_url.short_code == short_code
        assert result_url.click_count == 1  # Incremented count

        # Verify repository was called with the correct short code
        self.mock_repository.get_by_short_code.assert_called_once_with(short_code)

    @pytest.mark.asyncio
    async def test_execute_with_empty_short_code(self):
        """Test behavior with empty short code"""
        # Arrange
        empty_short_code = ""
        self.mock_repository.get_by_short_code.return_value = None

        # Act
        result_url, success = await self.use_case.execute(empty_short_code)

        # Assert
        assert result_url is None
        assert success is False

        # Verify repository was called with empty string
        self.mock_repository.get_by_short_code.assert_called_once_with(empty_short_code)
        self.mock_repository.increment_click_count.assert_not_called()

    @pytest.mark.asyncio
    async def test_execute_preserves_original_url(self):
        """Test that original URL data is preserved during redirect"""
        # Arrange
        original_url = (
            "https://very-long-domain-name.com/path/to/resource?param=value&other=data"
        )
        original_entity = Url(
            id=uuid4(),
            url=original_url,
            short_code=self.test_short_code,
            created_at=datetime.now(timezone.utc),
            updated_at=datetime.now(timezone.utc),
            click_count=100,
        )

        self.mock_repository.get_by_short_code.return_value = original_entity
        # Mock increment to return updated entity
        updated_entity = Url(
            id=original_entity.id,
            url=original_entity.url,
            short_code=original_entity.short_code,
            created_at=original_entity.created_at,
            updated_at=datetime.now(timezone.utc),
            click_count=original_entity.click_count + 1,
        )
        self.mock_repository.increment_click_count.return_value = updated_entity
        
        # Act
        result_url, success = await self.use_case.execute(self.test_short_code)
        
        # Assert
        assert success is True
        assert result_url == updated_entity  # Returns updated entity
        assert result_url.url == original_url  # Original URL preserved
        assert result_url.short_code == self.test_short_code  # Short code preserved
        assert result_url.id == original_entity.id  # ID preserved
        assert result_url.created_at == original_entity.created_at  # Creation time preserved
        assert result_url.click_count == 101  # Incremented count
        
        # Verify increment was called
        self.mock_repository.increment_click_count.assert_called_once_with(original_entity)
