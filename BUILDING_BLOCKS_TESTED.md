# Building Blocks Tested (OpenMinion 0.1)

| Building Block | How ReleaseGuard Uses It | Observations |
| :--- | :--- | :--- |
| **`openminion.Agent`** | Single-turn bounded fallback (`Agent(session_id=..., tools=...)` + `agent.run(prompt, timeout_seconds=...)`) | Clean context-manager lifecycle; raising `ProviderError` / `TurnTimeoutError` directly instead of returning error strings as text makes application error handling reliable. |
| **`openminion.api.APIRuntime`** | Primary application runtime via `APIRuntime.from_config_path(...)` and `runtime.submit_turn(...)` | Keeps application state (`AuditLedger`) cleanly decoupled from runtime state (`session_id`, `trace_id`, `result_id`). |
| **`@tool` & `allowed_tools`** | Three read-only repo inspection tools (`scan_repo_tree`, `inspect_manifest_and_deps`, `check_git_changelog`) | Explicit per-turn `allowed_tools` allowlist prevents accidental side effects during release audits. |
| **Streaming `TurnChunk` (`openminion.turn-stream.v1`)** | Iterates `handle.stream()` handling `status`, `approval`, and `final_text` while ignoring additive future kinds | Monotonic `sequence` ordering and explicit `approval` chunks make headless policy enforcement straightforward. |
| **Approval Resolution** | Calls `handle.resolve_approval(approval_id=..., decision="allow_once" | "deny")` based on allowlisted tool names | Clean two-value decision model (`allow_once` / `deny`) avoids ambiguous approval states. |
| **Session Continuity & Idempotency** | Generates application-owned `session_id` and `idempotency_key` (`request_id`) | Deduplicating exact requests while rejecting conflicting payload reuse is very helpful for CI/CD webhook retries. |
