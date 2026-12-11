import uuid
from pathlib import Path

import chromadb
import pymupdf
import pytest
from chromadb.api.types import EmbeddingFunction
from chromadb.config import Settings as ChromaSettings

from app.rag.policy_store import PolicyStore, load_policies

SAMPLE_DOCS = Path(__file__).resolve().parents[2] / "sample_docs"


class FakeEmbedding(EmbeddingFunction):
    """Deterministic, offline stand-in so tests never download a model."""

    def __init__(self):
        pass

    def __call__(self, input):
        return [[float(len(t)), float(t.count("a")), float(t.count("e")), 1.0] for t in input]

    @staticmethod
    def name():
        return "fake"

    def get_config(self):
        return {}

    @staticmethod
    def build_from_config(config):
        return FakeEmbedding()


@pytest.fixture
def embedder():
    return FakeEmbedding()


@pytest.fixture
def chroma_client(tmp_path):
    # A directory per test: in-memory clients share state within one process.
    return chromadb.PersistentClient(
        path=tmp_path / uuid.uuid4().hex, settings=ChromaSettings(anonymized_telemetry=False)
    )


@pytest.fixture
def policies():
    return load_policies(SAMPLE_DOCS / "corporate_policy.md")


@pytest.fixture
def policy_store(policies, chroma_client, embedder):
    return PolicyStore(policies, chroma_client, embedder)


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
