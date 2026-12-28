from collections.abc import Mapping
from typing import Annotated
from urllib.parse import unquote

from fastapi import Depends, Request

from app.auth.errors import UnauthorizedError
from app.auth.models import User
from app.auth.service import AuthService

SESSION_COOKIE_NAME = "better-auth.session_token"
SECURE_SESSION_COOKIE_NAME = f"__Secure-{SESSION_COOKIE_NAME}"


def find_signed_token(cookies: Mapping[str, str]) -> str | None:
    cookie = cookies.get(SECURE_SESSION_COOKIE_NAME) or cookies.get(SESSION_COOKIE_NAME)
    # Better Auth percent-encodes the value and Starlette leaves it encoded.
    return unquote(cookie) if cookie else None


async def get_current_user(
    request: Request, auth_service: Annotated[AuthService, Depends()]
) -> User:
    signed_token = find_signed_token(request.cookies)
    if signed_token is None:
        raise UnauthorizedError
    return await auth_service.get_user_by_signed_token(signed_token)


CurrentUser = Annotated[User, Depends(get_current_user)]
