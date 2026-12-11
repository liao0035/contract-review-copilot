import pytest
from pydantic import BaseModel, ValidationError

from app.domain.documents import SanitizedDocument
from app.ingestion.parsers import parse_document
from app.ingestion.service import ingest

PII_VALUES = ["s.jenkins@apexcloud-demo.ca", "(416) 555-0198", "TD-99482710-883"]


def test_sample_contract_is_fully_sanitized(sample_contract):
    doc = ingest("sample_vendor_contract.txt", sample_contract)
    # Line wrapping is not significant (PDFs wrap mid-phrase all the time).
    text = " ".join(" ".join(page.text for page in doc.pages).split())

    assert (doc.stats.email, doc.stats.phone, doc.stats.account) == (1, 1, 1)
    assert doc.stats.total == 3
    for value in PII_VALUES:
        assert value not in doc.model_dump_json()
    # Terms the compliance audit depends on must survive.
    for term in ["$120,000 USD", "(Net 15)", "ninety (90) days", "State of Delaware"]:
        assert term in text


def test_pdf_stats_are_summed_across_pages(make_pdf):
    doc = ingest("c.pdf", make_pdf("a@b.ca", "c@d.ca 416-555-0198"))

    assert (doc.stats.email, doc.stats.phone) == (2, 1)
    assert [p.page_number for p in doc.pages] == [1, 2]


def test_filename_is_redacted_but_not_counted():
    doc = ingest("a@b.ca.txt", b"no personal data here")

    assert "a@b.ca" not in doc.filename
    assert doc.stats.total == 0


def test_raw_document_cannot_pass_as_sanitized():
    class LlmInput(BaseModel):
        document: SanitizedDocument

    with pytest.raises(ValidationError):
        LlmInput(document=parse_document("c.txt", b"a@b.ca"))
