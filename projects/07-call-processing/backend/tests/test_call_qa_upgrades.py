import json

import httpx
import pytest
from conftest import authenticate, edit_input, job_input, run_job, sample
from fastapi.testclient import TestClient

from call_notes.config import Settings
from call_notes.domain.errors import AppError
from call_notes.domain.pii import redact_pii
from call_notes.domain.validation import validate_report
from call_notes.providers import cloudflare


def test_rbac_three_roles_and_csrf_protection(setup):
    admin_client, app, _ = setup

    # Tạo reviewer & agent trong cùng workspace bởi admin
    for email, name, role in [
        ("qa@may.vn", "QA Reviewer", "reviewer"),
        ("agent@may.vn", "Nhân viên Lan", "agent"),
    ]:
        res = admin_client.post(
            "/api/admin/users",
            json={
                "email": email,
                "name": name,
                "password": "MayNotes1234!",
                "role": role,
            },
        )
        assert res.status_code == 201, res.text

    assert len(admin_client.get("/api/admin/users").json()["items"]) == 3

    # Unauthenticated client không xem được workspace
    anon = TestClient(app, base_url="http://localhost")
    assert anon.get("/api/workspace").status_code == 401
    # Mutation thiếu CSRF bị chặn 403
    assert anon.post("/api/samples/vietnamese").status_code == 403
    anon.close()

    # Đăng nhập với vai trò agent
    agent = TestClient(app, base_url="http://localhost")
    authenticate(agent, email="agent@may.vn", password="MayNotes1234!", register=False)
    # Agent không được quản trị user
    assert agent.get("/api/admin/users").status_code == 403
    # Agent được nạp mẫu, phân tích & chỉnh sửa transcript
    detail = run_job(agent, sample(agent, "vietnamese_escalation"))
    assert detail["agent_name"] == "Nguyễn Thị Lan"
    # Agent KHÔNG được duyệt QA hoặc xóa cuộc gọi
    assert (
        agent.put(
            f"/api/calls/{detail['id']}/reports/{detail['report']['id']}/review",
            json={
                "revision": detail["revision"],
                "status": "reviewed",
                "note": "Tự duyệt",
                "final_qa_score": 100,
            },
        ).status_code
        == 403
    )
    assert (
        agent.request(
            "DELETE",
            f"/api/calls/{detail['id']}",
            json={"revision": detail["revision"]},
        ).status_code
        == 403
    )
    agent.close()

    # Đăng nhập với vai trò reviewer: được chốt điểm QA + audit trail, không được xem admin/users
    reviewer = TestClient(app, base_url="http://localhost")
    authenticate(reviewer, email="qa@may.vn", password="MayNotes1234!", register=False)
    assert reviewer.get("/api/admin/users").status_code == 403
    reviewed = reviewer.put(
        f"/api/calls/{detail['id']}/reports/{detail['report']['id']}/review",
        json={
            "revision": detail["revision"],
            "status": "reviewed",
            "note": "Nhân viên xử lý hạ hỏa tốt, chốt 91/100.",
            "final_qa_score": 91,
        },
    )
    assert reviewed.status_code == 200, reviewed.text
    body = reviewed.json()
    assert body["report"]["final_qa_score"] == 91
    assert body["qa_score"] == 91
    assert len(body["review_events"]) == 1
    assert body["review_events"][0]["actor_email"] == "qa@may.vn"
    assert body["review_events"][0]["actor_role"] == "reviewer"
    assert body["review_events"][0]["final_qa_score"] == 91
    reviewer.close()


