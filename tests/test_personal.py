import os, time
from app.database.personal import Personal, safe, edit_summary, summarize
from app.database.history import History
from app.ai.conversation.interview import Memory
from app.ai.embeddings import rank
from app.core.config import Settings
import pytest, numpy as np


@pytest.fixture
def store(tmp_path):
    obj = Personal(History(tmp_path), tmp_path)
    yield obj
    obj.db.close()


@pytest.mark.parametrize(
    "s",
    [
        "password is sunset",
        "card 4111 1111 1111 1111",
        "API_KEY=abcd",
        "name@example.com",
        "Bearer foo",
        "bank information",
        "पासवर्ड",
    ],
)
def test_sensitive(s):
    with pytest.raises(ValueError):
        safe(s)


def test_roundtrip(store, tmp_path):
    mem = Memory(
        objective="Dental clinic",
        requirements=["appointments"],
        prompt="Make a scheduling tool",
    )
    thread = store.history.save(mem)
    store.note("Technology", "Prefer modern Python.")
    with pytest.raises(ValueError):
        store.note("Technology", "Prefer modern Python.")
    store.approve(thread, mem)
    store.rate(thread, 2, {})
    store.note(
        "Interaction", summarize(mem), True, np.array([1, 0], dtype="<f4"), thread
    )
    prefs, vectors = store.inputs()
    assert "Python" in prefs[0] and rank(np.array([1.0, 0]), vectors, time.time()) == [
        summarize(mem)
    ]
    assert rank(np.array([0.0, 1]), vectors, time.time()) == []
    store.rate(thread, -1, {})
    assert not store.inputs()[1]
    file = tmp_path / "backup.json"
    store.export(file)
    store.clear("all")
    store.history.delete()
    store.restore(file, Settings())
    assert store.history.list()[0]["title"] == "Dental clinic"
    assert not store.inputs()[0] and store.dashboard(Settings())["examples"] == 0


def test_feedback_review(store):
    change = edit_summary(
        "a",
        "Please include all project requirements and test a schema with more test cases",
    )
    for t in ["a", "b", "c"]:
        store.rate(t, 2, change)
    note = store.dashboard(Settings())["notes"][0]
    assert not note["enabled"] and note["confidence"] < 1
    assert change["tone"] and change["technical depth"]


def test_quota(store):
    with pytest.raises(ValueError):
        store.reserve(Settings(storage=500), 500_000_000)


def test_storage_protection(store, tmp_path):
    store.note("Platform", "My private preference")
    if os.name == "nt":
        assert (
            b"My private preference" not in (tmp_path / "history.sqlite3").read_bytes()
        )
