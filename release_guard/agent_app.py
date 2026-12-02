"""CLI entrypoint for ReleaseGuard Agent using OpenMinion 0.1 Python SDK."""

from __future__ import annotations

import argparse
import sys
import uuid
from pathlib import Path

from openminion import Agent, ProviderError, TurnTimeoutError
from openminion.api import APIRuntime

from .ledger import AuditLedger
from .tools import check_git_changelog, inspect_manifest_and_deps, scan_repo_tree

ALLOWED_TOOLS = [
    "scan_repo_tree",
    "inspect_manifest_and_deps",
    "check_git_changelog",
]


def build_prompt(repo_path: str) -> str:
    return (
        f"Audit the repository at `{repo_path}` for release readiness.\n"
        "1. Call `scan_repo_tree`, `inspect_manifest_and_deps`, and `check_git_changelog`.\n"
        "2. Produce a concise Markdown Release-Readiness Report with:\n"
        "   - Verdict: READY / NEEDS_FIXES / BLOCKED\n"
        "   - Checklist (License, README, Tests, CI workflows, Clean working tree, Version)\n"
        "   - Top 3 actionable recommendations before tagging a release."
    )


def run_with_api_runtime(
    *,
    config_path: str,
    repo_path: str,
    session_id: str,
    request_id: str,
    ledger: AuditLedger,
    timeout_seconds: int,
) -> int:
    runtime = APIRuntime.from_config_path(config_path)
    try:
        handle = runtime.submit_turn(
            payload={
                "message": build_prompt(repo_path),
                "session_id": session_id,
                "agent_id": "default",
                "idempotency_key": request_id,
                "timeout_seconds": timeout_seconds,
                "allowed_tools": ALLOWED_TOOLS,
            }
        )
        final_chunks: list[str] = []
        for chunk in handle.stream():
            if chunk.kind == "status":
                phase = chunk.data.get("phase") or chunk.data.get("status")
                print(f"[status seq={chunk.sequence}] {phase}", file=sys.stderr)
            elif chunk.kind == "approval":
                approval_id = str(chunk.data.get("approval_id", ""))
                tool_name = str(chunk.data.get("tool_name", ""))
                decision = "allow_once" if tool_name in ALLOWED_TOOLS else "deny"
                handle.resolve_approval(approval_id=approval_id, decision=decision)
                print(f"[approval] {tool_name} -> {decision}", file=sys.stderr)
            elif chunk.kind == "final_text":
                text = str(chunk.data.get("text", ""))
                if text:
                    final_chunks.append(text)
                    print(text)

        response = handle.result()
        has_errors = bool(getattr(response, "errors", None))
        status = "failed" if has_errors else "completed"
        ledger.record_finish(
            request_id=request_id,
            trace_id=getattr(handle, "trace_id", None),
            result_id=getattr(response, "result_id", None),
            status=status,
            summary="\n".join(final_chunks)[:2000],
        )
        return 1 if has_errors else 0
    finally:
        runtime.close()


def run_with_agent_helper(
    *,
    repo_path: str,
    session_id: str,
    request_id: str,
    ledger: AuditLedger,
    timeout_seconds: int,
) -> int:
    with Agent(session_id=session_id, tools=[scan_repo_tree, inspect_manifest_and_deps, check_git_changelog]) as agent:
        try:
            result = agent.run(build_prompt(repo_path), timeout_seconds=timeout_seconds)
            print(result.text)
            ledger.record_finish(
                request_id=request_id,
                trace_id=None,
                result_id=getattr(result, "result_id", None),
                status="completed",
                summary=result.text[:2000],
            )
            return 0
        except (ProviderError, TurnTimeoutError) as exc:
            ledger.record_finish(
                request_id=request_id,
                trace_id=None,
                result_id=None,
                status="failed",
                summary=str(exc),
            )
            print(f"OpenMinion execution error: {exc}", file=sys.stderr)
            return 1


def main() -> int:
    parser = argparse.ArgumentParser(description="ReleaseGuard Agent powered by OpenMinion 0.1")
    parser.add_argument("repo", help="Path to local git repository to audit")
    parser.add_argument("--config", help="Optional agents.json path to run via APIRuntime.submit_turn()")
    parser.add_argument("--session-id", default=f"release-guard-{uuid.uuid4().hex[:8]}")
    parser.add_argument("--request-id", default=f"req-{uuid.uuid4().hex[:10]}")
    parser.add_argument("--db", default=".release_guard/audit.sqlite3")
    parser.add_argument("--timeout", type=int, default=120)
    args = parser.parse_args()

    ledger = AuditLedger(Path(args.db))
    ledger.record_start(
        request_id=args.request_id,
        repo_path=str(Path(args.repo).resolve()),
        session_id=args.session_id,
    )

    if args.config:
        return run_with_api_runtime(
            config_path=args.config,
            repo_path=args.repo,
            session_id=args.session_id,
            request_id=args.request_id,
            ledger=ledger,
            timeout_seconds=args.timeout,
        )
    return run_with_agent_helper(
        repo_path=args.repo,
        session_id=args.session_id,
        request_id=args.request_id,
        ledger=ledger,
        timeout_seconds=args.timeout,
    )


if __name__ == "__main__":
    raise SystemExit(main())