def test_escalation_sample_qa_scorecard_sentiment_pii_and_exports(setup):
    client, _, _ = setup
    detail = run_job(client, sample(client, "vietnamese_escalation"))
    content = detail["report"]["content"]

    assert content["summary"]
    assert content["agent_scorecard"] is not None
    scorecard = content["agent_scorecard"]
    assert 0 <= scorecard["total_score"] <= 100
    assert len(scorecard["criteria"]) == 5
    assert sum(c["max_score"] for c in scorecard["criteria"]) == 100
    assert sum(c["score"] for c in scorecard["criteria"]) == scorecard["total_score"]

    sentiment = content["customer_sentiment"]
    assert sentiment is not None
    assert 0 <= sentiment["score"] <= 100
    assert sentiment["trajectory"]["opening"] in {"positive", "neutral", "negative", "frustrated"}
    assert sentiment["trajectory"]["closing"] in {"positive", "neutral", "negative", "frustrated"}
    assert sentiment["escalation_risk"] in {"low", "medium", "high"}

    # Workspace trả đủ QA summary & thông số cuộc gọi
    ws = client.get("/api/workspace").json()
    assert ws["qa_summary"]["total_calls"] == 1
    assert ws["qa_summary"]["analyzed_calls"] == 1
    assert ws["qa_summary"]["avg_qa_score"] == scorecard["total_score"]
    assert len(ws["samples"]) == 3

    # Export JSON không che PII chứa số điện thoại & email gốc
    report_id = detail["report"]["id"]
    raw_json = client.get(f"/api/calls/{detail['id']}/reports/{report_id}/export").text
    assert "0912345678" in raw_json
    assert "minh.tran@example.com" in raw_json

    # Export JSON & Markdown có che PII xóa sạch SĐT và email
    masked_json = client.get(
        f"/api/calls/{detail['id']}/reports/{report_id}/export?mask_pii=true"
    ).text
    assert "0912345678" not in masked_json
    assert "minh.tran@example.com" not in masked_json
    assert "[SĐT ĐÃ CHE]" in masked_json
    assert "[EMAIL ĐÃ CHE]" in masked_json

    md_res = client.get(
        f"/api/calls/{detail['id']}/reports/{report_id}/export?format=markdown&mask_pii=true"
    )
    assert md_res.status_code == 200
    assert "text/markdown" in md_res.headers["content-type"]
    assert "# Báo cáo cuộc gọi:" in md_res.text
    assert "0912345678" not in md_res.text

    # Export CSV tổng hợp toàn workspace
    csv_res = client.get("/api/calls/export/csv?mask_pii=true")
    assert csv_res.status_code == 200
    assert "text/csv" in csv_res.headers["content-type"]
    assert "effective_qa_score" in csv_res.text
    assert "Nguyễn Thị Lan" in csv_res.text


def test_speaker_label_edit_and_cloudflare_provider_validation(setup):
    client, _, _ = setup
    detail = sample(client, "vietnamese")
    payload = edit_input(detail)
    payload["segments"][0]["speaker"] = "customer"
    payload["segments"][1]["speaker"] = "agent"
    updated = client.put(f"/api/calls/{detail['id']}/transcript", json=payload).json()
    assert updated["transcript"]["segments"][0]["speaker"] == "customer"
    assert updated["transcript"]["segments"][1]["speaker"] == "agent"

    # Chấp nhận cloudflare_whisper cho transcribe & cloudflare_llm cho summarize
    asr_done = run_job(client, updated, kind="transcribe", provider="cloudflare_whisper")
    assert asr_done["transcript"]["source"] == "cloudflare_whisper"
    sum_done = run_job(client, asr_done, kind="summarize", provider="cloudflare_llm")
    assert sum_done["report"]["provider"] == "cloudflare_llm"

    # Từ chối ghép sai kind/provider
    bad = client.post(
        f"/api/calls/{sum_done['id']}/jobs",
        json=job_input(sum_done, kind="transcribe", provider="cloudflare_llm"),
    )
    assert bad.status_code == 422


