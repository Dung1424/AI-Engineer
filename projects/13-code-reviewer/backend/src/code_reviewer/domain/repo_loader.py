"""Tải và lọc thông minh mã nguồn Repo theo đúng phần cần quét (bỏ test/generated, lọc thư mục chọn)."""

from __future__ import annotations

import io
import re
import shutil
import subprocess
import tempfile
import zipfile
from collections import defaultdict
from pathlib import Path

from code_reviewer.domain.diff_parser import detect_language
from code_reviewer.domain.models import DiffFile, DiffHunk, DiffLine
from code_reviewer.providers.dependency_auditor import is_manifest_file

IGNORED_DIRS = {
    ".git",
    "node_modules",
    ".venv",
    "venv",
    "env",
    "__pycache__",
    "dist",
    "build",
    "out",
    "bin",
    "obj",
    "Pods",
    "DerivedData",
    ".gradle",
    ".dart_tool",
    ".angular",
    ".expo",
    ".next",
    ".nuxt",
    ".output",
    ".svelte-kit",
    ".turbo",
    ".cache",
    ".npm-cache",
    ".parcel-cache",
    ".pytest_cache",
    ".mypy_cache",
    ".ruff_cache",
    "cmake-build-debug",
    "cmake-build-release",
    "coverage",
    "htmlcov",
    "storybook-static",
    "runtime",
    "target",
    "vendor",
    ".idea",
    ".vscode",
    "outputs",
}

NON_PROD_DIRS = {
    "test",
    "tests",
    "__tests__",
    "spec",
    "specs",
    "e2e",
    "fixtures",
    "mocks",
    "__mocks__",
    "generated",
    "migrations",
    "alembic",
    "storybook",
    "stories",
    "examples",
    "docs",
    "benchmarks",
    "public",
    "static",
    "assets",
    "storage",
    "bootstrap",
    "lang",
    "locales",
    "i18n",
    "ckeditor",
    "ckeditor4",
    "tinymce",
    "swagger",
    "api-docs",
    "third_party",
    "third-party",
    "external",
}

NON_PROD_FILE_RE = re.compile(
    r"(?:^test_.*|_test\.[^.]+$|\.(?:test|spec|stories|d|min|bundle|chunk|generated)\.[^.]+$|conftest\.py$)",
    re.IGNORECASE,
)

SECURITY_CRITICAL_RE = re.compile(
    r"(?:auth|login|session|token|jwt|security|permission|rbac|policy|guard|middleware|"
    r"route|routes|router|api|endpoint|controller|controllers|handler|service|services|"
    r"payment|billing|order|db|database|store|repo|repository|query|sql|model|models|"
    r"server|main|app/http|config|upload|exec|shell)",
    re.IGNORECASE,
)

SUPPORTED_EXTS = {
    ".py",
    ".php",
    ".ts",
    ".tsx",
    ".js",
    ".jsx",
    ".vue",
    ".svelte",
    ".astro",
    ".go",
    ".java",
    ".kt",
    ".kts",
    ".cs",
    ".swift",
    ".dart",
    ".rb",
    ".rs",
    ".scala",
    ".c",
    ".h",
    ".cpp",
    ".cc",
    ".cxx",
    ".hpp",
    ".sql",
    ".graphql",
    ".gql",
    ".proto",
    ".tf",
    ".sh",
    ".yml",
    ".yaml",
}

# Giới hạn bảo vệ bộ nhớ kỹ thuật đủ rộng cho repo thực tế cỡ lớn (hỗ trợ >1.000 file mượt mà)
MAX_FILES = 5000
MAX_FILE_BYTES = 250_000
MAX_LINES_PER_FILE = 1200
MAX_ZIP_BYTES = 100 * 1024 * 1024

GITHUB_URL_RE = re.compile(
    r"^https://(?:www\.)?github\.com/([A-Za-z0-9_.-]+)/([A-Za-z0-9_.-]+?)(?:\.git)?/?$"
)


