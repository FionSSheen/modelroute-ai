"""Five fixed probes. Explicit opt-in, one reservation per case, no automatic retries."""
import argparse
import json
import os
import time
from pathlib import Path
from unittest.mock import patch

CASES = [
    ("math", "Calculate 18 percent of 250. Return only the number.", ["45"]),
    ("coding", "Debug this Python claim: print(len([0,0,1])) prints 2. Return only the correct number.", ["3"]),
    ("translation", "Translate water into Spanish. Return one word.", ["agua"]),
    ("summary", "Summarize in one word, up or down. Sales fell from 90 to 70.", ["down"]),
    ("cache", "What is the capital of Japan? Return only the city name.", ["tokyo"]),
]


def run(count, folder):
    from backend.main import generate, PromptRequest, init_db, init_cache, HTTPException
    from backend.budget import usage
    from backend.providers.registry import live_routing_available
    if not live_routing_available():
        raise SystemExit("Live configuration missing. No calls sent.")
    init_db()
    init_cache()
    folder.mkdir(parents=True, exist_ok=True)
    print("Local rolling 24-hour usage", usage())
    for label, prompt, accepted in CASES[:count]:
        path = folder / (label + ".json")
        if path.exists():
            print(label, "already reserved, skipped")
            continue
        state = usage()
        if not state["remaining"]:
            raise SystemExit("Local budget exhausted.")
        if state["wait"]:
            time.sleep(state["wait"] + .1)
        req = PromptRequest(prompt=prompt, model="auto", use_cache=label=="cache",
                            allow_fallback=False)
        with path.open("x") as f:
            json.dump(dict(case=label,status="reserved"),f)
        try:
            data = generate(req)
        except HTTPException as exc:
            print("Stopped", exc.detail)
            raise SystemExit(1)
        if data["mode"] != "live":
            raise SystemExit("Unexpected mock mode")
        match = data["response"].strip(" *.\n\t`").casefold() in accepted
        report = dict(case=label, match=match, model=data["selected_model"],
                      latency_ms=data["latency_ms"], truncated=data["truncated"],
                      tokens=data["input_tokens"]+data["output_tokens"],
                      answer=data["response"], initial_cache=data["cache"]["type"])
        if label == "cache" and not data["truncated"]:
            with patch("backend.main.generate_with_fallback", side_effect=AssertionError("Cache miss blocked")):
                repeat = generate(req)
            report["repeat_verified"] = (repeat["cache"]["type"]=="exact" and
                                         repeat["execution"]["total_attempts"]==0 and
                                         repeat["response"]==data["response"])
        path.write_text(json.dumps(report, indent=2))
        print({k:v for k,v in report.items() if k!="answer"}, flush=True)
    print("Local rolling 24-hour usage", usage())


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--send",type=int,choices=range(1,6))
    args = parser.parse_args()
    if not args.send:
        print("Dry run. No network requests. Use --send 1 for math, --send 5 for all five.")
    else:
        os.environ["ENABLE_LIVE_MODELS"]="true"
        os.environ["GROQ_MAX_TOKENS"]="256"
        os.environ["GROQ_BASE_URL"]="https://api.groq.com/openai/v1"
        run(args.send, Path("data/probes"))
