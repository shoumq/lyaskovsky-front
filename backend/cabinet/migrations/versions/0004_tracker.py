"""Store Tracker bindings and stable issue IDs."""

from alembic import op

revision = "0004"
down_revision = "0003"


def upgrade():
    op.execute("""CREATE TABLE tracker_bindings (
        project INTEGER PRIMARY KEY REFERENCES projects(id),
        queue TEXT NOT NULL UNIQUE,
        stage INTEGER NOT NULL REFERENCES stages(id),
        requested INTEGER NOT NULL DEFAULT 1,
        last_attempt INTEGER,
        last_success INTEGER,
        error TEXT
    )""")
    op.execute("ALTER TABLE tasks ADD COLUMN tracker_id TEXT")
    op.execute("ALTER TABLE tasks ADD COLUMN tracker_key TEXT")
    op.execute("ALTER TABLE tasks ADD COLUMN tracker_assignee TEXT")
    op.execute(
        "ALTER TABLE tasks ADD COLUMN tracker_missing INTEGER NOT NULL DEFAULT 0"
    )
    op.execute("CREATE UNIQUE INDEX tasks_tracker_issue ON tasks(project,tracker_id)")


def downgrade():
    op.execute("DROP INDEX tasks_tracker_issue")
    for field in ("tracker_missing", "tracker_assignee", "tracker_key", "tracker_id"):
        op.execute(f"ALTER TABLE tasks DROP COLUMN {field}")
    op.execute("DROP TABLE tracker_bindings")
