import logging
from typing import Literal

from fastapi import FastAPI
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from app.db import SessionDep

logger = logging.getLogger(__name__)


class Health(BaseModel):
    status: Literal["ok"]
    service: str


def create_app() -> FastAPI:
    app = FastAPI(title="Data Room API")

    @app.get(
        "/health",
        response_model=Health,
        responses={503: {"description": "The database is unreachable"}},
    )
    async def health(  # pyright: ignore[reportUnusedFunction]
        session: SessionDep,
    ) -> Health | JSONResponse:
        try:
            await session.execute(text("SELECT 1"))
        except (SQLAlchemyError, OSError, TimeoutError):
            logger.exception("health check: database unreachable")
            return JSONResponse(
                status_code=503,
                content={
                    "statusCode": 503,
                    "message": "Database unreachable",
                    "error": "Service Unavailable",
                },
            )
        return Health(status="ok", service="api")

    return app


app = create_app()
