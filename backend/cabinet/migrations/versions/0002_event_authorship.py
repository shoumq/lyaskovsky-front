"""Record authorship and distinguish schedule changes in reports."""

from alembic import op

revision = "0002"
down_revision = "0001"


def upgrade():
    op.execute("ALTER TABLE events ADD COLUMN actor INTEGER REFERENCES users(id)")
    op.execute("ALTER TABLE events ADD COLUMN kind TEXT NOT NULL DEFAULT 'update'")
    op.execute(
        "UPDATE events SET kind='schedule' WHERE target LIKE 'overview%' OR body LIKE 'Срок задачи «%'"
    )


def downgrade():
    op.execute("ALTER TABLE events DROP COLUMN kind")
    op.execute("ALTER TABLE events DROP COLUMN actor")
