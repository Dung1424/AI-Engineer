"""Tầng 3: Model Routing song song (Qwen2.5-Coder 32B soi code + Llama 3.3 70B viết Tổng quan + Heuristic Offline)."""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor, as_completed
import json
import re

import httpx

from code_reviewer.config import Settings
from code_reviewer.domain.models import (
    AstImpact,
    DiffFile,
    RepoOverview,
    ReviewFinding,
)

SYSTEM_PROMPT = """Bạn là Principal Security & Reliability Code Reviewer.
Nguyên tắc CỐT LÕI: THÀ BỎ SÓT LỖI NHỎ CÒN HƠN BÁO NHẦM (Zero Nitpick).
BẮT BUỘC viết toàn bộ `title`, `explanation`, `suggested_patch` bằng TIẾNG VIỆT tự nhiên, súc tích.

CHỈ ĐƯỢC BÁO lỗi khi thuộc 1 trong 5 nhóm NGHIÊM TRỌNG / KHAI THÁC ĐƯỢC THẬT sau và nằm đúng các dòng L<số> được cung cấp:
1. Lỗ hổng phân quyền / IDOR (trả về, sửa hoặc xóa dữ liệu theo ID mà thiếu kiểm tra chủ sở hữu `owner_id == current_user.id` hoặc role).
2. Lỗi tài chính / nghiệp vụ nghiêm trọng (thiếu kiểm tra `amount <= 0`, race condition trừ tiền / tồn kho không có lock/transaction).
3. Lỗi crash chắc chắn xảy ra (chia cho 0, truy cập thuộc tính trên None/null không kiểm tra).
4. Lỗ hổng bảo mật thực tế chưa bị bắt ở phần quét tĩnh (SSRF, Path Traversal, SQLi/XSS tinh vi, rò rỉ dữ liệu nhạy cảm).
5. N+1 DB Query thật (gọi truy vấn CSDL/ORM bên trong vòng lặp).

TUYỆT ĐỐI CẤM BÁO (nếu chỉ có các điểm này thì PHẢI trả `{"findings": []}`):
- Chê đặt tên biến/hằng số, thiếu comment, code style, đề xuất refactor nhỏ (mức LOW).
- Chê thẻ/lệnh UI bình thường như `v-for`, `<NuxtLink>`, `computed()`, `useRuntimeConfig()`, `dict.get()`.
- Báo lỗi Regex/XSS khi code ĐÃ gọi hàm escape/sanitize ngay trên dòng đó (ví dụ `escapeRegExp(...)`, `DOMPurify.sanitize(...)`).
- Không lặp lại lỗi đã có ở phần quét tĩnh và TUYỆT ĐỐI KHÔNG bịa số dòng.

Trả về DUY NHẤT một JSON object hợp lệ đúng schema:
{
  "findings": [
    {
      "file": "đường/dẫn/file",
      "line": 12,
      "severity": "critical|high|medium",
      "category": "security|bug|performance",
      "rule_id": "LLM-SECURITY",
      "title": "Tiêu đề ngắn gọn bằng tiếng Việt",
      "evidence": "trích đúng 1 dòng code tại L<số>",
      "explanation": "Giải thích rõ tác động thực tế bằng tiếng Việt",
      "suggested_patch": "Đoạn code hoặc hướng sửa cụ thể bằng tiếng Việt"
    }
  ]
}
Nếu mã nguồn sạch hoặc không có lỗi nghiêm trọng thuộc 5 nhóm trên, trả về {"findings": []}."""

OVERVIEW_SYSTEM_PROMPT = """Bạn là Principal Software Architect.
Dựa trên danh sách file, tech stack và các lỗi đã xác minh, hãy viết đánh giá ngắn gọn, thực tế bằng tiếng Việt.
Trả về DUY NHẤT JSON:
{
  "architecture_summary": "2-3 câu ngắn gọn mô tả repo làm gì, cấu trúc có sạch không và rủi ro chính nằm ở đâu.",
  "top_priorities": [
    "Ưu tiên 1 cụ thể cần xử lý ngay",
    "Ưu tiên 2 cụ thể",
    "Ưu tiên 3 cụ thể"
  ]
}"""

