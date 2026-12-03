"""The agent's five tools (WP1). Definitions are byte-identical for every session so the prompt prefix caches.

File tools act on the run's workdir from the host. Every path is resolved (following symlinks) and must stay
inside the workdir, so a symlink the agent creates cannot expose host files. run_shell runs inside the
agent container (no network) through Sandbox.exec.
"""
from __future__ import annotations

import os
from pathlib import Path

import jsonschema

OUTPUT_LIMIT = 20_000      # characters of tool output returned to the agent; same rule for every group
READ_LIMIT_LINES = 400     # default lines per read_file call
SHELL_TIMEOUT_S = 120      # protocol: each shell command times out after 120 s
SKIP_DIRS = {".git", ".venv", "__pycache__", ".pytest_cache", "node_modules"}

TOOLS = [
    {
        "name": "read_file",
        "description": "Read a text file from the repository. Lines are numbered from 1. Use offset and limit to read part of a long file.",
        "input_schema": {
            "type": "object",
            "properties": {
                "path": {"type": "string", "description": "Path relative to the repository root."},
                "offset": {"type": "integer", "minimum": 1, "description": "First line to return (default 1)."},
                "limit": {"type": "integer", "minimum": 1, "description": f"Number of lines to return (default {READ_LIMIT_LINES})."},
            },
            "required": ["path"],
            "additionalProperties": False,
        },
    },
    {
        "name": "write_file",
        "description": "Create a file or replace its whole content. Missing directories are created.",
        "input_schema": {
            "type": "object",
            "properties": {
                "path": {"type": "string", "description": "Path relative to the repository root."},
                "content": {"type": "string", "description": "The complete new file content."},
            },
            "required": ["path", "content"],
            "additionalProperties": False,
        },
    },
    {
        "name": "edit_file",
        "description": "Replace one exact occurrence of old_text with new_text in a file. old_text must occur exactly once.",
        "input_schema": {
            "type": "object",
            "properties": {
                "path": {"type": "string", "description": "Path relative to the repository root."},
                "old_text": {"type": "string", "description": "Exact text to replace; must be unique in the file."},
                "new_text": {"type": "string", "description": "Replacement text."},
            },
            "required": ["path", "old_text", "new_text"],
            "additionalProperties": False,
        },
    },
    {
        "name": "list_dir",
        "description": "List the entries of a directory in the repository. Directories end with a slash.",
        "input_schema": {
            "type": "object",
            "properties": {"path": {"type": "string", "description": "Directory relative to the repository root (default: the root)."}},
            "additionalProperties": False,
        },
    },
    {
        "name": "run_shell",
        "description": f"Run a bash command in the repository root, for example to run tests. No network. Times out after {SHELL_TIMEOUT_S} seconds.",
        "input_schema": {
            "type": "object",
            "properties": {"command": {"type": "string", "description": "The bash command to run."}},
            "required": ["command"],
            "additionalProperties": False,
        },
    },
]
_SCHEMAS = {t["name"]: t["input_schema"] for t in TOOLS}


class ToolError(Exception):
    """Returned to the agent as an error tool result."""


def _truncate(text: str, limit: int = OUTPUT_LIMIT) -> str:
    if len(text) <= limit:
        return text
    half = limit // 2
    return f"{text[:half]}\n[... {len(text) - limit} characters omitted ...]\n{text[-half:]}"


def snapshot(root: Path) -> dict[str, tuple[int, int]]:
    """(mtime_ns, size) of every file under root, for files_changed per tool call."""
    out = {}
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS]
        for name in filenames:
            p = Path(dirpath, name)
            try:
                st = p.lstat()
            except FileNotFoundError:
                continue
            out[p.relative_to(root).as_posix()] = (st.st_mtime_ns, st.st_size)
    return out


def changed(before: dict, after: dict) -> list[str]:
    return sorted(k for k in before.keys() | after.keys() if before.get(k) != after.get(k))


class Tools:
    def __init__(self, sandbox):
        self.sandbox = sandbox
        self.root = Path(sandbox.workdir).resolve()

    def _path(self, raw: str, *, must_exist: bool = False) -> Path:
        raw = raw.strip() or "."
        if raw == "/workspace" or raw.startswith("/workspace/"):
            raw = raw[len("/workspace"):].lstrip("/") or "."
        p = Path(raw)
        if p.is_absolute():
            raise ToolError(f"Use a path relative to the repository root, not {raw!r}.")
        resolved = (self.root / p).resolve()
        if not resolved.is_relative_to(self.root):
            raise ToolError(f"{raw!r} is outside the repository.")
        if ".git" in resolved.relative_to(self.root).parts:
            raise ToolError("The .git directory cannot be accessed with file tools.")
        if must_exist and not resolved.exists():
            raise ToolError(f"{raw!r} does not exist.")
        return resolved

    def run(self, name: str, tool_input: dict) -> tuple[str, bool, int | None]:
        """Returns (content, is_error, exit_code). exit_code is set only for run_shell."""
        schema = _SCHEMAS.get(name)
        if schema is None:
            return f"Unknown tool {name!r}.", True, None
        try:
            jsonschema.validate(tool_input, schema)
        except jsonschema.ValidationError as e:
            return f"Invalid input for {name}: {e.message}", True, None
        try:
            return getattr(self, f"_{name}")(**tool_input)
        except ToolError as e:
            return str(e), True, None
        except (OSError, UnicodeDecodeError) as e:  # OS messages carry the host path: show the container path
            return f"{type(e).__name__}: {e}".replace(str(self.root), "/workspace"), True, None

    def _read_file(self, path, offset=1, limit=READ_LIMIT_LINES):
        p = self._path(path, must_exist=True)
        if p.is_dir():
            raise ToolError(f"{path!r} is a directory; use list_dir.")
        lines = p.read_text(encoding="utf-8").splitlines()
        part = lines[offset - 1: offset - 1 + limit]
        body = "\n".join(f"{i:>5}\t{line}" for i, line in enumerate(part, start=offset))
        more = len(lines) - (offset - 1 + len(part))
        if more > 0:
            body += f"\n[{more} more lines; continue with offset={offset + len(part)}]"
        return _truncate(body or "[empty file]"), False, None

    def _write_file(self, path, content):
        p = self._path(path)
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(content, encoding="utf-8")
        return f"Wrote {p.relative_to(self.root).as_posix()} ({len(content)} characters).", False, None

    def _edit_file(self, path, old_text, new_text):
        p = self._path(path, must_exist=True)
        text = p.read_text(encoding="utf-8")
        n = text.count(old_text)
        if n != 1:
            raise ToolError(f"old_text occurs {n} times in {path!r}; it must occur exactly once.")
        p.write_text(text.replace(old_text, new_text, 1), encoding="utf-8")
        return f"Edited {p.relative_to(self.root).as_posix()}.", False, None

    def _list_dir(self, path="."):
        p = self._path(path, must_exist=True)
        if not p.is_dir():
            raise ToolError(f"{path!r} is not a directory.")
        entries = sorted(e.name + ("/" if e.is_dir() else "") for e in p.iterdir() if e.name not in SKIP_DIRS)
        return _truncate("\n".join(entries) or "[empty directory]"), False, None

    def _run_shell(self, command):
        r = self.sandbox.exec(command, timeout_s=SHELL_TIMEOUT_S)
        head = f"[timed out after {SHELL_TIMEOUT_S} s]\n" if r.timed_out else ""
        body = f"{head}exit code {r.exit_code}\n--- stdout ---\n{r.stdout}\n--- stderr ---\n{r.stderr}"
        return _truncate(body), r.exit_code != 0, r.exit_code
