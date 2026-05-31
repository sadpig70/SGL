"""TestAuditImmutable — hash chain tamper detection (DESIGN: Tests.TestAuditImmutable)."""
from sgl.audit import AuditStore


def test_append_builds_chain():
    store = AuditStore()
    store.append("ingest", {"id": "x"})
    store.append("normalize", {"type": "earthquake"})
    assert len(store.chain) == 2
    assert store.chain[1]["prev"] == store.chain[0]["hash"]


def test_chain_verifies_clean():
    store = AuditStore()
    for i in range(5):
        store.append(f"step{i}", {"i": i})
    assert store.verify() is True


def test_tamper_data_detected():
    store = AuditStore()
    store.append("a", {"v": 1})
    store.append("b", {"v": 2})
    store._chain[0]["data"]["v"] = 999     # tamper
    assert store.verify() is False


def test_tamper_order_detected():
    store = AuditStore()
    store.append("a", {"v": 1})
    store.append("b", {"v": 2})
    store._chain[1]["prev"] = "0" * 64     # link tamper
    assert store.verify() is False


def test_empty_chain_valid():
    assert AuditStore().verify() is True
