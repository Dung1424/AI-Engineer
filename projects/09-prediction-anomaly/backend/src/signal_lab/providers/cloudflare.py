"""Adapter Cloudflare Workers AI tùy chọn viết Tóm tắt & Khuyến nghị vận hành từ số liệu ML thật.

ML lõi (scikit-learn) chạy 100% offline không phụ thuộc AI. Khi bật Cloudflare AI,
adapter chỉ nhận bản tóm tắt metrics/PSI/TP-FP-FN đã tính sẵn và trả về JSON khuyến nghị tiếng Việt.
"""

import json
import re
import urllib.error
import urllib.request

from signal_lab.domain.errors import AppError

DEFAULT_CF_MODEL = "@cf/meta/llama-3.1-8b-instruct-fast"
_JSON_FENCE = re.compile(r"```(?:json)?\s*(\{.*\})\s*```", re.DOTALL)


def _extract_json(text):
    raw = text.strip()
    match = _JSON_FENCE.search(raw)
    if match:
        return match.group(1).strip()
    start, end = raw.find("{"), raw.rfind("}")
    if start >= 0 and end > start:
        return raw[start : end + 1].strip()
    return raw


def deterministic_ops_brief(report):
    """Dựng khuyến nghị vận hành xác định 100% từ metrics thật khi không bật Cloudflare AI."""
    selected = report["selected_model"]
    test_mae = report["test"][selected]["mae"]
    val_mae = report["validation"][selected]["mae"]
    imp = report.get("test_improvement_percent") or 0.0
    drift = report.get("drift") or {}
    drift_status = drift.get("overall_status", "stable")
    alerts = report["alert_evaluation"]["test"]
    fn = alerts.get("fn", 0)
    fp = alerts.get("fp", 0)
    precision = alerts.get("precision")
    recall = alerts.get("recall")

    if drift_status == "drift" or imp < 0 or test_mae > val_mae * 2:
        verdict = "retrain_needed"
        verdict_label = "Cần huấn luyện lại (Retrain)"
        summary = (
            f"Mô hình {selected} có MAE test {test_mae:.2f} (so với validation {val_mae:.2f}) "
            f"và trạng thái phân phối '{drift_status}' (PSI tối đa {drift.get('max_psi', 0):.2f}). "
            "Chưa nên đưa trực tiếp vào vận hành tự động trước khi cập nhật dữ liệu huấn luyện mới."
        )
    elif fn > 0 and (recall is not None and recall < 0.7):
        verdict = "tune_threshold"
        verdict_label = "Nên tinh chỉnh ngưỡng cảnh báo"
        summary = (
            f"Mô hình {selected} dự báo ổn định (MAE test {test_mae:.2f}, giảm {imp:.1f}% so với baseline), "
            f"nhưng ở ngưỡng đuôi {report['tail_percent']}% vẫn còn bỏ sót {fn} sự cố (Recall {recall * 100:.1f}%). "
            "Nên xem bảng đánh đổi ngưỡng để tăng độ nhạy cảnh báo."
        )
    else:
        verdict = "ready_to_deploy"
        verdict_label = "Sẵn sàng theo dõi vận hành"
        summary = (
            f"Mô hình {selected} đạt MAE test {test_mae:.2f} (giảm {imp:.1f}% so với baseline), "
            f"phân phối dữ liệu ổn định (PSI tối đa {drift.get('max_psi', 0):.2f}) "
            f"và độ bao phủ khoảng tin cậy 90% đạt {(report.get('interval_coverage_test') or 0) * 100:.1f}%."
        )

    findings = [
        f"Dự báo tải: {selected} đạt MAE test {test_mae:.2f} với khoảng tin cậy 90% ±{report.get('interval_half_width', 0):.1f} yêu cầu/giờ.",
        f"Cảnh báo bất thường (ngưỡng {report['tail_percent']}%): TP={alerts['tp']}, FP={fp}, FN={fn}"
        + (
            f" (Precision {precision * 100:.1f}%, Recall {recall * 100:.1f}%)."
            if precision is not None and recall is not None
            else "."
        ),
        drift.get("summary", "Chưa có thống kê PSI Data Drift."),
    ]
    actions = []
    if verdict == "retrain_needed":
        actions.append("Thu thập dữ liệu chu kỳ mới và huấn luyện lại mô hình trước khi áp dụng.")
    if fn > 0:
        actions.append(
            "Đối chiếu bảng đánh đổi ngưỡng (ví dụ mức đuôi 8% hoặc 10%) nếu đội vận hành ưu tiên giảm bỏ sót sự cố."
        )
    if fp > 0:
        actions.append("Rà soát các ca cảnh báo nhầm (FP) để gắn ngữ cảnh đỉnh tải lành tính.")
    actions.append("Chạy Quét CSV hàng loạt mỗi ngày để theo dõi sớm chỉ số PSI Data Drift.")

    return {
        "provider": "deterministic",
        "model": "rule-based-mlops-v1",
        "verdict": verdict,
        "verdict_label": verdict_label,
        "summary": summary,
        "findings": findings,
        "actions": actions[:3],
    }


