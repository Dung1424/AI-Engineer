"""Bộ kiểm thử toàn diện cho 4 tầng pipeline, Golden Benchmark, API FastAPI và MCP Server."""

from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient

from code_reviewer.config import Settings
from code_reviewer.domain.diff_parser import parse_unified_diff
from code_reviewer.domain.models import ReviewFinding, ReviewRequest
from code_reviewer.domain.verifier import verify_and_merge_findings
from code_reviewer.main import create_app
from code_reviewer.mcp_server import handle_rpc_request
from code_reviewer.repositories.store import ReviewStore
from code_reviewer.services.reviewer import CodeReviewerService


def _make_service(tmp_path: Path) -> CodeReviewerService:
    settings = Settings(
        db_path=tmp_path / "test.sqlite3",
        allowed_origins=["http://127.0.0.1:5187"],
        cf_account_id="",
        cf_api_token="",
        cf_model="@cf/meta/llama-3.3-70b-instruct-fp8-fast",
        llm_timeout_s=5.0,
    )
    return CodeReviewerService(settings, ReviewStore(settings.db_path))


def test_grounding_verifier_drops_hallucinations():
    diff = """diff --git a/app.py b/app.py
--- a/app.py
+++ b/app.py
@@ -1,2 +1,4 @@
 def add(a, b):
+    return a + b
"""
    files = parse_unified_diff(diff)
    fake_llm = [
        ReviewFinding(
            id="f1",
            file="ghost_file.py",
            line=10,
            severity="high",
            category="bug",
            source="llm",
            rule_id="LLM-1",
            title="File ảo không tồn tại",
            evidence="foo()",
            explanation="...",
        ),
        ReviewFinding(
            id="f2",
            file="app.py",
            line=999,
            severity="medium",
            category="bug",
            source="llm",
            rule_id="LLM-2",
            title="Số dòng ảo ngoài diff",
            evidence="bar()",
            explanation="...",
        ),
        ReviewFinding(
            id="f3",
            file="app.py",
            line=2,
            severity="low",
            category="maintainability",
            source="llm",
            rule_id="LLM-3",
            title="Góp ý hợp lệ đúng dòng",
            evidence="return a + b",
            explanation="Nên thêm type hints.",
        ),
    ]
    merged, dropped, _ = verify_and_merge_findings(files, [], fake_llm)
    assert dropped == 2
    assert len(merged) == 1
    assert merged[0].line == 2
    assert merged[0].verified is True


def test_golden_benchmark_achieves_perfect_precision_and_recall(tmp_path: Path):
    service = _make_service(tmp_path)
    summary = service.run_golden_benchmark(use_ai=False)
    assert summary.total_cases == 6
    assert summary.passed_cases == 6
    assert summary.precision == 1.0
    assert summary.recall == 1.0
    assert summary.f1 == 1.0


def test_fastapi_endpoints_and_history_lifecycle(tmp_path: Path):
    settings = Settings(
        db_path=tmp_path / "api.sqlite3",
        allowed_origins=["http://127.0.0.1:5187"],
        cf_account_id="",
        cf_api_token="",
        cf_model="test-model",
        llm_timeout_s=5.0,
    )
    client = TestClient(create_app(settings))

    assert client.get("/api/health/ready").status_code == 200
    samples = client.get("/api/samples").json()["samples"]
    assert len(samples) == 6

    created = client.post(
        "/api/reviews", json={"sample_id": "pr-01-sqli-secret", "use_ai": False}
    )
    assert created.status_code == 200
    body = created.json()
    assert body["decision"] == "BLOCK"
    assert len(body["findings"]) >= 2

    rev_id = body["id"]
    md = client.get(f"/api/reviews/{rev_id}/markdown")
    assert md.status_code == 200
    assert "BLOCK" in md.text

    assert len(client.get("/api/reviews").json()["reviews"]) == 1
    assert client.delete(f"/api/reviews/{rev_id}").status_code == 200
    assert len(client.get("/api/reviews").json()["reviews"]) == 0


