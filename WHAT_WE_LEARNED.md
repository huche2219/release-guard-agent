# What We Learned & Feedback for OpenMinion 0.1

## What Worked Well
1. **Clear separation between app records and agent runtime state:** The `docs/building-agentic-applications.md` pattern (`request_id | session_id | trace_id | result_id | status`) prevented us from overloading agent memory as a database.
2. **Structured error boundary (`ProviderError`, `TurnTimeoutError`, `TurnResponse.errors`):** Checking structured errors instead of parsing prose makes automated CI/CD integration trustworthy.
3. **Zero-mystery public import surface (`API_COMPATIBILITY.md`):** Having an explicit list of supported root exports (`openminion` and `openminion.api`) saved significant time compared to guessing internal module paths.

## Friction Points & Suggested Improvements
1. **Local dry-run / mock provider for CI tests:** Adding a first-class deterministic mock provider or `--dry-run` adapter in `openminion` would let hackathon and CI builders verify tool wiring, approval callbacks, and `TurnChunk` consumers offline without burning provider quota.
2. **Typed helper for `TurnChunk.data`:** While additive fields are great for forward compatibility, lightweight TypedDicts or accessors for `status`, `approval`, and `final_text` payloads would catch key typos at static analysis time.
3. **Minimal `agents.json` generator for `APIRuntime.from_config_path`:** `openminion config init` sets up CLI config smoothly, and a companion `openminion config init --runtime-json agents.json` flag would remove boilerplate for Python SDK apps.
