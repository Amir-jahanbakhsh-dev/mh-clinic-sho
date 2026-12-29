"""
memory_manager.py — Memory Layer for the MH Clinic Autonomous Agent.

Responsibilities:
    - Persist chat history      -> memory/chat_history.json
    - Persist project decisions -> memory/project_state.json
    - Append activity records   -> logs/agent_activity.log
"""

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional, Union

AGENT_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_MEMORY_DIR = AGENT_ROOT / "memory"
LOG_FILE = AGENT_ROOT / "logs" / "agent_activity.log"


def _log(message: str) -> None:
    """Append a timestamped line to the agent activity log."""
    LOG_FILE.parent.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(timezone.utc).isoformat(timespec="seconds")
    with LOG_FILE.open("a", encoding="utf-8") as f:
        f.write(f"{stamp} [memory_manager] {message}\n")


class MemoryManager:
    """Reads and writes the agent's persistent JSON memory."""

    def __init__(self, memory_dir: Optional[Union[str, Path]] = None) -> None:
        self.memory_dir = Path(memory_dir) if memory_dir else DEFAULT_MEMORY_DIR
        self.chat_history_file = self.memory_dir / "chat_history.json"
        self.project_state_file = self.memory_dir / "project_state.json"
        self.memory_dir.mkdir(parents=True, exist_ok=True)
        self._ensure_file(self.chat_history_file, [])
        self._ensure_file(self.project_state_file, {})

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------
    @staticmethod
    def _ensure_file(path: Path, default) -> None:
        if not path.exists():
            path.write_text(
                json.dumps(default, indent=2, ensure_ascii=False),
                encoding="utf-8",
            )
            _log(f"created memory file: {path.name}")

    def _read_json(self, path: Path, default):
        try:
            return json.loads(path.read_text(encoding="utf-8"))
        except (FileNotFoundError, json.JSONDecodeError):
            return default

    def _write_json(self, path: Path, data) -> None:
        path.write_text(
            json.dumps(data, indent=2, ensure_ascii=False),
            encoding="utf-8",
        )

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------
    def load_memory(self) -> list:
        """Return the full chat history (list of entry dicts)."""
        return self._read_json(self.chat_history_file, [])

    def save_memory(self, entry: dict) -> dict:
        """
        Append one entry to the chat history and persist it.

        Example:
            memory.save_memory({"role": "assistant", "content": "Created header.php"})
        """
        if not isinstance(entry, dict):
            raise TypeError("entry must be a dict")
        record = {
            "timestamp": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            **entry,
        }
        history = self.load_memory()
        history.append(record)
        self._write_json(self.chat_history_file, history)
        _log(f"saved memory entry: {entry.get('role', 'unknown')}")
        return record

    def get_project_state(self) -> dict:
        """Return the current project state (decisions, progress, notes)."""
        return self._read_json(self.project_state_file, {})

    def update_project_state(self, key: str, value) -> dict:
        """Set a single key in the project state and persist it."""
        state = self.get_project_state()
        state[key] = value
        self._write_json(self.project_state_file, state)
        _log(f"project state updated: {key}")
        return state

    def reset_memory(self) -> None:
        """Wipe chat history and project state (use with care)."""
        self._write_json(self.chat_history_file, [])
        self._write_json(self.project_state_file, {})
        _log("memory reset")
