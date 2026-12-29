"""Tầng 1 (AST & Blast Radius): Trích xuất hàm/class bị tác động và dò callers chéo file cả trên đĩa lẫn trong RAM."""

from __future__ import annotations

import ast
import re
from pathlib import Path

from code_reviewer.domain.models import AstImpact, DiffFile

PY_DEF_RE = re.compile(r"^\s*(?:async\s+)?def\s+([a-zA-Z_]\w*)\s*\(")
PY_CLS_RE = re.compile(r"^\s*class\s+([a-zA-Z_]\w*)\s*[:(]")
JS_FN_RE = re.compile(
    r"^\s*(?:export\s+)?(?:async\s+)?function\s+([a-zA-Z_$]\w*)\s*\("
)
JS_ARROW_RE = re.compile(
    r"^\s*(?:export\s+)?const\s+([a-zA-Z_$]\w*)\s*=\s*(?:async\s*)?\("
)
GO_FN_RE = re.compile(r"^\s*func\s+(?:\([^)]+\)\s*)?([a-zA-Z_]\w*)\s*\(")
RUST_FN_RE = re.compile(r"^\s*(?:pub\s+)?(?:async\s+)?fn\s+([a-zA-Z_]\w*)\s*[<(]")
KT_FN_RE = re.compile(r"^\s*(?:public|private|internal|override|suspend|\s)*fun\s+([a-zA-Z_]\w*)\s*[<(]")
OOP_CLS_RE = re.compile(
    r"^\s*(?:export\s+)?(?:public|private|internal|protected|abstract|final|sealed|data|open|\s)*(?:class|struct|interface|enum|actor)\s+([a-zA-Z_]\w*)"
)
JAVA_CS_METHOD_RE = re.compile(
    r"^\s*(?:public|private|protected|internal)\s+(?:static\s+)?(?:async\s+)?(?:override\s+)?[\w<>\[\], ?]+\s+([a-zA-Z_]\w*)\s*\("
)

SKIP_DIRS = {
    ".git",
    "node_modules",
    ".venv",
    "venv",
    "dist",
    "__pycache__",
    "runtime",
    "outputs",
}

IGNORED_COMMON_NAMES = {
    "__init__",
    "main",
    "setup",
    "get",
    "set",
    "run",
    "render",
    "test",
    "toString",
}


def _reconstruct_diff_file_source(df: DiffFile) -> str | None:
    """Khôi phục mã nguồn Python khi file được nạp nguyên vẹn (upload/full_repo)."""
    if len(df.hunks) != 1 or df.hunks[0].new_start != 1 or df.deleted_count > 0:
        return None
    return "\n".join(dl.content for dl in df.hunks[0].lines if dl.kind != "del")


def _extract_symbols_from_diff(diff_file: DiffFile) -> list[tuple[str, str, int]]:
    """Tìm các hàm/class vừa được thêm hoặc sửa trong các hunk của file."""
    found: list[tuple[str, str, int]] = []
    seen: set[str] = set()

    patterns = (
        (PY_DEF_RE, "function"),
        (PY_CLS_RE, "class"),
        (JS_FN_RE, "function"),
        (JS_ARROW_RE, "function"),
        (GO_FN_RE, "function"),
        (RUST_FN_RE, "function"),
        (KT_FN_RE, "function"),
        (OOP_CLS_RE, "class"),
        (JAVA_CS_METHOD_RE, "function"),
    )

    for hunk in diff_file.hunks:
        tail = hunk.header.split("@@")[-1].strip()
        for regex, kind in patterns:
            m = regex.match(tail)
            if m and m.group(1) not in seen and m.group(1) not in IGNORED_COMMON_NAMES:
                seen.add(m.group(1))
                found.append((m.group(1), kind, hunk.new_start))

        for line in hunk.lines:
            if line.kind == "del":
                continue
            for regex, kind in patterns:
                m = regex.match(line.content)
                if m and m.group(1) not in seen and m.group(1) not in IGNORED_COMMON_NAMES:
                    seen.add(m.group(1))
                    found.append((m.group(1), kind, line.new_line or hunk.new_start))
    return found


def _extract_python_ast_symbols_from_source(
    source: str, changed_lines: set[int]
) -> list[tuple[str, str, int]]:
    try:
        tree = ast.parse(source)
    except SyntaxError:
        return []

    hits: list[tuple[str, str, int]] = []
    seen: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            if node.name in IGNORED_COMMON_NAMES:
                continue
            start = getattr(node, "lineno", 0)
            end = getattr(node, "end_lineno", start)
            if any(start <= ln <= end for ln in changed_lines):
                kind = "class" if isinstance(node, ast.ClassDef) else "function"
                if node.name not in seen:
                    seen.add(node.name)
                    hits.append((node.name, kind, start))
    return hits


