"""Shared launcher so all three MCP servers log cleanly for a readable demo console.

Serves Streamable HTTP at /mcp, stateless, with the noisy per-request logging muted.
"""
from __future__ import annotations

import logging

import config


def run_quiet(mcp, name: str) -> None:
    """Run a FastMCP server quietly: one startup line, then only warnings/errors."""
    # Mute the benign Windows ProactorEventLoop ConnectionResetError that fires every time a
    # stateless client drops its socket.
    logging.getLogger("asyncio").setLevel(logging.CRITICAL)
    # Drop the per-request "Processing request..." / "Terminating session..." / access lines.
    for noisy in ("mcp", "uvicorn", "uvicorn.access", "uvicorn.error", "sse_starlette", "FastMCP"):
        logging.getLogger(noisy).setLevel(logging.WARNING)

    print(f"{name}-mcp -> {config.mcp_url(name)}", flush=True)

    mcp.run(
        transport="http",
        host=config.MCP_HOST,
        port=config.MCP_PORTS[name],
        path="/mcp",
        stateless_http=True,
        show_banner=False,
        log_level="warning",
        uvicorn_config={"access_log": False},
    )
