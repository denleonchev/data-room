import logging
from typing import Annotated

from fastapi import Depends
from sqlalchemy.exc import SQLAlchemyError

from app.health.errors import DatabaseUnreachableError
from app.health.repository import HealthRepository

logger = logging.getLogger(__name__)


class HealthService:
    def __init__(self, repository: Annotated[HealthRepository, Depends()]) -> None:
        self.repository = repository

    async def check_database(self) -> None:
        try:
            await self.repository.ping_database()
        except (SQLAlchemyError, OSError, TimeoutError) as error:
            logger.warning("health check: database unreachable: %r", error)
            raise DatabaseUnreachableError from error
