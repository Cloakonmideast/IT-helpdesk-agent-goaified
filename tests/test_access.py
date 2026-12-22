import pytest

from mcp_server import server

ROLES = {"E101": "hr_admin", "E102": "employee", "E103": "employee"}

@pytest.fixture(autouse=True)
def fake_db(monkeypatch):
    def query(sql, params):
        return [(ROLES[params[0]],)] if "SELECT role" in sql and params[0] in ROLES else []
    monkeypatch.setattr(server, "_query", query)

def test_own_record_and_hr_admin_allowed(monkeypatch):
    for user in ("E102", "E101"):
        monkeypatch.setenv("REQUESTER_ID", user)
        assert server._allowed("E102")

def test_other_employee_and_unknown_user_denied(monkeypatch):
    for user in ("E103", "E999"):
        monkeypatch.setenv("REQUESTER_ID", user)
        for tool in (server.get_leave_balance, server.get_employee_profile, server.get_assets):
            assert tool("E102") == server.DENIED