def test_cloudflare_whisper_and_llm_mock_transport_with_grounding(monkeypatch):
    real_client = httpx.Client

    def asr_handler(request):
        assert "/ai/run/@cf/openai/whisper-large-v3-turbo" in str(request.url)
        return httpx.Response(
            200,
            json={
                "success": True,
                "result": {
                    "text": "Xin chào tôi muốn hỏi đơn hàng.",
                    "segments": [
                        {"start": 0.0, "end": 2.4, "text": "Xin chào, tôi muốn hỏi đơn hàng."},
                        {"start": 2.6, "end": 5.0, "text": "Em sẽ kiểm tra và gửi email ngay ạ."},
                    ],
                },
            },
        )

    monkeypatch.setattr(
        cloudflare.httpx,
        "Client",
        lambda **kwargs: real_client(transport=httpx.MockTransport(asr_handler), **kwargs),
    )
    settings = Settings(cloudflare_account_id="acc-demo", cloudflare_api_token="tok-demo")
    asr = cloudflare.transcribe_cloudflare(b"RIFFdemo", 5.5, settings, language="vi")
    assert len(asr["segments"]) == 2
    assert asr["segments"][0]["text"] == "Xin chào, tôi muốn hỏi đơn hàng."

    segments = [
        {"id": 0, "start": 0.0, "end": 2.4, "text": "Xin chào, tôi rất bức xúc vì giao trễ."},
        {
            "id": 1,
            "start": 2.6,
            "end": 5.0,
            "text": "Em xin lỗi anh, em sẽ gửi mã vận đơn qua email trước 17 giờ chiều nay ạ.",
        },
    ]

    llm_response = {
        "summary": "Khách phàn nàn đơn hàng giao trễ, nhân viên xin lỗi và hẹn gửi mã vận đơn trước 17 giờ chiều nay.",
        "speaker_labels": {"0": "customer", "1": "agent"},
        "key_points": [
            {
                "text": "Khách hàng phản ánh đơn giao trễ.",
                "citations": [{"segment_id": 0, "quote": "tôi rất bức xúc vì giao trễ"}],
            }
        ],
        "decisions": [
            {
                "text": "Nhân viên gửi mã vận đơn qua email trước 17 giờ chiều nay.",
                "citations": [
                    {
                        "segment_id": 1,
                        "quote": "em sẽ gửi mã vận đơn qua email trước 17 giờ chiều nay",
                    }
                ],
            }
        ],
        "actions": [
            {
                "text": "Gửi mã vận đơn qua email cho khách",
                "citations": [
                    {
                        "segment_id": 1,
                        "quote": "em sẽ gửi mã vận đơn qua email trước 17 giờ chiều nay",
                    }
                ],
                "assignee": None,
                "due": "17 giờ chiều nay",
            }
        ],
        "agent_scorecard": {
            "total_score": 82,
            "grade": "Tốt",
            "criteria": [
                {
                    "key": "greeting_politeness",
                    "label": "Chào hỏi & Lễ phép",
                    "score": 16,
                    "max_score": 20,
                    "reason": "Nhân viên dùng kính ngữ lịch sự.",
                    "citations": [{"segment_id": 1, "quote": "Em xin lỗi anh"}],
                },
                {
                    "key": "empathy_listening",
                    "label": "Đồng cảm & Xử lý bức xúc",
                    "score": 18,
                    "max_score": 20,
                    "reason": "Xin lỗi ngay khi khách bức xúc.",
                    "citations": [{"segment_id": 1, "quote": "Em xin lỗi anh"}],
                },
                {
                    "key": "resolution_clarity",
                    "label": "Giải pháp rõ ràng",
                    "score": 20,
                    "max_score": 25,
                    "reason": "Đề xuất gửi mã vận đơn qua email.",
                    "citations": [{"segment_id": 1, "quote": "gửi mã vận đơn qua email"}],
                },
                {
                    "key": "commitment_followup",
                    "label": "Cam kết & Hạn xử lý",
                    "score": 18,
                    "max_score": 20,
                    "reason": "Có mốc thời gian cụ thể trước 17 giờ chiều nay.",
                    "citations": [{"segment_id": 1, "quote": "trước 17 giờ chiều nay"}],
                },
                {
                    "key": "closing_professionalism",
                    "label": "Kết thúc chuyên nghiệp",
                    "score": 10,
                    "max_score": 15,
                    "reason": "Giữ thái độ lịch sự cuối đoạn.",
                    "citations": [],
                },
            ],
            "strengths": ["Xin lỗi kịp thời và có hạn xử lý rõ ràng."],
            "coaching_tips": ["Bổ sung lời chúc kết thúc cuộc gọi."],
        },
        "customer_sentiment": {
            "label": "frustrated",
            "score": 28,
            "escalation_risk": "high",
            "summary": "Khách hàng bày tỏ sự bức xúc rõ rệt vì giao hàng chậm.",
            "trajectory": {"opening": "frustrated", "middle": "negative", "closing": "neutral"},
            "signals": [
                {
                    "segment_id": 0,
                    "sentiment": "frustrated",
                    "quote": "tôi rất bức xúc vì giao trễ",
                }
            ],
        },
        "warnings": [],
    }

    def llm_handler(request):
        assert "/ai/run/@cf/meta/llama-3.1-8b-instruct-fast" in str(request.url)
        return httpx.Response(
            200,
            json={
                "success": True,
                "result": {"response": json.dumps(llm_response, ensure_ascii=False)},
            },
        )

    monkeypatch.setattr(
        cloudflare.httpx,
        "Client",
        lambda **kwargs: real_client(transport=httpx.MockTransport(llm_handler), **kwargs),
    )
    res = cloudflare.summarize_cloudflare(segments, settings)
    validated = validate_report(res["content"], segments)
    assert validated["agent_scorecard"]["total_score"] == 82
    assert validated["customer_sentiment"]["escalation_risk"] == "high"
    assert validated["actions"][0]["due"] == "17 giờ chiều nay"


