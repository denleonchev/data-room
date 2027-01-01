from fastapi import Request
from fastapi.responses import JSONResponse

from app.nodes.errors import (
    NodeMoveIntoOwnSubtreeError,
    NodeNameConflictError,
    NodeNotFoundError,
    RootNodeError,
    TreeTooDeepError,
)

STATUS_CODES: dict[type[Exception], int] = {
    NodeNotFoundError: 404,
    NodeNameConflictError: 409,
    TreeTooDeepError: 400,
    RootNodeError: 400,
    NodeMoveIntoOwnSubtreeError: 400,
}


async def handle_node_error(_request: Request, error: Exception) -> JSONResponse:
    status_code = STATUS_CODES[type(error)]
    return JSONResponse(
        status_code=status_code,
        content={
            "statusCode": status_code,
            "message": str(error),
            "error": type(error).__name__,
        },
    )