def _should_ignore_path(rel_path: str) -> bool:
    clean = rel_path.replace("\\", "/").lstrip("/")
    if not clean or ".." in Path(clean).parts:
        return True
    parts = [p for p in clean.split("/") if p]
    if any(part in IGNORED_DIRS for part in parts[:-1]):
        return True
    name = parts[-1]
    if name.startswith(".") and name not in {".env", ".env.local"}:
        return True
    lower = name.lower()
    if lower == "dockerfile" or lower.endswith(".dockerfile") or is_manifest_file(clean):
        return False
    suffix = Path(lower).suffix
    return suffix not in SUPPORTED_EXTS


def is_production_code_path(rel_path: str) -> bool:
    """Phân biệt mã nguồn chạy thật với file test, mock, generated hoặc migration."""
    clean = rel_path.replace("\\", "/").lstrip("/")
    parts = [p.lower() for p in clean.split("/") if p]
    if any(part in NON_PROD_DIRS for part in parts[:-1]):
        return False
    if is_manifest_file(clean):
        return True
    filename = parts[-1] if parts else ""
    if NON_PROD_FILE_RE.search(filename):
        return False
    return True


def is_security_critical_path(rel_path: str) -> bool:
    """Ưu tiên các vùng nhạy cảm: API, Auth, DB, Payment, Service, Server, Config & Manifest thư viện."""
    if not is_production_code_path(rel_path):
        return False
    return is_manifest_file(rel_path) or bool(SECURITY_CRITICAL_RE.search(rel_path))


def matches_scope(
    rel_path: str,
    scope_profile: str = "production_code",
    include_dirs: list[str] | None = None,
) -> bool:
    clean = rel_path.replace("\\", "/").lstrip("/")
    if include_dirs:
        normalized_inc = [d.replace("\\", "/").strip("/") for d in include_dirs if d.strip()]
        if normalized_inc:
            matched = False
            for inc in normalized_inc:
                if inc == "." and "/" not in clean:
                    matched = True
                    break
                if clean == inc or clean.startswith(f"{inc}/"):
                    matched = True
                    break
            if not matched:
                return False

    if scope_profile == "all_code":
        return True
    if scope_profile == "security_critical":
        return is_security_critical_path(clean)
    return is_production_code_path(clean)


def folder_group_key(rel_path: str) -> str:
    """Gom đường dẫn thành nhóm thư mục dễ nhìn (tối đa 2 cấp, ví dụ `backend/src`, `frontend/src`, `tests`)."""
    clean = rel_path.replace("\\", "/").lstrip("/")
    parts = [p for p in clean.split("/") if p]
    if len(parts) <= 1:
        return "."
    if len(parts) == 2:
        return parts[0]
    return f"{parts[0]}/{parts[1]}"


def _is_minified_text(text: str) -> bool:
    """Nhận diện file nén 1 dòng (minified JS/CSS/lang) để tránh rác & báo nhầm."""
    lines = text.splitlines()
    if not lines:
        return False
    longest = max(len(line) for line in lines[:30])
    if longest > 2000:
        return True
    if longest > 700 and (len(text) / max(1, len(lines))) > 220:
        return True
    return False


def _decode_text(raw: bytes) -> str | None:
    if b"\x00" in raw[:4096]:
        return None
    try:
        return raw.decode("utf-8")
    except UnicodeDecodeError:
        try:
            return raw.decode("latin-1")
        except UnicodeDecodeError:
            return None


def wrap_source_file_as_diff(rel_path: str, content: str) -> DiffFile:
    """Biến toàn bộ 1 file mã nguồn thành cấu trúc DiffFile để dùng chung Pipeline 4 tầng."""
    raw_lines = content.splitlines()[:MAX_LINES_PER_FILE]
    diff_lines = [
        DiffLine(kind="add", old_line=None, new_line=idx + 1, content=line)
        for idx, line in enumerate(raw_lines)
    ]
    hunk = DiffHunk(
        header=f"@@ -0,0 +1,{len(diff_lines)} @@ {rel_path}",
        old_start=0,
        new_start=1,
        lines=diff_lines,
    )
    return DiffFile(
        path=rel_path,
        language=detect_language(rel_path),
        added_count=len(diff_lines),
        deleted_count=0,
        hunks=[hunk] if diff_lines else [],
    )