def test_pii_redaction_patterns_and_invalid_qa_score_rejected():
    masked = redact_pii("Liên hệ 0912.345.678 hoặc +84 987654321, email a@b.vn, CCCD 012345678901.")
    assert "0912" not in masked
    assert "987654321" not in masked
    assert "a@b.vn" not in masked
    assert "012345678901" not in masked

    source = [{"id": 0, "start": 0.0, "end": 2.0, "text": "Xin chào anh.", "flags": []}]
    bad_qa = {
        "key_points": [],
        "decisions": [],
        "actions": [],
        "warnings": [],
        "agent_scorecard": {
            "total_score": 90,
            "grade": "Xuất sắc",
            "criteria": [
                {
                    "key": "greeting_politeness",
                    "label": "Chào hỏi",
                    "score": 25,  # Vượt max_score 20
                    "max_score": 20,
                    "reason": "Tốt",
                    "citations": [{"segment_id": 0, "quote": "Xin chào anh."}],
                }
            ],
            "strengths": [],
            "coaching_tips": [],
        },
    }
    with pytest.raises(AppError) as caught:
        validate_report(bad_qa, source)
    assert caught.value.code == "invalid_qa_score"


def test_speaker_inference_keeps_split_turns_together_and_respects_manual_roles():
    from call_notes.domain.call_rules import infer_speakers

    # Đoạn 2 và 3 là cùng một lượt nói của khách bị Whisper cắt đôi (liền mạch, không có khoảng lặng).
    segments = [
        {
            "id": 0,
            "start": 0.0,
            "end": 3.0,
            "text": "Alo, Tổng Đài nghe đây, có chuyện gì nói nhanh đi anh.",
        },
        {
            "id": 1,
            "start": 4.0,
            "end": 10.0,
            "text": "Chào bạn, tôi vừa thanh toán đơn hàng nhưng ứng dụng báo lỗi rồi trừ tiền trong thẻ 2 lần liền.",
        },
        {
            "id": 2,
            "start": 10.0,
            "end": 15.0,
            "text": "Tôi rất lo và bực mình, bạn kiểm tra hoàn tiền giúp tôi ngay nhé.",
        },
        {
            "id": 3,
            "start": 15.5,
            "end": 24.0,
            "text": "Cái này do ngân hàng của anh bị lỗi chứ bên tôi không giữ tiền.",
        },
    ]
    labels = infer_speakers(segments)
    assert [labels[str(i)] for i in range(4)] == ["agent", "customer", "customer", "agent"]

    # Vai trò QA đã sửa tay luôn được ưu tiên hơn suy luận tự động.
    segments[3]["speaker"] = "customer"
    assert infer_speakers(segments)["3"] == "customer"


