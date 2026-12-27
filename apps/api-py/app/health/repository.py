from sqlalchemy import text

from app.db import SessionDep


class HealthRepository:
    def __init__(self, db_session: SessionDep) -> None:
        self.db_session = db_session

    async def ping_database(self) -> None:
        await self.db_session.execute(text("SELECT 1"))
