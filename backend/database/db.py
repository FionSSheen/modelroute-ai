
import sqlite3
import os

from pathlib import Path
from contextlib import contextmanager
from datetime import datetime, timezone


DB_PATH = Path("data/modelroute.db")


@contextmanager
def get_connection():

    path = Path(
        os.getenv("MODELROUTE_DB_PATH", str(DB_PATH))
    )

    path.parent.mkdir(parents=True, exist_ok=True)

    connection = sqlite3.connect(path)
    connection.row_factory = sqlite3.Row

    try:
        yield connection
        connection.commit()

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()


def init_db():

    with get_connection() as connection:

        connection.execute("""
            CREATE TABLE IF NOT EXISTS request_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp TEXT NOT NULL,
                selected_model TEXT NOT NULL,
                task_type TEXT NOT NULL,
                complexity TEXT NOT NULL,
                routing_mode TEXT NOT NULL,
                input_tokens INTEGER,
                output_tokens INTEGER,
                latency_ms REAL,
                estimated_cost REAL
            )
        """)


def log_request(data):

    with get_connection() as connection:

        cursor = connection.execute("""
            INSERT INTO request_logs (
                timestamp,
                selected_model,
                task_type,
                complexity,
                routing_mode,
                input_tokens,
                output_tokens,
                latency_ms,
                estimated_cost
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            datetime.now(timezone.utc).isoformat(),
            data["selected_model"],
            data["task_type"],
            data["complexity"],
            data["routing_mode"],
            data["input_tokens"],
            data["output_tokens"],
            data["latency_ms"],
            data["estimated_cost"]
        ))

        return cursor.lastrowid


def get_logs(limit=20):

    with get_connection() as connection:

        rows = connection.execute("""
            SELECT * FROM request_logs
            ORDER BY id DESC
            LIMIT ?
        """, (limit,)).fetchall()

        return [dict(row) for row in rows]


def get_stats():

    with get_connection() as connection:

        row = connection.execute("""
            SELECT
                COUNT(*) AS total_requests,
                COALESCE(AVG(latency_ms), 0)
                    AS average_latency_ms,
                COALESCE(SUM(input_tokens), 0)
                    AS total_input_tokens,
                COALESCE(SUM(output_tokens), 0)
                    AS total_output_tokens,
                COALESCE(SUM(estimated_cost), 0)
                    AS total_cost
            FROM request_logs
        """).fetchone()

        stats = dict(row)

        stats["average_latency_ms"] = round(
            stats["average_latency_ms"], 2
        )

        stats["total_tokens"] = (
            stats["total_input_tokens"]
            + stats["total_output_tokens"]
        )

        stats["total_cost"] = round(
            stats["total_cost"], 8
        )

        return stats


def get_model_stats():

    with get_connection() as connection:

        rows = connection.execute("""
            SELECT
                selected_model,
                COUNT(*) AS requests,
                ROUND(AVG(latency_ms), 2)
                    AS average_latency_ms,
                SUM(input_tokens + output_tokens)
                    AS total_tokens,
                SUM(estimated_cost) AS total_cost
            FROM request_logs
            GROUP BY selected_model
            ORDER BY requests DESC, selected_model
        """).fetchall()

        return [dict(row) for row in rows]