def _find_callers_in_memory(
    all_files: list[DiffFile], symbol: str, origin_rel: str, limit: int = 6
) -> list[str]:
    """Dò callers chéo file ngay trong RAM — hoạt động đầy đủ cả khi upload .zip/thư mục."""
    pattern = re.compile(rf"\b{re.escape(symbol)}\s*\(")
    def_re = re.compile(r"^\s*(?:export\s+)?(?:async\s+)?(?:def|function|func|class)\s+")
    callers: list[str] = []

    for df in all_files:
        if df.path == origin_rel:
            continue
        for h in df.hunks:
            for dl in h.lines:
                if dl.kind == "del" or dl.new_line is None:
                    continue
                if pattern.search(dl.content) and not def_re.match(dl.content):
                    callers.append(f"{df.path}:{dl.new_line}")
                    if len(callers) >= limit:
                        return callers
    return callers


def _find_callers_in_repo(
    repo_root: Path, symbol: str, origin_rel: str, limit: int = 6
) -> list[str]:
    """Quét nhanh các file mã nguồn trong repo trên đĩa để tìm vị trí gọi hàm (Blast Radius)."""
    pattern = re.compile(rf"\b{re.escape(symbol)}\s*\(")
    def_re = re.compile(r"^\s*(?:export\s+)?(?:async\s+)?(?:def|function|func|class)\s+")
    callers: list[str] = []
    checked_files = 0

    for path in repo_root.rglob("*"):
        if checked_files >= 300 or len(callers) >= limit:
            break
        if any(part in SKIP_DIRS for part in path.parts):
            continue
        if not path.is_file() or path.suffix.lower() not in {
            ".py", ".php", ".ts", ".tsx", ".js", ".jsx", ".vue", ".svelte",
            ".go", ".java", ".kt", ".cs", ".swift", ".dart", ".rs", ".rb", ".c", ".cpp", ".h", ".hpp",
        }:
            continue
        checked_files += 1
        rel = path.relative_to(repo_root).as_posix()
        if rel == origin_rel:
            continue
        try:
            text = path.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            continue
        for idx, line in enumerate(text.splitlines(), start=1):
            if pattern.search(line) and not def_re.match(line):
                callers.append(f"{rel}:{idx}")
                if len(callers) >= limit:
                    return callers
    return callers


def analyze_ast_impacts(
    files: list[DiffFile], repo_root: Path | None = None
) -> list[AstImpact]:
    """Trả về danh sách hàm/class bị tác động kèm danh sách caller chéo file (cả đĩa lẫn RAM, tối ưu O(N) cho repo >1.000 file)."""
    impacts: list[AstImpact] = []
    use_disk = repo_root is not None and repo_root.is_dir()

    # Với repo rất lớn (>80 file), chỉ phân tích AST chi tiết trên tối đa 60 file trọng yếu đầu tiên để giữ độ trễ <300ms
    ast_targets = files if len(files) <= 80 else files[:60]

    # Xây chỉ mục ngược tên hàm -> danh sách (file, line) trong 1 lượt duyệt để dò callers O(1) thay vì O(N^2)
    call_index: dict[str, list[tuple[str, int]]] | None = None
    if not use_disk and len(files) > 20:
        call_index = {}
        call_re = re.compile(r"\b([a-zA-Z_]\w{2,})\s*\(")
        def_re = re.compile(r"^\s*(?:export\s+)?(?:async\s+)?(?:def|function|func|class)\s+")
        for df in files[:600]:
            for h in df.hunks:
                for dl in h.lines:
                    if dl.kind == "del" or dl.new_line is None or def_re.match(dl.content):
                        continue
                    for m in call_re.finditer(dl.content):
                        sym_name = m.group(1)
                        bucket = call_index.setdefault(sym_name, [])
                        if len(bucket) < 12:
                            bucket.append((df.path, dl.new_line))

    for df in ast_targets:
        if len(impacts) >= 80:
            break
        changed_lines = {
            ln.new_line
            for h in df.hunks
            for ln in h.lines
            if ln.kind == "add" and ln.new_line is not None
        }
        symbols: list[tuple[str, str, int]] = []
        if df.language == "python":
            source: str | None = None
            if use_disk and repo_root is not None:
                full = repo_root / df.path
                if full.is_file():
                    try:
                        source = full.read_text(encoding="utf-8", errors="ignore")
                    except OSError:
                        source = None
            if source is None:
                source = _reconstruct_diff_file_source(df)
            if source:
                symbols = _extract_python_ast_symbols_from_source(source, changed_lines)

        if not symbols:
            symbols = _extract_symbols_from_diff(df)

        for sym, kind, lineno in symbols[:4]:
            if use_disk and repo_root is not None:
                callers = _find_callers_in_repo(repo_root, sym, df.path)
            elif call_index is not None:
                callers = [
                    f"{p}:{ln}"
                    for p, ln in call_index.get(sym, [])
                    if p != df.path
                ][:6]
            else:
                callers = _find_callers_in_memory(files, sym, df.path)
            impacts.append(
                AstImpact(
                    file=df.path,
                    symbol=sym,
                    kind=kind,  # type: ignore[arg-type]
                    line=lineno,
                    callers=callers,
                )
            )
    return impacts
