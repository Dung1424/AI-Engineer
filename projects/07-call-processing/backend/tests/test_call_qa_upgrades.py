import json

import httpx
import pytest
from conftest import edit_input, job_input, run_job, sample

from call_notes.config import Settings
from call_notes.domain.errors import AppError
from call_notes.domain.pii import redact_pii
from call_notes.domain.validation import validate_report
from call_notes.providers import cloudflare


def test_local_workspace_full_access_and_review_audit_trail(setup):
    client, _, _ = setup

    # Không còn endpoint auth/RBAC; mở thẳng workspace với toàn quyền local.
    assert client.get("/api/auth/me").status_code == 404
    assert client.get("/api/admin/users").status_code == 404
    ws = client.get("/api/workspace")
    assert ws.status_code == 200
    assert "user" not in ws.json()

    detail = run_job(client, sample(client, "vietnamese_escalation"))
    assert detail["agent_name"] == "Nguyễn Thị Lan"

    # Phê duyệt & chốt điểm QA trực tiếp, ghi nhận vào nhật ký review_events.
    reviewed = client.put(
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
    assert body["review_events"][0]["actor_email"] == "local@may.vn"
    assert body["review_events"][0]["actor_role"] == "reviewer"
    assert body["review_events"][0]["final_qa_score"] == 91

    # Cho phép xóa cuộc gọi trực tiếp khi truyền đúng revision.
    deleted = client.request(
        "DELETE",
        f"/api/calls/{detail['id']}",
        json={"revision": body["revision"]},
    )
    assert deleted.status_code == 204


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


def test_dynamic_qa_rubric_crud_and_validation(setup):
    client, _, _ = setup

    # Mặc định trả về bộ tiêu chí CSKH chuẩn và 3 preset dựng sẵn.
    res = client.get("/api/rubric")
    assert res.status_code == 200
    body = res.json()
    assert body["rubric"]["name"] == "CSKH tổng đài (Chuẩn)"
    assert sum(c["max_score"] for c in body["rubric"]["criteria"]) == 100
    assert len(body["presets"]) == 3

    # Từ chối nếu tổng điểm tối đa khác 100.
    bad_total = client.put(
        "/api/rubric",
        json={
            "name": "Rubric lỗi tổng điểm",
            "criteria": [
                {
                    "key": "c_one",
                    "label": "Tiêu chí 1",
                    "max_score": 40,
                    "scoring_guide": "Mô tả chi tiết cách chấm tiêu chí 1.",
                },
                {
                    "key": "c_two",
                    "label": "Tiêu chí 2",
                    "max_score": 40,
                    "scoring_guide": "Mô tả chi tiết cách chấm tiêu chí 2.",
                },
            ],
            "fatal_rules": [],
        },
    )
    assert bad_total.status_code == 422

    # Lưu bộ tiêu chí tùy chỉnh hợp lệ (tổng đúng 100 điểm) và kiểm tra bền vững qua /api/workspace.
    sales = next(p for p in body["presets"] if p["id"] == "sales_consulting")
    saved = client.put(
        "/api/rubric",
        json={
            "name": sales["name"],
            "criteria": sales["criteria"],
            "fatal_rules": sales["fatal_rules"],
        },
    )
    assert saved.status_code == 200, saved.text
    assert saved.json()["rubric"]["name"] == sales["name"]
    assert saved.json()["rubric"]["updated_at"]

    ws = client.get("/api/workspace").json()
    assert ws["rubric"]["name"] == sales["name"]
    assert len(ws["rubric_presets"]) == 3


def test_cloudflare_llm_uses_custom_rubric_and_grounded_fatal_error(monkeypatch):
    from call_notes.domain.rubrics import RUBRIC_PRESETS

    real_client = httpx.Client
    sales_rubric = next(p for p in RUBRIC_PRESETS if p["id"] == "sales_consulting")
    segments = [
        {"id": 0, "start": 0.0, "end": 2.5, "text": "Alo, bên anh có bán gói doanh nghiệp không?"},
        {
            "id": 1,
            "start": 2.6,
            "end": 6.0,
            "text": "Không mua thì thôi đừng hỏi mất thời gian, bên em hoàn tiền 100% trọn đời.",
        },
    ]
    captured_prompt = {}

    llm_response = {
        "summary": "Khách hỏi gói doanh nghiệp nhưng nhân viên thái độ kém và hứa hoàn tiền sai sự thật.",
        "speaker_labels": {"0": "customer", "1": "agent"},
        "key_points": [
            {
                "text": "Khách hỏi mua gói doanh nghiệp.",
                "citations": [{"segment_id": 0, "quote": "có bán gói doanh nghiệp không"}],
            }
        ],
        "decisions": [],
        "actions": [],
        "agent_scorecard": {
            "criteria": [
                {
                    "key": "opening_rapport",
                    "score": 4,
                    "reason": "Thái độ thiếu thiện cảm.",
                    "citations": [{"segment_id": 1, "quote": "Không mua thì thôi"}],
                },
                {
                    "key": "needs_discovery",
                    "score": 5,
                    "reason": "Không khai thác nhu cầu khách.",
                    "citations": [],
                },
                {
                    "key": "value_pitch",
                    "score": 5,
                    "reason": "Đưa thông tin hoàn tiền sai chính sách.",
                    "citations": [{"segment_id": 1, "quote": "hoàn tiền 100% trọn đời"}],
                },
                {
                    "key": "next_step_closing",
                    "score": 0,
                    "reason": "Không chốt bước tiếp theo.",
                    "citations": [],
                },
                {
                    "key": "closing_courtesy",
                    "score": 2,
                    "reason": "Kết thúc thiếu lịch sự.",
                    "citations": [],
                },
            ],
            "fatal_violations": [
                {
                    "key": "false_promise",
                    "reason": "Nhân viên hứa hoàn tiền 100% trọn đời sai chính sách.",
                    "citations": [{"segment_id": 1, "quote": "hoàn tiền 100% trọn đời"}],
                },
                {
                    "key": "aggressive_pressure",
                    "reason": "Bịa trích dẫn không có thật nên phải bị loại.",
                    "citations": [{"segment_id": 1, "quote": "câu trích dẫn không tồn tại"}],
                },
            ],
            "strengths": [],
            "coaching_tips": ["Chấn chỉnh thái độ và tuyệt đối không cam kết sai chính sách."],
        },
        "customer_sentiment": {
            "label": "negative",
            "score": 30,
            "escalation_risk": "high",
            "summary": "Khách không hài lòng với thái độ tư vấn.",
            "trajectory": {"opening": "neutral", "middle": "negative", "closing": "negative"},
            "signals": [],
        },
    }

    def handler(request):
        req_json = json.loads(request.content.decode())
        captured_prompt["system"] = req_json["messages"][0]["content"]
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
        lambda **kwargs: real_client(transport=httpx.MockTransport(handler), **kwargs),
    )
    settings = Settings(cloudflare_account_id="acc-demo", cloudflare_api_token="tok-demo")
    res = cloudflare.summarize_cloudflare(segments, settings, rubric=sales_rubric)
    scorecard = res["content"]["agent_scorecard"]

    # Prompt phải mang đúng tiêu chí & hướng dẫn chấm của bộ Sales.
    assert "needs_discovery" in captured_prompt["system"]
    assert "false_promise" in captured_prompt["system"]
    assert scorecard["rubric_name"] == sales_rubric["name"]
    assert [c["key"] for c in scorecard["criteria"]] == [c["key"] for c in sales_rubric["criteria"]]

    # Chỉ giữ lại vi phạm có trích dẫn khớp nguyên văn, loại vi phạm bịa quote, và kéo tổng điểm về 0.
    assert len(scorecard["fatal_violations"]) == 1
    assert scorecard["fatal_violations"][0]["key"] == "false_promise"
    assert scorecard["total_score"] == 0
    assert scorecard["grade"] == "Điểm liệt (Fatal)"
