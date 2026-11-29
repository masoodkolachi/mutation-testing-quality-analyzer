import json
import threading
import time
import urllib.request
import urllib.error
from http.server import ThreadingHTTPServer
from pathlib import Path
import pytest
from mutation_analyzer import ui

ROOT = Path(__file__).resolve().parents[2]


@pytest.fixture
def server():
    srv = ThreadingHTTPServer(("127.0.0.1", 0), ui.Handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    ui.STATE.update(status="idle", message="", summary="", out=None, done=0, total=0)
    yield f"http://127.0.0.1:{srv.server_address[1]}"
    srv.shutdown()


def _post(url, data):
    import urllib.parse
    req = urllib.request.Request(url + "/run", urllib.parse.urlencode(data).encode(), method="POST")
    return urllib.request.urlopen(req)


@pytest.mark.slow
def test_ui_runs_python_project(server, ev):
    """TC-S20 | FR-UI | Positive | The web interface runs an analysis and serves the dashboard
    Pre: UI server on a free port, sample Python project
    Input: POST /run with project, source, tests, operators=AOR
    Expected: status becomes done, summary mentions the score, /report/report.html is served
    """
    _post(server, {"project": str(ROOT / "sample_project"), "source": "shop", "tests": "tests",
                   "language": "auto", "operators": "AOR", "workers": "2"})
    for _ in range(120):
        s = json.load(urllib.request.urlopen(server + "/status"))
        if s["status"] != "running":
            break
        time.sleep(1)
    ev(f"status={s['status']} {s['message'][:80]}")
    assert s["status"] == "done" and "MUTATION SCORE" in s["summary"]
    assert b"<html" in urllib.request.urlopen(server + "/report/report.html").read()[:500].lower()


def test_ui_rejects_missing_folder(server, ev):
    """TC-S21 | FR-UI | Negative | A folder that does not exist is refused with a clear message
    Pre: UI server running
    Input: POST /run with a non-existent project path
    Expected: HTTP 400 and the message names the folder
    """
    with pytest.raises(urllib.error.HTTPError) as e:
        _post(server, {"project": "/no/such/folder", "source": "src", "tests": "tests"})
    msg = e.value.read().decode()
    ev(f"{e.value.code} {msg}")
    assert e.value.code == 400 and "/no/such/folder" in msg


def test_ui_home_page(server, ev):
    """TC-S22 | FR-UI | Positive | The home page loads with the form
    Pre: UI server running
    Input: GET /
    Expected: 200 and the page contains the project folder field
    """
    body = urllib.request.urlopen(server + "/").read().decode()
    ev(f"{len(body)} bytes")
    assert "Project folder" in body and "Run analysis" in body