PRIORITY_PATH_RE = re.compile(
    r"(?:auth|login|security|payment|order|route|routes|api|controller|controllers|service|services|handler|middleware|policy|db|store|repo|query|server|main|app/http)",
    re.IGNORECASE,
)
TEST_PATH_RE = re.compile(r"(?:^|/)(?:tests?|__tests__|spec|public|static|assets)/|\.(?:test|spec|min)\.", re.IGNORECASE)

MAX_LLM_FILES = 18
MAX_LLM_BATCHES = 4
MAX_BATCH_CHARS = 9600
MAX_FILE_BLOCK_CHARS = 2400
MAX_LINES_PER_FILE_IN_PROMPT = 90


def _rank_files_for_llm(
    files: list[DiffFile], static_findings: list[ReviewFinding]
) -> list[DiffFile]:
    """Ưu tiên gửi lên LLM các file nghiệp vụ có rủi ro cao nhất (auth/controller/service/route/file dính lỗi tĩnh)."""
    flagged_counts: dict[str, int] = {}
    for sf in static_findings:
        flagged_counts[sf.file] = flagged_counts.get(sf.file, 0) + 1

    def score_file(df: DiffFile) -> tuple[int, int]:
        score = 0
        if df.path in flagged_counts:
            score += 45 + min(25, flagged_counts[df.path] * 8)
        if PRIORITY_PATH_RE.search(df.path):
            score += 35
        if df.language in {
            "python", "php", "typescript", "javascript", "vue", "svelte",
            "go", "java", "kotlin", "csharp", "swift", "dart", "rust", "ruby", "c", "cpp", "sql",
        }:
            score += 15
        if TEST_PATH_RE.search(df.path):
            score -= 60
        return (score, min(df.added_count, 300))

    ranked = sorted(files, key=score_file, reverse=True)
    return ranked[:MAX_LLM_FILES]


def _render_file_block(df: DiffFile) -> str:
    lines = [f"\nFILE: {df.path} ({df.language})"]
    emitted = 0
    total_chars = len(lines[0])
    for h in df.hunks[:4]:
        lines.append(h.header)
        total_chars += len(h.header) + 1
        for dl in h.lines:
            if emitted >= MAX_LINES_PER_FILE_IN_PROMPT or total_chars >= MAX_FILE_BLOCK_CHARS:
                lines.append("... (đã rút gọn phần còn lại của file)")
                break
            prefix = "+" if dl.kind == "add" else "-" if dl.kind == "del" else " "
            ln = dl.new_line if dl.new_line is not None else dl.old_line
            clipped = dl.content[:180] + ("..." if len(dl.content) > 180 else "")
            entry = f"L{ln} {prefix} {clipped}"
            lines.append(entry)
            total_chars += len(entry) + 1
            emitted += 1
        if emitted >= MAX_LINES_PER_FILE_IN_PROMPT or total_chars >= MAX_FILE_BLOCK_CHARS:
            break
    return "\n".join(lines)


def _split_into_batches(files: list[DiffFile]) -> list[list[DiffFile]]:
    """Chia danh sách file thành tối đa 4 lô gọn nhẹ để gọi song song không bị cắt mất ngữ cảnh."""
    batches: list[list[DiffFile]] = []
    current: list[DiffFile] = []
    current_chars = 0

    for df in files:
        block_len = len(_render_file_block(df))
        if current and (current_chars + block_len > MAX_BATCH_CHARS or len(current) >= 5):
            batches.append(current)
            if len(batches) >= MAX_LLM_BATCHES:
                return batches
            current = []
            current_chars = 0
        current.append(df)
        current_chars += block_len

    if current and len(batches) < MAX_LLM_BATCHES:
        batches.append(current)
    return batches


