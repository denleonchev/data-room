import pytest

from app.auth.current_user import find_signed_token
from app.auth.service import verify_session_token

# Signed by better-call's signCookieValue with the secret from conftest.py.
SESSION_COOKIE = (
    "session-token.2kLk8z%2BsO1BEt42dR%2F6%2F%2BdzPBHy%2FRd2s1x3gfHNARGg%3D"
)


@pytest.mark.parametrize(
    "cookie_name",
    ["better-auth.session_token", "__Secure-better-auth.session_token"],
)
def test_better_auth_cookie_is_accepted_under_either_name(cookie_name: str) -> None:
    signed_token = find_signed_token({cookie_name: SESSION_COOKIE})

    assert signed_token is not None
    assert verify_session_token(signed_token) == "session-token"


@pytest.mark.parametrize(
    "signed_token",
    ["", ".", "session-token", "session-token.", "session-token.я", "\x00.\ufffd"],
)
def test_malformed_signed_token_is_rejected(signed_token: str) -> None:
    assert verify_session_token(signed_token) is None
