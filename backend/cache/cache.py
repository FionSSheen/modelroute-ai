
import time

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from backend.database.db import get_connection


SIMILARITY_THRESHOLD = 0.90
CACHE_TTL = 3600
MAX_CANDIDATES = 200


def init_cache():

    with get_connection() as connection:

        connection.execute("""
            CREATE TABLE IF NOT EXISTS response_cache (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                prompt TEXT NOT NULL,
                model TEXT NOT NULL,
                response TEXT NOT NULL,
                task_type TEXT NOT NULL,
                created_at REAL NOT NULL,
                UNIQUE(prompt, model)
            )
        """)

        connection.execute("""
            CREATE TABLE IF NOT EXISTS cache_events (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                event_type TEXT NOT NULL
            )
        """)


def record_cache_event(event_type):

    with get_connection() as connection:

        connection.execute("""
            INSERT INTO cache_events (event_type)
            VALUES (?)
        """, (event_type,))


def same_terms(left, right):
    # TF-IDF discards order, punctuation and single digits. Only allow
    # whitespace and terminal sentence punctuation changes in general prose.
    def canonical(text):
        return " ".join(text.split()).rstrip("?.!")
    return canonical(left) == canonical(right)


def find_cached_response(prompt, model, task_type):

    expiry = time.time() - CACHE_TTL

    with get_connection() as connection:

        connection.execute("""
            DELETE FROM response_cache
            WHERE created_at < ?
        """, (expiry,))

        exact = connection.execute("""
            SELECT * FROM response_cache
            WHERE prompt = ? AND model = ?
        """, (prompt, model)).fetchone()

        if exact:

            return {
                "response": exact["response"],
                "model": exact["model"],
                "cache_type": "exact",
                "similarity": 1.0
            }

        # Restrict similarity matching to general questions

        if task_type != "general":
            return None

        rows = connection.execute("""
            SELECT * FROM response_cache
            WHERE model = ? AND task_type = ?
            ORDER BY created_at DESC
            LIMIT ?
        """, (
            model,
            task_type,
            MAX_CANDIDATES
        )).fetchall()

    rows = [row for row in rows if same_terms(prompt, row["prompt"])]
    if not rows:
        return None

    documents = [prompt]

    documents.extend(
        row["prompt"] for row in rows
    )

    try:

        vectors = TfidfVectorizer().fit_transform(
            documents
        )

        scores = cosine_similarity(
            vectors[0:1],
            vectors[1:]
        )[0]

    except ValueError:
        return None

    best_index = int(scores.argmax())

    best_score = float(scores[best_index])

    if best_score >= SIMILARITY_THRESHOLD:

        best_match = rows[best_index]

        return {
            "response": best_match["response"],
            "model": best_match["model"],
            "cache_type": "semantic",
            "similarity": round(best_score, 4)
        }

    return None


def store_response(prompt, model, response, task_type):

    with get_connection() as connection:

        connection.execute("""
            INSERT OR REPLACE INTO response_cache (
                prompt,
                model,
                response,
                task_type,
                created_at
            )
            VALUES (?, ?, ?, ?, ?)
        """, (
            prompt,
            model,
            response,
            task_type,
            time.time()
        ))


def get_cache_stats():

    with get_connection() as connection:

        connection.execute("""
            DELETE FROM response_cache
            WHERE created_at < ?
        """, (time.time() - CACHE_TTL,))

        rows = connection.execute("""
            SELECT event_type, COUNT(*) AS count
            FROM cache_events
            GROUP BY event_type
        """).fetchall()

        entries = connection.execute("""
            SELECT COUNT(*) FROM response_cache
        """).fetchone()[0]

    counts = {
        row["event_type"]: row["count"]
        for row in rows
    }

    exact_hits = counts.get("exact", 0)
    semantic_hits = counts.get("semantic", 0)
    misses = counts.get("miss", 0)

    hits = exact_hits + semantic_hits
    total = hits + misses

    return {
        "cached_responses": entries,
        "exact_hits": exact_hits,
        "semantic_hits": semantic_hits,
        "cache_hits": hits,
        "cache_misses": misses,
        "total_cache_lookups": total,
        "hit_rate": round(
            hits / total * 100, 2
        ) if total else 0.0
    }


def clear_cache():

    with get_connection() as connection:

        connection.execute(
            "DELETE FROM response_cache"
        )

        connection.execute(
            "DELETE FROM cache_events"
        )
