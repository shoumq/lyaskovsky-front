"""Project workspaces and immutable client materials."""

from alembic import op

revision = "0001"
down_revision = None

definitions = {
    "users": "id INTEGER PRIMARY KEY, email TEXT UNIQUE NOT NULL, name TEXT NOT NULL, hash TEXT, admin INTEGER DEFAULT 0 NOT NULL",
    "sessions": "token TEXT PRIMARY KEY, user INTEGER REFERENCES users NOT NULL, csrf TEXT NOT NULL, expires INTEGER NOT NULL",
    "links": "token TEXT PRIMARY KEY, user INTEGER REFERENCES users NOT NULL, expires INTEGER NOT NULL",
    "attempts": "key TEXT PRIMARY KEY, count INTEGER NOT NULL, since INTEGER NOT NULL",
    "projects": "id INTEGER PRIMARY KEY, name TEXT NOT NULL, release TEXT NOT NULL, forecast TEXT, timezone TEXT DEFAULT 'Europe/Moscow' NOT NULL",
    "members": "project INTEGER REFERENCES projects NOT NULL, user INTEGER REFERENCES users NOT NULL, role TEXT NOT NULL, PRIMARY KEY(project,user)",
    "people": "id INTEGER PRIMARY KEY, project INTEGER REFERENCES projects NOT NULL, name TEXT NOT NULL, title TEXT NOT NULL, area TEXT NOT NULL",
    "stages": "id INTEGER PRIMARY KEY, project INTEGER REFERENCES projects NOT NULL, name TEXT NOT NULL, start TEXT NOT NULL, end TEXT NOT NULL, main INTEGER DEFAULT 0 NOT NULL",
    "tasks": "id INTEGER PRIMARY KEY, project INTEGER REFERENCES projects NOT NULL, stage INTEGER REFERENCES stages NOT NULL, title TEXT NOT NULL, result TEXT NOT NULL, person INTEGER REFERENCES people, due TEXT NOT NULL, status TEXT NOT NULL, critical INTEGER DEFAULT 0 NOT NULL",
    "files": "id INTEGER PRIMARY KEY, project INTEGER REFERENCES projects NOT NULL, name TEXT NOT NULL, category TEXT NOT NULL, task INTEGER REFERENCES tasks",
    "versions": "id INTEGER PRIMARY KEY, file INTEGER REFERENCES files NOT NULL, label TEXT NOT NULL, author TEXT NOT NULL, updated TEXT NOT NULL, description TEXT NOT NULL, mime TEXT NOT NULL, bytes BLOB NOT NULL, UNIQUE(file,label)",
    "requests": "version INTEGER PRIMARY KEY REFERENCES versions, assignee INTEGER REFERENCES users NOT NULL, due TEXT NOT NULL, status TEXT NOT NULL DEFAULT 'pending', actor INTEGER REFERENCES users, comment TEXT, decided TEXT",
    "messages": "id INTEGER PRIMARY KEY, project INTEGER REFERENCES projects NOT NULL, user INTEGER REFERENCES users NOT NULL, task INTEGER REFERENCES tasks, body TEXT NOT NULL, stamp TEXT NOT NULL, nonce TEXT NOT NULL, UNIQUE(project,user,nonce)",
    "events": "id INTEGER PRIMARY KEY, project INTEGER REFERENCES projects NOT NULL, body TEXT NOT NULL, target TEXT NOT NULL, stamp TEXT NOT NULL",
    "notices": "id INTEGER PRIMARY KEY, event INTEGER REFERENCES events NOT NULL, user INTEGER REFERENCES users NOT NULL, seen INTEGER DEFAULT 0 NOT NULL",
}


def upgrade():
    for name, cols in definitions.items():
        op.execute(f"CREATE TABLE {name} ({cols})")
    for table in ("people", "stages", "tasks", "files", "events", "messages"):
        op.execute(f"CREATE INDEX {table}_project ON {table}(project)")


def downgrade():
    for name in reversed(definitions):
        op.execute("DROP TABLE " + name)
