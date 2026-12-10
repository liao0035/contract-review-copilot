from pathlib import Path

import pymupdf
import pytest

SAMPLE_DOCS = Path(__file__).resolve().parents[2] / "sample_docs"


@pytest.fixture
def sample_contract() -> bytes:
    return (SAMPLE_DOCS / "sample_vendor_contract.txt").read_bytes()


@pytest.fixture
def make_pdf():
    """Build an in-memory PDF with one page per string ('' = blank page)."""

    def _make(*page_texts: str, **save_options) -> bytes:
        with pymupdf.open() as doc:
            for text in page_texts:
                page = doc.new_page()
                if text:
                    page.insert_text((72, 72), text)
            return doc.tobytes(**save_options)

    return _make
