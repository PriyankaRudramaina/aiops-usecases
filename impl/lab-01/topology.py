"""The e-commerce checkout service graph the agents reason over.

    frontend-web -> checkout-api -> { payment-service   -> [payments-sql-db (SQL), payment-gateway (HTTP)],
                                      inventory-service -> inventory-sql-db (SQL) }

Flat and self-contained. BFS walks return nearest-hop-first so an agent can reason outward from a
symptom toward the deepest abnormal node.
"""
from __future__ import annotations

from collections import deque

# node name -> kind
NODES: dict[str, str] = {
    "frontend-web": "service",
    "checkout-api": "service",
    "payment-service": "service",
    "inventory-service": "service",
    "payments-sql-db": "sql",
    "inventory-sql-db": "sql",
    "payment-gateway": "external",
}

# (caller, callee, type) — type is "HTTP" or "SQL"
EDGES: list[tuple[str, str, str]] = [
    ("frontend-web", "checkout-api", "HTTP"),
    ("checkout-api", "payment-service", "HTTP"),
    ("checkout-api", "inventory-service", "HTTP"),
    ("payment-service", "payments-sql-db", "SQL"),
    ("payment-service", "payment-gateway", "HTTP"),
    ("inventory-service", "inventory-sql-db", "SQL"),
]

# Service nodes (emit request telemetry); dependency targets (SQL + external).
SERVICES: list[str] = [n for n, k in NODES.items() if k == "service"]
DEPENDENCY_TARGETS: list[str] = [n for n, k in NODES.items() if k in ("sql", "external")]


def get_topology() -> dict:
    """The whole graph as plain dicts/lists, for tools and the UI."""
    return {
        "nodes": [{"name": n, "kind": k} for n, k in NODES.items()],
        "edges": [{"caller": a, "callee": b, "type": t} for a, b, t in EDGES],
        "services": list(SERVICES),
    }


def _walk(start: str, forward: bool) -> list[dict]:
    if start not in NODES:
        raise KeyError(f"unknown node '{start}'")
    # adjacency: forward = caller->callee (downstream), backward = callee->caller (upstream)
    seen = {start}
    out: list[dict] = []
    q: deque[tuple[str, int]] = deque([(start, 0)])
    while q:
        node, depth = q.popleft()
        for a, b, t in EDGES:
            nxt = b if (forward and a == node) else (a if (not forward and b == node) else None)
            if nxt is None or nxt in seen:
                continue
            seen.add(nxt)
            via = node
            out.append({"name": nxt, "kind": NODES[nxt], "depth": depth + 1, "type": t, "via": via})
            q.append((nxt, depth + 1))
    return out


def walk_downstream(service: str) -> list[dict]:
    """BFS of everything `service` calls (directly or transitively), nearest hop first."""
    return _walk(service, forward=True)


def walk_upstream(service: str) -> list[dict]:
    """BFS of everything that calls `service` (directly or transitively), nearest hop first."""
    return _walk(service, forward=False)


if __name__ == "__main__":
    import json

    print(json.dumps(walk_downstream("checkout-api"), indent=2))
