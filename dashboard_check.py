"""Exercise Streamlit against a private, temporary mock backend."""
import os
import secrets
import socket
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from urllib.request import urlopen
from streamlit.testing.v1 import AppTest


def exercise():
    app = AppTest.from_file("frontend/app.py", default_timeout=20).run()

    def check():
        assert not app.exception and not app.error, [e.value for e in app.error]

    check()
    app.radio[0].set_value("AI Playground").run()
    check()
    app.text_area[0].set_value("Design a distributed AI architecture")
    app.button[0].click().run()
    check()
    assert any("mock-advanced" in x.value for x in app.subheader)
    app.checkbox[0].check()
    for expected in ("miss", "exact"):
        app.button[1].click().run()
        check()
        result = app.session_state["generation_result"]
        assert result["cache"]["type"] == expected and result["mode"] == "mock"
        print("Cache", expected, "OK")
    for page in app.radio[0].options:
        app.radio[0].set_value(page).run()
        check()
        print(page, "OK")


if __name__ == "__main__":
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = str(sock.getsockname()[1])
    with tempfile.TemporaryDirectory() as tmp:
        url = "http://127.0.0.1:" + port
        os.environ.update(MODELROUTE_DB_PATH=str(Path(tmp) / "demo.db"),
                          MODELROUTE_API_URL=url, MODELROUTE_API_KEY=secrets.token_hex(20),
                          ENABLE_LIVE_MODELS="false", PYTHON_DOTENV_DISABLED="1")
        api = subprocess.Popen([sys.executable, "-m", "uvicorn", "backend.main:app",
                                "--port", port, "--log-level", "warning"])
        try:
            for _ in range(120):
                if api.poll() is not None:
                    sys.exit("Temporary API exited")
                try:
                    with urlopen(url + "/health", timeout=1):
                        break
                except OSError:
                    time.sleep(.25)
            else:
                sys.exit("Temporary API timed out")
            exercise()
        finally:
            api.terminate()
            api.wait(timeout=10)
