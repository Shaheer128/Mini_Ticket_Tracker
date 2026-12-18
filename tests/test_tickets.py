"""Pytest suite for Class 5 Mini Ticket Tracker.

Uses pytest's built-in `tmp_path` fixture so every test runs against its own
brand-new temporary SQLite file and never touches your real `tickets.db`.
"""

import sys
from pathlib import Path

from fastapi.testclient import TestClient

# Project root ko sys.path mein add karo taake `from app.main import create_app` chale.
# Add the project root to `sys.path` so imports from `app/` work.
STARTER_ROOT = Path(__file__).resolve().parents[1]
if str(STARTER_ROOT) not in sys.path:
    sys.path.insert(0, str(STARTER_ROOT))

from app.main import create_app


def _make_client(tmp_path: Path) -> TestClient:
    """Create a TestClient backed by a fresh temporary SQLite file."""
    # Har test ko apni alag temporary DB milti hai, asli tickets.db safe rehti hai.
    app = create_app(db_path=tmp_path / "test_tickets.db")
    return TestClient(app)


# Test 1: /health endpoint {"status": "ok"} return kare.
def test_health(tmp_path: Path) -> None:
    client = _make_client(tmp_path)
    resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.json() == {"status": "ok"}


# Test 2: ticket banao (201) aur list mein nazar aaye.
def test_create_and_list_ticket(tmp_path: Path) -> None:
    client = _make_client(tmp_path)
    create_resp = client.post(
        "/tickets",
        json={"title": "Finish Class 5 starter", "description": "Implement PATCH", "priority": "high"},
    )
    assert create_resp.status_code == 201
    created = create_resp.json()
    assert created["title"] == "Finish Class 5 starter"
    assert created["status"] == "open"  # nayi ticket hamesha "open" se shuru hoti hai

    list_resp = client.get("/tickets")
    assert list_resp.status_code == 200
    items = list_resp.json()
    assert len(items) == 1
    assert items[0]["id"] == created["id"]


# Test 3: PATCH se status "done" ho jaye.
def test_update_ticket_status(tmp_path: Path) -> None:
    client = _make_client(tmp_path)
    created = client.post("/tickets", json={"title": "Update me"}).json()

    resp = client.patch(f"/tickets/{created['id']}", json={"status": "done"})
    assert resp.status_code == 200
    assert resp.json()["status"] == "done"


# Test 4: galat priority ("critical") par 422 aaye.
def test_create_ticket_invalid_priority(tmp_path: Path) -> None:
    client = _make_client(tmp_path)
    resp = client.post("/tickets", json={"title": "Bad priority", "priority": "critical"})
    assert resp.status_code == 422


# Test 5: maujood na hone wali ID par PATCH karne se 404 aaye.
def test_update_missing_ticket_returns_404(tmp_path: Path) -> None:
    client = _make_client(tmp_path)
    resp = client.patch("/tickets/9999", json={"status": "done"})
    assert resp.status_code == 404


# Test 6 (extra): empty title par 422 aaye.
def test_create_ticket_empty_title(tmp_path: Path) -> None:
    client = _make_client(tmp_path)
    resp = client.post("/tickets", json={"title": ""})
    assert resp.status_code == 422


# Test 7 (extra): PATCH mein galat status ("finished") par 422 aaye.
def test_update_ticket_invalid_status(tmp_path: Path) -> None:
    client = _make_client(tmp_path)
    created = client.post("/tickets", json={"title": "Check status"}).json()
    resp = client.patch(f"/tickets/{created['id']}", json={"status": "finished"})
    assert resp.status_code == 422

# Filter test: sirf "done" tickets wapas aayein; galat status par 422.
def test_filter_tickets_by_status(tmp_path: Path) -> None:
    client = _make_client(tmp_path)
    a = client.post("/tickets", json={"title": "A"}).json()
    client.post("/tickets", json={"title": "B"})
    client.patch(f"/tickets/{a['id']}", json={"status": "done"})
    resp = client.get("/tickets", params={"status": "done"})
    assert [t["id"] for t in resp.json()] == [a["id"]]
    assert client.get("/tickets", params={"status": "bad"}).status_code == 422

# Delete test: pehli baar 204, list khali, doosri baar 404.
def test_delete_ticket(tmp_path: Path) -> None:
    client = _make_client(tmp_path)
    created = client.post("/tickets", json={"title": "Delete me"}).json()
    assert client.delete(f"/tickets/{created['id']}").status_code == 204
    assert client.get("/tickets").json() == []
    assert client.delete(f"/tickets/{created['id']}").status_code == 404