def _build_batch_prompt(
    batch_files: list[DiffFile],
    impacts: list[AstImpact],
    static_findings: list[ReviewFinding],
) -> str:
    batch_paths = {df.path for df in batch_files}
    parts = ["=== MÃ NGUỒN CẦN REVIEW (chỉ báo lỗi trên đúng đường dẫn và số dòng L<n>) ==="]
    for df in batch_files:
        parts.append(_render_file_block(df))

    rel_impacts = [imp for imp in impacts if imp.file in batch_paths][:10]
    if rel_impacts:
        parts.append("\n=== AST BLAST RADIUS (Hàm bị tác động & nơi gọi) ===")
        for imp in rel_impacts:
            callers = ", ".join(imp.callers) if imp.callers else "none"
            parts.append(f"- {imp.file}:{imp.line} {imp.symbol}() -> callers: {callers}")

    rel_static = [sf for sf in static_findings if sf.file in batch_paths][:12]
    if rel_static:
        parts.append("\n=== ĐÃ BẮT Ở TẦNG QUÉT TĨNH (không cần lặp lại) ===")
        for sf in rel_static:
            parts.append(f"- {sf.file}:{sf.line} [{sf.rule_id}] {sf.title}")

    return "\n".join(parts)[:11500]


def _extract_json_block(raw_text: str) -> dict:
    text = raw_text.strip()
    if text.startswith("```"):
        text = re.sub(r"^```(?:json)?\s*|\s*```$", "", text, flags=re.DOTALL).strip()
    start = text.find("{")
    end = text.rfind("}")
    if start == -1 or end == -1 or end <= start:
        return {}
    try:
        return json.loads(text[start : end + 1])
    except json.JSONDecodeError:
        return {}


def _call_cloudflare_json(
    settings: Settings,
    model_id: str,
    system_prompt: str,
    user_prompt: str,
    max_tokens: int = 900,
) -> dict:
    url = (
        f"https://api.cloudflare.com/client/v4/accounts/"
        f"{settings.cf_account_id}/ai/run/{model_id}"
    )
    payload = {
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        "temperature": 0.1,
        "max_tokens": max_tokens,
    }
    with httpx.Client(timeout=settings.llm_timeout_s) as client:
        resp = client.post(
            url,
            headers={"Authorization": f"Bearer {settings.cf_api_token}"},
            json=payload,
        )
        resp.raise_for_status()
        data = resp.json()

    raw_reply = (
        data.get("result", {}).get("response")
        or data.get("result", {}).get("choices", [{}])[0]
        .get("message", {})
        .get("content", "")
    )
    if isinstance(raw_reply, dict):
        return raw_reply
    return _extract_json_block(str(raw_reply))


def _heuristic_logic_review(
    files: list[DiffFile], impacts: list[AstImpact]
) -> list[ReviewFinding]:
    """Bộ phân tích logic chuyên sâu chạy offline (0 token): bắt N+1 query trong vòng lặp & cảnh báo caller."""
    findings: list[ReviewFinding] = []
    idx = 0

    for df in files:
        for h in df.hunks:
            in_loop_indent: int | None = None
            for dl in h.lines:
                if dl.kind != "add" or dl.new_line is None:
                    continue
                content = dl.content
                stripped = content.strip()
                indent = len(content) - len(content.lstrip())

                if re.match(r"^(?:for|while)\s+.+:\s*$", stripped):
                    in_loop_indent = indent
                    continue

                if in_loop_indent is not None and stripped and indent <= in_loop_indent:
                    in_loop_indent = None

                # Bắt lỗi N+1 query (chỉ bắt truy vấn DB/ORM thật bên trong vòng lặp, tuyệt đối không báo nhầm dict.get())
                if in_loop_indent is not None and re.search(
                    r"(?:\.(?:execute|fetchone|fetchall|query|findOne|findById)\s*\(|::(?:find|where|first)\s*\()",
                    stripped,
                ):
                    idx += 1
                    findings.append(
                        ReviewFinding(
                            id=f"llm-h-{idx}",
                            file=df.path,
                            line=dl.new_line,
                            severity="medium",
                            category="performance",
                            source="llm",
                            rule_id="PERF-001",
                            title="Nguy cơ N+1 Query: truy vấn DB nằm bên trong vòng lặp",
                            evidence=stripped[:140],
                            explanation="Gọi truy vấn cơ sở dữ liệu lặp lại ở mỗi phần tử trong vòng lặp làm độ trễ tăng tuyến tính theo kích thước danh sách.",
                            suggested_patch="Gom tất cả ID trước vòng lặp rồi dùng 1 truy vấn duy nhất với `WHERE id IN (...)` hoặc `JOIN`.",
                            verified=False,
                        )
                    )

    for imp in impacts:
        if len(imp.callers) >= 2:
            idx += 1
            findings.append(
                ReviewFinding(
                    id=f"llm-h-{idx}",
                    file=imp.file,
                    line=imp.line,
                    severity="low",
                    category="maintainability",
                    source="ast",
                    rule_id="AST-001",
                    title=f"Hàm `{imp.symbol}()` có {len(imp.callers)} nơi gọi chéo file cần đối chiếu",
                    evidence=f"def {imp.symbol}(...)",
                    explanation=f"Thay đổi tại `{imp.symbol}` ảnh hưởng trực tiếp tới: {', '.join(imp.callers[:4])}. Cần kiểm tra tương thích tham số và giá trị trả về.",
                    suggested_patch="Chạy lại unit test của các module gọi hàm này trước khi merge.",
                    verified=False,
                )
            )

    return findings


