"""Response envelopes. Errors are shaped in `middleware/error_handler.py`."""

from typing import Generic, Literal, TypeVar

from pydantic import BaseModel

T = TypeVar("T")


class DataResponse(BaseModel, Generic[T]):
    data: T


class Health(BaseModel):
    status: Literal["ok"] = "ok"
