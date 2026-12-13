"""Resolves what to analyze: an uploaded file or the bundled demo contract."""

from dataclasses import dataclass, field
from typing import Annotated

from fastapi import Depends, File, UploadFile

from app.core.config import Settings
from app.core.dependencies import get_settings
from app.core.errors import BadRequestError


@dataclass(frozen=True)
class Upload:
    filename: str
    # Raw, unredacted bytes: keep them out of reprs and tracebacks.
    data: bytes = field(repr=False)


def get_upload(
    settings: Annotated[Settings, Depends(get_settings)],
    file: Annotated[UploadFile | None, File()] = None,
    use_demo: bool = False,
) -> Upload:
    if (file is not None) == use_demo:
        raise BadRequestError("Send either a file or use_demo=true, not both.")
    if file is None:
        sample = settings.sample_contract_path
        return Upload(sample.name, sample.read_bytes())
    return Upload(file.filename or "", file.file.read())
