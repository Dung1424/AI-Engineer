"""Schema v1 được đóng băng; thay đổi về sau cần revision mới."""

from alembic import op

revision = "0001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade():
    op.execute(
        "\nCREATE TABLE datasets (\n\tid VARCHAR(32) NOT NULL, \n\towner VARCHAR(64) NOT NULL, \n\thash VARCHAR(64) NOT NULL, \n\ttitle VARCHAR(100) NOT NULL, \n\tpayload TEXT NOT NULL, \n\tcreated_at VARCHAR(40) NOT NULL, \n\tPRIMARY KEY (id), \n\tUNIQUE (owner, hash)\n)\n\n"
    )
    op.execute("CREATE INDEX ix_datasets_owner ON datasets (owner)")
    op.execute(
        "\nCREATE TABLE runs (\n\tid VARCHAR(32) NOT NULL, \n\tdataset_id VARCHAR(32) NOT NULL, \n\trequest_id VARCHAR(32) NOT NULL, \n\tpayload_hash VARCHAR(64) NOT NULL, \n\ttail_percent INTEGER NOT NULL, \n\tstatus VARCHAR(20) NOT NULL, \n\tresult TEXT NOT NULL, \n\tartifact BLOB NOT NULL, \n\tartifact_hash VARCHAR(64) NOT NULL, \n\terror TEXT NOT NULL, \n\tcreated_at VARCHAR(40) NOT NULL, \n\tfinished_at VARCHAR(40) NOT NULL, \n\tduration_ms INTEGER NOT NULL, \n\tPRIMARY KEY (id), \n\tUNIQUE (dataset_id, request_id), \n\tFOREIGN KEY(dataset_id) REFERENCES datasets (id) ON DELETE CASCADE\n)\n\n"
    )
    op.execute(
        "CREATE UNIQUE INDEX ix_active_run ON runs (dataset_id) WHERE status IN ('queued','running')"
    )
    op.execute("CREATE INDEX ix_runs_dataset_id ON runs (dataset_id)")
    op.execute(
        "\nCREATE TABLE predictions (\n\tid VARCHAR(32) NOT NULL, \n\trun_id VARCHAR(32) NOT NULL, \n\trequest_id VARCHAR(32) NOT NULL, \n\tpayload_hash VARCHAR(64) NOT NULL, \n\tfeatures TEXT NOT NULL, \n\tresult TEXT NOT NULL, \n\tcreated_at VARCHAR(40) NOT NULL, \n\tPRIMARY KEY (id), \n\tUNIQUE (run_id, request_id), \n\tFOREIGN KEY(run_id) REFERENCES runs (id) ON DELETE CASCADE\n)\n\n"
    )
    op.execute(
        "\nCREATE TABLE reviews (\n\trun_id VARCHAR(32) NOT NULL, \n\trecord INTEGER NOT NULL, \n\trevision INTEGER NOT NULL, \n\tstatus VARCHAR(20) NOT NULL, \n\tnote TEXT NOT NULL, \n\tupdated_at VARCHAR(40) NOT NULL, \n\tPRIMARY KEY (run_id, record), \n\tFOREIGN KEY(run_id) REFERENCES runs (id) ON DELETE CASCADE\n)\n\n"
    )


def downgrade():
    op.drop_table("reviews")
    op.drop_table("predictions")
    op.drop_table("runs")
    op.drop_table("datasets")