def guess_plain_code_filename(raw_text: str) -> str:
    sample = raw_text.strip()
    if "<template>" in sample or "v-html" in sample:
        return "snippet.vue"
    if re.search(r"\b(const|let|function|export\s+default|import\s+\{)\b", sample):
        return "snippet.ts"
    if re.search(r"\b(package\s+main|func\s+\w+)\b", sample):
        return "snippet.go"
    return "snippet.py"


def wrap_plain_code_as_diff(raw_text: str, filename: str | None = None) -> list[DiffFile]:
    path = filename or guess_plain_code_filename(raw_text)
    return [wrap_source_file_as_diff(path, raw_text)]


def _strip_common_root(paths: list[str]) -> list[str]:
    if not paths:
        return paths
    split_parts = [p.replace("\\", "/").strip("/").split("/") for p in paths]
    if all(len(parts) > 1 for parts in split_parts):
        first = split_parts[0][0]
        if all(parts[0] == first for parts in split_parts):
            return ["/".join(parts[1:]) for parts in split_parts]
    return ["/".join(parts) for parts in split_parts]


def preview_directory_folders(root: Path) -> list[dict]:
    """Liệt kê nhanh các nhóm thư mục trong repo để người dùng tick chọn đúng phần cần quét."""
    target = root.expanduser().resolve()
    if not target.is_dir():
        raise ValueError(f"Không tìm thấy thư mục: {target}")

    stats: dict[str, dict] = defaultdict(
        lambda: {"total_files": 0, "prod_files": 0, "critical_files": 0}
    )
    for path in sorted(target.rglob("*")):
        if not path.is_file():
            continue
        rel = path.relative_to(target).as_posix()
        if _should_ignore_path(rel):
            continue
        group = folder_group_key(rel)
        stats[group]["total_files"] += 1
        if is_production_code_path(rel):
            stats[group]["prod_files"] += 1
        if is_security_critical_path(rel):
            stats[group]["critical_files"] += 1

    groups = [
        {
            "folder": folder,
            "total_files": info["total_files"],
            "prod_files": info["prod_files"],
            "critical_files": info["critical_files"],
            "selected_by_default": info["prod_files"] > 0,
        }
        for folder, info in sorted(
            stats.items(),
            key=lambda kv: (kv[1]["prod_files"] == 0, -kv[1]["prod_files"], kv[0]),
        )
    ]
    if not groups:
        raise ValueError("Không tìm thấy tệp mã nguồn hợp lệ nào trong thư mục này.")
    return groups


