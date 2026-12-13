"""Kiểm danh tính/CSRF/quyền trên SQLite file, không dùng dữ liệu người học."""

import json
from dataclasses import replace

import pytest
from alembic import command
from conftest import TEST_PASSWORD, authenticate_client, new_conversation, send
from fastapi.testclient import TestClient
from sqlalchemy import select, text

from support_chat.cli import export_legacy, initialize_database, migration_config
from support_chat.database import create_database, write_transaction
from support_chat.domain.entities import BotReply
from support_chat.domain.errors import AppError, AuthenticationError
from support_chat.main import create_app
from support_chat.repositories.models import Conversation, Order, SessionRecord, User
from support_chat.repositories.orders import OrderRepository
from support_chat.repositories.sessions import token_hash
from support_chat.repositories.users import UserRepository
from support_chat.services.passwords import hash_password
from support_chat.services.store_tools import StoreTools


@pytest.fixture
def guest(app):
    with TestClient(app, base_url="http://localhost") as value:
        value.headers["Origin"] = "http://localhost:8010"
        yield value


def bootstrap(value):
    result = value.get("/api/v1/auth/csrf")
    assert result.status_code == 200
    value.headers["X-CSRF-Token"] = result.json()["csrf_token"]
    return result


def test_guest_preauth_origin_and_csrf_bound_to_session(guest, app):
    assert guest.get("/api/v1/conversations").status_code == 401
    body = {"email": "a@example.com", "password": TEST_PASSWORD}
    assert guest.post("/api/v1/auth/login", json=body).status_code == 401
    result = bootstrap(guest)
    assert (
        "HttpOnly" in result.headers["set-cookie"]
        and "SameSite=strict" in result.headers["set-cookie"]
    )
    cookie = guest.cookies.get("support_session")
    assert bootstrap(guest).json() == result.json()
    assert guest.cookies.get("support_session") == cookie
    with TestClient(app, base_url="http://localhost") as other:
        other.headers["Origin"] = "http://localhost:8010"
        bootstrap(other)
        assert (
            other.post(
                "/api/v1/auth/register",
                json=body,
                headers={"X-CSRF-Token": result.json()["csrf_token"]},
            ).status_code
            == 403
        )
    assert (
        guest.post(
            "/api/v1/auth/register", json=body, headers={"Origin": "https://evil.example"}
        ).status_code
        == 403
    )
    assert (
        guest.get("/api/v1/auth/csrf", headers={"Sec-Fetch-Site": "cross-site"}).status_code == 403
    )
    assert guest.get("/api/v1/conversations").status_code == 401


def test_login_rotates_both_tokens_and_old_preauth_cannot_be_used(guest, app):
    bootstrap(guest)
    previous = guest.cookies.get("support_session")
    old_csrf = guest.headers["X-CSRF-Token"]
    user = authenticate_client(guest)
    raw = guest.cookies.get("support_session")
    assert raw != previous and guest.headers["X-CSRF-Token"] != old_csrf
    assert guest.get("/api/v1/auth/me").json() == user
    with app.state.session_factory() as session:
        stored = session.get(SessionRecord, token_hash(raw))
        assert stored.phase == "authenticated" and stored.user_id == user["id"]
        assert stored.token_hash != raw
        account = session.get(User, user["id"])
        assert (
            account.password_hash.startswith("$argon2id$")
            and TEST_PASSWORD not in account.password_hash
        )
    with TestClient(app, base_url="http://localhost") as replay:
        replay.cookies.set("support_session", previous, path="/api")
        assert replay.get("/api/v1/auth/me").status_code == 401
    assert (
        guest.post("/api/v1/conversations", json={}, headers={"X-CSRF-Token": old_csrf}).status_code
        == 403
    )
    current = bootstrap(guest).json()["csrf_token"]
    assert current == guest.headers["X-CSRF-Token"]
    assert guest.post("/api/v1/auth/logout", json={}).status_code == 204
    with TestClient(app, base_url="http://localhost") as replay:
        replay.cookies.set("support_session", raw, path="/api")
        assert replay.get("/api/v1/conversations").status_code == 401


def test_public_registration_cannot_set_role_or_weak_password(guest):
    bootstrap(guest)
    payload = {"email": "admin@example.com", "password": TEST_PASSWORD, "role": "admin"}
    assert guest.post("/api/v1/auth/register", json=payload).status_code == 422
    payload.pop("role")
    payload["password"] = "short"
    assert guest.post("/api/v1/auth/register", json=payload).status_code == 422
    payload["password"] = TEST_PASSWORD
    assert guest.post("/api/v1/auth/register", json=payload).json()["role"] == "customer"


