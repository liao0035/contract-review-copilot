"""Turns uploaded bytes into a RawDocument. Nothing is written to disk."""

from pathlib import PurePath

import pymupdf

from app.domain.documents import Page, RawDocument
from app.ingestion.errors import (
    EncryptedDocumentError,
    NoExtractableTextError,
    UnreadableDocumentError,
    UnsupportedFileTypeError,
)


def _pdf_page_texts(data: bytes) -> list[str]:
    try:
        doc = pymupdf.open(stream=data, filetype="pdf")
    except (pymupdf.FileDataError, ValueError) as exc:
        raise UnreadableDocumentError("The PDF is corrupt or empty.") from exc

    with doc:
        if doc.needs_pass:
            raise EncryptedDocumentError("The PDF is password protected.")
        if doc.page_count == 0:
            raise UnreadableDocumentError("The PDF has no readable pages.")

        texts = []
        for number, page in enumerate(doc, start=1):
            text = page.get_text(sort=True)
            # Images without text means a scan; auditing it would miss clauses.
            if not text.strip() and page.get_images():
                raise NoExtractableTextError(
                    f"No text on page {number}; it looks scanned (OCR is not supported)."
                )
            texts.append(text)
        return texts


def _txt_page_texts(data: bytes) -> list[str]:
    try:
        text = data.decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        raise UnreadableDocumentError("Text files must be UTF-8 encoded.") from exc
    return text.removesuffix("\f").split("\f")


_PARSERS = {".pdf": _pdf_page_texts, ".txt": _txt_page_texts}


def parse_document(filename: str, data: bytes) -> RawDocument:
    parser = _PARSERS.get(PurePath(filename).suffix.lower())
    if parser is None:
        raise UnsupportedFileTypeError("Only PDF and TXT files are supported.")

    texts = parser(data)
    if not any(t.strip() for t in texts):
        raise NoExtractableTextError("The document contains no extractable text.")

    pages = tuple(Page(page_number=n, text=t) for n, t in enumerate(texts, start=1))
    return RawDocument(filename=filename, pages=pages)
