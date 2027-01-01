from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.auth.errors import UnauthorizedError
from app.auth.router import router as auth_router
from app.config import settings
from app.health.router import router as health_router
from app.nodes.router import router as nodes_router


async def handle_unauthorized(_request: Request, _error: Exception) -> JSONResponse:
    return JSONResponse(
        status_code=401,
        content={"statusCode": 401, "message": "Unauthorized"},
    )


def create_app() -> FastAPI:
    app = FastAPI(title="Data Room API")
    app.add_middleware(
        CORSMiddleware,
        allow_origins=[settings.cors_origin],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    app.add_exception_handler(UnauthorizedError, handle_unauthorized)
    app.include_router(health_router)
    app.include_router(auth_router)
    app.include_router(nodes_router)
    return app


app = create_app()