def test_mcp_server_rpc_tools(tmp_path: Path):
    service = _make_service(tmp_path)
    init_res = handle_rpc_request({"id": 1, "method": "initialize"}, service)
    assert init_res and init_res["result"]["serverInfo"]["name"] == "may-guard-code-reviewer"

    list_res = handle_rpc_request({"id": 2, "method": "tools/list"}, service)
    assert list_res and len(list_res["result"]["tools"]) == 2

    call_res = handle_rpc_request(
        {
            "id": 3,
            "method": "tools/call",
            "params": {
                "name": "review_git_diff",
                "arguments": {
                    "title": "MCP SQLi Check",
                    "use_ai": False,
                    "diff_text": """diff --git a/db.py b/db.py
--- a/db.py
+++ b/db.py
@@ -1,2 +1,4 @@
 def q(cur, uid):
+    cur.execute(f"SELECT * FROM users WHERE id = {uid}")
""",
                },
            },
        },
        service,
    )
    assert call_res and call_res["result"]["isError"] is True
    assert "SQL Injection" in call_res["result"]["content"][0]["text"]


def test_upload_zip_folder_full_repo_and_plain_code(tmp_path: Path):
    import io
    import zipfile

    settings = Settings(
        db_path=tmp_path / "upload.sqlite3",
        allowed_origins=["http://127.0.0.1:5187"],
        cf_account_id="",
        cf_api_token="",
        cf_model="test-model",
        llm_timeout_s=5.0,
    )
    client = TestClient(create_app(settings))

    # 1. Upload file .zip (tự bỏ qua node_modules & file nhị phân)
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as zf:
        zf.writestr(
            "demo-repo/src/orders.py",
            'API_KEY = "sk-live-1234567890abcdef123456"\n'
            'def find(cur, oid):\n'
            '    cur.execute(f"SELECT * FROM orders WHERE id = {oid}")\n',
        )
        zf.writestr("demo-repo/node_modules/ignored.js", "eval('should_ignore')")
    buf.seek(0)

    res_zip = client.post(
        "/api/reviews/upload",
        data={"title": "Demo ZIP Repo", "use_ai": "false"},
        files=[("files", ("demo-repo.zip", buf.getvalue(), "application/zip"))],
    )
    assert res_zip.status_code == 200
    zip_body = res_zip.json()
    assert zip_body["source_kind"] == "repo_upload"
    assert zip_body["scanned_files_count"] == 1
    assert zip_body["decision"] == "BLOCK"
    rules = {f["rule_id"] for f in zip_body["findings"]}
    assert "SEC-001" in rules and "SEC-002" in rules

    # 2. Dán thẳng code Python thuần (không cần header git diff)
    res_plain = client.post(
        "/api/reviews",
        json={
            "title": "Dán code nhanh",
            "diff_text": 'def run(cmd):\n    import os\n    os.system(cmd)\n',
            "use_ai": False,
        },
    )
    assert res_plain.status_code == 200
    plain_body = res_plain.json()
    assert plain_body["decision"] == "BLOCK"
    assert any(f["rule_id"] == "SEC-003" for f in plain_body["findings"])

    # 3. Quét toàn bộ thư mục trên máy (không cần có uncommitted git diff)
    sample_dir = tmp_path / "local_project"
    sample_dir.mkdir()
    (sample_dir / "clean.py").write_text("def add(a: int, b: int) -> int:\n    return a + b\n")
    res_dir = client.post(
        "/api/reviews",
        json={"repo_path": str(sample_dir), "scan_mode": "full_repo", "use_ai": False},
    )
    assert res_dir.status_code == 200
    assert res_dir.json()["decision"] == "APPROVE"
    assert res_dir.json()["scanned_files_count"] == 1


