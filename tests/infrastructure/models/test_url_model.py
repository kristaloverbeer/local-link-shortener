from app.infrastructure.models.url_model import UrlModel


class TestUrlModel:
    def test_create_url(self):
        # Given
        url_str = "https://example.com"
        short_code = "abcd1234"
        # Test creating a URL instance
        url = UrlModel(url=url_str, short_code=short_code)
        assert url.url == url_str
        assert url.short_code == short_code
        assert url.id is not None
        assert url.created_at is not None
        assert url.updated_at is not None
