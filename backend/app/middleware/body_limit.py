"""Rejects a declared oversized body with our error shape.

The routes' `max_body_size` still enforces the limit on the bytes actually
received. But when Content-Length is already too large, Starlette replaces any
response with plain text, so that case has to be answered before routing.
"""

from collections.abc import Awaitable, Callable

from fastapi import Request, Response

from app.core.config import MAX_UPLOAD_BYTES
from app.middleware.error_handler import error_response


async def reject_oversized_body(
    request: Request, call_next: Callable[[Request], Awaitable[Response]]
) -> Response:
    length = request.headers.get("content-length", "")
    if length.isdigit() and int(length) > MAX_UPLOAD_BYTES:
        return error_response(413, "Content Too Large")
    return await call_next(request)
