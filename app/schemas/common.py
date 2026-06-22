from pydantic import BaseModel


class SuccessResponse(BaseModel):
    success: bool = True
    data: dict | list | None = None


class ErrorResponse(BaseModel):
    success: bool = False
    error: str
    error_id: str | None = None
