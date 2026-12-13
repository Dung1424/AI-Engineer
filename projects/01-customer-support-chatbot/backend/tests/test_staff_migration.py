"""Nâng database M4 có dữ liệu thật và legacy mà không mất lịch sử hỏi/đáp."""

from alembic import command
from sqlalchemy import MetaData, select, text

from support_chat.cli import initialize_database, migration_config
from support_chat.database import create_database
from support_chat.repositories.models import Conversation, Message, Ticket, Turn


def test_upgrade_populated_m4_preserves_messages_tickets_and_foreign_keys(settings, tmp_path):
    options = settings.model_copy(update={"database_path": tmp_path / "m4.sqlite3"})
    engine, factory = create_database(options.database_path)
    try:
        config = migration_config()
        config.attributes["engine"] = engine
        command.upgrade(config, "0004")
        metadata = MetaData()
        metadata.reflect(engine)
        tables = metadata.tables
        with engine.begin() as connection:
            connection.execute(
                tables["users"].insert(),
                dict(
                    id="customer",
                    email_normalized="migration@example.com",
                    password_hash="migration-fixture",
                    role="customer",
                    status="active",
                    created_at="2026-12-10T00:00:00+00:00",
                ),
            )
            for identifier, legacy in [("owned", False), ("legacy", True)]:
                connection.execute(
                    tables["conversations"].insert(),
                    dict(
                        id=identifier,
                        owner_id="old-owner" if legacy else "customer",
                        customer_id=None if legacy else "customer",
                        is_legacy=legacy,
                        title="Hội thoại được giữ lại",
                        provider="demo",
                        status="handoff",
                        created_at="2026-12-10T00:00:00+00:00",
                        updated_at="2026-12-10T00:00:02+00:00",
                    ),
                )
                connection.execute(
                    tables["turns"].insert(),
                    dict(
                        id=identifier + "-turn",
                        conversation_id=identifier,
                        request_id="request-" + identifier,
                        request_hash="a" * 64,
                        status="completed",
                        attempt_token="b" * 32,
                        lease_expires_at="2026-12-10T00:03:00+00:00",
                        sources_json="[]",
                        tool_calls=1,
                        model_rounds=1,
                        created_at="2026-12-10T00:00:00+00:00",
                        completed_at="2026-12-10T00:00:01+00:00",
                    ),
                )
                for role, second in [("user", 0), ("assistant", 1)]:
                    connection.execute(
                        tables["messages"].insert(),
                        dict(
                            id=identifier + "-" + role,
                            conversation_id=identifier,
                            turn_id=identifier + "-turn",
                            role=role,
                            content="Nội dung " + role,
                            rating=1 if role == "assistant" else None,
                            created_at=f"2026-12-10T00:00:0{second}+00:00",
                        ),
                    )
                connection.execute(
                    tables["tickets"].insert(),
                    dict(
                        id=identifier + "-ticket",
                        conversation_id=identifier,
                        reason="Lý do được giữ lại",
                        status="open",
                        created_at="2026-12-10T00:00:02+00:00",
                    ),
                )
        initialize_database(options)
        # Chạy lại init-db cũng không đánh lại số thứ tự hoặc nạp dữ liệu mẫu.
        initialize_database(options)
        with factory() as session:
            assert session.execute(text("PRAGMA foreign_key_check")).all() == []
            assert session.scalar(text("SELECT version_num FROM alembic_version")) == "0005"
            for identifier, legacy in [("owned", False), ("legacy", True)]:
                conversation = session.get(Conversation, identifier)
                assert conversation.status == "waiting_staff"
                assert conversation.message_cursor == 2
                assert conversation.is_legacy == legacy
                rows = session.scalars(
                    select(Message)
                    .where(Message.conversation_id == identifier)
                    .order_by(Message.sequence)
                ).all()
                assert [row.sequence for row in rows] == [1, 2]
                assert [row.content for row in rows] == ["Nội dung user", "Nội dung assistant"]
                assert rows[0].client_message_id == "request-" + identifier
                assert rows[0].author_id == (None if legacy else "customer")
                assert rows[1].rating == 1 and rows[1].author_id is None
                assert all(row.legacy == legacy for row in rows)
                assert session.get(Turn, identifier + "-turn").status == "completed"
                ticket = session.get(Ticket, identifier + "-ticket")
                assert ticket.status == "waiting" and ticket.assignee_id is None
                assert ticket.reason == "Lý do được giữ lại"
            assert session.scalar(text("SELECT count(*) FROM orders")) == 0
        assert list((options.database_path.parent / "backups").glob("*.sqlite3"))
    finally:
        engine.dispose()
