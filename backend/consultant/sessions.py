import secrets
from dataclasses import dataclass, field
from time import monotonic

from anyio import CancelScope

from .http import Problem


@dataclass
class Session:
    expires: float
    history: list[tuple[str, str]] = field(default_factory=list)
    actions: set[str] = field(default_factory=set)
    briefs: int = 0
    active: CancelScope | None = None


class Sessions:
    def __init__(self, maximum, ttl, concurrent, clock=monotonic):
        self.items = {}
        self.maximum = maximum
        self.ttl = ttl
        self.concurrent = concurrent
        self.clock = clock
        self.active = 0

    def prune(self):
        for token, session in list(self.items.items()):
            if session.expires <= self.clock() and session.active is None:
                del self.items[token]

    def create(self):
        self.prune()
        if len(self.items) >= self.maximum:
            raise Problem(503, "busy")
        token = secrets.token_urlsafe(32)
        self.items[token] = Session(self.clock() + self.ttl)
        return token

    def get(self, token):
        self.prune()
        if token not in self.items:
            raise Problem(404, "session_expired")
        session = self.items[token]
        session.expires = self.clock() + self.ttl
        return session

    def delete(self, token):
        session = self.items.pop(token, None)
        if session and session.active:
            session.active.cancel()

    def start(self, session, action_id):
        if action_id in session.actions:
            raise Problem(409, "duplicate")
        if session.active or self.active >= self.concurrent:
            raise Problem(503, "busy")
        if len(session.actions) >= 128:
            raise Problem(429, "session_full")
        session.actions.add(action_id)
        session.active = CancelScope()
        self.active += 1
        return session.active

    def finish(self, session):
        session.expires = self.clock() + self.ttl
        session.active = None
        self.active -= 1
