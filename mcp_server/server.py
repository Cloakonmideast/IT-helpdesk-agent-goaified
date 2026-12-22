"""MCP server exposing narrow, parameterised Postgres tools over stdio.

There is deliberately no 'run SQL' tool: a prompt-injected model can only do what these allow.
The signed-in employee comes from REQUESTER_ID, set by the app when it starts this server (never by the model).
"""
import os

import psycopg
from mcp.server.mcpserver import MCPServer

mcp = MCPServer("helpdesk-postgres", log_level="WARNING")
DENIED = {"error": "access_denied", "message": "You can only view your own records."}

def _query(sql: str, params: tuple) -> list[tuple]:
    with psycopg.connect(os.environ["DATABASE_URL"]) as conn:
        return conn.execute(sql, params).fetchall()

def _requester() -> str:
    return os.environ["REQUESTER_ID"]

def _allowed(employee_id: str) -> bool:
    requester_id = _requester()
    rows = _query("SELECT role FROM employees WHERE id = %s", (requester_id,))
    return bool(rows) and (requester_id == employee_id or rows[0][0] == "hr_admin")

@mcp.tool()
def get_leave_balance(employee_id: str) -> dict:
    """Remaining leave days, by leave type, for one employee (ID like E102)."""
    employee_id = employee_id.strip().upper()
    if not _allowed(employee_id):
        return DENIED
    rows = _query("SELECT leave_type, entitled, used FROM leave_balances WHERE employee_id = %s ORDER BY leave_type", (employee_id,))
    if not rows:
        return {"error": "not_found", "message": f"No leave records for {employee_id}."}
    balances = {kind: {"entitled": float(e), "used": float(u), "remaining": float(e - u)} for kind, e, u in rows}
    return {"employee_id": employee_id, "balances": balances,
            "total_remaining": sum(b["remaining"] for b in balances.values())}

@mcp.tool()
def get_employee_profile(employee_id: str) -> dict:
    """Name, department, contact details and manager of one employee."""
    employee_id = employee_id.strip().upper()
    if not _allowed(employee_id):
        return DENIED
    rows = _query(
        "SELECT e.name, e.department, e.email, e.phone, m.name FROM employees e "
        "LEFT JOIN employees m ON m.id = e.manager_id WHERE e.id = %s", (employee_id,))
    if not rows:
        return {"error": "not_found", "message": f"No employee {employee_id}."}
    return dict(zip(("name", "department", "email", "phone", "manager"), rows[0]), employee_id=employee_id)

@mcp.tool()
def get_assets(employee_id: str) -> dict:
    """IT assets (laptop, monitor and so on) issued to one employee."""
    employee_id = employee_id.strip().upper()
    if not _allowed(employee_id):
        return DENIED
    rows = _query("SELECT asset_tag, kind, model, issued_on FROM assets WHERE employee_id = %s ORDER BY asset_tag", (employee_id,))
    return {"employee_id": employee_id,
            "assets": [{"tag": t, "kind": k, "model": m, "issued_on": str(d)} for t, k, m, d in rows]}

@mcp.tool()
def create_ticket(category: str, summary: str) -> dict:
    """Raise a helpdesk ticket for the signed-in employee. category is 'HR' or 'IT'. Only when the user asks for one."""
    requester_id = _requester()
    category = category.upper()
    if category not in ("HR", "IT") or not summary.strip():
        return {"error": "invalid", "message": "category must be HR or IT and summary must not be empty."}
    if not _query("SELECT 1 FROM employees WHERE id = %s", (requester_id,)):
        return DENIED
    ticket_id = _query("INSERT INTO tickets (employee_id, category, summary) VALUES (%s, %s, %s) RETURNING id",
                       (requester_id, category, summary.strip()[:500]))[0][0]
    return {"ticket_id": f"TKT-{ticket_id}", "status": "open", "category": category}

if __name__ == "__main__":
    mcp.run("stdio")