def load_files_from_directory(
    root: Path,
    *,
    scope_profile: str = "production_code",
    include_dirs: list[str] | None = None,
) -> tuple[list[DiffFile], int]:
    """Đọc các tệp mã nguồn thuộc đúng phạm vi cần quét trong thư mục repo."""
    target = root.expanduser().resolve()
    if not target.is_dir():
        raise ValueError(f"Không tìm thấy thư mục: {target}")

    all_candidates: list[tuple[str, Path]] = []
    for path in sorted(target.rglob("*")):
        if not path.is_file():
            continue
        rel = path.relative_to(target).as_posix()
        if _should_ignore_path(rel):
            continue
        all_candidates.append((rel, path))

    if not all_candidates:
        raise ValueError(
            "Không tìm thấy file mã nguồn hợp lệ (.py, .ts, .js, .vue, .go, .sql...) trong thư mục này."
        )

    selected = [
        (rel, path)
        for rel, path in all_candidates
        if matches_scope(rel, scope_profile=scope_profile, include_dirs=include_dirs)
    ]
    # Nếu lọc quá chặt (ví dụ security_critical) mà repo nhỏ không khớp tên file chuẩn, tự fallback sang production_code/tất cả
    if not selected and not include_dirs:
        selected = [
            (rel, path)
            for rel, path in all_candidates
            if is_production_code_path(rel)
        ] or all_candidates

    if not selected:
        raise ValueError("Không có tệp mã nguồn nào khớp các thư mục và bộ lọc đã chọn.")

    files: list[DiffFile] = []
    skipped = len(all_candidates) - len(selected)

    for rel, path in selected:
        if len(files) >= MAX_FILES:
            skipped += 1
            continue
        try:
            size = path.stat().st_size
            if size == 0 or size > MAX_FILE_BYTES:
                skipped += 1
                continue
            text = _decode_text(path.read_bytes())
        except OSError:
            skipped += 1
            continue
        if text is None or not text.strip():
            skipped += 1
            continue
        if scope_profile != "all_code" and _is_minified_text(text):
            skipped += 1
            continue
        files.append(wrap_source_file_as_diff(rel, text))

    if not files:
        raise ValueError("Các tệp đã chọn đều rỗng hoặc không đọc được dạng văn bản.")
    return files, skipped


def load_files_from_zip_bytes(
    data: bytes,
    *,
    scope_profile: str = "production_code",
    include_dirs: list[str] | None = None,
) -> tuple[list[DiffFile], int]:
    """Giải nén an toàn file .zip trong bộ nhớ (chống Zip-Slip) và lọc đúng phần cần quét."""
    if len(data) > MAX_ZIP_BYTES:
        raise ValueError("File ZIP vượt quá giới hạn 100 MB.")
    try:
        zf = zipfile.ZipFile(io.BytesIO(data))
    except zipfile.BadZipFile as exc:
        raise ValueError("File tải lên không phải định dạng ZIP hợp lệ.") from exc

    raw_entries: list[tuple[str, bytes]] = []
    skipped = 0
    with zf:
        for info in zf.infolist():
            if info.is_dir():
                continue
            if info.file_size == 0 or info.file_size > MAX_FILE_BYTES:
                skipped += 1
                continue
            name = info.filename.replace("\\", "/")
            if name.startswith("/") or ".." in Path(name).parts:
                skipped += 1
                continue
            raw_entries.append((name, zf.read(info)))

    if not raw_entries:
        raise ValueError("File ZIP không chứa mã nguồn hợp lệ nào.")

    normalized_paths = _strip_common_root([e[0] for e in raw_entries])
    valid_entries = [
        (rel, raw)
        for rel, (_, raw) in zip(normalized_paths, raw_entries)
        if not _should_ignore_path(rel)
    ]
    if not valid_entries:
        raise ValueError(
            "Không tìm thấy file mã nguồn hợp lệ (.py, .ts, .js, .vue, .go, .sql...) trong file ZIP."
        )

    selected = [
        (rel, raw)
        for rel, raw in valid_entries
        if matches_scope(rel, scope_profile=scope_profile, include_dirs=include_dirs)
    ]
    if not selected and not include_dirs:
        selected = [
            (rel, raw) for rel, raw in valid_entries if is_production_code_path(rel)
        ] or valid_entries

    skipped += len(valid_entries) - len(selected)
    files: list[DiffFile] = []
    for rel, content_bytes in selected:
        if len(files) >= MAX_FILES:
            skipped += 1
            continue
        text = _decode_text(content_bytes)
        if text is None or not text.strip():
            skipped += 1
            continue
        if scope_profile != "all_code" and _is_minified_text(text):
            skipped += 1
            continue
        files.append(wrap_source_file_as_diff(rel, text))

    if not files:
        raise ValueError("Không có tệp mã nguồn hợp lệ nào khớp phạm vi đã chọn trong file ZIP.")
    return files, skipped


