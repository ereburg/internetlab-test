import traceback
from uuid import uuid4

from fastapi import Request
from fastapi.responses import JSONResponse

from app.utils.logger import logger


class AppError(Exception):
    def __init__(self, message: str, status_code: int = 400):
        self.message = message
        self.status_code = status_code


class AIFallbackError(AppError):
    def __init__(self, message: str = "AI service unavailable, using fallback"):
        super().__init__(message, status_code=503)


async def global_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    error_id = uuid4().hex[:8]

    if isinstance(exc, AppError):
        logger.warning(
            "App error",
            extra={
                "request_id": error_id,
                "path": str(request.url.path),
                "status": exc.status_code,
                "error": exc.message,
            },
        )
        return JSONResponse(
            {"success": False, "error": exc.message, "error_id": error_id},
            status_code=exc.status_code,
        )

    logger.error(
        "Unhandled exception",
        extra={
            "request_id": error_id,
            "path": str(request.url.path),
            "traceback": "".join(
                traceback.format_exception(type(exc), exc, exc.__traceback__)
            ),
        },
    )
    return JSONResponse(
        {"success": False, "error": "Internal server error", "error_id": error_id},
        status_code=500,
    )
