import base64
import hashlib
import hmac
import os
from urllib.parse import quote

import httpx2

from app.auth.models import User
from tests.contract.common.factories.users import UserSessionFactory

SESSION_COOKIE_NAME = "better-auth.session_token"

UNAUTHORIZED = {"statusCode": 401, "message": "Unauthorized"}
NODE_NOT_FOUND = {
    "statusCode": 404,
    "message": "Node not found",
    "error": "NodeNotFoundError",
}


def sign_session_token(token: str, secret: str) -> str:
    digest = hmac.new(secret.encode(), token.encode(), hashlib.sha256).digest()
    return quote(f"{token}.{base64.b64encode(digest).decode()}", safe="")


def build_session_cookie(token: str) -> str:
    return sign_session_token(token, os.environ["BETTER_AUTH_SECRET"])


def build_session_headers(user: User) -> dict[str, str]:
    session = UserSessionFactory(user=user)
    return {"Cookie": f"{SESSION_COOKIE_NAME}={build_session_cookie(session.token)}"}


def get_as_user(
    api_client: httpx2.Client,
    user: User,
    path: str,
    params: dict[str, str] | None = None,
) -> httpx2.Response:
    return api_client.get(path, params=params, headers=build_session_headers(user))


def post_as_user(
    api_client: httpx2.Client, user: User, path: str, body: dict[str, str]
) -> httpx2.Response:
    return api_client.post(path, json=body, headers=build_session_headers(user))


def patch_as_user(
    api_client: httpx2.Client, user: User, path: str, body: dict[str, str]
) -> httpx2.Response:
    return api_client.patch(path, json=body, headers=build_session_headers(user))


def build_name_conflict(name: str) -> dict[str, int | str]:
    return {
        "statusCode": 409,
        "message": f'A file or folder named "{name}" already exists here',
        "error": "NodeNameConflictError",
    }


def delete_as_user(api_client: httpx2.Client, user: User, path: str) -> httpx2.Response:
    return api_client.delete(path, headers=build_session_headers(user))
