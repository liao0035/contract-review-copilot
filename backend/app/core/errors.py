"""HTTP-level errors. Domain code raises its own exceptions instead."""


class ApiError(Exception):
    """Base error carrying an HTTP status code."""

    def __init__(self, message: str, status: int):
        super().__init__(message)
        self.message = message
        self.status = status


class BadRequestError(ApiError):
    """400 BAD REQUEST error."""

    def __init__(self, message: str = "Bad request."):
        super().__init__(message, 400)


class ServiceUnavailableError(ApiError):
    """503 SERVICE UNAVAILABLE error."""

    def __init__(self, message: str = "Service unavailable."):
        super().__init__(message, 503)
