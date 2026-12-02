# ReleaseGuard Agent — OpenMinion 0.1 Hackathon #5 Submission

A focused, repeatable **Repository Release-Readiness Triage Agent** built on the **OpenMinion 0.1 Python SDK** for **Cortensor Hackathon #5**.

## What It Does
Given any local Git repository path, ReleaseGuard Agent executes a bounded, auditable workflow through OpenMinion:
1. Registers three read-only `@tool` functions (`scan_repo_tree`, `inspect_manifest_and_deps`, `check_git_changelog`).
2. Submits a structured turn via `APIRuntime.submit_turn()` (with `session_id`, `idempotency_key`, `allowed_tools`, and live `TurnChunk` streaming) or `Agent.run()`.
3. Handles tool approval chunks programmatically (`allow_once` only for the read-only allowlist; `deny` for anything else).
4. Persists an application-owned SQLite audit table (`request_id | session_id | trace_id | result_id | status`) following `docs/building-agentic-applications.md`.

## Quick Start
```bash
python3.11 -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\Activate.ps1
pip install -e .
openminion config init      # Configure your model provider & credential
release-guard /path/to/repo --session-id demo-01
```

To run through `APIRuntime` with streaming `TurnChunk` events and approval handling:
```bash
release-guard /path/to/repo --config agents.json --session-id demo-01 --request-id req-001
```

## Hackathon Deliverables Included
- Source code: `release_guard/tools.py`, `release_guard/ledger.py`, `release_guard/agent_app.py`
- SDK evaluation notes: [BUILDING_BLOCKS_TESTED.md](./BUILDING_BLOCKS_TESTED.md)
- Engineering feedback: [WHAT_WE_LEARNED.md](./WHAT_WE_LEARNED.md)
- License: [LICENSE](./LICENSE) (MIT)
