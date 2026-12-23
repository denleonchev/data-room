import logging
from typing import Literal

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from app.config import settings
from app.db import SessionDep

logger = logging.getLogger(__name__)


class Health(BaseModel):
    status: Literal["ok"]
    service: str


def create_app() -> FastAPI:
    app = FastAPI(title="Data Room API")
    app.add_middleware(
        CORSMiddleware,
        allow_origins=[settings.cors_origin],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.get(
        "/health",
        response_model=Health,
        responses={503: {"description": "The database is unreachable"}},
    )
    async def check_health(  # pyright: ignore[reportUnusedFunction]
        session: SessionDep,
    ) -> Health | JSONResponse:
        try:
            await session.execute(text("SELECT 1"))
        except (SQLAlchemyError, OSError, TimeoutError) as error:
            logger.warning("health check: database unreachable: %r", error)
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
