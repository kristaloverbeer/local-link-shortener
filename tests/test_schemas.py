import pytest
from pydantic import ValidationError

from app.infrastructure.schemas import UrlRequest


class TestUrlRequestValidation:
    """Tests for URL validation in UrlRequest schema"""

    def test_valid_http_url(self):
        """Test that valid HTTP URL is accepted"""
        valid_url = "http://www.example.com"
        input_url = UrlRequest(url=valid_url)
        # Pydantic normalizes by adding trailing slash
        assert str(input_url.url) == "http://www.example.com/"

    def test_valid_https_url(self):
        """Test that valid HTTPS URL is accepted"""
        valid_url = "https://www.example.com"
        input_url = UrlRequest(url=valid_url)
        # Pydantic normalizes by adding trailing slash
        assert str(input_url.url) == "https://www.example.com/"

    def test_valid_url_with_path(self):
        """Test that URL with path is accepted"""
        valid_url = "https://www.example.com/path/to/page"
        input_url = UrlRequest(url=valid_url)
        assert str(input_url.url) == valid_url

    def test_valid_url_with_query_params(self):
        """Test that URL with query parameters is accepted"""
        valid_url = "https://www.example.com/page?param1=value1&param2=value2"
        input_url = UrlRequest(url=valid_url)
        assert str(input_url.url) == valid_url

    def test_valid_url_with_port(self):
        """Test that URL with port is accepted"""
        valid_url = "http://localhost:8000"
        input_url = UrlRequest(url=valid_url)
        # Pydantic normalizes by adding trailing slash
        assert str(input_url.url) == "http://localhost:8000/"

    def test_invalid_url_missing_scheme(self):
        """Test that URL without scheme is rejected"""
        invalid_url = "www.example.com"
        with pytest.raises(ValidationError) as exc_info:
            UrlRequest(url=invalid_url)

        error = exc_info.value.errors()[0]
        assert error["type"] == "url_parsing"
        assert "url" in error["loc"]

    def test_invalid_url_malformed(self):
        """Test that malformed URL is rejected"""
        invalid_url = "not-a-valid-url"
        with pytest.raises(ValidationError) as exc_info:
            UrlRequest(url=invalid_url)

        error = exc_info.value.errors()[0]
        assert error["type"] == "url_parsing"
        assert "url" in error["loc"]

    def test_invalid_url_empty_string(self):
        """Test that empty string is rejected"""
        invalid_url = ""
        with pytest.raises(ValidationError) as exc_info:
            UrlRequest(url=invalid_url)

        error = exc_info.value.errors()[0]
        assert error["type"] == "url_parsing"
        assert "url" in error["loc"]

    def test_invalid_url_spaces_in_domain(self):
        """Test that URL with spaces in domain is rejected"""
        invalid_url = "https://www.example .com"
        with pytest.raises(ValidationError) as exc_info:
            UrlRequest(url=invalid_url)

        error = exc_info.value.errors()[0]
        assert error["type"] == "url_parsing"
        assert "url" in error["loc"]

    def test_url_with_leading_trailing_spaces(self):
        """Test that URLs with leading/trailing spaces are trimmed and accepted"""
        url_with_spaces = " https://www.example.com "
        input_url = UrlRequest(url=url_with_spaces)
        # Pydantic trims spaces and normalizes
        assert str(input_url.url) == "https://www.example.com/"

    def test_url_normalization(self):
        """Test that URLs are normalized properly"""
        # Pydantic's HttpUrl normalizes URLs
        input_url = UrlRequest(url="HTTPS://WWW.EXAMPLE.COM/Path")
        normalized = str(input_url.url)

        # Should be normalized to lowercase domain
        assert normalized.startswith("https://www.example.com")


class TestUrlRequestTypes:
    """Tests for different URL types and edge cases"""

    @pytest.mark.parametrize(
        "valid_url",
        [
            "http://example.com",
            "https://example.com",
            "http://subdomain.example.com",
            "https://example.com/path",
            "https://example.com/path?query=value",
            "https://example.com/path#fragment",
            "https://example.com:8080",
            "http://192.168.1.1",
            "https://example.com/path/with/multiple/segments",
        ],
    )
    def test_various_valid_urls(self, valid_url):
        """Test various formats of valid URLs"""
        input_url = UrlRequest(url=valid_url)
        assert str(input_url.url) is not None

    @pytest.mark.parametrize(
        "invalid_url",
        [
            "ftp://example.com",  # HttpUrl only accepts http/https by default
            "file:///path/to/file",
            "javascript:alert('xss')",
            "example.com",  # Missing scheme
            "http://",  # Missing domain
            "://example.com",  # Missing scheme name
        ],
    )
    def test_various_invalid_urls(self, invalid_url):
        """Test various formats of invalid URLs"""
        with pytest.raises(ValidationError):
            UrlRequest(url=invalid_url)


# Fixtures for integration tests
@pytest.fixture
def valid_input_url():
    """Fixture providing a valid UrlRequest instance"""
    return UrlRequest(url="https://www.example.com/very/long/path")


@pytest.fixture
def invalid_url():
    """Fixture providing invalid URL data for testing"""
    return {
        "missing_scheme": "www.example.com",
        "malformed": "not-a-url",
        "empty": "",
        "spaces": "https://example .com",
    }