def _parse_llm_findings(parsed: dict, batch_idx: int) -> list[ReviewFinding]:
    items: list[ReviewFinding] = []
    for i, raw in enumerate(parsed.get("findings", [])[:10], start=1):
        if not isinstance(raw, dict):
            continue
        sev = str(raw.get("severity", "medium")).lower()
        if sev not in {"critical", "high", "medium", "low"}:
            sev = "medium"
        cat = str(raw.get("category", "bug")).lower()
        if cat not in {"security", "bug", "performance", "maintainability"}:
            cat = "bug"
        try:
            line_num = int(raw.get("line", 0))
        except (TypeError, ValueError):
            line_num = 0
        items.append(
            ReviewFinding(
                id=f"llm-b{batch_idx}-{i}",
                file=str(raw.get("file", "")).strip(),
                line=line_num,
                severity=sev,  # type: ignore[arg-type]
                category=cat,  # type: ignore[arg-type]
                source="llm",
                rule_id=str(raw.get("rule_id", "LLM-REVIEW"))[:24],
                title=str(raw.get("title", "Phát hiện từ AI Reviewer"))[:140],
                evidence=str(raw.get("evidence", ""))[:160],
                explanation=str(raw.get("explanation", ""))[:400],
                suggested_patch=str(raw.get("suggested_patch", ""))[:320],
                verified=False,
            )
        )
    return items