def test_in_memory_ast_callers_multiline_ast_security_and_overview(tmp_path: Path):
    import io
    import zipfile

    settings = Settings(
        db_path=tmp_path / "ast_deep.sqlite3",
        allowed_origins=["http://127.0.0.1:5187"],
        cf_account_id="",
        cf_api_token="",
        cf_model="test-model",
        llm_timeout_s=5.0,
    )
    client = TestClient(create_app(settings))

    # Tạo ZIP gồm 3 file: 1 hàm lõi gọi subprocess shell=True nhiều dòng + 2 file gọi hàm đó
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as zf:
        zf.writestr(
            "repo/core/runner.py",
            "import subprocess, requests\n"
            "def execute_job(cmd, items=[]):\n"
            "    subprocess.run(\n"
            "        cmd,\n"
            "        shell=True,\n"
            "    )\n"
            "    requests.get(\n"
            "        'https://example.com',\n"
            "        verify=False,\n"
            "    )\n",
        )
        zf.writestr(
            "repo/api/orders.py",
            "from core.runner import execute_job\n"
            "def api_a():\n"
            "    return execute_job('ls')\n",
        )
        zf.writestr(
            "repo/api/reports.py",
            "from core.runner import execute_job\n"
            "def api_b():\n"
            "    return execute_job('pwd')\n",
        )
    buf.seek(0)

    res = client.post(
        "/api/reviews/upload",
        data={"title": "Deep AST ZIP", "use_ai": "false"},
        files=[("files", ("deep.zip", buf.getvalue(), "application/zip"))],
    )
    assert res.status_code == 200
    body = res.json()
    rules = {f["rule_id"] for f in body["findings"]}
    # Bắt được lỗi nhiều dòng bằng Python AST + SSL verify=False + mutable default []
    assert "SEC-003" in rules
    assert "REL-001" in rules
    assert "SEC-007" in rules
    assert "REL-004" in rules

    # Kiểm tra AST callers chéo file hoạt động ngay trong RAM (upload ZIP không cần đĩa)
    runner_impacts = [i for i in body["ast_impacts"] if i["symbol"] == "execute_job"]
    assert runner_impacts and len(runner_impacts[0]["callers"]) == 2

    # Kiểm tra Repo Overview tự động có Tech Stack & Priorities
    overview = body["repo_overview"]
    assert "Python" in overview["tech_stack"]
    assert overview["total_lines_scanned"] > 0
    assert len(overview["top_priorities"]) >= 1


def test_smart_scope_filters_out_tests_and_previews_folders(tmp_path: Path):
    settings = Settings(
        db_path=tmp_path / "scope.sqlite3",
        allowed_origins=["http://127.0.0.1:5187"],
        cf_account_id="",
        cf_api_token="",
        cf_model="test-model",
        llm_timeout_s=5.0,
    )
    client = TestClient(create_app(settings))

    repo = tmp_path / "sample_repo"
    (repo / "backend" / "api").mkdir(parents=True)
    (repo / "tests").mkdir(parents=True)
    (repo / "backend" / "api" / "auth.py").write_text(
        'def login(cur, u):\n    cur.execute(f"SELECT * FROM users WHERE name={u}")\n'
    )
    # File test cố tình chứa eval() — phải bị bỏ qua khi chọn chế độ mặc định production_code
    (repo / "tests" / "test_dummy.py").write_text("def test_x():\n    eval('1+1')\n")

    prev = client.post("/api/repo/preview", json={"repo_path": str(repo)})
    assert prev.status_code == 200
    folders = {g["folder"]: g for g in prev.json()["folders"]}
    assert folders["backend/api"]["selected_by_default"] is True
    assert folders["tests"]["selected_by_default"] is False

    res_prod = client.post(
        "/api/reviews",
        json={
            "repo_path": str(repo),
            "scan_mode": "full_repo",
            "scope_profile": "production_code",
            "use_ai": False,
        },
    )
    assert res_prod.status_code == 200
    body = res_prod.json()
    assert body["scanned_files_count"] == 1
    assert all("test_dummy.py" not in f["file"] for f in body["findings"])