class CloudflareOpsAdvisor:
    """Gọi Cloudflare Workers AI viết tóm tắt & khuyến nghị vận hành dựa trên báo cáo ML thật."""

    def __init__(self, account_id="", api_token="", model=DEFAULT_CF_MODEL):
        self.account_id = (account_id or "").strip()
        self.api_token = (api_token or "").strip()
        self.model = (model or DEFAULT_CF_MODEL).strip()

    def status(self):
        ready = bool(self.account_id and self.api_token)
        return {
            "ready": ready,
            "provider": "cloudflare",
            "model": self.model,
            "message": f"Sẵn sàng ({self.model})"
            if ready
            else "Tùy chọn: cấu hình SIGNAL_CLOUDFLARE_ACCOUNT_ID / SIGNAL_CLOUDFLARE_API_TOKEN trong backend/.env để bật AI tóm tắt vận hành (ML lõi vẫn chạy offline 100%).",
        }

    def summarize(self, report, mode="auto"):
        if mode == "deterministic" or (mode == "auto" and not self.status()["ready"]):
            return deterministic_ops_brief(report)
        if not self.status()["ready"]:
            raise AppError(
                "cloudflare_unavailable",
                "Chưa cấu hình Cloudflare AI token trong backend/.env; có thể chọn chế độ xác định offline.",
                503,
            )

        selected = report["selected_model"]
        compact = {
            "selected_model": selected,
            "validation_mae": round(report["validation"][selected]["mae"], 3),
            "test_mae": round(report["test"][selected]["mae"], 3),
            "baseline_mean_test_mae": round(report["test"]["baseline_mean"]["mae"], 3),
            "baseline_naive_test_mae": round(report["test"]["baseline_naive"]["mae"], 3),
            "improvement_vs_mean_pct": round(report.get("test_improvement_percent") or 0.0, 1),
            "interval_half_width_p90": round(report.get("interval_half_width") or 0.0, 2),
            "interval_coverage_test_pct": round(
                (report.get("interval_coverage_test") or 0.0) * 100, 1
            ),
            "tail_percent": report["tail_percent"],
            "test_alerts": report["alert_evaluation"]["test"],
            "drift": report.get("drift"),
            "threshold_curve": [
                {
                    "tail_percent": item["tail_percent"],
                    "precision": round(item["precision"] * 100, 1)
                    if item["precision"] is not None
                    else None,
                    "recall": round(item["recall"] * 100, 1)
                    if item["recall"] is not None
                    else None,
                    "fp": item["fp"],
                    "fn": item["fn"],
                }
                for item in report.get("threshold_curve", [])
            ],
        }
        system_prompt = """Bạn là kỹ sư MLOps viết tóm tắt đánh giá mô hình và khuyến nghị vận hành bằng tiếng Việt súc tích.
CHỈ trả về MỘT đối tượng JSON hợp lệ, KHÔNG thêm chữ ngoài JSON.
Quy tắc:
1. Chỉ dùng đúng con số có trong dữ liệu đầu vào; tuyệt đối không bịa số.
2. "verdict": chỉ chọn 1 trong "ready_to_deploy", "tune_threshold", "retrain_needed".
   - Nếu drift.overall_status == "drift" hoặc improvement_vs_mean_pct < 0 hoặc test_mae > 2 * validation_mae -> bắt buộc "retrain_needed".
3. "verdict_label": nhãn tiếng Việt ngắn gọn tương ứng ("Sẵn sàng theo dõi vận hành" / "Nên tinh chỉnh ngưỡng cảnh báo" / "Cần huấn luyện lại (Retrain)").
4. "summary": 2-3 câu ngắn gọn giải thích chất lượng dự báo, cảnh báo và trôi dữ liệu.
5. "findings": đúng 3 gạch đầu dòng ngắn gọn nêu số liệu thật (MAE, TP/FP/FN, PSI).
6. "actions": 2-3 hành động cụ thể đội vận hành nên làm ngay.

Mẫu JSON:
{
  "verdict": "ready_to_deploy",
  "verdict_label": "Sẵn sàng theo dõi vận hành",
  "summary": "...",
  "findings": ["...", "...", "..."],
  "actions": ["...", "..."]
}"""
        url = f"https://api.cloudflare.com/client/v4/accounts/{self.account_id}/ai/run/{self.model}"
        body = json.dumps(
            {
                "messages": [
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": json.dumps(compact, ensure_ascii=False)},
                ],
                "temperature": 0.1,
                "max_tokens": 900,
            }
        ).encode("utf-8")

        req = urllib.request.Request(
            url,
            data=body,
            method="POST",
            headers={
                "Authorization": f"Bearer {self.api_token}",
                "Content-Type": "application/json",
            },
        )
        try:
            with urllib.request.urlopen(req, timeout=45) as resp:
                raw = json.loads(resp.read().decode("utf-8"))
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as error:
            raise AppError(
                "cloudflare_failed",
                "Không kết nối được Cloudflare AI; bạn vẫn có thể xem bản khuyến nghị xác định offline.",
                502,
            ) from error

        result = raw.get("result", raw)
        content = result.get("response") if isinstance(result, dict) else result
        if isinstance(content, dict):
            parsed = content
        else:
            try:
                parsed = json.loads(_extract_json(str(content or "")))
            except json.JSONDecodeError as error:
                raise AppError(
                    "invalid_output", "Phản hồi Cloudflare AI chưa đúng định dạng JSON.", 502
                ) from error

        verdict = parsed.get("verdict")
        if verdict not in {"ready_to_deploy", "tune_threshold", "retrain_needed"}:
            verdict = deterministic_ops_brief(report)["verdict"]
        labels = {
            "ready_to_deploy": "Sẵn sàng theo dõi vận hành",
            "tune_threshold": "Nên tinh chỉnh ngưỡng cảnh báo",
            "retrain_needed": "Cần huấn luyện lại (Retrain)",
        }
        summary = str(parsed.get("summary") or "").strip()
        findings = [str(x).strip() for x in (parsed.get("findings") or []) if str(x).strip()][:4]
        actions = [str(x).strip() for x in (parsed.get("actions") or []) if str(x).strip()][:3]
        if len(summary) < 10 or not findings:
            return deterministic_ops_brief(report)
        return {
            "provider": "cloudflare",
            "model": self.model,
            "verdict": verdict,
            "verdict_label": str(parsed.get("verdict_label") or labels[verdict]).strip(),
            "summary": summary,
            "findings": findings,
            "actions": actions,
        }