def run_llm_review(
    settings: Settings,
    files: list[DiffFile],
    impacts: list[AstImpact],
    static_findings: list[ReviewFinding],
    use_ai: bool = True,
) -> tuple[list[ReviewFinding], str, str, int, int]:
    """
    Chạy Tầng 3 Reviewer đa lô song song:
    - Trả về `(findings, ai_mode, model_used, llm_files_reviewed, llm_batches_run)`.
    """
    heuristic_items = _heuristic_logic_review(files, impacts)

    if not use_ai or not settings.has_cloudflare_ai:
        return (
            heuristic_items,
            "heuristic",
            "Local AST + Heuristic Engine (Offline)",
            0,
            0,
        )

    ranked_files = _rank_files_for_llm(files, static_findings)
    batches = _split_into_batches(ranked_files)
    if not batches:
        return heuristic_items, "heuristic", "Local AST + Heuristic Engine (Offline)", 0, 0

    llm_items: list[ReviewFinding] = []
    succeeded_batches = 0
    reviewed_files = 0

    def _run_one(batch_index: int, batch: list[DiffFile]) -> tuple[list[ReviewFinding], int, str]:
        prompt = _build_batch_prompt(batch, impacts, static_findings)
        try:
            parsed = _call_cloudflare_json(
                settings, settings.cf_code_model, SYSTEM_PROMPT, prompt, max_tokens=900
            )
            return _parse_llm_findings(parsed, batch_index), len(batch), settings.cf_code_model
        except Exception:
            if settings.cf_overview_model and settings.cf_overview_model != settings.cf_code_model:
                parsed = _call_cloudflare_json(
                    settings, settings.cf_overview_model, SYSTEM_PROMPT, prompt, max_tokens=900
                )
                return _parse_llm_findings(parsed, batch_index), len(batch), settings.cf_overview_model
            raise

    active_model_used = settings.cf_code_model
    max_workers = min(3, len(batches))
    with ThreadPoolExecutor(max_workers=max_workers) as pool:
        futures = {
            pool.submit(_run_one, idx, batch): idx
            for idx, batch in enumerate(batches, start=1)
        }
        for fut in as_completed(futures):
            try:
                batch_findings, count, used_m = fut.result()
                llm_items.extend(batch_findings)
                reviewed_files += count
                succeeded_batches += 1
                active_model_used = used_m
            except Exception:
                continue

    if succeeded_batches == 0:
        return (
            heuristic_items,
            "heuristic",
            "Fallback Heuristic (Cloudflare tạm gián đoạn)",
            0,
            0,
        )

    return (
        heuristic_items + llm_items,
        "cloudflare",
        active_model_used,
        reviewed_files,
        succeeded_batches,
    )


def detect_tech_stack(files: list[DiffFile]) -> list[str]:
    """Tự nhận diện đầy đủ ngôn ngữ và framework trong Repo (Backend, Frontend, Mobile, Systems, IaC)."""
    stack: list[str] = []
    langs = {df.language for df in files}
    paths_joined = "\n".join(df.path.lower() for df in files[:300])
    all_text = "\n".join(
        dl.content[:200]
        for df in files[:60]
        for h in df.hunks[:1]
        for dl in h.lines[:35]
    )
    lower_text = all_text.lower()

    if "php" in langs or ".php" in paths_joined:
        stack.append("PHP")
        if "illuminate\\" in lower_text or ".blade.php" in paths_joined or "app/http/controllers" in paths_joined:
            stack.append("Laravel")
    if "python" in langs:
        stack.append("Python")
        if "fastapi" in lower_text:
            stack.append("FastAPI")
        elif "django" in lower_text:
            stack.append("Django")
        elif "flask" in lower_text:
            stack.append("Flask")
    if "csharp" in langs:
        stack.append("C# / .NET")
    if "java" in langs:
        stack.append("Java / Spring" if "springframework" in lower_text else "Java")
    if "kotlin" in langs:
        stack.append("Kotlin / Android" if "android." in lower_text else "Kotlin")
    if "swift" in langs:
        stack.append("Swift / iOS" if ("swiftui" in lower_text or "uikit" in lower_text) else "Swift")
    if "dart" in langs:
        stack.append("Flutter / Dart" if "package:flutter/" in lower_text else "Dart")
    if "go" in langs:
        stack.append("Go")
    if "rust" in langs:
        stack.append("Rust")
    if "ruby" in langs:
        stack.append("Ruby on Rails" if "applicationcontroller" in lower_text else "Ruby")
    if "cpp" in langs or "c" in langs:
        stack.append("C / C++")
    if "vue" in langs:
        stack.append("Vue 3")
    if "svelte" in langs:
        stack.append("Svelte")
    if "astro" in langs:
        stack.append("Astro")
    if "react" in lower_text or any(df.path.endswith((".tsx", ".jsx")) for df in files):
        stack.append("Next.js" if ("next/" in lower_text or "next.config" in paths_joined) else "React")
    if "@nestjs/" in lower_text:
        stack.append("NestJS")
    if "typescript" in langs:
        stack.append("TypeScript")
    elif "javascript" in langs:
        stack.append("JavaScript")
    if "sql" in langs or "sqlite3" in lower_text or "sqlalchemy" in lower_text or "eloquent" in lower_text:
        stack.append("SQL / Database")
    if "terraform" in langs:
        stack.append("Terraform")
    if "docker" in langs:
        stack.append("Docker")

    return stack[:8] or ["Source Code"]


