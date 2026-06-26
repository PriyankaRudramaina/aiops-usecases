"""Lab configuration: settings, one shared Azure credential, and MCP URLs.

Everything else in the lab imports from here. Flat and self-contained — no packages, no classes.
Auth is AAD via DefaultAzureCredential (az login); we never use API keys.
"""
from __future__ import annotations

import os
from functools import lru_cache
from pathlib import Path

from dotenv import load_dotenv

# Load .env from this folder if present, else search upward.
_HERE = Path(__file__).resolve().parent
_local_env = _HERE / ".env"
if _local_env.exists():
    load_dotenv(_local_env)
else:
    load_dotenv()  # walks up from cwd

# --- MCP servers (read-only tools the agents act through) ---
MCP_HOST = "127.0.0.1"
MCP_PORTS = {"telemetry": 8101, "topology": 8102, "deployments": 8103}


def mcp_url(name: str) -> str:
    """Streamable-HTTP URL for an MCP server, e.g. http://127.0.0.1:8101/mcp."""
    if name not in MCP_PORTS:
        raise KeyError(f"unknown MCP server '{name}'; known: {sorted(MCP_PORTS)}")
    return f"http://{MCP_HOST}:{MCP_PORTS[name]}/mcp"


# --- Azure routing guard ---
def force_azure_routing() -> None:
    """Raise if OPENAI_API_KEY is set — we route to Azure OpenAI only.

    A stray public-OpenAI key would silently send prompts to api.openai.com. Fail loud instead.
    """
    if os.getenv("OPENAI_API_KEY"):
        raise RuntimeError(
            "OPENAI_API_KEY is set — this lab routes to Azure OpenAI via DefaultAzureCredential only. "
            "Unset OPENAI_API_KEY (it is never written to .env) and re-run."
        )


# --- Required env accessors (clear error if missing) ---
def _require(name: str) -> str:
    val = os.getenv(name)
    if not val:
        raise RuntimeError(
            f"Required environment variable '{name}' is missing. "
            f"Run the provisioning scripts (provision/02_write_dotenv.ps1) to write .env."
        )
    return val


def appinsights_connection_string() -> str:
    return _require("APPINSIGHTS_CONNECTION_STRING")


def appinsights_resource_id() -> str:
    return _require("APPINSIGHTS_RESOURCE_ID")


def loganalytics_workspace_id() -> str:
    return _require("LOGANALYTICS_WORKSPACE_ID")


def azure_openai_endpoint() -> str:
    return _require("AZURE_OPENAI_ENDPOINT")


def azure_openai_deployment() -> str:
    return os.getenv("AZURE_OPENAI_DEPLOYMENT", "gpt-5.1")


def azure_openai_api_version() -> str:
    return os.getenv("AZURE_OPENAI_API_VERSION", "2025-04-01-preview")


# --- One shared Azure credential (chat client, KQL client, OTel exporter) ---
@lru_cache(maxsize=1)
def get_credential():
    """Cached DefaultAzureCredential shared across the whole lab."""
    from azure.identity import DefaultAzureCredential

    return DefaultAzureCredential()
