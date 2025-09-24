from app.domain.entities.url import Url


class TestUrl:
    def test_should_create_url_entity(self):
        # Given
        url_str, short_code = "http://example.com/test", "abcd1234"
        # When
        url = Url(url=url_str, short_code=short_code)
        # Then
        assert url is not None
        assert url.url == url_str
        assert url.short_code == short_code
        assert url.id is not None
        assert url.created_at is not None
        assert url.updated_at is not None
        assert url.click_count == 0

    def test_should_validate_correct_url(self):
        # Given
        valid_url_str, short_code = "http://example.com/test", "abcd1234"
        # When
        url = Url(url=valid_url_str, short_code=short_code)
        is_valid_url = url.is_valid_url()
        # Then
        assert is_valid_url is True

    def test_should_not_validate_incorrect_url(self):
        # Given
        invalid_url_str, short_code = "ftp://my-ftp-server/test", "abcd1234"
        # When
        url = Url(url=invalid_url_str, short_code=short_code)
        is_valid_url = url.is_valid_url()
        # Then
        assert is_valid_url is False

    def test_should_increment_url_click_count(self):
        # Given
        url_str, short_code = "http://example.com/test", "abcd1234"
        # When
        url = Url(url=url_str, short_code=short_code)
        initial_click_count, initial_updated_at = url.click_count, url.updated_at
        url.increment_click_count()
        new_click_count, new_updated_at = url.click_count, url.updated_at
        # Then
        assert initial_click_count == 0
        assert new_click_count == 1
        assert new_updated_at > initial_updated_at