def build_repo_overview(
    settings: Settings,
    *,
    title: str,
    files: list[DiffFile],
    findings: list[ReviewFinding],
    llm_files_reviewed: int,
    llm_batches_run: int,
    use_ai: bool,
) -> RepoOverview:
    """Tạo bản tóm tắt kiến trúc & 3 ưu tiên xử lý trước (dùng AI khi có key, luôn có fallback chuẩn)."""
    tech_stack = detect_tech_stack(files)
    total_lines = sum(df.added_count for df in files)

    crit_high = [f for f in findings if f.severity in {"critical", "high"}]
    medium_low = [f for f in findings if f.severity in {"medium", "low"}]

    # Fallback xác định luôn gọn, bám 100% số liệu thật
    if not findings:
        default_summary = (
            f"Đã quét {len(files)} tệp ({total_lines} dòng) dùng {', '.join(tech_stack)}. "
            "Chưa ghi nhận lỗ hổng bảo mật hay lỗi độ tin cậy nghiêm trọng nào."
        )
        default_priorities = [
            "Duy trì kiểm thử tự động (unit/integration test) cho các luồng chính.",
            "Cân nhắc chạy quét lại bằng CLI (`code-reviewer review --staged`) trước mỗi lần commit.",
        ]
    else:
        top_files = list(dict.fromkeys(f.file for f in findings))[:3]
        default_summary = (
            f"Repo sử dụng {', '.join(tech_stack)} ({len(files)} tệp, {total_lines} dòng). "
            f"Phát hiện {len(crit_high)} lỗi nghiêm trọng/cao và {len(medium_low)} cảnh báo trung bình/thấp, "
            f"tập trung chủ yếu tại {', '.join(top_files)}."
        )
        default_priorities = [
            f"[{f.rule_id}] Sửa `{f.file}:{f.line}` — {f.title}"
            for f in (crit_high + medium_low)[:3]
        ]

    # Chỉ gọi AI viết tổng quan khi bật AI + có Cloudflare key + quét nhiều hơn 1 file nhỏ
    if use_ai and settings.has_cloudflare_ai and len(files) >= 2:
        sample_tree = "\n".join(f"- {df.path} ({df.added_count} dòng)" for df in files[:35])
        finding_brief = "\n".join(
            f"- [{f.severity.upper()} · {f.rule_id}] {f.file}:{f.line}: {f.title}"
            for f in findings[:15]
        ) or "(Không có lỗi nào)"
        prompt = (
            f"Tên lần quét: {title}\n"
            f"Tech stack: {', '.join(tech_stack)}\n"
            f"Tổng số file: {len(files)}, tổng số dòng: {total_lines}\n"
            f"Danh sách file tiêu biểu:\n{sample_tree}\n\n"
            f"Các lỗi đã xác minh:\n{finding_brief}"
        )
        try:
            parsed = _call_cloudflare_json(
                settings,
                settings.cf_overview_model,
                OVERVIEW_SYSTEM_PROMPT,
                prompt,
                max_tokens=420,
            )
            ai_summary = str(parsed.get("architecture_summary", "")).strip()
            raw_prios = parsed.get("top_priorities", [])
            ai_prios = [
                str(p).strip() for p in raw_prios if isinstance(p, str) and str(p).strip()
            ][:3]
            if ai_summary:
                return RepoOverview(
                    tech_stack=tech_stack,
                    total_lines_scanned=total_lines,
                    llm_files_reviewed=llm_files_reviewed,
                    llm_batches_run=llm_batches_run,
                    architecture_summary=ai_summary,
                    top_priorities=ai_prios or default_priorities,
                )
        except Exception:
            pass

    return RepoOverview(
        tech_stack=tech_stack,
        total_lines_scanned=total_lines,
        llm_files_reviewed=llm_files_reviewed,
        llm_batches_run=llm_batches_run,
        architecture_summary=default_summary,
        top_priorities=default_priorities,
    )
