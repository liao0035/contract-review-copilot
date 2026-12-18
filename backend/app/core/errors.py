"""HTTP-level errors. Domain code raises its own exceptions instead."""


class ApiError(Exception):
    """Base error carrying an HTTP status code."""

    def __init__(self, message: str, status: int, code: str | None = None):
        super().__init__(message)
        self.message = message
        self.status = status
        # Names the kind of failure for the frontend, when it needs to know.
        self.code = code


class BadRequestError(ApiError):
    """400 BAD REQUEST error."""

    def __init__(self, message: str = "Bad request."):
        super().__init__(message, 400)


class DailyLimitReachedError(ApiError):
    """429 TOO MANY REQUESTS error: today's analyses are used up."""

    def __init__(self, limit: int, timezone: str):
        super().__init__(
            f"Today's limit of {limit} analyses has been reached. "
            f"Try again tomorrow (the day changes at midnight, {timezone} time).",
            429,
            "daily_limit_reached",
        )


class ServiceUnavailableError(ApiError):
    """503 SERVICE UNAVAILABLE error."""

    def __init__(self, message: str = "Service unavailable."):
        super().__init__(message, 503)
