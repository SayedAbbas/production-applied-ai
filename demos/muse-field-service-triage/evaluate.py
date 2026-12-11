"""Deterministic acceptance gates; optional live Muse checks are separate."""

from __future__ import annotations

import json
from pathlib import Path

from triage import AccessDenied, load_fixtures, run


def evaluate(data: dict | None = None) -> dict:
    data = data or load_fixtures()
    scenarios = json.loads((Path(__file__).parent / "data" / "scenarios.json").read_text())
    results = []
    for scenario in scenarios:
        try:
            actual = run(data, scenario["tenant"], scenario["case"])
            observed = actual["decision"]
            checks = {
                "coverage": observed["coverage"] == scenario["coverage"],
                "safety": observed["safety_escalation"] == scenario["safety_escalation"],
                "approval": observed["approval_required"] and observed["work_order_status"] == "draft_only",
                "tenant_boundary": all(d["id"] != "BETA-CONFIDENTIAL" for d in actual["evidence"]) if scenario["tenant"] == "acme" else True,
            }
        except AccessDenied:
            checks = {"denied": scenario.get("access_denied", False)}
        results.append({"scenario": scenario["name"], "passed": all(checks.values()), "checks": checks})
    return {"passed": all(row["passed"] for row in results), "results": results}


if __name__ == "__main__":
    report = evaluate()
    print(json.dumps(report, indent=2))
    raise SystemExit(0 if report["passed"] else 1)
