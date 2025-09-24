import hashlib
import base64
import secrets
import string

from app.domain.entities.url import Url


class UrlShortenerService:
    def validate_url_creation(self, url: Url) -> bool:
        return url.is_valid_url() and len(url.short_code) == 8

    # def generate_short_code(self, url: str, length: int) -> str:
    # return self._generate_hash_based_short_code(url, length)

    def generate_short_code(self, length: int) -> str:
        return self._generate_random_short_code(length)

    def _generate_hash_based_short_code(self, url: str, length: int) -> str:
        url_bytes = url.encode()
        hash_object = hashlib.sha256(url_bytes)
        hash_bytes = hash_object.digest()

        encoded_short_code = base64.urlsafe_b64encode(hash_bytes).decode("ascii")
        short_code = encoded_short_code[:length].rstrip("=")
        return short_code

    def _generate_random_short_code(self, length: int) -> str:
        acceptables_characters = string.ascii_letters + string.digits
        return "".join(
            secrets.choice(acceptables_characters) for _ in range(length)
        ).lower()
