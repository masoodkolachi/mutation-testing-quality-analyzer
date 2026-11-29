"""Small local web interface: choose a project, press Run, read the dashboard.

    python -m mutation_analyzer ui
Runs only on this computer (127.0.0.1). Uses the same engine as the command line.
"""
from __future__ import annotations

import html
import json
import shlex
import tempfile
import threading
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

from .report import write_reports, text_summary
from .runner import AnalyzerError, analyze

STATE = {"status": "idle", "message": "", "summary": "", "out": None, "done": 0, "total": 0}
LOCK = threading.Lock()
PAGE = """<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Mutation Testing Quality Analyzer</title>
<style>
:root{--bg:#f6f7f9;--card:#fff;--ink:#1c2430;--mut:#5d6877;--line:#dde2ea;--acc:#2457d6}
@media(prefers-color-scheme:dark){:root{--bg:#12161c;--card:#1a2029;--ink:#e8ecf2;--mut:#9aa6b6;--line:#2b3441;--acc:#6b95ff}}
body{margin:0;background:var(--bg);color:var(--ink);font:15px/1.5 system-ui,Segoe UI,sans-serif}
main{max-width:720px;margin:0 auto;padding:24px 16px}
h1{font-size:22px;margin:0 0 4px}p.s{color:var(--mut);margin:0 0 20px}
form,.box{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:18px;margin-bottom:16px}
label{display:block;font-weight:600;margin:12px 0 4px}small{color:var(--mut);font-weight:400}
input,select{width:100%;box-sizing:border-box;padding:9px;border:1px solid var(--line);border-radius:7px;background:var(--bg);color:var(--ink);font:inherit}
.row{display:grid;grid-template-columns:1fr 1fr;gap:12px}@media(max-width:560px){.row{grid-template-columns:1fr}}
button{margin-top:16px;padding:10px 18px;border:0;border-radius:7px;background:var(--acc);color:#fff;font:inherit;font-weight:600;cursor:pointer}
button:disabled{opacity:.5}pre{white-space:pre-wrap;font-size:13px;background:var(--bg);padding:12px;border-radius:7px;overflow:auto}
.bar{height:8px;background:var(--line);border-radius:4px;overflow:hidden}.bar i{display:block;height:100%;background:var(--acc);width:0}
a.btn{display:inline-block;margin-top:8px;color:var(--acc);font-weight:600}
</style><main>
<h1>Mutation Testing Quality Analyzer</h1><p class="s">Python (pytest) and Java (JUnit via PIT). Runs on this computer only.</p>
<form id="f">
<label>Project folder <small>full path, e.g. G:\\student-gradebook</small></label><input name="project" required>
<div class="row"><div><label>Language</label><select name="language"><option value="auto">Auto-detect</option><option value="python">Python</option><option value="java">Java</option></select></div>
<div><label>Workers <small>parallel runs</small></label><input name="workers" type="number" min="1" value="2"></div></div>
<div class="row"><div><label>Source folder <small>relative to project</small></label><input name="source" value="src" required></div>
<div><label>Tests folder</label><input name="tests" value="tests" required></div></div>
<div class="row"><div><label>Python operators <small>optional, e.g. AOR ROR</small></label><input name="operators"></div>
<div><label>Java PIT mutators <small>optional, e.g. MATH</small></label><input name="pit" value="DEFAULTS"></div></div>
<label>Maximum mutants <small>optional, runs a random sample</small></label><input name="max" type="number" min="1">
<label>Extra pytest arguments <small>optional</small></label><input name="pytest_args" placeholder="-k fast">
<label><input type="checkbox" name="no_addopts" style="width:auto"> Ignore addopts in pytest.ini (use if it contains --cov)</label>
<button id="go">Run analysis</button></form>
<div class="box" id="st" hidden><b id="msg"></b><div class="bar" style="margin:10px 0"><i id="pb"></i></div><pre id="out" hidden></pre><a id="rep" class="btn" href="/report/report.html" target="_blank" hidden>Open full dashboard</a></div>
</main><script>
const f=document.getElementById('f'),st=document.getElementById('st');
f.onsubmit=async e=>{e.preventDefault();document.getElementById('go').disabled=true;
 const r=await fetch('/run',{method:'POST',body:new URLSearchParams(new FormData(f))});
 if(!r.ok){alert(await r.text());document.getElementById('go').disabled=false;return}poll()};
async function poll(){const s=await (await fetch('/status')).json();st.hidden=false;
 document.getElementById('msg').textContent=s.status==='running'?'Running... '+(s.total?s.done+' / '+s.total+' mutants':'preparing (Java runs can take several minutes)'):s.status==='done'?'Finished':s.status==='error'?'Could not finish':'Idle';
 document.getElementById('pb').style.width=(s.total?100*s.done/s.total:s.status==='done'?100:5)+'%';
 const o=document.getElementById('out');o.hidden=!(s.summary||s.message);o.textContent=s.message||s.summary;
 document.getElementById('rep').hidden=s.status!=='done';
 if(s.status==='running')setTimeout(poll,1000);else document.getElementById('go').disabled=false}
fetch('/status').then(r=>r.json()).then(s=>{if(s.status==='running'){document.getElementById('go').disabled=true;poll()}});
</script></html>"""


