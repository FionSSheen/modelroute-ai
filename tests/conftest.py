
import pytest

from backend.database.db import init_db
from backend.cache.cache import init_cache


@pytest.fixture(autouse=True)
def isolated_database(tmp_path, monkeypatch):

    test_db = tmp_path / "test.db"

    monkeypatch.setenv(
        "MODELROUTE_DB_PATH",
        str(test_db)
    )

    init_db()
    init_cache()
