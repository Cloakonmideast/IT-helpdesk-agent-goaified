"""Connects the agent to the Postgres MCP server."""
import sys
from pathlib import Path

from google.adk.tools.mcp_tool import McpToolset, StdioConnectionParams
from mcp import StdioServerParameters

from .config import env

SERVER = Path(__file__).resolve().parent.parent / "mcp_server" / "server.py"

def mcp_toolset(user_id: str) -> McpToolset:
    """Start one MCP server for this user. The ID is fixed here, so the model never sees or sets it."""
    return McpToolset(connection_params=StdioConnectionParams(
        server_params=StdioServerParameters(
            command=sys.executable, args=[str(SERVER)],
            env={"DATABASE_URL": env("DATABASE_URL"), "REQUESTER_ID": user_id},  # no API keys
        ),
        timeout=30,
    ))
