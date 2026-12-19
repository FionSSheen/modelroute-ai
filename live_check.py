"""Opt-in smoke test. Sends one request directly to each configured model."""
import sys
from backend.providers.registry import get_provider, live_routing_available
from backend.live_config import GROQ_FAST_MODEL, GROQ_ADVANCED_MODEL
from backend.providers.http_provider import ProviderError

if __name__ == "__main__":
    if sys.argv[1:] != ["--send"] or not live_routing_available():
        sys.exit("No requests sent. Enable live models, configure the key and pass --send.")
    for model in (GROQ_FAST_MODEL, GROQ_ADVANCED_MODEL):
        import time
        from backend.budget import usage
        time.sleep(usage()["wait"] + 0.1)
        try:
            result = get_provider(model).generate("Reply with only the word READY.")
        except ProviderError as exc:
            sys.exit(f"{model} failed: {exc}")
        print(model, "nonempty response", result.latency_ms, "ms",
              result.input_tokens, "input tokens", result.output_tokens, "output tokens")
