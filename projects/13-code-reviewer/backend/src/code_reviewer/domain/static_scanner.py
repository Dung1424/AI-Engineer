"""Tầng 2: Bộ quét tĩnh xác định (0 AI Call) gồm 18 luật bảo mật/độ tin cậy đa ngôn ngữ + Python AST Checker."""

from __future__ import annotations

import ast
import re

from code_reviewer.domain.models import DiffFile, ReviewFinding

# Danh sách 18 quy tắc bảo mật & độ tin cậy chính xác cao (đa ngôn ngữ, giữ 0 false positive trên PR sạch)
STATIC_RULES: list[dict] = [
    {
        "rule_id": "SEC-001",
        "severity": "critical",
        "category": "security",
        "title": "Lộ khóa bí mật / API Token cứng trong mã nguồn",
        "pattern": re.compile(
            r"(?:sk-[A-Za-z0-9\-]{16,}|ghp_[A-Za-z0-9]{20,}|AKIA[0-9A-Z]{16}|"
            r"AIza[0-9A-Za-z\-_]{30,}|"
            r"(?:API_KEY|API_TOKEN|SECRET_KEY|JWT_SECRET|PASSWORD|DB_PASSWORD)\s*[:=]\s*['\"][A-Za-z0-9_\-\.]{10,}['\"])"
        ),
        "explanation": "Khóa bí mật hoặc mật khẩu gắn cứng trong mã nguồn sẽ bị lộ vĩnh viễn trong lịch sử Git và có thể bị khai thác ngay.",
        "suggested_patch": "Chuyển sang đọc từ biến môi trường: `os.environ['API_TOKEN']` / `process.env.API_TOKEN` và giữ `.env` trong `.gitignore`.",
    },
    {
        "rule_id": "SEC-002",
        "severity": "critical",
        "category": "security",
        "title": "Nguy cơ SQL Injection do ghép chuỗi trực tiếp vào truy vấn",
        "pattern": re.compile(
            r"(?:execute\s*\(\s*f['\"]|execute\s*\([^)]{0,140}\+\s*[a-zA-Z_]|"
            r"(?:SELECT\s+[^;]{1,90}\s+FROM|INSERT\s+INTO|UPDATE\s+\w+\s+SET|DELETE\s+FROM)[^;]{0,90}\{\s*[a-zA-Z_]\w*\s*\}|"
            r"`[^`]{0,140}(?:SELECT\s+[^`]{1,80}\s+FROM|INSERT\s+INTO|UPDATE\s+\w+\s+SET|DELETE\s+FROM)[^`]{0,90}\$\{[^}]+\}[^`]*`|"
            r"(?:DB::(?:raw|select|statement|unprepared)|->(?:whereRaw|selectRaw|orderByRaw|havingRaw))\s*\([^)]{0,140}(?:\$[a-zA-Z_]\w*|\.\s*\$)|"
            r"fmt\.Sprintf\s*\(\s*['\"`][^'\"`]{0,120}(?:SELECT\s+.{1,60}\s+FROM|INSERT\s+INTO|UPDATE\s+\w+\s+SET|DELETE\s+FROM)[^'\"`]*%[sv]|"
            r"(?:executeQuery|executeUpdate|FromSqlRaw|SqlCommand)\s*\(\s*(?:\$\"|['\"][^'\"]{0,100}(?:SELECT|INSERT|UPDATE|DELETE)[^'\"]*['\"]\s*\+))",
            re.IGNORECASE,
        ),
        "explanation": "Nội suy hoặc nối trực tiếp biến vào câu SQL (Python, JS/TS, PHP/Laravel, Go fmt.Sprintf, Java JDBC hoặc C# FromSqlRaw) cho phép kẻ tấn công chèn lệnh SQL tùy ý.",
        "suggested_patch": "Dùng truy vấn tham số hóa (`?`, `$1`, `@param`, PreparedStatement, FromSqlInterpolated hoặc ORM bindings).",
    },
    {
        "rule_id": "SEC-003",
        "severity": "critical",
        "category": "security",
        "title": "Nguy cơ Command Injection khi thực thi lệnh hệ điều hành động",
        "pattern": re.compile(
            r"(?:subprocess\.[a-zA-Z_]+\([^)]*shell\s*=\s*True|os\.system\s*\(|"
            r"(?:child_process\.)?exec(?:Sync)?\s*\(\s*(?:`[^`]*\$\{|[^'\")]+\+)|"
            r"\b(?:shell_exec|passthru|proc_open|popen)\s*\(|\b(?:exec|system)\s*\(\s*[^'\")]*\$|"
            r"Runtime\.getRuntime\(\)\.exec\s*\(|"
            r"exec\.Command\s*\(\s*['\"](?:sh|bash|cmd(?:\.exe)?)['\"]\s*,\s*['\"](?:-c|/c)['\"]|"
            r"\bProcess\.Start\s*\([^)]{0,120}(?:\$|\+)|"
            r"\b(?:system|popen)\s*\(\s*[a-zA-Z_]\w*)"
        ),
        "explanation": "Chạy lệnh hệ điều hành qua shell với dữ liệu động (Python, Node.js, PHP, Java, Go, C#, C/C++) cho phép kẻ xấu nối thêm lệnh độc hại.",
        "suggested_patch": "Truyền trực tiếp tên lệnh và mảng tham số riêng biệt không qua shell (`shell=False`, `ProcessBuilder`, `exec.Command('bin', arg1)`).",
    },
    {
        "rule_id": "SEC-004",
        "severity": "critical",
        "category": "security",
        "title": "Thực thi mã, giải tuần tự hoặc bộ nhớ không an toàn (eval / pickle / BinaryFormatter / strcpy)",
        "pattern": re.compile(
            r"(?:(?<!\.)\b(?:eval|exec)\s*\(|new\s+Function\s*\(|pickle\.loads?\s*\(|yaml\.load\s*\((?![^)]*SafeLoader)|"
            r"\bunserialize\s*\(\s*\$|\bBinaryFormatter\b|\bObjectInputStream\b|Marshal\.load\s*\(|"
            r"\b(?:gets|strcpy|strcat|sprintf)\s*\()"
        ),
        "explanation": "Các API thực thi động (`eval`/`exec`), giải tuần tự không an toàn (`pickle`, `BinaryFormatter`, `ObjectInputStream`, `unserialize`) hoặc hàm C/C++ không kiểm tra kích thước bộ đệm (`gets`, `strcpy`, `sprintf`) có nguy cơ RCE / tràn bộ đệm.",
        "suggested_patch": "Dùng `json` / `System.Text.Json`, `yaml.safe_load()`, hoặc `strncpy` / `snprintf` / `std::string` trong C/C++.",
    },
    {
        "rule_id": "SEC-005",
        "severity": "high",
        "category": "security",
        "title": "Nguy cơ XSS / WebView Injection khi chèn HTML thô chưa lọc",
        "pattern": re.compile(
            r"(?:v-html\s*=|\.innerHTML\s*=(?!\s*(?:'[^'`]*'|\"[^\"`]*\")\s*;?\s*(?://.*)?$)|\[innerHTML\]\s*=|dangerouslySetInnerHTML|document\.write\s*\(|"
            r"\{!!\s*[^!]*\$[^!]*!!\}|\{@html\s+[^}]+\}|addJavascriptInterface\s*\()"
        ),
        "explanation": "Hiển thị HTML chưa lọc (Vue `v-html`, React, Angular, Svelte `{@html}`, Blade `{!! !!}`) hoặc mở `addJavascriptInterface` trên Android WebView dễ bị chèn mã thực thi.",
        "suggested_patch": "Dùng text interpolation an toàn hoặc lọc sạch HTML qua DOMPurify / HTMLPurifier trước khi hiển thị.",
    },
    {
        "rule_id": "SEC-006",
        "severity": "critical",
        "category": "security",
        "title": "Lộ Private Key hoặc chuỗi kết nối DB chứa mật khẩu cứng",
        "pattern": re.compile(
            r"(?:-----BEGIN\s+(?:RSA|EC|OPENSSH|DSA)?\s*PRIVATE KEY-----|"
            r"(?:postgres|postgresql|mysql|mongodb(?:\+srv)?|redis)://[^/\s:@'\"]+:[^/\s@'\"]{4,}@)"
        ),
        "explanation": "Private key hoặc URI cơ sở dữ liệu chứa mật khẩu trực tiếp trong mã nguồn làm lộ toàn bộ hạ tầng dữ liệu nếu repo bị rò rỉ.",
        "suggested_patch": "Đưa chuỗi kết nối DB và private key vào Secret Manager hoặc biến môi trường (`DATABASE_URL`).",
    },
    {
        "rule_id": "SEC-007",
        "severity": "high",
        "category": "security",
        "title": "Tắt xác minh chứng chỉ SSL/TLS (nguy cơ tấn công MITM)",
        "pattern": re.compile(
            r"(?:\bverify\s*=\s*False\b|NODE_TLS_REJECT_UNAUTHORIZED\s*=\s*['\"]?0['\"]?|"
            r"InsecureSkipVerify\s*:\s*true|badCertificateCallback\s*=\s*[^;]{0,80}=>\s*true|"
            r"ServerCertificateCustomValidationCallback\s*=\s*[^;]{0,80}=>\s*true|"
            r"allowsAnyHTTPSCertificate|setAllowsAnyHTTPSCertificate)"
        ),
        "explanation": "Tắt xác minh TLS (Python, Node.js, Go, Flutter/Dart, C#/.NET, iOS/Swift) khiến kết nối HTTPS dễ bị nghe lén hoặc giả mạo máy chủ trung gian.",
        "suggested_patch": "Giữ xác minh chứng chỉ TLS mặc định và cấu hình CA bundle tin cậy thay vì bỏ qua kiểm tra.",
    },
    {
        "rule_id": "SEC-008",
        "severity": "high",
        "category": "security",
        "title": "Cấu hình CORS mở rộng quá mức (wildcard `*`)",
        "pattern": re.compile(
            r"(?:allow_origins\s*=\s*\[\s*['\"]\*['\"]\s*\]|Access-Control-Allow-Origin['\"]?\s*[:,]\s*['\"]\*['\"]|AllowAnyOrigin\s*\(\s*\))"
        ),
        "explanation": "Cho phép mọi origin (`*`) kết nối API làm tăng nguy cơ rò rỉ dữ liệu người dùng từ các trang web độc hại khác.",
        "suggested_patch": "Giới hạn rõ danh sách domain tin cậy trong biến môi trường (`ALLOWED_ORIGINS`), đặc biệt khi bật credentials.",
    },
    {
        "rule_id": "SEC-009",
        "severity": "high",
        "category": "security",
        "title": "Dùng hàm băm yếu (MD5 / SHA-1) dễ bị bẻ khóa va chạm",
        "pattern": re.compile(
            r"(?:hashlib\.(?:md5|sha1)\s*\(|crypto\.createHash\s*\(\s*['\"](?:md5|sha1)['\"]\s*\)|"
            r"\b(?:md5|sha1)\s*\(\s*\$|MessageDigest\.getInstance\s*\(\s*['\"](?:MD5|SHA-?1)['\"]\s*\)|"
            r"\b(?:MD5|SHA1)\.Create\s*\(\s*\)|md5\.New\s*\(\s*\)|md5\.convert\s*\()"
        ),
        "explanation": "MD5 và SHA-1 đã bị phá vỡ an toàn mật mã; nếu dùng cho mật khẩu, token hoặc chữ ký bảo mật sẽ rất dễ bị brute-force.",
        "suggested_patch": "Dùng `Argon2id` / `bcrypt` cho mật khẩu, hoặc `SHA-256` / `SHA-512` cho checksum dữ liệu.",
    },
    {
        "rule_id": "SEC-012",
        "severity": "medium",
        "category": "security",
        "title": "Cấu hình hạ tầng mở đặc quyền quá mức (privileged / 0.0.0.0/0)",
        "pattern": re.compile(
            r"(?:^\s*privileged\s*:\s*true\b|cidr_blocks\s*=\s*\[\s*['\"]0\.0\.0\.0/0['\"]\s*\])"
        ),
        "explanation": "Chạy container `privileged: true` hoặc mở firewall Terraform `0.0.0.0/0` tạo bề mặt tấn công rộng cho toàn bộ hạ tầng.",
        "suggested_patch": "Bỏ `privileged: true`, dùng non-root user và giới hạn dải IP/VPC cho security group.",
    },
    {
        "rule_id": "SEC-010",
        "severity": "medium",
        "category": "security",
        "title": "Bật chế độ Debug cứng trong cấu hình server",
        "pattern": re.compile(
            r"(?:^\s*DEBUG\s*=\s*True\b|\.run\s*\([^)]*\bdebug\s*=\s*True\b)"
        ),
        "explanation": "Để `DEBUG = True` trên môi trường production sẽ làm lộ stack trace, biến môi trường và đôi khi mở trình gỡ lỗi từ xa.",
        "suggested_patch": "Đọc cờ debug từ biến môi trường với mặc định tắt: `DEBUG = os.getenv('APP_DEBUG') == '1'`.",
    },
    {
        "rule_id": "SEC-011",
        "severity": "medium",
        "category": "security",
        "title": "Cấp quyền file mở toàn bộ (chmod 777 / 0o777)",
        "pattern": re.compile(r"(?:\b0o777\b|chmod\s+(?:-R\s+)?777\b)"),
        "explanation": "Quyền `777` cho phép mọi user trên máy chủ đọc, sửa và thực thi tệp, vi phạm nguyên tắc đặc quyền tối thiểu.",
        "suggested_patch": "Giới hạn quyền vừa đủ như `0o600` (tệp bí mật) hoặc `0o755` (thư mục thực thi).",
    },
    {
        "rule_id": "REL-001",
        "severity": "high",
        "category": "bug",
        "title": "Gọi HTTP bên ngoài thiếu tham số timeout",
        "pattern": re.compile(
            r"\b(?:requests|httpx)\.(?:get|post|put|delete|patch)\s*\((?![^)]*timeout\s*=)[^)]+\)"
        ),
        "explanation": "Lệnh gọi mạng không đặt `timeout` có thể treo vĩnh viễn worker khi API đối tác chậm hoặc mất kết nối.",
        "suggested_patch": "Bổ sung tham số rõ ràng: `timeout=15.0` (và xử lý `httpx.TimeoutException`).",
    },
    {
        "rule_id": "REL-002",
        "severity": "medium",
        "category": "maintainability",
        "title": "Bắt ngoại lệ trần `except:` nuốt toàn bộ lỗi",
        "pattern": re.compile(r"^\s*except\s*:\s*$"),
        "explanation": "Dùng `except:` trần bắt cả `KeyboardInterrupt`/`SystemExit` và che giấu nguyên nhân lỗi thực sự khiến việc debug cực kỳ khó.",
        "suggested_patch": "Chỉ bắt đúng lớp ngoại lệ dự kiến, ví dụ `except (ValueError, KeyError) as exc:` và ghi log rõ ràng.",
    },
    {
        "rule_id": "REL-003",
        "severity": "medium",
        "category": "bug",
        "title": "Khối `catch` rỗng nuốt lỗi không ghi nhận (JS/TS)",
        "pattern": re.compile(r"\bcatch\s*(?:\([^)]*\))?\s*\{\s*\}"),
        "explanation": "Nuốt lỗi im lặng trong `catch {}` khiến lỗi mạng hoặc dữ liệu hỏng bị ẩn hoàn toàn trên production.",
        "suggested_patch": "Ghi log lỗi có ngữ cảnh hoặc báo trạng thái lỗi rõ ràng cho người dùng / caller.",
    },
    {
        "rule_id": "REL-004",
        "severity": "medium",
        "category": "bug",
        "title": "Tham số mặc định khả biến (`[]` hoặc `{}`) trong hàm Python",
        "pattern": re.compile(r"^\s*(?:async\s+)?def\s+\w+\s*\([^)]*=\s*(?:\[\s*\]|\{\s*\})"),
        "explanation": "Giá trị mặc định `[]` hoặc `{}` chỉ được khởi tạo 1 lần khi nạp module nên bị dùng chung giữa các lần gọi hàm, gây lỗi rò rỉ dữ liệu khó tìm.",
        "suggested_patch": "Đặt mặc định là `None` rồi khởi tạo trong thân hàm: `items = [] if items is None else items`.",
    },
]


