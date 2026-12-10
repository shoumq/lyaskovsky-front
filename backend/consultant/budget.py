import sqlite3
from contextlib import contextmanager
from datetime import datetime
from decimal import Decimal, ROUND_CEILING
from pathlib import Path
from zoneinfo import ZoneInfo

MICROS = Decimal(1_000_000)
MOSCOW = ZoneInfo("Europe/Moscow")


class Budget:
    def __init__(self, path, limit, day=None):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.limit = int(limit * MICROS)
        self.day = day or (lambda: datetime.now(MOSCOW).date().isoformat())
        with self.transaction() as connection:
            connection.execute(
                "CREATE TABLE IF NOT EXISTS costs (day TEXT, model TEXT, "
                "settled INTEGER NOT NULL DEFAULT 0, estimated INTEGER NOT NULL DEFAULT 0, "
                "reserved INTEGER NOT NULL DEFAULT 0, "
                "PRIMARY KEY(day, model))"
            )

    @contextmanager
    def transaction(self):
        connection = sqlite3.connect(self.path, timeout=1)
        try:
            with connection:
                connection.execute("BEGIN IMMEDIATE")
                yield connection
        finally:
            connection.close()

    def reserve(self, model, input_tokens, output_tokens, prices):
        amount = int((input_tokens * prices[0] + output_tokens * prices[1]).to_integral_value(rounding=ROUND_CEILING))
        day = self.day()
        with self.transaction() as connection:
            total, = connection.execute(
                "SELECT coalesce(sum(settled + estimated + reserved), 0) FROM costs WHERE day=?", (day,)
            ).fetchone()
            if total + amount > self.limit:
                return None
            connection.execute(
                "INSERT INTO costs(day,model,reserved) VALUES(?,?,?) "
                "ON CONFLICT(day,model) DO UPDATE SET reserved=reserved+excluded.reserved",
                (day, model, amount),
            )
        return day, model, amount

    def settle(self, reservation, cost):
        day, model, amount = reservation
        actual = 0 if cost is None else int((cost * MICROS).to_integral_value(rounding=ROUND_CEILING))
        estimated = amount if cost is None else 0
        with self.transaction() as connection:
            connection.execute(
                "UPDATE costs SET reserved=reserved-?, settled=settled+?, estimated=estimated+? WHERE day=? AND model=?",
                (amount, actual, estimated, day, model),
            )
