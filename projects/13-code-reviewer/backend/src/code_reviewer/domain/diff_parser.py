"""Tầng 1: Bộ bóc tách Unified Git Diff chính xác từng số dòng và đọc Git local chỉ đọc."""

from __future__ import annotations

import re
import subprocess
from pathlib import Path

from code_reviewer.domain.models import DiffFile, DiffHunk, DiffLine

HUNK_RE = re.compile(r"^@@ -(\d+)(?:,\d+)? \+(\d+)(?:,\d+)? @@")

EXT_LANG_MAP = {
    ".py": "python",
    ".php": "php",
    ".ts": "typescript",
    ".tsx": "typescript",
    ".js": "javascript",
    ".jsx": "javascript",
    ".vue": "vue",
    ".svelte": "svelte",
    ".astro": "astro",
    ".go": "go",
    ".java": "java",
    ".kt": "kotlin",
    ".kts": "kotlin",
    ".cs": "csharp",
    ".swift": "swift",
    ".dart": "dart",
    ".rb": "ruby",
    ".rs": "rust",
    ".scala": "scala",
    ".c": "c",
    ".h": "c",
    ".cpp": "cpp",
    ".cc": "cpp",
    ".cxx": "cpp",
    ".hpp": "cpp",
    ".sql": "sql",
    ".graphql": "graphql",
    ".gql": "graphql",
    ".proto": "protobuf",
    ".tf": "terraform",
    ".yml": "yaml",
    ".yaml": "yaml",
    ".json": "json",
    ".sh": "bash",
    ".dockerfile": "docker",
}


def detect_language(file_path: str) -> str:
    lower = file_path.lower()
    if lower.endswith("dockerfile") or "/dockerfile" in lower:
        return "docker"
    suffix = Path(lower).suffix
    return EXT_LANG_MAP.get(suffix, "text")


def parse_unified_diff(diff_text: str) -> list[DiffFile]:
    """Chuyển chuỗi unified git diff thành cấu trúc DiffFile/DiffHunk kèm số dòng thật."""
    files: list[DiffFile] = []
    current_file: DiffFile | None = None
    current_hunk: DiffHunk | None = None
    old_line = 0
    new_line = 0

    for raw in diff_text.splitlines():
        if raw.startswith("diff --git "):
            parts = raw.split()
            path = parts[-1]
            if path.startswith("b/"):
                path = path[2:]
            current_file = DiffFile(path=path, language=detect_language(path))
            files.append(current_file)
            current_hunk = None
            continue

        if raw.startswith("+++ "):
            target = raw[4:].strip()
            if target != "/dev/null":
                clean = target[2:] if target.startswith("b/") else target
                if current_file is None:
                    current_file = DiffFile(path=clean, language=detect_language(clean))
                    files.append(current_file)
                else:
                    current_file.path = clean
                    current_file.language = detect_language(clean)
            continue

        if raw.startswith("--- "):
            continue

        hunk_match = HUNK_RE.match(raw)
        if hunk_match and current_file is not None:
            old_line = int(hunk_match.group(1))
            new_line = int(hunk_match.group(2))
            current_hunk = DiffHunk(
                header=raw, old_start=old_line, new_start=new_line
            )
            current_file.hunks.append(current_hunk)
            continue

        if current_hunk is None or current_file is None:
            continue

        if raw.startswith("+") and not raw.startswith("+++"):
            current_hunk.lines.append(
                DiffLine(kind="add", old_line=None, new_line=new_line, content=raw[1:])
            )
            current_file.added_count += 1
            new_line += 1
        elif raw.startswith("-") and not raw.startswith("---"):
            current_hunk.lines.append(
                DiffLine(kind="del", old_line=old_line, new_line=None, content=raw[1:])
            )
            current_file.deleted_count += 1
            old_line += 1
        elif raw.startswith(" "):
            current_hunk.lines.append(
                DiffLine(
                    kind="context", old_line=old_line, new_line=new_line, content=raw[1:]
                )
            )
            old_line += 1
            new_line += 1

    return files


def read_local_git_diff(
    repo_path: str, scope: str = "working"
) -> tuple[str, str]:
    """Đọc git diff chỉ đọc từ repo local trên máy (không bao giờ ghi hay chỉnh sửa repo)."""
    target = Path(repo_path).expanduser().resolve()
    if not target.is_dir():
        raise ValueError(f"Không tìm thấy thư mục repo: {target}")

    if scope == "staged":
        cmd = ["git", "diff", "--cached", "--unified=3"]
        label = f"Staged diff · {target.name}"
    elif scope == "last_commit":
        cmd = ["git", "show", "--format=", "--unified=3", "HEAD"]
        label = f"Commit mới nhất · {target.name}"
    else:
        cmd = ["git", "diff", "--unified=3"]
        label = f"Working diff · {target.name}"

    proc = subprocess.run(
        cmd,
        cwd=target,
        capture_output=True,
        text=True,
        timeout=10,
        check=False,
    )
    if proc.returncode != 0:
        err = proc.stderr.strip() or "Thư mục này chưa phải là git repository."
        raise ValueError(err)
    return label, proc.stdout
