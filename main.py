"""Start the private dashboard and API together."""
import os
import signal
import subprocess
import sys
import time
from pathlib import Path
from urllib.request import urlopen
from dotenv import load_dotenv

if __name__ == "__main__":
    def stop(signum, frame):
        raise KeyboardInterrupt

    signal.signal(signal.SIGTERM, stop)
    os.chdir(Path(__file__).resolve().parent)
    load_dotenv()
    os.environ["MODELROUTE_API_URL"] = "http://127.0.0.1:8000"
    children = []
    try:
        api = subprocess.Popen([sys.executable, "-m", "uvicorn", "backend.main:app"])
        children.append(api)
        for _ in range(120):
            if api.poll() is not None:
                raise SystemExit("API stopped. Check port 8000 and configuration.")
            try:
                with urlopen("http://127.0.0.1:8000/health", timeout=1):
                    break
            except OSError:
                time.sleep(.25)
        else:
            raise SystemExit("API startup timed out")
        ui_env = {k: v for k, v in os.environ.items() if not k.startswith("GROQ_")}
        children.append(subprocess.Popen([sys.executable, "-m", "streamlit", "run",
                                          "frontend/app.py"], env=ui_env))
        while all(child.poll() is None for child in children):
            time.sleep(.5)
        raise SystemExit("A service stopped. Check the terminal messages.")
    except KeyboardInterrupt:
        pass
    finally:
        for child in reversed(children):
            if child.poll() is None:
                child.terminate()
                try:
                    child.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    child.kill()
                    child.wait()
