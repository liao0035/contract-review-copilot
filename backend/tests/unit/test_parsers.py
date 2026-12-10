import pymupdf
import pytest

from app.ingestion.errors import (
    EncryptedDocumentError,
    NoExtractableTextError,
    UnreadableDocumentError,
    UnsupportedFileTypeError,
)
from app.ingestion.parsers import parse_document


def test_pdf_pages_are_numbered_from_one(make_pdf):
    doc = parse_document("c.PDF", make_pdf("First page", "Second page"))

    assert [p.page_number for p in doc.pages] == [1, 2]
    assert "First page" in doc.pages[0].text
    assert "Second page" in doc.pages[1].text


def test_blank_pdf_page_keeps_later_page_numbers(make_pdf):
    doc = parse_document("c.pdf", make_pdf("First", "", "Third"))

    assert [p.page_number for p in doc.pages] == [1, 2, 3]
    assert "Third" in doc.pages[2].text


def test_encrypted_pdf_is_rejected(make_pdf):
    data = make_pdf(
        "secret",
        encryption=pymupdf.PDF_ENCRYPT_AES_256,
        user_pw="user",
        owner_pw="owner",
    )

    with pytest.raises(EncryptedDocumentError):
        parse_document("c.pdf", data)


def test_pdf_without_any_text_is_rejected(make_pdf):
    with pytest.raises(NoExtractableTextError):
        parse_document("c.pdf", make_pdf(""))


def test_pdf_with_a_scanned_page_is_rejected():
    # A partially scanned contract must not be audited as if it were complete.
    with pymupdf.open() as source:
        source.new_page().insert_text((72, 72), "scanned clause")
        image = source[0].get_pixmap()
    with pymupdf.open() as doc:
        doc.new_page().insert_text((72, 72), "typed clause")
        scanned = doc.new_page()
        scanned.insert_image(scanned.rect, pixmap=image)
        data = doc.tobytes()

    with pytest.raises(NoExtractableTextError, match="page 2"):
        parse_document("c.pdf", data)


@pytest.mark.parametrize("data", [b"", b"this is not a pdf"])
def test_corrupt_pdf_is_rejected(data):
    with pytest.raises(UnreadableDocumentError):
        parse_document("c.pdf", data)


def test_txt_without_form_feed_is_one_page():
    doc = parse_document("c.txt", "\ufeffhello\nworld".encode("utf-8"))

    assert [(p.page_number, p.text) for p in doc.pages] == [(1, "hello\nworld")]


def test_txt_splits_pages_on_form_feed():
    doc = parse_document("c.txt", b"one\ftwo\f")

    assert [(p.page_number, p.text) for p in doc.pages] == [(1, "one"), (2, "two")]


def test_blank_txt_is_rejected():
    with pytest.raises(NoExtractableTextError):
        parse_document("c.txt", b"  \n ")


def test_non_utf8_txt_is_rejected():
    with pytest.raises(UnreadableDocumentError):
        parse_document("c.txt", b"\xff\xfe\x00bad")


def test_unsupported_extension_is_rejected():
    with pytest.raises(UnsupportedFileTypeError):
        parse_document("c.docx", b"data")


def test_raw_document_repr_hides_content():
    doc = parse_document("c.txt", b"a@b.ca")

    assert "a@b.ca" not in repr(doc)