def test_session_expiry_cleanup_and_missing_origin(guest, app):
    bootstrap(guest)
    digest = token_hash(guest.cookies.get("support_session"))
    with write_transaction(app.state.session_factory) as session:
        session.get(SessionRecord, digest).expires_at = "2000-01-01T00:00:00+00:00"
    assert (
        guest.post(
            "/api/v1/auth/register", json={"email": "a@example.com", "password": TEST_PASSWORD}
        ).status_code
        == 401
    )
    bootstrap(guest)
    with app.state.session_factory() as session:
        assert session.get(SessionRecord, digest) is None
    del guest.headers["Origin"]
    assert (
        guest.post(
            "/api/v1/auth/login", json={"email": "a@example.com", "password": TEST_PASSWORD}
        ).status_code
        == 403
    )


def test_account_scope_orders_ignore_email_and_session_reset_revokes(client, app):
    user = client.get("/api/v1/auth/me").json()
    repository = OrderRepository(app.state.session_factory)
    repository.assign("MAY-1001", user["email"], True)
    actor = app.state.services.auth.authenticate(client.cookies.get("support_session"))
    tools = StoreTools(repository)
    assert tools.execute("lookup_order", {"order_code": "MAY-1001"}, actor=actor).data["found"]
    with TestClient(app, base_url="http://localhost") as other:
        authenticate_client(other, "other@example.com")
        second = app.state.services.auth.authenticate(other.cookies.get("support_session"))
        inaccessible = tools.execute("lookup_order", {"order_code": "MAY-1001"}, actor=second)
        unknown = tools.execute("lookup_order", {"order_code": "MAY-9999"}, actor=second)
        assert inaccessible.data == unknown.data and inaccessible.source == unknown.source
        with pytest.raises(AuthenticationError):
            repository.find("MAY-1001", replace(second, user_id=actor.user_id))
    for extra in [{"email": user["email"]}, {"customer_id": actor.user_id}, {"role": "admin"}]:
        with pytest.raises(ValueError):
            tools.execute("lookup_order", {"order_code": "MAY-1001", **extra}, actor=actor)
    users = UserRepository(app.state.session_factory)
    users.reset_password(user["email"], hash_password("new-local-password-456"))
    assert client.get("/api/v1/conversations").status_code == 401
    with pytest.raises(AuthenticationError):
        repository.find("MAY-1001", actor)


@pytest.mark.parametrize("role", ["staff", "admin"])
def test_non_customer_role_cannot_open_customer_data(guest, app, role):
    users = UserRepository(app.state.session_factory)
    users.create("worker@example.com", hash_password(TEST_PASSWORD), role)
    authenticate_client(guest, "worker@example.com")
    assert guest.get("/api/v1/auth/me").json()["role"] == role
    assert guest.get("/api/v1/conversations").status_code == 403
    assert guest.post("/api/v1/conversations", json={}).status_code == 403
    if role == "admin":
        with pytest.raises(AppError, match="cuối cùng"):
            users.disable("worker@example.com")
    else:
        users.disable("worker@example.com")
        assert guest.get("/api/v1/auth/me").status_code == 401


def test_login_and_bootstrap_rate_limits(settings):
    application = create_app(
        settings.model_copy(update={"auth_login_limit": 2, "auth_bootstrap_limit": 2})
    )
    with TestClient(application, base_url="http://localhost") as guest:
        guest.headers["Origin"] = "http://localhost:8010"
        bootstrap(guest)
        for _ in range(2):
            assert (
                guest.post(
                    "/api/v1/auth/login",
                    json={"email": "missing@example.com", "password": TEST_PASSWORD},
                ).status_code
                == 401
            )
        result = guest.post(
            "/api/v1/auth/login", json={"email": "missing@example.com", "password": TEST_PASSWORD}
        )
        assert result.status_code == 429 and result.headers["retry-after"] == "60"
        bootstrap(guest)
        assert guest.get("/api/v1/auth/csrf").status_code == 429


def test_logout_during_model_call_prevents_finalization(client, app):
    class LogoutProvider:
        def reply(self, history, actor=None):
            app.state.services.auth.logout(actor)
            return BotReply("Không được lưu câu trả lời này.")

    app.state.services.chat.providers["demo"] = LogoutProvider()
    identifier = new_conversation(client)
    assert send(client, identifier).status_code == 401
    with app.state.session_factory() as session:
        from support_chat.repositories.models import Message

        assert not session.scalars(
            select(Message).where(
                Message.conversation_id == identifier, Message.role == "assistant"
            )
        ).all()


def test_order_reassignment_during_model_call_prevents_old_snapshot(client, app):
    first = client.get("/api/v1/auth/me").json()
    users = UserRepository(app.state.session_factory)
    users.create("new-owner@example.com", hash_password(TEST_PASSWORD))
    orders = OrderRepository(app.state.session_factory)
    orders.assign("MAY-1001", first["email"], True)

    class ReassignProvider:
        def reply(self, history, actor=None):
            source = (
                StoreTools(orders)
                .execute("lookup_order", {"order_code": "MAY-1001"}, actor=actor)
                .source
            )
            orders.assign("MAY-1001", "new-owner@example.com", True)
            return BotReply("Kết quả cũ", [source], 1, 1)

    app.state.services.chat.providers["demo"] = ReassignProvider()
    result = send(client, new_conversation(client))
    assert result.status_code == 503 and result.json()["error"]["code"] == "source_access_changed"


