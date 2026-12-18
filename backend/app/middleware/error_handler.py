"""Turns every failure into `{"error": {"message": ...}}`."""

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException

from app.agents.service import NotAwaitingApprovalError, UnknownReviewError
from app.core.errors import ApiError
from app.ingestion.errors import IngestionError, UnsupportedFileTypeError
from app.llm.client import LLMError

# Domain exceptions whose messages are safe to show. Subclasses match first.
_DOMAIN_STATUS = {
    UnsupportedFileTypeError: 415,
    IngestionError: 422,
    UnknownReviewError: 404,
    NotAwaitingApprovalError: 409,
}

# HTTP status for each kind of model failure (`LLMError.code`).
_LLM_STATUS = {
    "quota_exceeded": 429,
    "service_busy": 503,
    "invalid_credentials": 502,
    "llm_failed": 502,
}


def error_response(
    status: int,
    message: str,
    headers: dict | None = None,
    code: str | None = None,
) -> JSONResponse:
    """`code`, when given, names the kind of failure for the frontend."""
    error = {"message": message} if code is None else {"message": message, "code": code}
    return JSONResponse({"error": error}, status_code=status, headers=headers)


def _handle_domain(_request: Request, error: Exception) -> JSONResponse:
    status = next(
        _DOMAIN_STATUS[cls] for cls in type(error).__mro__ if cls in _DOMAIN_STATUS
    )
    return error_response(status, str(error))


def _handle_llm(_request: Request, error: LLMError) -> JSONResponse:
    status = _LLM_STATUS.get(error.code, 502)
    return error_response(status, str(error), code=error.code)


def _handle_api(_request: Request, error: ApiError) -> JSONResponse:
    return error_response(error.status, error.message, code=error.code)


def _handle_http(_request: Request, error: HTTPException) -> JSONResponse:
    return error_response(error.status_code, str(error.detail), error.headers)


def _handle_validation(
    _request: Request, error: RequestValidationError
) -> JSONResponse:
    # Never echo the input back: it can hold contract text.
    problems = "; ".join(
        f"{'.'.join(str(part) for part in item['loc'])}: {item['msg']}"
        for item in error.errors()
    )
    return error_response(422, f"Invalid request: {problems}")


def _handle_unexpected(_request: Request, _exception: Exception) -> JSONResponse:
    return error_response(500, "Internal server error.")


def register_error_handlers(app: FastAPI) -> None:
    for exception_class in _DOMAIN_STATUS:
        app.add_exception_handler(exception_class, _handle_domain)
    app.add_exception_handler(LLMError, _handle_llm)
    app.add_exception_handler(ApiError, _handle_api)
    app.add_exception_handler(HTTPException, _handle_http)
    app.add_exception_handler(RequestValidationError, _handle_validation)
    app.add_exception_handler(Exception, _handle_unexpected)
