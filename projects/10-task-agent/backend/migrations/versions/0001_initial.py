"""Schema v1 cố định cho workspace agent."""

from alembic import op

revision = "0001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade():
    op.execute(
        "\nCREATE TABLE runs (\n\tid VARCHAR(32) NOT NULL, \n\towner VARCHAR(64) NOT NULL, \n\trequest_id VARCHAR(32) NOT NULL, \n\tpayload_hash VARCHAR(64) NOT NULL, \n\tticket_id VARCHAR(20) NOT NULL, \n\tgoal TEXT NOT NULL, \n\tmode VARCHAR(10) NOT NULL, \n\tprovider TEXT NOT NULL, \n\tengine VARCHAR(30) NOT NULL, \n\tstatus VARCHAR(30) NOT NULL, \n\tproposal TEXT NOT NULL, \n\tproposal_hash VARCHAR(64) NOT NULL, \n\tdecision TEXT NOT NULL, \n\tdecision_request_id VARCHAR(32) NOT NULL, \n\tdecision_hash VARCHAR(64) NOT NULL, \n\tresult TEXT NOT NULL, \n\terror TEXT NOT NULL, \n\tcreated_at VARCHAR(40) NOT NULL, \n\tupdated_at VARCHAR(40) NOT NULL, \n\tPRIMARY KEY (id), \n\tUNIQUE (owner, request_id)\n)\n\n"
    )
    op.execute("CREATE INDEX ix_runs_owner ON runs (owner)")
    op.execute(
        "\nCREATE TABLE tickets (\n\towner VARCHAR(64) NOT NULL, \n\tid VARCHAR(20) NOT NULL, \n\tpayload TEXT NOT NULL, \n\trevision INTEGER NOT NULL, \n\tteam_id VARCHAR(30) NOT NULL, \n\tpriority VARCHAR(10) NOT NULL, \n\tnote TEXT NOT NULL, \n\tPRIMARY KEY (owner, id)\n)\n\n"
    )
    op.execute(
        "\nCREATE TABLE actions (\n\trun_id VARCHAR(32) NOT NULL, \n\tproposal_hash VARCHAR(64) NOT NULL, \n\treceipt TEXT NOT NULL, \n\tcreated_at VARCHAR(40) NOT NULL, \n\tPRIMARY KEY (run_id), \n\tFOREIGN KEY(run_id) REFERENCES runs (id) ON DELETE CASCADE\n)\n\n"
    )
    op.execute(
        "\nCREATE TABLE events (\n\tid INTEGER NOT NULL, \n\trun_id VARCHAR(32) NOT NULL, \n\tevent_key VARCHAR(100) NOT NULL, \n\tkind VARCHAR(30) NOT NULL, \n\tpayload TEXT NOT NULL, \n\tcreated_at VARCHAR(40) NOT NULL, \n\tPRIMARY KEY (id), \n\tUNIQUE (run_id, event_key), \n\tFOREIGN KEY(run_id) REFERENCES runs (id) ON DELETE CASCADE\n)\n\n"
    )
    op.execute("CREATE INDEX ix_events_run_id ON events (run_id)")


def downgrade():
    op.drop_table("events")
    op.drop_table("actions")
    op.drop_table("tickets")
    op.drop_table("runs")
