"""
Ownership checks on the mission read endpoints.

Supabase is not contacted: the mission lookup and the signed-in user are stubbed.
"""
import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.core.auth import AuthenticatedUser, get_current_user
from app.routers import studio_read

OWNER = AuthenticatedUser(user_id="owner-1")
OTHER = AuthenticatedUser(user_id="other-1")
ADMIN = AuthenticatedUser(user_id="admin-1", is_admin=True)


@pytest.mark.parametrize("path", ["report", "interview/latest"])
@pytest.mark.parametrize(
    "owner_id, user, expected_status",
    [
        ("owner-1", OWNER, 200),
        ("owner-1", OTHER, 403),
        (None, OTHER, 403),
        (None, ADMIN, 200),
    ],
    ids=["owner", "other-user", "ownerless-user", "ownerless-admin"],
)
def test_mission_ownership(monkeypatch, tmp_path, path, owner_id, user, expected_status):
    mission = {"id": "m1", "owner_id": owner_id, "result_json": {"ok": True}}
    monkeypatch.setattr(studio_read, "_get_mission_record", lambda _id: mission)
    monkeypatch.setattr(studio_read, "DATA_DIR", str(tmp_path))
    monkeypatch.setenv("CRAFTCONNECT_DATA_DIR", str(tmp_path))
    # interview/latest reads SQLite directly, so give it empty tables.
    import sqlite3

    conn = sqlite3.connect(tmp_path / "craftconnect.db")
    conn.execute("CREATE TABLE interview_sessions (session_id, artisan_id, status, completed_at)")
    conn.close()

    app = FastAPI()
    app.include_router(studio_read.router)
    app.dependency_overrides[get_current_user] = lambda: user

    response = TestClient(app).get(f"/api/mission/m1/{path}")

    assert response.status_code == expected_status
    if expected_status == 403:
        assert response.json() == {"detail": "Unauthorized"}
