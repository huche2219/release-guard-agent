"""Read-only repository inspection tools exposed to the OpenMinion 0.1 runtime."""

from __future__ import annotations

import json
import subprocess
from pathlib import Path
from typing import Any

from openminion import tool


@tool(
    name="scan_repo_tree",
    description="Summarize top-level files, tests, CI workflows, and license presence in a repository.",
)
def scan_repo_tree(repo_path: str) -> str:
    root = Path(repo_path).expanduser().resolve()
    if not root.is_dir():
        return json.dumps({"error": f"Repository directory not found: {root}"})

    entries = sorted(p.name for p in root.iterdir() if not p.name.startswith(".git"))
    has_license = any(name.upper().startswith("LICENSE") for name in entries)
    has_readme = any(name.upper().startswith("README") for name in entries)
    has_tests = any(name in {"tests", "test", "__tests__"} for name in entries)
    workflows_dir = root / ".github" / "workflows"
    workflows = (
        sorted(p.name for p in workflows_dir.glob("*.y*ml"))
        if workflows_dir.is_dir()
        else []
    )

    return json.dumps(
        {
            "repo": str(root),
            "top_level_count": len(entries),
            "top_level_entries": entries[:40],
            "has_license": has_license,
            "has_readme": has_readme,
            "has_tests_dir": has_tests,
            "ci_workflows": workflows,
        },
        indent=2,
    )


@tool(
    name="inspect_manifest_and_deps",
    description="Read package.json or pyproject.toml metadata, version, and dependency counts.",
)
def inspect_manifest_and_deps(repo_path: str) -> str:
    root = Path(repo_path).expanduser().resolve()
    result: dict[str, Any] = {"repo": str(root), "manifests": []}

    pkg_json = root / "package.json"
    if pkg_json.is_file():
        data = json.loads(pkg_json.read_text(encoding="utf-8"))
        result["manifests"].append(
            {
                "file": "package.json",
                "name": data.get("name"),
                "version": data.get("version"),
                "scripts": list((data.get("scripts") or {}).keys()),
                "dependencies_count": len(data.get("dependencies") or {}),
                "dev_dependencies_count": len(data.get("devDependencies") or {}),
            }
        )

    pyproject = root / "pyproject.toml"
    if pyproject.is_file():
        lines = pyproject.read_text(encoding="utf-8").splitlines()
        summary = [ln.strip() for ln in lines if ln.strip().startswith(("name =", "version =", "requires-python ="))]
        result["manifests"].append({"file": "pyproject.toml", "highlights": summary[:10]})

    return json.dumps(result, indent=2)


@tool(
    name="check_git_changelog",
    description="Return recent git commits, current branch, and dirty working tree status.",
)
def check_git_changelog(repo_path: str, limit: int = 10) -> str:
    root = Path(repo_path).expanduser().resolve()
    bounded = max(1, min(int(limit), 30))

    def _run(args: list[str]) -> str:
        proc = subprocess.run(
            ["git", *args],
            cwd=str(root),
            capture_output=True,
            text=True,
            timeout=10,
            check=False,
        )
        return proc.stdout.strip() if proc.returncode == 0 else f"error: {proc.stderr.strip()}"

    return json.dumps(
        {
            "branch": _run(["rev-parse", "--abbrev-ref", "HEAD"]),
            "status_short": _run(["status", "--short"]),
            "recent_commits": _run(["log", f"-n{bounded}", "--oneline"]).splitlines(),
        },
        indent=2,
    )