def _job(form: dict) -> None:
    def g(k, d=""):
        return (form.get(k, [d])[0] or d).strip()
    try:
        project = Path(g("project"))
        source, tests = shlex.split(g("source"), posix=False), shlex.split(g("tests"), posix=False)
        lang = g("language", "auto")
        if lang == "auto":
            src0 = project / source[0]
            is_java = (project / "pom.xml").is_file() or (
                src0.is_dir() and any(src0.rglob("*.java")) and not any(src0.rglob("*.py")))
            lang = "java" if is_java else "python"
        maxm = int(g("max")) if g("max") else None
        workers = int(g("workers", "2") or 2)

        def progress(done, total, m):
            with LOCK:
                STATE.update(done=done, total=total)

        if lang == "java":
            from .java_pit import analyze_java, PIT_VERSION
            result = analyze_java(project, source, tests, workers=workers, max_mutants=maxm,
                                  pit_mutators=g("pit", "DEFAULTS"), pit_version=PIT_VERSION)
        else:
            extra = shlex.split(g("pytest_args"))
            if form.get("no_addopts"):
                extra = ["-o", "addopts="] + extra
            ops = g("operators").replace(",", " ").split() or None
            result = analyze(project, source, tests, operators=ops, workers=workers, max_mutants=maxm,
                             pytest_args=extra or None, progress=progress)
        out = Path(tempfile.mkdtemp(prefix="mtqa_ui_"))
        data = write_reports(result, out)
        with LOCK:
            STATE.update(status="done", summary=text_summary(data), message="", out=str(out))
    except AnalyzerError as e:
        with LOCK:
            STATE.update(status="error", message=str(e))
    except Exception as e:  # keep the UI alive and show the reason
        with LOCK:
            STATE.update(status="error", message=f"{type(e).__name__}: {e}")


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def _send(self, code, body, ctype="text/html; charset=utf-8"):
        data = body if isinstance(body, bytes) else body.encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        path = urlparse(self.path).path
        if path == "/":
            return self._send(200, PAGE)
        if path == "/status":
            with LOCK:
                return self._send(200, json.dumps(STATE), "application/json")
        if path.startswith("/report/"):
            with LOCK:
                out = STATE["out"]
            name = Path(path[len("/report/"):]).name
            f = Path(out) / name if out else None
            if f and f.is_file():
                ctype = "application/json" if name.endswith(".json") else "text/html; charset=utf-8"
                return self._send(200, f.read_bytes(), ctype)
        self._send(404, "Not found", "text/plain")

    def do_POST(self):
        if urlparse(self.path).path != "/run":
            return self._send(404, "Not found", "text/plain")
        form = parse_qs(self.rfile.read(int(self.headers.get("Content-Length", 0))).decode("utf-8"))
        project = (form.get("project", [""])[0]).strip()
        if not project or not Path(project).is_dir():
            return self._send(400, f"Project folder not found: {project or '(empty)'}", "text/plain")
        with LOCK:
            if STATE["status"] == "running":
                return self._send(409, "An analysis is already running.", "text/plain")
            STATE.update(status="running", message="", summary="", out=None, done=0, total=0)
        threading.Thread(target=_job, args=(form,), daemon=True).start()
        self._send(200, "started", "text/plain")


def serve(port: int = 8765, open_browser: bool = True) -> None:
    srv = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    url = f"http://127.0.0.1:{port}/"
    print(f"Analyzer UI running at {url}  (press Ctrl+C to stop)")
    if open_browser:
        threading.Timer(0.8, lambda: webbrowser.open(url)).start()
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        srv.server_close()
