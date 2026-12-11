"""Scope conversations by project and customer."""

from alembic import op

revision = "0003"
down_revision = "0002"


def upgrade():
    op.execute("ALTER TABLE messages ADD COLUMN customer INTEGER REFERENCES users(id)")
    op.execute("""
        UPDATE messages AS m SET customer = m.user
        WHERE EXISTS (SELECT 1 FROM members WHERE project=m.project AND user=m.user AND role='client')
    """)
    # Old replies were broadcast. Recover them only when their original
    # notification identifies exactly one recipient who is still a customer.
    op.execute("""
        UPDATE messages AS m SET customer = (
            SELECT min(n.user) FROM notices n JOIN events e ON e.id=n.event
            WHERE e.project=m.project AND e.actor=m.user AND e.stamp=m.stamp
              AND e.body LIKE 'Сообщение · %'
            HAVING count(DISTINCT n.user)=1
        )
        WHERE m.customer IS NULL
          AND EXISTS (SELECT 1 FROM members WHERE project=m.project AND user=m.user AND role='manager')
    """)
    op.execute("""
        UPDATE messages AS m SET customer=NULL WHERE customer IS NOT NULL AND NOT EXISTS (
            SELECT 1 FROM members WHERE project=m.project AND user=m.customer AND role='client'
        )
    """)
    op.execute("CREATE INDEX messages_conversation ON messages(project,customer,id)")


def downgrade():
    op.execute("DROP INDEX messages_conversation")
    op.execute("ALTER TABLE messages DROP COLUMN customer")
