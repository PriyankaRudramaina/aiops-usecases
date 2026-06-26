"""Start all three read-only MCP servers together (one subprocess each).

Leave this running in its own terminal while you run rca_lab.ipynb. Ctrl+C terminates all three.
If any server exits early, the others are shut down too.
"""
from __future__ import annotations

import subprocess
import sys
import time
from pathlib import Path

import config

_HERE = Path(__file__).resolve().parent

SERVERS = {
    "telemetry": "telemetry_server.py",
    "topology": "topology_server.py",
    "deployments": "deployments_server.py",
}


def main() -> None:
    procs: dict[str, subprocess.Popen] = {}
    try:
        for name, file in SERVERS.items():
            procs[name] = subprocess.Popen([sys.executable, str(_HERE / file)])
            print(f"{name}-mcp   -> {config.mcp_url(name)}", flush=True)

        print("\nAll three MCP servers starting. Press Ctrl+C to stop.\n", flush=True)

        # Watch: if any server exits early, report it and shut the rest down.
        while True:
            for name, p in procs.items():
                rc = p.poll()
                if rc is not None:
                    print(f"\n[!] {name}-mcp exited early (code {rc}) — shutting down the rest.", flush=True)
                    return
            time.sleep(0.5)
    except KeyboardInterrupt:
        print("\nStopping MCP servers...", flush=True)
    finally:
        for name, p in procs.items():
            if p.poll() is None:
                p.terminate()
        # give them a moment, then hard-kill stragglers
        deadline = time.time() + 5
        for p in procs.values():
            remaining = max(0.0, deadline - time.time())
            try:
                p.wait(timeout=remaining)
            except subprocess.TimeoutExpired:
                p.kill()
        print("All MCP servers stopped.", flush=True)


if __name__ == "__main__":
    main()
