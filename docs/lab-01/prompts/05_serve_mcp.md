# Prompt 05 — serve_mcp.py

**Goal:** start all three MCP servers together, so the agents have something to connect to.

---

### Paste into GitHub Copilot Chat

```
Create serve_mcp.py — a launcher that starts the three MCP servers (telemetry_server.py,
topology_server.py, deployments_server.py) each as its own subprocess via
subprocess.Popen([sys.executable, "<file>"]). Print the URL for each (config.mcp_url(name)).
Keep running until Ctrl+C, then terminate all three cleanly. If any server exits early, report it
and shut down the rest.
```

---

### Run it

```powershell
python serve_mcp.py
# telemetry-mcp   -> http://127.0.0.1:8101/mcp
# topology-mcp    -> http://127.0.0.1:8102/mcp
# deployments-mcp -> http://127.0.0.1:8103/mcp
```

Each server logs cleanly — one URL line, then only warnings/errors (via `mcp_runtime.run_quiet`
from prompt 04) — so the demo console stays readable.

Leave this running in its own terminal. Now open **`rca_lab.ipynb`** and build the agents
(**`06_agents.md`**), the workflow (**`07_workflow.md`**), and the UI (**`08_ui.md`**).