def load_files_from_uploads(
    entries: list[tuple[str, bytes]],
    *,
    scope_profile: str = "production_code",
    include_dirs: list[str] | None = None,
) -> tuple[list[DiffFile], int]:
    """Hỗ trợ đồng thời: 1 file .zip, cả thư mục đã chọn lọc hoặc nhiều file code lẻ."""
    if not entries:
        raise ValueError("Chưa chọn file hoặc thư mục mã nguồn nào để tải lên.")

    if len(entries) == 1 and entries[0][0].lower().endswith(".zip"):
        return load_files_from_zip_bytes(
            entries[0][1], scope_profile=scope_profile, include_dirs=include_dirs
        )

    normalized_paths = _strip_common_root([e[0] for e in entries])
    valid_entries = [
        (rel, raw)
        for rel, (_, raw) in zip(normalized_paths, entries)
        if rel.lower().endswith(".zip") or not _should_ignore_path(rel)
    ]
    files: list[DiffFile] = []
    skipped = 0

    for rel, raw in valid_entries:
        if rel.lower().endswith(".zip"):
            zip_files, zip_skipped = load_files_from_zip_bytes(
                raw, scope_profile=scope_profile, include_dirs=include_dirs
            )
            files.extend(zip_files[: max(0, MAX_FILES - len(files))])
            skipped += zip_skipped
            continue
        if not matches_scope(rel, scope_profile=scope_profile, include_dirs=include_dirs):
            skipped += 1
            continue
        if len(raw) == 0 or len(raw) > MAX_FILE_BYTES or len(files) >= MAX_FILES:
            skipped += 1
            continue
        text = _decode_text(raw)
        if text is None or not text.strip():
            skipped += 1
            continue
        if scope_profile != "all_code" and _is_minified_text(text):
            skipped += 1
            continue
        files.append(wrap_source_file_as_diff(rel, text))

    # Nếu người dùng up 1-2 file lẻ (vd test_helper.py) và bật mặc định production_code thì vẫn quét luôn
    if not files and not include_dirs and len(valid_entries) <= 5:
        for rel, raw in valid_entries:
            if rel.lower().endswith(".zip"):
                continue
            text = _decode_text(raw)
            if text and text.strip():
                files.append(wrap_source_file_as_diff(rel, text))

    if not files:
        raise ValueError(
            "Không có file mã nguồn hợp lệ nào khớp phạm vi đã chọn (hỗ trợ .zip, .py, .ts, .js, .vue, .go, .sql...)."
        )
    return files, skipped


def clone_github_repo(repo_url: str) -> tuple[str, Path]:
    """Shallow-clone an toàn 1 kho GitHub công khai vào thư mục tạm để quét rồi xóa sạch."""
    url = repo_url.strip()
    match = GITHUB_URL_RE.match(url)
    if not match:
        raise ValueError(
            "Link GitHub không hợp lệ. Ví dụ đúng: https://github.com/owner/repo"
        )
    owner, repo = match.group(1), match.group(2)
    clean_url = f"https://github.com/{owner}/{repo}.git"
    tmp_dir = Path(tempfile.mkdtemp(prefix="may_guard_gh_"))
    try:
        proc = subprocess.run(
            ["git", "clone", "--depth", "1", "--single-branch", clean_url, str(tmp_dir)],
            capture_output=True,
            text=True,
            timeout=35,
            check=False,
        )
        if proc.returncode != 0:
            shutil.rmtree(tmp_dir, ignore_errors=True)
            detail = (
                proc.stderr.strip().splitlines()[-1]
                if proc.stderr.strip()
                else "Không thể tải kho GitHub."
            )
            raise ValueError(f"Không clone được kho GitHub ({owner}/{repo}): {detail}")
        return f"GitHub · {owner}/{repo}", tmp_dir
    except subprocess.TimeoutExpired as exc:
        shutil.rmtree(tmp_dir, ignore_errors=True)
        raise ValueError("Quá thời gian tải kho GitHub (35 giây).") from exc
