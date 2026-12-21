from typing import Literal

from fastapi import FastAPI
from pydantic import BaseModel


class Health(BaseModel):
    status: Literal["ok"]
    service: str


def create_app() -> FastAPI:
    app = FastAPI(title="Data Room API")

    @app.get("/health")
    async def health() -> Health:  # pyright: ignore[reportUnusedFunction]
        # Same body as the NestJS health check: the contract is identical.
        return Health(status="ok", service="api")

    return app


app = create_app()