def _run_python_ast_multiline_scan(df: DiffFile, start_counter: int) -> list[ReviewFinding]:
    """Quét sâu bằng Python AST để bắt các lỗi trải trên nhiều dòng mà regex 1 dòng bỏ sót."""
    if df.language != "python" or len(df.hunks) != 1 or df.hunks[0].new_start != 1 or df.deleted_count > 0:
        return []

    source_lines = [dl.content for dl in df.hunks[0].lines if dl.kind != "del"]
    source = "\n".join(source_lines)
    try:
        tree = ast.parse(source)
    except SyntaxError:
        return []

    findings: list[ReviewFinding] = []
    counter = start_counter

    for node in ast.walk(tree):
        # 1. Bắt subprocess.*(..., shell=True) viết trải nhiều dòng
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute):
            owner = node.func.value.id if isinstance(node.func.value, ast.Name) else ""
            attr = node.func.attr
            lineno = getattr(node, "lineno", 0)
            if not lineno or lineno > len(source_lines):
                continue

            if owner == "subprocess":
                for kw in node.keywords:
                    if kw.arg == "shell" and isinstance(kw.value, ast.Constant) and kw.value.value is True:
                        counter += 1
                        findings.append(
                            ReviewFinding(
                                id=f"ast-sec-{counter}",
                                file=df.path,
                                line=lineno,
                                severity="critical",
                                category="security",
                                source="ast",
                                rule_id="SEC-003",
                                title="Nguy cơ Command Injection (subprocess với shell=True nhiều dòng)",
                                evidence=source_lines[lineno - 1].strip()[:140],
                                explanation="Python AST phát hiện lời gọi `subprocess` bật `shell=True` trải nhiều dòng, có nguy cơ thực thi lệnh ngoài ý muốn.",
                                suggested_patch="Truyền danh sách tham số an toàn với `shell=False`.",
                                verified=True,
                            )
                        )

            # 2. Bắt requests/httpx gọi mạng trải nhiều dòng nhưng thiếu timeout=
            if owner in {"requests", "httpx"} and attr in {"get", "post", "put", "delete", "patch"}:
                has_timeout = any(kw.arg == "timeout" for kw in node.keywords)
                if not has_timeout:
                    counter += 1
                    findings.append(
                        ReviewFinding(
                            id=f"ast-sec-{counter}",
                            file=df.path,
                            line=lineno,
                            severity="high",
                            category="bug",
                            source="ast",
                            rule_id="REL-001",
                            title="Gọi HTTP nhiều dòng thiếu tham số timeout",
                            evidence=source_lines[lineno - 1].strip()[:140],
                            explanation="Python AST xác nhận lời gọi `requests/httpx` không truyền `timeout=`, có thể gây treo worker vô thời hạn.",
                            suggested_patch="Thêm `timeout=15.0` vào lời gọi HTTP.",
                            verified=True,
                        )
                    )

            # 3. Bắt yaml.load(...) trải nhiều dòng thiếu SafeLoader
            if owner == "yaml" and attr == "load":
                uses_safe = any(
                    kw.arg == "Loader" and "Safe" in ast.unparse(kw.value)
                    for kw in node.keywords
                )
                if not uses_safe:
                    counter += 1
                    findings.append(
                        ReviewFinding(
                            id=f"ast-sec-{counter}",
                            file=df.path,
                            line=lineno,
                            severity="critical",
                            category="security",
                            source="ast",
                            rule_id="SEC-004",
                            title="Dùng yaml.load() không dùng SafeLoader",
                            evidence=source_lines[lineno - 1].strip()[:140],
                            explanation="`yaml.load()` mặc định có thể khởi tạo đối tượng Python tùy ý dẫn đến thực thi mã từ xa (RCE).",
                            suggested_patch="Đổi sang `yaml.safe_load(...)`.",
                            verified=True,
                        )
                    )

    return findings


