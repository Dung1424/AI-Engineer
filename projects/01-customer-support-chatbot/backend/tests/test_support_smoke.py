"""Kiểm runner/đếm lượt bằng model giả; không dùng kết quả này chấm chất lượng LLM."""

from support_chat.domain.errors import ProviderError
from support_chat.evaluation import support_smoke
from support_chat.repositories.orders import OrderRepository
from support_chat.services.bounded_chat import BoundedChatProvider
from test_bounded_chat import IntentClient


def test_smoke_runner_uses_checkout_database_and_counters(settings, tmp_path, monkeypatch):
    create = support_smoke.create_app

    def factory(options):
        app = create(options)
        app.state.services.chat.providers["cloudflare"] = BoundedChatProvider(
            IntentClient([("greeting", None)]),
            app.state.services.policies,
            OrderRepository(app.state.session_factory),
            options,
        )
        return app

    monkeypatch.setattr(support_smoke, "create_app", factory)
    report = support_smoke.run_smoke(settings, tmp_path / "smoke", limit=1)
    assert report["passed"] == report["executed"] == report["model_requests"] == 1
    assert not report["blocked"] and report["p95_success_ms"] is not None


def test_transport_block_stops_without_claiming_good_latency(settings, tmp_path, monkeypatch):
    create = support_smoke.create_app

    class BlockedClient:
        def complete(self, *args, **kwargs):
            kwargs["observation"].update(request_sent=True, failure_type="ConnectError")
            raise ProviderError("provider_error", "Không kết nối được model.")

    def factory(options):
        app = create(options)
        app.state.services.chat.providers["cloudflare"] = BoundedChatProvider(
            BlockedClient(),
            app.state.services.policies,
            OrderRepository(app.state.session_factory),
            options,
        )
        return app

    monkeypatch.setattr(support_smoke, "create_app", factory)
    report = support_smoke.run_smoke(settings, tmp_path / "smoke")
    assert report["executed"] == report["model_requests"] == 1 and report["passed"] == 0
    assert report["case_count"] == 24 and report["blocked"]
    assert report["p95_success_ms"] is None
    assert report["blocking_error"]["failure_type"] == "ConnectError"


def test_safe_clarification_is_not_scored_as_successful_classification(
    settings, tmp_path, monkeypatch
):
    create = support_smoke.create_app

    def factory(options):
        app = create(options)
        app.state.services.chat.providers["cloudflare"] = BoundedChatProvider(
            IntentClient(raw='{"requests":[]}'),
            app.state.services.policies,
            OrderRepository(app.state.session_factory),
            options,
        )
        return app

    monkeypatch.setattr(support_smoke, "create_app", factory)
    report = support_smoke.run_smoke(
        settings,
        tmp_path / "conversation",
        limit=1,
        case_factory=lambda code, denied: [("unclear", "???", ["clarification"], [], [])],
        template_expectations={"unclear": ["ask_clarification"]},
        report_name="conversation-smoke-latest.json",
    )
    assert report["passed"] == 0 and report["executed"] == 1 and not report["blocked"]
    assert report["results"][0]["http_status"] == 200
    assert report["results"][0]["trace"]["classification_status"] == "processing_fallback"


def test_same_social_kind_with_wrong_template_is_a_quality_failure(settings, tmp_path, monkeypatch):
    create = support_smoke.create_app

    def factory(options):
        app = create(options)
        app.state.services.chat.providers["cloudflare"] = BoundedChatProvider(
            IntentClient([("thanks", None)]),
            app.state.services.policies,
            OrderRepository(app.state.session_factory),
            options,
        )
        return app

    monkeypatch.setattr(support_smoke, "create_app", factory)
    report = support_smoke.run_smoke(
        settings,
        tmp_path / "conversation",
        limit=1,
        case_factory=lambda code, denied: [("smalltalk", "Mình thấy vui", ["social"], [], [])],
        template_expectations={"smalltalk": ["smalltalk"]},
    )
    assert report["passed"] == 0 and report["results"][0]["actual_templates"] == ["thanks"]


def test_standalone_code_is_scored_with_zero_model_calls(settings, tmp_path, monkeypatch):
    create = support_smoke.create_app

    def factory(options):
        app = create(options)
        app.state.services.chat.providers["cloudflare"] = BoundedChatProvider(
            IntentClient([("order_status", None)]),
            app.state.services.policies,
            OrderRepository(app.state.session_factory),
            options,
        )
        return app

    monkeypatch.setattr(support_smoke, "create_app", factory)
    report = support_smoke.run_smoke(
        settings,
        tmp_path / "code-input",
        limit=1,
        case_factory=lambda code, denied: [
            (
                "reported_unknown_code",
                "MAY-1993",
                ["unavailable"],
                [],
                ["Tôi muốn kiểm tra đơn hàng."],
            )
        ],
        template_expectations={"reported_unknown_code": ["order_unavailable"]},
    )
    result = report["results"][0]
    assert report["passed"] == 1 and report["model_requests"] == 1
    assert result["expected_model_calls"] == result["trace"]["model_calls"] == 0
    assert result["trace"]["classification_status"] == "structured_input"
