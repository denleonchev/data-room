from typing import Annotated

from fastapi import APIRouter, Depends
from fastapi.responses import JSONResponse

from app.health.errors import DatabaseUnreachableError
from app.health.schemas import HealthDto
from app.health.service import HealthService

router = APIRouter()


@router.get(
    "/health",
    response_model=HealthDto,
    responses={503: {"description": "The database is unreachable"}},
)
async def check_health(
    health_service: Annotated[HealthService, Depends()],
) -> HealthDto | JSONResponse:
    try:
        await health_service.check_database()
    except DatabaseUnreachableError:
        return JSONResponse(
            status_code=503,
            content={
                "statusCode": 503,
                "message": "Database unreachable",
                "error": "Service Unavailable",
            },
        )
    return HealthDto(status="ok", service="api")
