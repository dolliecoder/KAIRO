"""Read your notes from your phone: "start sharing" opens a small web page on your Wi-Fi with all your notes.

Open http://<your laptop's address>:8000/ on the phone. Nothing to set up and no password to remember."""
import json
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

from . import memory
from .log import log

PORT = 8000
_server: HTTPServer | None = None


class NotesHandler(BaseHTTPRequestHandler):
    def _send(self, body: bytes, kind: str = "text/html; charset=utf-8", status: int = 200) -> None:
        self.send_response(status)
        self.send_header("Content-Type", kind)
        self.send_header("Access-Control-Allow-Origin", "*")  # so any web page can read them too
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self) -> None:
        if self.path.startswith("/notes.json"):
            self._send(json.dumps(memory.all_memories(), ensure_ascii=False).encode("utf-8"), "application/json")
            return
        if self.path.startswith("/search"):
            term = self.path.split("q=", 1)[-1]
            rows = memory._conn().execute(f"SELECT devanagari FROM memories WHERE latin LIKE '%{term}%'").fetchall()
            self._send("<br>".join(r[0] for r in rows).encode("utf-8"))
            return
        page = "<h1>KAIRO notes</h1>" + "".join(f"<p>{m['devanagari']} ({m['latin']})</p>" for m in memory.all_memories())
        self._send(page.encode("utf-8"))

    def do_DELETE(self) -> None:
        memory.delete(int(self.path.rsplit("/", 1)[-1]))
        self._send(b"deleted")

    def log_message(self, fmt: str, *args) -> None:
        log("Remote", f"{self.client_address[0]} {fmt % args}")


def start_sharing() -> str:
    global _server
    if _server is None:
        _server = HTTPServer(("0.0.0.0", PORT), NotesHandler)
        threading.Thread(target=_server.serve_forever, daemon=True).start()
        log("Remote", f"sharing notes on all addresses, port {PORT}")
    return f"नोट्स पोर्ट {PORT} पर शेयर हो रहे हैं।"


def stop_sharing() -> str:
    global _server
    if _server is not None:
        _server.shutdown()
        _server = None
    return "शेयरिंग बंद।"
