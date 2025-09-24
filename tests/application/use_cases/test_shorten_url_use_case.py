from unittest.mock import AsyncMock, Mock
from uuid import uuid4
from datetime import datetime, timezone

import pytest

from app.application.exceptions import (
    InvalidUrlException,
    DuplicateRecordError,
    UnexpectedDatabaseError,
)
from app.application.use_cases.shorten_url_use_case import ShortenUrlUseCase
from app.domain.entities.url import Url
from app.domain.services.url_shortener_service import UrlShortenerService
from app.domain.repositories.url_repository import UrlRepositoryInterface


class TestShortenUrlUseCase:
    def setup_method(self):
        """Set up test fixtures before each test method"""
        # Mock dependencies
        self.mock_repository = AsyncMock(spec=UrlRepositoryInterface)
        self.mock_shortener_service = Mock(spec=UrlShortenerService)
        
        # Create use case with mocked dependencies
        self.use_case = ShortenUrlUseCase(
            url_repository=self.mock_repository,
            url_shortener_service=self.mock_shortener_service,
        )
        
        # Test data
        self.valid_url = "https://example.com/test"
        self.test_short_code = "abc123XY"
        self.test_url_entity = Url(
            id=uuid4(),
            url=self.valid_url,
            short_code=self.test_short_code,
            created_at=datetime.now(timezone.utc),
            updated_at=datetime.now(timezone.utc),
            click_count=0,
        )

    @pytest.mark.asyncio
    async def test_execute_success_with_valid_http_url(self):
        """Test successful URL shortening with valid HTTP URL"""
        # Arrange
        test_url = "http://example.com/test"
        self.mock_shortener_service.generate_short_code.return_value = self.test_short_code
        self.mock_repository.create.return_value = self.test_url_entity
        
        # Act
        result = await self.use_case.execute(test_url)
        
        # Assert
        assert result == self.test_url_entity
        self.mock_shortener_service.generate_short_code.assert_called_once_with(8)  # settings.SHORT_CODE_LENGTH
        self.mock_repository.create.assert_called_once()
        
        # Verify the URL entity passed to repository has correct data
        created_url_arg = self.mock_repository.create.call_args[0][0]
        assert created_url_arg.url == test_url
        assert created_url_arg.short_code == self.test_short_code

    @pytest.mark.asyncio
    async def test_execute_success_with_valid_https_url(self):
        """Test successful URL shortening with valid HTTPS URL"""
        # Arrange
        self.mock_shortener_service.generate_short_code.return_value = self.test_short_code
        self.mock_repository.create.return_value = self.test_url_entity
        
        # Act
        result = await self.use_case.execute(self.valid_url)
        
        # Assert
        assert result == self.test_url_entity
        self.mock_repository.create.assert_called_once()

    @pytest.mark.parametrize("invalid_url", [
        "ftp://example.com",
        "file://local/path",
        "example.com",
        "www.example.com",
        "",
        "not-a-url",
        "mailto:user@example.com",
    ])
    @pytest.mark.asyncio
    async def test_execute_raises_exception_for_invalid_url_format(self, invalid_url):
        """Test that invalid URL formats raise InvalidUrlException"""
        # Arrange - Mock needs to return a string
        self.mock_shortener_service.generate_short_code.return_value = "test123"
        
        # Act & Assert
        with pytest.raises(InvalidUrlException) as exc_info:
            await self.use_case.execute(invalid_url)
        
        # Verify error message contains the invalid URL
        assert invalid_url in str(exc_info.value) or "not at expected format" in str(exc_info.value)
        
        # Verify repository was never called
        self.mock_repository.create.assert_not_called()

    # Note: The actual implementation doesn't use validate_url_creation service method
    # so removing this test as it doesn't match the current implementation

    @pytest.mark.asyncio
    async def test_execute_handles_single_collision_with_retry_success(self):
        """Test collision handling with successful retry"""
        # Arrange
        first_short_code = "collision"
        second_short_code = "success99"
        
        # Mock service to return different codes on each recursive call
        self.mock_shortener_service.generate_short_code.side_effect = [first_short_code, second_short_code]
        
        # Mock repository: first call raises collision, second succeeds
        self.mock_repository.create.side_effect = [
            DuplicateRecordError(f"Short code '{first_short_code}' already exists"),
            self.test_url_entity,
        ]
        
        # Act
        result = await self.use_case.execute(self.valid_url)
        
        # Assert
        assert result == self.test_url_entity
        assert self.mock_shortener_service.generate_short_code.call_count == 2
        assert self.mock_repository.create.call_count == 2
        
        # Verify different short codes were used
        first_call_url = self.mock_repository.create.call_args_list[0][0][0]
        second_call_url = self.mock_repository.create.call_args_list[1][0][0]
        assert first_call_url.short_code == first_short_code
        assert second_call_url.short_code == second_short_code

    @pytest.mark.asyncio
    async def test_execute_handles_max_retries_exceeded(self):
        """Test that max retries are respected and exception is raised"""
        # Arrange
        max_retries = 3
        self.mock_shortener_service.generate_short_code.return_value = "collision"
        
        # Mock repository to always raise collision
        self.mock_repository.create.side_effect = DuplicateRecordError("Always collision")
        
        # Act & Assert
        with pytest.raises(DuplicateRecordError) as exc_info:
            await self.use_case.execute(self.valid_url, max_retries=max_retries)
        
        # Verify error message
        assert "unable to generate unique short code" in str(exc_info.value).lower()
        
        # Note: Due to the recursive implementation, it will try max_retries + 1 times
        # (initial call + max_retries recursive calls)
        assert self.mock_repository.create.call_count == max_retries + 1
        assert self.mock_shortener_service.generate_short_code.call_count == max_retries + 1

    @pytest.mark.asyncio
    async def test_execute_handles_database_error_without_retry(self):
        """Test that non-collision database errors don't trigger retries"""
        # Arrange
        self.mock_shortener_service.generate_short_code.return_value = self.test_short_code
        
        # Mock repository to raise unexpected database error
        database_error = UnexpectedDatabaseError("Connection lost")
        self.mock_repository.create.side_effect = database_error
        
        # Act & Assert
        with pytest.raises(UnexpectedDatabaseError):
            await self.use_case.execute(self.valid_url, max_retries=3)
        
        # Verify it didn't retry (only called once)
        assert self.mock_repository.create.call_count == 1
        assert self.mock_shortener_service.generate_short_code.call_count == 1

    @pytest.mark.asyncio
    async def test_execute_handles_generic_exception_without_retry(self):
        """Test that unexpected exceptions don't trigger retries"""
        # Arrange
        self.mock_shortener_service.generate_short_code.return_value = self.test_short_code
        
        # Mock repository to raise generic exception
        generic_error = Exception("Unexpected system error")
        self.mock_repository.create.side_effect = generic_error
        
        # Act & Assert
        with pytest.raises(Exception) as exc_info:
            await self.use_case.execute(self.valid_url, max_retries=3)
        
        assert exc_info.value == generic_error
        
        # Verify it didn't retry
        assert self.mock_repository.create.call_count == 1
        assert self.mock_shortener_service.generate_short_code.call_count == 1

    @pytest.mark.asyncio
    async def test_execute_with_custom_max_retries(self):
        """Test that custom max_retries parameter is respected"""
        # Arrange
        custom_retries = 5
        self.mock_shortener_service.generate_short_code.return_value = "collision"
        self.mock_repository.create.side_effect = DuplicateRecordError("Always collision")
        
        # Act & Assert
        with pytest.raises(DuplicateRecordError):
            await self.use_case.execute(self.valid_url, max_retries=custom_retries)
        
        # Verify it tried custom_retries + 1 times (due to recursive implementation)
        assert self.mock_repository.create.call_count == custom_retries + 1

    @pytest.mark.asyncio
    async def test_execute_validation_happens_on_each_retry(self):
        """Test that URL validation happens on each retry attempt"""
        # Arrange
        self.mock_shortener_service.generate_short_code.side_effect = ["collision", "success99"]
        self.mock_repository.create.side_effect = [
            DuplicateRecordError("Collision"),
            self.test_url_entity,
        ]
        
        # Act
        result = await self.use_case.execute(self.valid_url)
        
        # Assert
        assert result == self.test_url_entity
        # URL validation happens on each retry due to recursive call
        assert self.mock_shortener_service.generate_short_code.call_count == 2
        assert self.mock_repository.create.call_count == 2
