import base64
import hashlib
import hmac
import os
from urllib.parse import quote

SESSION_COOKIE_NAME = "better-auth.session_token"


def sign_session_token(token: str, secret: str) -> str:
    digest = hmac.new(secret.encode(), token.encode(), hashlib.sha256).digest()
    return quote(f"{token}.{base64.b64encode(digest).decode()}", safe="")


def build_session_cookie(token: str) -> str:
    return sign_session_token(token, os.environ["BETTER_AUTH_SECRET"])