def test_over_1000_files_upload_succeeds_fast(tmp_path: Path):
    settings = Settings(
        db_path=tmp_path / "big.sqlite3",
        allowed_origins=["http://127.0.0.1:5187"],
        cf_account_id="",
        cf_api_token="",
        cf_model="test-model",
        llm_timeout_s=5.0,
    )
    client = TestClient(create_app(settings))

    # 1. Thử upload 1.150 file qua JSON bundle (vượt xa trần cũ 1.000 file của Starlette)
    bundle_files = [
        {"path": f"bigrepo/src/mod_{i}.py", "content": f"def fn_{i}(x):\n    return x + {i}\n"}
        for i in range(1149)
    ]
    bundle_files.append(
        {
            "path": "bigrepo/src/payments.py",
            "content": 'def pay(cur, oid):\n    cur.execute(f"SELECT * FROM orders WHERE id={oid}")\n',
        }
    )
    res = client.post(
        "/api/reviews/upload-bundle",
        json={"title": "Big 1150 Files Repo", "scope_profile": "production_code", "use_ai": False, "files": bundle_files},
    )
    assert res.status_code == 200
    body = res.json()
    assert body["scanned_files_count"] == 1150
    assert body["decision"] == "BLOCK"
    assert any(f["rule_id"] == "SEC-002" for f in body["findings"])

    # 2. Thử upload 1.050 file trực tiếp qua multipart /api/reviews/upload (vượt max_files=1000 mặc định)
    multipart_files = [
        ("files", (f"mrepo/src/f_{i}.py", b"def ok():\n    return 1\n", "text/plain"))
        for i in range(1050)
    ]
    res_mp = client.post(
        "/api/reviews/upload",
        data={"title": "Multipart 1050", "scope_profile": "production_code", "use_ai": "false"},
        files=multipart_files,
    )
    assert res_mp.status_code == 200
    assert res_mp.json()["scanned_files_count"] == 1050


def test_laravel_detection_and_zero_false_positives_on_ckeditor_and_dict_get(tmp_path: Path):
    settings = Settings(
        db_path=tmp_path / "laravel_reg.sqlite3",
        allowed_origins=["http://127.0.0.1:5187"],
        cf_account_id="",
        cf_api_token="",
        cf_model="test-model",
        llm_timeout_s=5.0,
    )
    client = TestClient(create_app(settings))

    minified_ckeditor = (
        'CKEDITOR.lang["en"]={"select":"Select all","delete":"Delete",'
        + ("a" * 900)
        + ',"placeholder":"{token}"};'
    )
    bundle_files = [
        # File vendor trong public/ (nén 1 dòng) phải bị loại & không bao giờ báo nhầm SQLi
        {"path": "zuno-api/public/ckeditor4/lang/en.js", "content": minified_ckeditor},
        # Vòng lặp dict.get() Python không bao giờ được báo nhầm là N+1 query
        {
            "path": "zuno-api/scripts/remap.py",
            "content": "def remap(params):\n    for p in params:\n        if p.get('name') == 'photo_id':\n            return p\n",
        },
        # Lỗi thật Laravel SQLi + Blade XSS phải bắt chuẩn + nhận diện PHP / Laravel
        {
            "path": "zuno-api/app/Http/Controllers/OrderController.php",
            "content": (
                "<?php\n"
                "namespace App\\Http\\Controllers;\n"
                "use Illuminate\\Support\\Facades\\DB;\n"
                "class OrderController {\n"
                "    public function show($id) {\n"
                "        return DB::table('orders')->whereRaw('id = ' . $id)->first();\n"
                "    }\n"
                "}\n"
            ),
        },
        {
            "path": "zuno-api/resources/views/card.blade.php",
            "content": "<div>{!! $userBio !!}</div>\n",
        },
    ]

    res = client.post(
        "/api/reviews/upload-bundle",
        json={"title": "Laravel Regression", "scope_profile": "production_code", "use_ai": False, "files": bundle_files},
    )
    assert res.status_code == 200
    body = res.json()

    # public/ckeditor4 bị bỏ qua khỏi production_code -> chỉ quét 3 file thật
    assert body["scanned_files_count"] == 3
    finding_files = {f["file"] for f in body["findings"]}
    finding_rules = {f["rule_id"] for f in body["findings"]}

    assert not any("ckeditor" in p for p in finding_files)
    assert "PERF-001" not in finding_rules  # Không báo nhầm dict.get()
    assert "SEC-002" in finding_rules       # Bắt chuẩn Laravel whereRaw nối $id
    assert "SEC-005" in finding_rules       # Bắt chuẩn Blade {!! $userBio !!}
    assert "PHP" in body["repo_overview"]["tech_stack"]
    assert "Laravel" in body["repo_overview"]["tech_stack"]


