"""Local, shared SQLite budget. A reservation survives process failure."""
import os
import time
from backend.database.db import get_connection
from backend.providers.http_provider import ProviderError


class BudgetError(ProviderError):
    def __init__(self, message):
        super().__init__(message, retryable=False)


def usage(reserve=False):
    limit = min(5, max(0, int(os.getenv("MODELROUTE_DAILY_CALLS", "5"))))
    with get_connection() as db:
        db.execute("BEGIN IMMEDIATE")
        db.execute("""CREATE TABLE IF NOT EXISTS hosted_calls
                   (id INTEGER PRIMARY KEY, stamp REAL, tokens INTEGER)""")
        now = time.time()
        n, last, tokens, unknown = db.execute(
            "SELECT count(*),max(stamp),coalesce(sum(tokens),0),count(*)-count(tokens) "
            "FROM hosted_calls WHERE stamp > ?", (now-86400,)).fetchone()
        if reserve:
            if n >= limit:
                raise BudgetError("Local 24-hour call limit reached")
            if last is not None and now-last < 12:
                raise BudgetError("Wait 12 seconds between hosted calls")
            return db.execute("INSERT INTO hosted_calls(stamp) VALUES (?)", (now,)).lastrowid
        return dict(limit=limit, attempts=n, remaining=max(0,limit-n), known_tokens=tokens,
                    unreported=unknown, wait=max(0,12-now+last) if last else 0)


def record(ticket, result):
    with get_connection() as db:
        db.execute("UPDATE hosted_calls SET tokens=? WHERE id=?",
                   (result.input_tokens + result.output_tokens, ticket))


class Metered:
    def __init__(self, provider):
        self.provider = provider

    def generate(self, prompt):
        ticket = usage(reserve=True)
        try:
            result = self.provider.generate(prompt)
        except ProviderError as exc:
            raise BudgetError(str(exc)) from exc
        record(ticket, result)
        return result
