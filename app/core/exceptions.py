"""
Global exception classes and handlers for FinSight.

Custom exceptions decouple business logic from HTTP concerns.
The ``register_exception_handlers`` function wires everything up in one call.
"""

import logging

from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

logger = logging.getLogger(__name__)


# --------------------------------------------------------------------------- #
# Custom exception classes
# --------------------------------------------------------------------------- #

class NotFoundException(Exception):
    def __init__(self, detail: str = "Resource not found"):
        self.detail = detail


class ForbiddenException(Exception):
    def __init__(self, detail: str = "You do not have permission to perform this action"):
        self.detail = detail


class UnauthorizedException(Exception):
    def __init__(self, detail: str = "Authentication required"):
        self.detail = detail


class DuplicateResourceException(Exception):
    def __init__(self, detail: str = "Resource already exists"):
        self.detail = detail


class BadRequestException(Exception):
    def __init__(self, detail: str = "Invalid request"):
        self.detail = detail


# --------------------------------------------------------------------------- #
# Handler functions
# --------------------------------------------------------------------------- #

async def not_found_handler(request: Request, exc: NotFoundException) -> JSONResponse:
    return JSONResponse(
        status_code=404,
        content={"detail": exc.detail, "status": "error", "code": 404},
    )


async def forbidden_handler(request: Request, exc: ForbiddenException) -> JSONResponse:
    return JSONResponse(
        status_code=403,
        content={"detail": exc.detail, "status": "error", "code": 403},
    )


async def unauthorized_handler(request: Request, exc: UnauthorizedException) -> JSONResponse:
    return JSONResponse(
        status_code=401,
        content={"detail": exc.detail, "status": "error", "code": 401},
    )


async def duplicate_resource_handler(request: Request, exc: DuplicateResourceException) -> JSONResponse:
    return JSONResponse(
        status_code=400,
        content={"detail": exc.detail, "status": "error", "code": 400},
    )


async def bad_request_handler(request: Request, exc: BadRequestException) -> JSONResponse:
    return JSONResponse(
        status_code=400,
        content={"detail": exc.detail, "status": "error", "code": 400},
    )


async def validation_exception_handler(request: Request, exc: RequestValidationError) -> JSONResponse:
    errors = exc.errors()
    first_error = errors[0] if errors else {}
    field = " → ".join(str(loc) for loc in first_error.get("loc", []))
    msg = first_error.get("msg", "Validation error")
    detail = f"{field}: {msg}" if field else msg
    return JSONResponse(
        status_code=422,
        content={"detail": detail, "status": "error", "code": 422},
    )


async def http_exception_handler(request: Request, exc: HTTPException) -> JSONResponse:
    return JSONResponse(
        status_code=exc.status_code,
        content={"detail": exc.detail, "status": "error", "code": exc.status_code},
    )


async def generic_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    logger.error(f"Unhandled exception: {exc}", exc_info=True)
    return JSONResponse(
        status_code=500,
        content={"detail": "An internal server error occurred", "status": "error", "code": 500},
    )


# --------------------------------------------------------------------------- #
# Registration helper
# --------------------------------------------------------------------------- #

def register_exception_handlers(app: FastAPI) -> None:
    """Register all custom exception handlers on the FastAPI application."""
    app.add_exception_handler(NotFoundException, not_found_handler)
    app.add_exception_handler(ForbiddenException, forbidden_handler)
    app.add_exception_handler(UnauthorizedException, unauthorized_handler)
    app.add_exception_handler(DuplicateResourceException, duplicate_resource_handler)
    app.add_exception_handler(BadRequestException, bad_request_handler)
    app.add_exception_handler(RequestValidationError, validation_exception_handler)
    app.add_exception_handler(HTTPException, http_exception_handler)
    app.add_exception_handler(Exception, generic_exception_handler)