def test_polyglot_tech_stacks_csharp_java_go_flutter_swift_cpp_rust(tmp_path: Path):
    settings = Settings(
        db_path=tmp_path / "polyglot.sqlite3",
        allowed_origins=["http://127.0.0.1:5187"],
        cf_account_id="",
        cf_api_token="",
        cf_model="test-model",
        llm_timeout_s=5.0,
    )
    client = TestClient(create_app(settings))

    bundle_files = [
        {
            "path": "poly/dotnet/OrdersController.cs",
            "content": (
                "public class OrdersController {\n"
                "    public object Load(string id) {\n"
                "        var bf = new BinaryFormatter();\n"
                '        return db.FromSqlRaw($"SELECT * FROM Orders WHERE Id = {id}");\n'
                "    }\n"
                "}\n"
            ),
        },
        {
            "path": "poly/spring/ExportService.java",
            "content": (
                "import org.springframework.stereotype.Service;\n"
                "public class ExportService {\n"
                "    public void run(String arg) throws Exception {\n"
                "        Runtime.getRuntime().exec(arg);\n"
                "    }\n"
                "}\n"
            ),
        },
        {
            "path": "poly/go/repo.go",
            "content": (
                "package db\n"
                "func FindUser(id string) string {\n"
                '    return fmt.Sprintf("SELECT * FROM users WHERE id = %s", id)\n'
                "}\n"
            ),
        },
        {
            "path": "poly/mobile/http_client.dart",
            "content": (
                "import 'package:flutter/material.dart';\n"
                "void configure(client) {\n"
                "  client.badCertificateCallback = (cert, host, port) => true;\n"
                "}\n"
            ),
        },
        {
            "path": "poly/native/parser.cpp",
            "content": "void copyName(char* dst, const char* src) {\n    strcpy(dst, src);\n}\n",
        },
        {
            "path": "poly/ios/ApiClient.swift",
            "content": "import SwiftUI\nstruct ApiClient { let allowsAnyHTTPSCertificate = true }\n",
        },
        {
            "path": "poly/android/MainActivity.kt",
            "content": "import android.webkit.WebView\nfun setup(wv: WebView) { wv.addJavascriptInterface(this, \"app\") }\n",
        },
    ]

    res = client.post(
        "/api/reviews/upload-bundle",
        json={"title": "Polyglot Suite", "scope_profile": "production_code", "use_ai": False, "files": bundle_files},
    )
    assert res.status_code == 200
    body = res.json()
    assert body["scanned_files_count"] == 7
    rules = {f["rule_id"] for f in body["findings"]}
    assert {"SEC-002", "SEC-003", "SEC-004", "SEC-005", "SEC-007"}.issubset(rules)

    stack = body["repo_overview"]["tech_stack"]
    assert "C# / .NET" in stack
    assert "Java / Spring" in stack
    assert "Flutter / Dart" in stack
    assert "Go" in stack


