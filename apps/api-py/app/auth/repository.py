from datetime import UTC, datetime

from sqlalchemy import select

from app.auth.models import User, UserSession
from app.db import SessionDep


class AuthRepository:
    def __init__(self, db_session: SessionDep) -> None:
        self.db_session = db_session

    async def find_user_by_session_token(self, token: str) -> User | None:
        # The column has no time zone, and asyncpg rejects an aware datetime for it.
        now = datetime.now(UTC).replace(tzinfo=None)
        return await self.db_session.scalar(
            select(User)
            .join(UserSession, UserSession.user_id == User.id)
            .where(UserSession.token == token, UserSession.expires_at >= now)
        )