def test_wal_pragmas_and_database_busy_are_explicit(settings):
    engine, _ = create_database(settings.database_path)
    application = create_app(settings.model_copy(update={"sqlite_busy_timeout_ms": 20}))
    try:
        with engine.connect() as connection:
            assert connection.exec_driver_sql("PRAGMA journal_mode").scalar() == "wal"
            assert connection.exec_driver_sql("PRAGMA foreign_keys").scalar() == 1
            assert connection.exec_driver_sql("PRAGMA synchronous").scalar() == 2
            assert connection.exec_driver_sql("PRAGMA busy_timeout").scalar() == 5000
        with TestClient(application, base_url="http://localhost") as client:
            authenticate_client(client)
            with engine.connect() as blocker:
                blocker.execute(text("BEGIN IMMEDIATE"))
                try:
                    result = client.post("/api/v1/conversations", json={})
                    assert (
                        result.status_code == 503
                        and result.json()["error"]["code"] == "database_busy"
                    )
                    assert result.headers["retry-after"] == "1"
                finally:
                    blocker.rollback()
    finally:
        engine.dispose()


def test_migration_preserves_legacy_and_does_not_seed_or_assign(settings, tmp_path):
    path = tmp_path / "legacy.sqlite3"
    options = settings.model_copy(update={"database_path": path})
    engine, _ = create_database(path)
    config = migration_config()
    config.attributes["engine"] = engine
    command.upgrade(config, "0001")
    with engine.begin() as connection:
        connection.execute(
            text(
                "INSERT INTO conversations VALUES ('legacy', :owner, 'Lịch sử cũ', 'demo', 'active', 'old', 'old')"
            ),
            {"owner": "a" * 64},
        )
    engine.dispose()
    initialize_database(options)
    engine, factory = create_database(path)
    try:
        with factory() as session:
            legacy = session.get(Conversation, "legacy")
            assert legacy.is_legacy and legacy.customer_id is None and legacy.title == "Lịch sử cũ"
            assert not session.scalars(select(Order)).all()
        output = tmp_path / "legacy-export.json"
        export_legacy(factory, output)
        assert json.loads(output.read_text())["conversations"][0]["id"] == "legacy"
        assert list((path.parent / "backups").glob("*.sqlite3"))
        with TestClient(create_app(options), base_url="http://localhost") as client:
            authenticate_client(client)
            assert client.get("/api/v1/conversations").json()["total"] == 0
            assert client.get("/api/v1/conversations/legacy").status_code == 404
    finally:
        engine.dispose()


def test_database_rejects_inconsistent_session_phase(client, app):
    from sqlalchemy.exc import IntegrityError

    user = client.get("/api/v1/auth/me").json()
    for phase, user_id in [("preauth", user["id"]), ("authenticated", None)]:
        with pytest.raises(IntegrityError):
            with write_transaction(app.state.session_factory) as session:
                session.add(
                    SessionRecord(
                        token_hash="f" * 64,
                        phase=phase,
                        user_id=user_id,
                        csrf_token="x" * 43,
                        created_at="now",
                        expires_at="later",
                    )
                )


def test_cli_password_reset_uses_hidden_input_and_revokes_sessions(
    client, app, settings, monkeypatch, capsys
):
    from support_chat import cli

    email = client.get("/api/v1/auth/me").json()["email"]
    secret = "new-cli-hidden-password-123"
    monkeypatch.setattr(cli, "Settings", lambda: settings)
    monkeypatch.setattr(cli, "getpass", lambda message: secret)
    monkeypatch.setattr("sys.argv", ["support-chat", "reset-password", "--email", email])
    assert cli.main() == 0
    assert secret not in capsys.readouterr().out
    assert client.get("/api/v1/auth/me").status_code == 401


def test_pre_session_cannot_be_consumed_by_two_simultaneous_logins(guest, app, monkeypatch):
    from concurrent.futures import ThreadPoolExecutor
    from threading import Barrier

    import support_chat.services.auth as auth_module

    bootstrap(guest)
    auth = app.state.services.auth
    raw = guest.cookies.get("support_session")
    csrf = guest.headers["X-CSRF-Token"]
    auth.register(raw, "parallel@example.com", TEST_PASSWORD, "test")
    original = auth_module.verify_password
    barrier = Barrier(2)

    def verify(*args):
        result = original(*args)
        barrier.wait(timeout=5)
        return result

    monkeypatch.setattr(auth_module, "verify_password", verify)

    def login(_):
        try:
            auth.login(raw, csrf, "parallel@example.com", TEST_PASSWORD, "test")
            return 200
        except AuthenticationError:
            return 401

    with ThreadPoolExecutor(max_workers=2) as pool:
        assert sorted(pool.map(login, range(2))) == [200, 401]
