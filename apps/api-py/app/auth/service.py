import base64
import hashlib
import hmac
from typing import Annotated

from fastapi import Depends

from app.auth.errors import UnauthorizedError
from app.auth.models import User
from app.auth.repository import AuthRepository
from app.config import settings


def verify_session_token(signed_token: str) -> str | None:
    token, _, signature = signed_token.rpartition(".")
    digest = hmac.digest(
        settings.better_auth_secret.encode(), token.encode(), hashlib.sha256
    )
    is_valid = hmac.compare_digest(base64.b64encode(digest), signature.encode())
    return token if token and is_valid else None


class AuthService:
    def __init__(self, repository: Annotated[AuthRepository, Depends()]) -> None:
        self.repository = repository

    async def get_user_by_signed_token(self, signed_token: str) -> User:
        token = verify_session_token(signed_token)
        if token is None:
            raise UnauthorizedError
        user = await self.repository.find_user_by_session_token(token)
        if user is None:
            raise UnauthorizedError
        return user
