from typing import Annotated

from fastapi import Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict, Field

PositiveInt = Annotated[int, Field(gt=0, le=2**63 - 1)]


class Body(BaseModel):
    model_config = ConfigDict(strict=True, extra="forbid")


class ApiError(Exception):
    def __init__(self, status, code):
        self.status = status
        self.code = code


async def api_error(request: Request, error: ApiError):
    return JSONResponse({"error": error.code}, status_code=error.status)


async def invalid_request(request: Request, error: RequestValidationError):
    return JSONResponse({"error": "invalid_request"}, status_code=422)
