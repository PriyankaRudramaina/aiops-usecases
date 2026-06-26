"""The 7 curated, annotated RCA signals — shown to participants FIRST.

Read these aloud before the agent runs: symptom vs cause, the healthy control, the deploy, the
timeout. The point lands before the agent ever proves it: *symptom != cause, three hops apart.*

  show()    -> prints a clean annotated list + the takeaway (terminal).
  as_html() -> an HTML table (healthy green / faulty red) + takeaway, for IPython.display.
"""
from __future__ import annotations

SIGNALS = [
    {
        "signal": "checkout-api (requests)",
        "healthy": "p95 483 ms, 0% errors",
        "faulty": "p95 1858 ms, 19% errors",
        "note": "THE ALARM — the symptom everyone sees.",
    },
    {
        "signal": "payment-service (requests)",
        "healthy": "p95 394 ms",
        "faulty": "p95 1782 ms",
        "note": "also slow — cause, or victim?",
    },
    {
        "signal": "inventory-service (requests)",
        "healthy": "p95 79 ms, 0% errors",
        "faulty": "p95 81 ms, 0% errors",
        "note": "THE HEALTHY CONTROL — fault is localized, not systemic.",
    },
    {
        "signal": "payments-sql-db (dependency, SQL)",
        "healthy": "p95 53 ms",
        "faulty": "p95 1500 ms",
        "note": "THE SMOKING GUN — a SQL dependency two hops down went 30x slower.",
    },
    {
        "signal": "inventory-sql-db (dependency, SQL)",
        "healthy": "p95 45 ms",
        "faulty": "p95 47 ms",
        "note": "untouched — confirms the fault is on the PAYMENT path.",
    },
    {
        "signal": "Deployment marker",
        "healthy": "(none)",
        "faulty": "payment-service v2.4.1 @ 20:12 (PR-3471 optimize payment lookup)",
        "note": "a change landed minutes before onset — the prime suspect.",
    },
    {
        "signal": "Exception",
        "healthy": "(none)",
        "faulty": "System.TimeoutException on checkout-api ('timed out after 1500ms')",
        "note": "the user-facing symptom.",
    },
]

TAKEAWAY = (
    "symptom = checkout-api, cause = payments-sql-db slowed by the payment-service v2.4.1 deploy; "
    "inventory proves it's localized — symptom != cause, three hops apart. "
    "This is what the agent will figure out on its own."
)


def show() -> None:
    """Print the 7 annotated signals and the takeaway."""
    import sys

    try:  # ensure em-dashes render on the Windows console (cp1252)
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
    print("\n=== RCA signals — read these before the agent runs ===\n")
    for i, s in enumerate(SIGNALS, 1):
        print(f"{i}. {s['signal']}")
        print(f"     healthy: {s['healthy']}")
        print(f"     faulty : {s['faulty']}")
        print(f"     note   : {s['note']}\n")
    print(f"TAKEAWAY: {TAKEAWAY}\n")


def as_html() -> str:
    """Return an HTML table (healthy green, faulty red) + takeaway, for IPython.display."""
    rows = []
    for i, s in enumerate(SIGNALS, 1):
        rows.append(
            f"<tr>"
            f"<td style='padding:6px 10px;text-align:right;color:#888'>{i}</td>"
            f"<td style='padding:6px 10px;font-weight:600'>{s['signal']}</td>"
            f"<td style='padding:6px 10px;color:#137333;background:#e6f4ea'>{s['healthy']}</td>"
            f"<td style='padding:6px 10px;color:#a50e0e;background:#fce8e6'>{s['faulty']}</td>"
            f"<td style='padding:6px 10px;color:#444;font-style:italic'>{s['note']}</td>"
            f"</tr>"
        )
    header = (
        "<tr style='background:#f1f3f4;text-align:left'>"
        "<th style='padding:6px 10px'>#</th>"
        "<th style='padding:6px 10px'>Signal</th>"
        "<th style='padding:6px 10px'>Healthy</th>"
        "<th style='padding:6px 10px'>Faulty</th>"
        "<th style='padding:6px 10px'>Note</th></tr>"
    )
    return (
        "<div style='font-family:Segoe UI,Arial,sans-serif;font-size:13px'>"
        "<table style='border-collapse:collapse;border:1px solid #dadce0'>"
        f"{header}{''.join(rows)}</table>"
        f"<p style='margin-top:10px;max-width:820px'><b>Takeaway:</b> {TAKEAWAY}</p>"
        "</div>"
    )


if __name__ == "__main__":
    show()
