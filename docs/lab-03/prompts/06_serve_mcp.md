# Prompt 06 — serve_mcp.py

**Goal:** start both MCP servers together, so the agents have something to connect to.

---

### Paste into GitHub Copilot Chat

```
Create serve_mcp.py — a launcher that starts the two MCP servers (telemetry_server.py,
azureml_server.py) each as its own subprocess via subprocess.Popen([sys.executable, "<file>"]).
Print the URL for each (config.mcp_url(name)). Keep running until Ctrl+C, then terminate both
cleanly. If any server exits early, report it and shut down the rest.
```

---

### Run it

```powershell
python serve_mcp.py
# telemetry-mcp -> http://127.0.0.1:8101/mcp
# azureml-mcp   -> http://127.0.0.1:8104/mcp
```

Each server logs cleanly — one URL line, then only warnings/errors (via `mcp_runtime.run_quiet` from
prompt 05) — so the demo console stays readable.

Leave this running in its own terminal. Now build the **pattern memory** (**`07_pattern_memory.md`**),
then open **`anomaly_lab.ipynb`** for the agents (**`08_agents.md`**), the workflow
(**`09_workflow.md`**), and the UI (**`10_ui.md`**).

➡️ Next: **`07_pattern_memory.md`**.
