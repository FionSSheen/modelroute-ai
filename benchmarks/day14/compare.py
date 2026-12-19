"""Compare the current router to predictions captured from the uploaded code."""
import csv
import hashlib
from pathlib import Path
from unittest.mock import patch
from backend.routing.router import route_prompt

HERE = Path(__file__).resolve().parent
SETS = [
    (HERE / "evaluation.csv", "original.csv", "aec967c2612de17554d8c6b451ec8461d583a65e1f7602ae010a41c754f4b24f"),
    (HERE.parent / "day13/holdout.csv", "holdout_original.csv", "e257a92ffc366207469e62b1245c8b509a6364af21c4b36076a16377a79ae885")
]


def read(path):
    with path.open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def compare(path, snapshot, digest):
    if hashlib.sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest() != digest:
        raise ValueError("Dataset changed. Recompute the baseline before comparing.")
    rows, before = read(path), read(HERE / snapshot)
    with patch("backend.routing.router.live_routing_available", return_value=False):
        after = [route_prompt(row["prompt"]) for row in rows]
    print(path.name, len(rows), "prompts | uploaded -> updated")
    for key in ("task_type", "complexity", "selected_model"):
        target = "target_model" if key == "selected_model" else key
        counts = [sum(x[key] == y[target] for x, y in zip(pred, rows, strict=True))
                  for pred in (before, after)]
        print(key, " -> ".join(f"{n}/{len(rows)} ({n/len(rows):.2%})" for n in counts))
    print("Remaining tier mismatches", ", ".join(r["id"] for r, p in zip(rows, after)
                                               if r["target_model"] != p["selected_model"]))


if __name__ == "__main__":
    for dataset in SETS:
        compare(*dataset)
