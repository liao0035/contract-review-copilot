import pytest

from app.rag.policy_store import Policy, PolicyStore, load_policies


def test_loads_every_policy_from_the_corporate_document(policies):
    assert [p.policy_id for p in policies] == ["1.1", "1.2", "2.1", "3.1", "3.2", "4.1", "4.2"]
    assert policies[0].title == "Standard Payment Terms"
    assert "Net 45" in policies[0].text


def test_document_without_policies_is_an_error(tmp_path):
    path = tmp_path / "empty.md"
    path.write_text("# Nothing here")

    with pytest.raises(ValueError):
        load_policies(path)


def test_store_lists_all_and_searches(policy_store, policies):
    assert policy_store.all() == policies
    assert len(policy_store.search("governing law", limit=2)) == 2


def test_reindexing_removes_deleted_policies(chroma_client, embedder):
    old = [Policy("1.1", "A", "a"), Policy("9.9", "B", "b")]
    PolicyStore(old, chroma_client, embedder)
    store = PolicyStore(old[:1], chroma_client, embedder)

    assert [p.policy_id for p in store.search("anything", limit=5)] == ["1.1"]
