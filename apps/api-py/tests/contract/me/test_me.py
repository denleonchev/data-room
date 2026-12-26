from datetime import timedelta

import httpx2
import pytest

from tests.contract.common.factories.base import get_utc_now
from tests.contract.common.factories.users import UserSessionFactory
from tests.contract.common.helpers import (
    SESSION_COOKIE_NAME,
    build_session_cookie,
    sign_session_token,
)

pytestmark = pytest.mark.python_pending

UNAUTHORIZED = {"statusCode": 401, "message": "Unauthorized"}


def get_me(api_client: httpx2.Client, session_cookie: str | None) -> httpx2.Response:
    headers = (
        {"Cookie": f"{SESSION_COOKIE_NAME}={session_cookie}"} if session_cookie else {}
    )
    return api_client.get("/me", headers=headers)


def test_me_returns_the_signed_in_user(api_client: httpx2.Client) -> None:
    session = UserSessionFactory()

    response = get_me(api_client, build_session_cookie(session.token))

    assert response.status_code == 200
    assert response.json() == {
        "user": {
            "id": session.user.id,
            "email": session.user.email,
            "name": session.user.name,
            "image": None,
            "emailVerified": True,
        }
    }


def test_me_is_401_without_a_session_cookie(api_client: httpx2.Client) -> None:
    response = get_me(api_client, None)

    assert response.status_code == 401
    assert response.json() == UNAUTHORIZED


def test_me_is_401_when_the_signature_is_tampered_with(
    api_client: httpx2.Client,
) -> None:
    session = UserSessionFactory()

    response = get_me(api_client, sign_session_token(session.token, "another-secret"))

    assert response.status_code == 401
    assert response.json() == UNAUTHORIZED


def test_me_is_401_for_an_unknown_session_token(api_client: httpx2.Client) -> None:
    response = get_me(api_client, build_session_cookie("unknown-token"))

    assert response.status_code == 401
    assert response.json() == UNAUTHORIZED


def test_me_is_401_when_the_session_has_expired(api_client: httpx2.Client) -> None:
    session = UserSessionFactory(expires_at=get_utc_now() - timedelta(seconds=1))

    response = get_me(api_client, build_session_cookie(session.token))

    assert response.status_code == 401
    assert response.json() == UNAUTHORIZED
