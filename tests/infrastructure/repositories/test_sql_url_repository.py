from datetime import datetime, timezone
from uuid import uuid4
from app.domain.entities.url import Url
from app.infrastructure.models.url_model import UrlModel
from app.infrastructure.repositories.sql_url_repository import SqlUrlRepository
from unittest.mock import AsyncMock


class TestSqlUrlRepository:
    def setup_method(self):
        self.session = AsyncMock()
        self.repository = SqlUrlRepository(self.session)

    def test_casting_url_model_to_url(self):
        url_model = UrlModel(
            id=uuid4(),
            url="https://example.com",
            short_code="abcd1234",
            created_at=datetime.now(timezone.utc),
            updated_at=datetime.now(timezone.utc),
            click_count=5,
        )
        url = self.repository._to_domain(url_model)

        assert url.id == url_model.id
        assert url.url == url_model.url
        assert url.short_code == url_model.short_code
        assert url.created_at == url_model.created_at
        assert url.updated_at == url_model.updated_at
        assert url.click_count == url_model.click_count

    def test_casting_url_to_url_model(self):
        url = Url(
            id=uuid4(),
            url="https://example.com",
            short_code="abcd1234",
            created_at=datetime.now(timezone.utc),
            updated_at=datetime.now(timezone.utc),
            click_count=5,
        )
        url_model = self.repository._to_model(url)

        assert url_model.id == url.id
        assert url_model.url == url.url
        assert url_model.short_code == url.short_code
        assert url_model.created_at == url.created_at
        assert url_model.updated_at == url.updated_at
        assert url_model.click_count == url.click_count
