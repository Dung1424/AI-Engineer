"""API test client với fixture giả lập;không mở cổng hoặc gửi báo cáo ra ngoài."""

from pathlib import Path
from tempfile import TemporaryDirectory
from fastapi.testclient import TestClient
from report_flow.api import create_app


def main():
    with (
        TemporaryDirectory() as folder,
        TestClient(create_app(Path(folder) / "api.sqlite3")) as client,
    ):
        state = client.post("/runs", json={"request_key": "lab-api-001"}).json()
        run_id = state["run_id"]
        for _ in range(3):
            state = client.post(
                f"/runs/{run_id}/advance", json={"expected_version": state["version"]}
            ).json()
        print("Bản nháp:", state["status"], "; tổng:", state["aggregate"]["total"])
        # Tự duyệt fixture trong DB tạm chỉ để kiểm happy path của API.
        state = client.post(
            f"/runs/{run_id}/review",
            json={
                "expected_version": state["version"],
                "decision": "approve",
                "report_sha256": state["draft"]["report_sha256"],
            },
        ).json()
        state = client.post(
            f"/runs/{run_id}/advance", json={"expected_version": state["version"]}
        ).json()
        print("Sau duyệt/publish local:", state["status"])
        print(
            "Publication đọc được:",
            client.get(f"/publications/{state['publication_id']}").status_code,
        )
    print("API lab chưa auth reviewer;không dùng cấu hình này làm review production.")


if __name__ == "__main__":
    main()
