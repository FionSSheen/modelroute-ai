"""Run from the repository root with python -m benchmarks.day13 check or run."""

import argparse
import os
import sys
import tempfile
from pathlib import Path

from .experiment import ContractError, check, run
from .report import save
from .scoring import HERE, MODELS, load_cases

ROOT = HERE.parents[1]


def protect(work):
    """Install process-only guards before importing the backend. Exit removes them."""
    os.chdir(work)
    os.environ["ENABLE_LIVE_MODELS"] = "false"
    os.environ["MODELROUTE_API_KEY"] = ""
    os.environ["PYTHON_DOTENV_DISABLED"] = "1"
    os.environ["MODELROUTE_DB_PATH"] = str(work / "bench.db")
    # Leave the caller's terminal and .env untouched. Never read or print keys.
    sys.path.insert(0, str(ROOT))

    def audit(event, args):
        if event in ("socket.connect", "socket.getaddrinfo", "socket.sendto"):
            raise PermissionError("Network access is disabled in this benchmark")
        if event == "sqlite3.connect":
            db = os.fsdecode(args[0])
            if db.startswith("file:") or (
                db != ":memory:" and not Path(db).resolve().is_relative_to(work)
            ):
                raise PermissionError("Blocked a database outside the temporary folder")

    sys.addaudithook(audit)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("check", "run"))
    args = parser.parse_args()
    if not (ROOT / "backend" / "main.py").is_file():
        raise ContractError(
            "Expected backend/main.py next to benchmarks/. Extract from the project root."
        )
    tuning, holdout = load_cases()
    print(f"PASS  {len(tuning)} tuning + {len(holdout)} held-out prompts", flush=True)
    initial_dir = Path.cwd()
    with tempfile.TemporaryDirectory(prefix="modelroute-offline-") as name:
        try:
            protect(Path(name).resolve())
            from backend.main import app
            from backend.providers.mock import MockProvider
            from backend.providers.registry import get_provider
            from fastapi.testclient import TestClient

            if any(
                not isinstance(get_provider(model), MockProvider) for model in MODELS
            ):
                raise ContractError("Both configured mock providers are required")
            with TestClient(app) as client:
                check(client, tuning)
                if args.action == "run":
                    save(*run(client, tuning, holdout))
        finally:
            os.chdir(initial_dir)
    print("Temporary benchmark database removed.")


if __name__ == "__main__":
    try:
        main()
    except (ContractError, PermissionError, ValueError) as exc:
        sys.exit(f"Stopped. {exc}")
    except KeyError as exc:
        sys.exit(
            f"Stopped. Missing expected API field {exc}. Check the Day 12 response format."
        )
    except ModuleNotFoundError as exc:
        sys.exit(
            f"Missing module {exc.name}. Check your project folder and activate the project .venv."
        )
