"""
git_handler.py — Git Tool for the MH Clinic Autonomous Agent.

Responsibilities:
    - Run the standard workflow: status -> add -> commit -> push
    - Report the result of every step
    - Append activity records -> logs/agent_activity.log
"""

import subprocess
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional, Union

AGENT_ROOT = Path(__file__).resolve().parent.parent
WORKSPACE_ROOT = AGENT_ROOT.parent  # the git repository root
LOG_FILE = AGENT_ROOT / "logs" / "agent_activity.log"


def _log(message: str) -> None:
    """Append a timestamped line to the agent activity log."""
    LOG_FILE.parent.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(timezone.utc).isoformat(timespec="seconds")
    with LOG_FILE.open("a", encoding="utf-8") as f:
        f.write(f"{stamp} [git_handler] {message}\n")


class GitHandler:
    """Executes git commands inside the project repository."""

    def __init__(self, repo_path: Optional[Union[str, Path]] = None) -> None:
        self.repo_path = Path(repo_path) if repo_path else WORKSPACE_ROOT

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------
    def _run(self, *args: str) -> subprocess.CompletedProcess:
        """Run a git command and return the CompletedProcess result."""
        result = subprocess.run(
            ["git", *args],
            cwd=self.repo_path,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
        )
        _log(f"git {' '.join(args)} -> exit {result.returncode}")
        return result

    @staticmethod
    def _output(result: subprocess.CompletedProcess) -> str:
        return (result.stdout + result.stderr).strip()

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------
    def status(self) -> str:
        """Return the output of `git status` as a string."""
        return self._run("status").stdout

    def execute_git_workflow(self, message: str) -> dict:
        """
        Run the full git workflow for a code change:

            1. git status --porcelain   (see what changed)
            2. git add -A               (stage everything)
            3. git commit -m <message>  (e.g. 'feat: added custom header style')
            4. git push

        Returns a dict describing every step.
        """
        report = {"success": False, "steps": []}

        status = self._run("status", "--porcelain")
        report["steps"].append(
            {
                "step": "status",
                "returncode": status.returncode,
                "output": status.stdout.strip(),
            }
        )
        if not status.stdout.strip():
            report["summary"] = "Working tree clean — nothing to commit."
            return report

        add = self._run("add", "-A")
        report["steps"].append(
            {"step": "add", "returncode": add.returncode, "output": self._output(add)}
        )

        commit = self._run("commit", "-m", message)
        report["steps"].append(
            {
                "step": "commit",
                "returncode": commit.returncode,
                "output": self._output(commit),
            }
        )

        push = self._run("push")
        report["steps"].append(
            {"step": "push", "returncode": push.returncode, "output": self._output(push)}
        )

        report["success"] = commit.returncode == 0 and push.returncode == 0
        report["summary"] = (
            "Committed and pushed successfully."
            if report["success"]
            else "Workflow finished with errors — see steps."
        )
        return report
