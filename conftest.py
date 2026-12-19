"""Keep tests offline even when the developer has a live .env."""
import os

os.environ["ENABLE_LIVE_MODELS"] = "false"
os.environ["MODELROUTE_API_KEY"] = ""
os.environ["GROQ_API_KEY"] = ""
for tier in ("FAST", "ADVANCED"):
    for direction in ("INPUT", "OUTPUT"):
        os.environ[f"GROQ_{tier}_{direction}_USD_PER_M"] = ""
