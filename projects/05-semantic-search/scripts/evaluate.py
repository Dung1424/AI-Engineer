"""Kiểm toàn luồng với model thật; bộ mẫu rất nhỏ, không phải benchmark production."""

import json
import sys
import tempfile
from pathlib import Path

from fastapi.testclient import TestClient
from semantic_search.cli import initialize_database
from semantic_search.config import Settings
from semantic_search.main import create_app

ROOT = Path(__file__).resolve().parents[1]
CASES = [
    ("text", "Mua rồi có trả lại được không?", "Đổi trả sản phẩm"),
    ("text", "Tôi không nhớ mật khẩu đăng nhập", "Khôi phục tài khoản"),
    ("text", "Bao lâu thì nhận được hàng?", "Phí và thời gian giao hàng"),
    ("text", "Máy bị hỏng thì được sửa miễn phí bao lâu?", "Bảo hành thiết bị"),
    ("text", "Cách tách thư viện giữa các dự án lập trình", "Chọn môi trường Python"),
    ("text", "Làm thế nào để cây trồng trong chậu không bị úng?", "Chăm sóc hoa trong chậu"),
    ("description", "a pink flower in a garden", "Hoa giữa khu vườn"),
    (
        "description",
        "a traditional Chinese building with red columns",
        "Sân và kiến trúc truyền thống",
    ),
    (
        "description",
        "a portrait of a female astronaut in an orange spacesuit",
        "Chân dung phi hành gia",
    ),
]


def require(response):
    if not response.is_success:
        raise RuntimeError(f"API {response.status_code}: {response.text}")
    return response.json()


def main():
    rows = []
    with tempfile.TemporaryDirectory(prefix="search-evaluation-") as directory:
        settings = Settings(database_path=Path(directory) / "evaluation.sqlite3")
        initialize_database(settings)
        with TestClient(create_app(settings), base_url="http://localhost") as client:
            require(client.get("/api/workspace"))
            require(client.post("/api/seed", json={}))
            workspace = require(client.get("/api/workspace"))
            indices = {}
            for state in workspace["collections"]:
                indices[state["kind"]] = require(
                    client.post(f"/api/index/{state['kind']}", json={"revision": state["revision"]})
                )
            for mode, query, expected in CASES:
                result = require(client.post("/api/search", json={"mode": mode, "query": query}))
                first = result["results"][0] if result["results"] else None
                row = {
                    "mode": mode,
                    "query": query,
                    "expected": expected,
                    "first": first,
                    "hit": bool(first and first["title"] == expected),
                    "duration_ms": result["duration_ms"],
                }
                rows.append(row)
                print(
                    ("PASS" if row["hit"] else "MISS"),
                    query,
                    "→",
                    first["title"] if first else "—",
                    flush=True,
                )
            source = next(
                item for item in workspace["assets"] if item["title"] == "Hoa giữa khu vườn"
            )
            similar = require(
                client.post("/api/search", json={"mode": "similar", "asset_id": source["id"]})
            )
            first = similar["results"][0]
            rows.append(
                {
                    "mode": "similar",
                    "query": source["title"],
                    "expected": "Hoa — phiên bản ảnh mờ",
                    "first": first,
                    "hit": first["title"] == "Hoa — phiên bản ảnh mờ",
                    "duration_ms": similar["duration_ms"],
                }
            )
            report = {
                "scope": "Tiny local smoke set; not held-out benchmark",
                "models": workspace["models"],
                "indices": indices,
                "cases": rows,
                "top1_hits": sum(row["hit"] for row in rows),
                "total": len(rows),
            }
    target = ROOT / "backend/runtime/evaluation_report.json"
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(report, ensure_ascii=False, indent=2))
    print(f"Top-1: {report['top1_hits']}/{report['total']} · {target}", flush=True)
    return 0 if all(row["hit"] for row in rows) else 1


if __name__ == "__main__":
    sys.exit(main())