def test_dependency_manifest_extraction_and_osv_audit(tmp_path: Path, monkeypatch):
    from code_reviewer.domain.repo_loader import wrap_source_file_as_diff
    from code_reviewer.providers import dependency_auditor as dep_mod

    manifest_files = [
        wrap_source_file_as_diff(
            "package.json",
            '{\n  "dependencies": {\n    "axios": "^0.21.1",\n    "vue": "^3.5.0"\n  }\n}\n',
        ),
        wrap_source_file_as_diff(
            "composer.json",
            '{\n  "require": {\n    "php": "^8.2",\n    "laravel/framework": "^10.10"\n  }\n}\n',
        ),
        wrap_source_file_as_diff(
            "requirements.txt",
            "fastapi==0.115.0\nrequests==2.25.0\n",
        ),
        wrap_source_file_as_diff(
            "go.mod",
            "module demo\nrequire github.com/gin-gonic/gin v1.7.0\n",
        ),
    ]
    deps = dep_mod.extract_dependencies_from_files(manifest_files)
    names_eco = {(d.ecosystem, d.name, d.version) for d in deps}
    assert ("npm", "axios", "0.21.1") in names_eco
    assert ("Packagist", "laravel/framework", "10.10.0") in names_eco
    assert ("PyPI", "requests", "2.25.0") in names_eco
    assert ("Go", "github.com/gin-gonic/gin", "1.7.0") in names_eco

    # Giả lập phản hồi API OSV.dev (querybatch + vulns/{id}) để test offline 100% ổn định
    class FakeResp:
        def __init__(self, payload: dict):
            self._payload = payload

        def raise_for_status(self):
            return None

        def json(self):
            return self._payload

    class FakeClient:
        def __init__(self, *args, **kwargs):
            pass

        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

        def post(self, url, json=None):
            queries = (json or {}).get("queries", [])
            results = []
            for q in queries:
                if q["package"]["name"] == "axios":
                    results.append({"vulns": [{"id": "GHSA-cph5-m8f7-6c5x"}]})
                else:
                    results.append({})
            return FakeResp({"results": results})

        def get(self, url):
            return FakeResp(
                {
                    "id": "GHSA-cph5-m8f7-6c5x",
                    "aliases": ["CVE-2021-3749"],
                    "summary": "Inefficient Regular Expression Complexity in axios",
                    "database_specific": {"severity": "CRITICAL"},
                    "affected": [
                        {
                            "package": {"name": "axios"},
                            "ranges": [{"events": [{"introduced": "0"}, {"fixed": "0.21.2"}]}],
                        }
                    ],
                }
            )

    monkeypatch.setattr(dep_mod.httpx, "Client", FakeClient)

    settings = Settings(
        db_path=tmp_path / "osv.sqlite3",
        allowed_origins=["http://127.0.0.1:5187"],
        cf_account_id="",
        cf_api_token="",
        cf_model="test-model",
        llm_timeout_s=5.0,
    )
    client = TestClient(create_app(settings))
    res = client.post(
        "/api/reviews/upload-bundle",
        json={
            "title": "OSV Audit Demo",
            "scope_profile": "production_code",
            "use_ai": False,
            "files": [
                {
                    "path": "demo/package.json",
                    "content": '{\n  "dependencies": {\n    "axios": "^0.21.1"\n  }\n}\n',
                }
            ],
        },
    )
    assert res.status_code == 200
    body = res.json()
    assert body["decision"] == "BLOCK"
    assert body["repo_overview"]["dependencies_checked"] == 1
    assert body["repo_overview"]["cve_findings_count"] == 1
    cve_finding = next(f for f in body["findings"] if f["rule_id"] == "DEP-CVE")
    assert cve_finding["file"] == "package.json"
    assert cve_finding["line"] == 3
    assert "CVE-2021-3749" in cve_finding["title"]
    assert "0.21.2" in cve_finding["suggested_patch"]


def test_zero_false_positives_on_js_regex_exec_static_innerhtml_and_nuxt_output(tmp_path: Path):
    settings = Settings(
        db_path=tmp_path / "nuxt_reg.sqlite3",
        allowed_origins=["http://127.0.0.1:5187"],
        cf_account_id="",
        cf_api_token="",
        cf_model="test-model",
        llm_timeout_s=5.0,
    )
    client = TestClient(create_app(settings))

    res = client.post(
        "/api/reviews/upload-bundle",
        json={
            "title": "Nuxt Clean Check",
            "scope_profile": "production_code",
            "use_ai": False,
            "files": [
                {
                    "path": "zuno-web/utils/highlight.js",
                    "content": "export function find(re, s) {\n  let m = re.exec(s);\n  return m;\n}\n",
                },
                {
                    "path": "zuno-web/components/Icon.vue",
                    "content": "closeIcon.innerHTML = '<i class=\"fa-solid fa-xmark\"></i>'; // static icon\n",
                },
                {
                    "path": "zuno-web/.output/server/index.js",
                    "content": "eval('build artifact should be ignored');\n",
                },
            ],
        },
    )
    assert res.status_code == 200
    body = res.json()
    assert body["scanned_files_count"] == 2
    assert body["decision"] == "APPROVE"
    assert body["findings"] == []

    # Đảm bảo innerHTML nhận dữ liệu động vẫn bị bắt chuẩn SEC-005
    res_dyn = client.post(
        "/api/reviews",
        json={"title": "Dynamic innerHTML", "diff_text": "box.innerHTML = userInput;\n", "use_ai": False},
    )
    assert res_dyn.status_code == 200
    assert any(f["rule_id"] == "SEC-005" for f in res_dyn.json()["findings"])