def test_upload_auto_transcribes_then_analyzes_without_choosing_engine(auto_setup):
    import time

    from test_audio_and_grounding import wav_bytes

    client, _, _ = auto_setup
    res = client.post(
        "/api/calls/upload",
        data={"title": "Cuộc gọi tự xử lý", "language": "vi"},
        files={"file": ("auto.wav", wav_bytes(seconds=1.5), "audio/wav")},
    )
    assert res.status_code == 201, res.text
    body = res.json()
    assert body["auto_started"] is True
    call_id = body["call"]["id"]
    deadline = time.monotonic() + 8
    detail = None
    while time.monotonic() < deadline:
        detail = client.get(f"/api/calls/{call_id}").json()
        if detail["report"] and not any(
            j["status"] in {"queued", "running"} for j in detail["jobs"]
        ):
            break
        time.sleep(0.05)
    assert detail["transcript"]["source"] == "cloudflare_whisper"
    assert detail["report"]["provider"] == "cloudflare_llm"
    kinds = sorted((j["kind"], j["provider"]) for j in detail["jobs"])
    assert kinds == [("summarize", "cloudflare_llm"), ("transcribe", "cloudflare_whisper")]

    # Gửi lại đúng file cũ không chạy lại pipeline.
    again = client.post(
        "/api/calls/upload",
        data={"title": "Cuộc gọi tự xử lý"},
        files={"file": ("auto.wav", wav_bytes(seconds=1.5), "audio/wav")},
    ).json()
    assert again["duplicate"] is True and "auto_started" not in again


def test_cloudflare_asr_drops_whisper_youtube_hallucination(monkeypatch):
    real_client = httpx.Client

    def handler(request):
        return httpx.Response(
            200,
            json={
                "result": {
                    "segments": [
                        {"start": 0.0, "end": 2.0, "text": "Xin chào, em là Linh."},
                        {
                            "start": 2.1,
                            "end": 4.0,
                            "text": "Hãy subscribe cho kênh La La School Để không bỏ lỡ những video hấp dẫn",
                        },
                    ]
                }
            },
        )

    monkeypatch.setattr(
        cloudflare.httpx,
        "Client",
        lambda **kwargs: real_client(transport=httpx.MockTransport(handler), **kwargs),
    )
    settings = Settings(cloudflare_account_id="acc", cloudflare_api_token="tok")
    result = cloudflare.transcribe_cloudflare(b"RIFF", 4.0, settings, language="vi")
    assert [segment["text"] for segment in result["segments"]] == ["Xin chào, em là Linh."]


def test_edit_transcript_auto_reanalyzes_when_enabled(auto_setup):
    import time

    client, _, _ = auto_setup
    created = client.post("/api/samples/vietnamese").json()
    call_id = created["call"]["id"]

    # Đợi lượt phân tích đầu tiên hoàn tất
    deadline = time.monotonic() + 8
    while time.monotonic() < deadline:
        detail = client.get(f"/api/calls/{call_id}").json()
        if detail["report"] and not any(
            j["status"] in {"queued", "running"} for j in detail["jobs"]
        ):
            break
        time.sleep(0.05)
    assert detail["report"]["transcript_version"] == 1

    # Hiệu chỉnh bản chép -> phải tự tạo job summarize cho phiên bản v2
    payload = edit_input(detail)
    payload["segments"][0]["text"] = "Xin chào, tôi rất hài lòng với đơn hàng hôm qua."
    edited = client.put(f"/api/calls/{call_id}/transcript", json=payload)
    assert edited.status_code == 200, edited.text
    edited_body = edited.json()
    assert edited_body["current_version"] == 2
    assert any(
        j["kind"] == "summarize" and j["provider"] == "cloudflare_llm" for j in edited_body["jobs"]
    )

    # Đợi job phân tích lại v2 hoàn tất
    deadline = time.monotonic() + 8
    while time.monotonic() < deadline:
        final = client.get(f"/api/calls/{call_id}").json()
        if final["report"] and final["report"]["transcript_version"] == 2:
            break
        time.sleep(0.05)
    assert final["report"] is not None
    assert final["report"]["transcript_version"] == 2
    assert len(final["reports"]) == 2
