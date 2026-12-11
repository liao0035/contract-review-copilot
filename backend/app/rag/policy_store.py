"""Indexes the corporate policy document in ChromaDB, one entry per policy."""

import re
from dataclasses import dataclass
from pathlib import Path

import chromadb
from chromadb.api import ClientAPI
from chromadb.config import Settings as ChromaSettings

_POLICY_LINE = re.compile(
    r"^- \*\*Policy (?P<id>\d+\.\d+) \((?P<title>.+?)\)\*\*:\s*(?P<text>.+)$", re.MULTILINE
)
_COLLECTION = "corporate_policy"


@dataclass(frozen=True)
class Policy:
    policy_id: str
    title: str
    text: str


def load_policies(path: Path) -> list[Policy]:
    content = path.read_text(encoding="utf-8")
    policies = [
        Policy(m["id"], m["title"], m["text"].replace("**", "").strip())
        for m in _POLICY_LINE.finditer(content)
    ]
    if not policies:
        raise ValueError(f"No policies found in {path.name}.")
    return policies


def persistent_client(path: Path) -> ClientAPI:
    return chromadb.PersistentClient(
        path=path, settings=ChromaSettings(anonymized_telemetry=False)
    )


class PolicyStore:
    def __init__(self, policies: list[Policy], client: ClientAPI, embedding_function=None):
        """Without an embedding function, Chroma's local default model is used."""
        self._policies = {p.policy_id: p for p in policies}
        options = {"embedding_function": embedding_function} if embedding_function else {}
        self._collection = client.get_or_create_collection(_COLLECTION, **options)

        stale = set(self._collection.get()["ids"]) - set(self._policies)
        if stale:
            self._collection.delete(ids=list(stale))
        self._collection.upsert(
            ids=list(self._policies),
            documents=[f"{p.title}: {p.text}" for p in self._policies.values()],
        )

    def all(self) -> list[Policy]:
        return list(self._policies.values())

    def search(self, query: str, *, limit: int = 2) -> list[Policy]:
        result = self._collection.query(
            query_texts=[query], n_results=min(limit, len(self._policies))
        )
        return [self._policies[i] for i in result["ids"][0]]