def run_static_scan(files: list[DiffFile]) -> list[ReviewFinding]:
    """Quét mọi dòng mới thêm (`kind == 'add'`) qua 15 luật đa ngôn ngữ + Python AST Checker."""
    findings: list[ReviewFinding] = []
    seen_keys: set[tuple[str, int, str]] = set()
    counter = 0

    for df in files:
        # 1. Quét regex nhanh theo từng dòng
        for hunk in df.hunks:
            for dl in hunk.lines:
                if dl.kind != "add" or dl.new_line is None:
                    continue
                stripped = dl.content.strip()
                if (
                    not stripped
                    or len(dl.content) > 500
                    or stripped.startswith("#")
                    or stripped.startswith("//")
                    or stripped.startswith("*")
                ):
                    continue
                for rule in STATIC_RULES:
                    if rule["pattern"].search(dl.content):
                        key = (df.path, dl.new_line, rule["rule_id"])
                        if key in seen_keys:
                            continue
                        seen_keys.add(key)
                        counter += 1
                        findings.append(
                            ReviewFinding(
                                id=f"st-{counter}",
                                file=df.path,
                                line=dl.new_line,
                                severity=rule["severity"],
                                category=rule["category"],
                                source="static",
                                rule_id=rule["rule_id"],
                                title=rule["title"],
                                evidence=stripped[:140],
                                explanation=rule["explanation"],
                                suggested_patch=rule["suggested_patch"],
                                verified=True,
                            )
                        )

        # 2. Quét bổ sung bằng Python AST cho các lệnh gọi trải nhiều dòng
        ast_hits = _run_python_ast_multiline_scan(df, counter)
        for item in ast_hits:
            key = (item.file, item.line, item.rule_id)
            if key not in seen_keys:
                seen_keys.add(key)
                counter += 1
                findings.append(item)

    return findings
