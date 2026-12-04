import base64
import hashlib
import hmac
import json
import os
import time
from typing import Any, Protocol


class PasswordHasher(Protocol):
    """Абстракция хэширования паролей (DIP)."""

    def hash(self, plain_password: str) -> str: ...
    def verify(self, plain_password: str, stored_hash: str) -> bool: ...


class TokenService(Protocol):
    """Абстракция выпуска и проверки токенов доступа (DIP)."""

    def create_token(self, payload: dict[str, Any]) -> str: ...
    def decode_token(self, token: str) -> dict[str, Any] | None: ...


class Pbkdf2PasswordHasher:
    """Надежное хэширование на базе стандартной библиотеки PBKDF2-HMAC-SHA256."""

    def __init__(self, iterations: int = 100_000) -> None:
        self._iterations = iterations

    def hash(self, plain_password: str) -> str:
        salt = os.urandom(16).hex()
        dk = hashlib.pbkdf2_hmac(
            "sha256",
            plain_password.encode("utf-8"),
            salt.encode("utf-8"),
            self._iterations,
        ).hex()
        return f"pbkdf2_sha256${self._iterations}${salt}${dk}"

    def verify(self, plain_password: str, stored_hash: str) -> bool:
        try:
            algo, iter_str, salt, expected_hex = stored_hash.split("$", 3)
            if algo != "pbkdf2_sha256":
                return False
            iterations = int(iter_str)
            candidate_hex = hashlib.pbkdf2_hmac(
                "sha256",
                plain_password.encode("utf-8"),
                salt.encode("utf-8"),
                iterations,
            ).hex()
            return hmac.compare_digest(candidate_hex, expected_hex)
        except (ValueError, TypeError):
            return False


class HmacTokenService:
    """Компактная реализация JWT (HS256) без сторонних криптозависимостей."""

    def __init__(self, secret_key: str, ttl_seconds: int = 43200) -> None:
        self._secret = secret_key.encode("utf-8")
        self._ttl = ttl_seconds

    @staticmethod
    def _b64encode(data: bytes) -> str:
        return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")

    @staticmethod
    def _b64decode(text: str) -> bytes:
        padding = "=" * (-len(text) % 4)
        return base64.urlsafe_b64decode((text + padding).encode("ascii"))

    def create_token(self, payload: dict[str, Any]) -> str:
        now = int(time.time())
        body = {
            **payload,
            "iat": now,
            "exp": now + self._ttl,
        }
        header_b64 = self._b64encode(json.dumps({"alg": "HS256", "typ": "JWT"}).encode("utf-8"))
        payload_b64 = self._b64encode(json.dumps(body, ensure_ascii=False).encode("utf-8"))
        signing_input = f"{header_b64}.{payload_b64}".encode("ascii")
        sig = hmac.new(self._secret, signing_input, hashlib.sha256).digest()
        return f"{header_b64}.{payload_b64}.{self._b64encode(sig)}"

    def decode_token(self, token: str) -> dict[str, Any] | None:
        try:
            parts = token.split(".")
            if len(parts) != 3:
                return None
            header_b64, payload_b64, sig_b64 = parts
            signing_input = f"{header_b64}.{payload_b64}".encode("ascii")
            expected_sig = hmac.new(self._secret, signing_input, hashlib.sha256).digest()
            actual_sig = self._b64decode(sig_b64)
            if not hmac.compare_digest(expected_sig, actual_sig):
                return None
            payload = json.loads(self._b64decode(payload_b64).decode("utf-8"))
            if int(payload.get("exp", 0)) < int(time.time()):
                return None
            return payload
        except Exception:
            return None