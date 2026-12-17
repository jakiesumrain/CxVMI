"""Local HTTP adapter. The browser calls the same model as the terminal."""

from base64 import b64encode
from dataclasses import asdict
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
from threading import Thread
from urllib.parse import quote
import webbrowser

from .simulation import DEFAULT_RUN, Config, simulate_browser_request


ASSETS = Path(__file__).with_name("static")
GUIDE = "cxvmi-simulation-guide.html"
REFERENCE_RUN = "cxvmi-simulation-reference-run.json"
VIEWER = "cxvmi-interactive.html"
FILES = {
    "/": ("index.html", "text/html; charset=utf-8"),
    f"/{VIEWER}": ("index.html", "text/html; charset=utf-8"),
    f"/{GUIDE}": (GUIDE, "text/html; charset=utf-8"),
    f"/{REFERENCE_RUN}": (REFERENCE_RUN, "application/json"),
    "/style.css": ("style.css", "text/css; charset=utf-8"),
    "/viewer.js": ("viewer.js", "text/javascript; charset=utf-8"),
}
PYODIDE_FILES = (
    "pyodide.js", "pyodide.asm.js", "pyodide.asm.wasm", "python_stdlib.zip", "pyodide-lock.json"
)


def json_script(element_id: str, value: object) -> str:
    data = json.dumps(value, allow_nan=False).replace("<", "\\u003c")
    return f'<script type="application/json" id="{element_id}">{data}</script>'


def write_snapshot(result_path: Path, output_path: Path, runtime_dir: Path | None = None) -> None:
    if output_path.name.lower() in {GUIDE, REFERENCE_RUN}:
        raise ValueError("Choose an output name that differs from the guide and reference-run filenames.")
    result = json.loads(result_path.read_text(encoding="utf-8"))
    if not isinstance(result, dict) or not {"config", "results", "seed"} <= result.keys():
        raise ValueError("Expected a JSON result from the simulate command.")
    template = (ASSETS / "index.html").read_text(encoding="utf-8")
    stylesheet = (ASSETS / "style.css").read_text(encoding="utf-8")
    script = (ASSETS / "viewer.js").read_text(encoding="utf-8")
    html = template.replace('<link rel="stylesheet" href="/style.css">', f"<style>{stylesheet}</style>")
    html = html.replace('<script defer src="/viewer.js"></script>', "")
    worker = (ASSETS / "python-worker.js").read_text(encoding="utf-8")
    source = (ASSETS.parent / "simulation.py").read_text(encoding="utf-8")
    embedded = (
        json_script("recorded-run", result)
        + json_script("viewer-defaults", {"config": asdict(Config()), **DEFAULT_RUN})
        + json_script("python-source", source)
        + json_script("python-worker", worker)
    )
    if runtime_dir is not None:
        assets = {name: b64encode((runtime_dir / name).read_bytes()).decode("ascii")
                  for name in PYODIDE_FILES}
        assets["license"] = (runtime_dir / "LICENSE").read_text(encoding="utf-8")
        embedded += json_script("python-runtime", assets)
    html = html.replace(
        "</body>", f"{embedded}<script>{script}</script></body>",
    )
    guide = output_path.with_name(GUIDE)
    if not guide.exists():
        guide_html = (ASSETS / GUIDE).read_text(encoding="utf-8")
        guide.write_text(
            guide_html.replace(f'href="{VIEWER}"', f'href="{quote(output_path.name)}"'),
            encoding="utf-8",
        )
    reference = output_path.with_name(REFERENCE_RUN)
    if not reference.exists():
        reference.write_bytes((ASSETS / REFERENCE_RUN).read_bytes())
    output_path.write_text(html, encoding="utf-8")


class ViewerHandler(BaseHTTPRequestHandler):
    def send_bytes(self, status: int, body: bytes, kind: str) -> None:
        self.send_response(status)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def send_json(self, status: int, value: dict) -> None:
        self.send_bytes(status, json.dumps(value, allow_nan=False).encode(), "application/json")

    def do_GET(self) -> None:
        if self.path == "/api/defaults":
            self.send_json(200, {"config": asdict(Config()), **DEFAULT_RUN})
        elif self.path in FILES:
            name, kind = FILES[self.path]
            self.send_bytes(200, (ASSETS / name).read_bytes(), kind)
        else:
            self.send_error(404)

    def do_POST(self) -> None:
        if self.path != "/api/simulate":
            self.send_error(404)
            return
        if self.headers.get_content_type() != "application/json":
            self.send_error(415)
            return
        try:
            size = int(self.headers["Content-Length"])
            if not 0 < size <= 16_384:
                raise ValueError("Invalid request size.")
            result = simulate_browser_request(json.loads(self.rfile.read(size)))
        except (KeyError, TypeError, ValueError, OverflowError) as exc:
            self.send_json(400, {"error": str(exc)})
            return
        self.send_json(200, result)


def _open_viewer(url: str) -> None:
    try:
        if webbrowser.open_new_tab(url):
            return
    except (OSError, webbrowser.Error):
        pass
    print(f"Could not open the default browser. Open {url} manually.", flush=True)


def serve(port: int, *, open_browser: bool = True) -> None:
    with ThreadingHTTPServer(("127.0.0.1", port), ViewerHandler) as server:
        url = f"http://127.0.0.1:{server.server_port}"
        print(f"CxVMI viewer at {url}", flush=True)
        try:
            if open_browser:
                Thread(target=_open_viewer, args=(url,), daemon=True).start()
            server.serve_forever()
        except KeyboardInterrupt:
            pass
