from __future__ import annotations

import json
import secrets
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from mimetypes import guess_type
from pathlib import Path
from urllib.parse import parse_qs, urlsplit
import hmac

from .core import list_assets, status, verify_audit

UI_ROOT = Path(__file__).resolve().parent.parent / "ui"
STATIC_FILES = {
    "/": "index.html",
    "/index.html": "index.html",
    "/app.js": "app.js",
    "/styles.css": "styles.css",
    "/manifest.webmanifest": "manifest.webmanifest",
}


def create_server(vault: str | Path, password: str, host: str = "127.0.0.1", port: int = 8741):
    """Create a loopback-only, read-only local library API.

    A fresh 256-bit bearer credential is generated for this process. It is
    returned to the caller and must be delivered to the local UI out-of-band.
    The credential is never accepted in a URL or logged by this module.
    """
    if host != "127.0.0.1":
        raise ValueError("DyFile local service may bind only to 127.0.0.1.")
    if not isinstance(port, int) or not 0 <= port <= 65535:
        raise ValueError("Port must be between 0 and 65535.")
    library = Path(vault).expanduser().resolve()
    status(library, password)  # Authenticate before opening a listener.
    bearer = secrets.token_urlsafe(32)

    class Handler(BaseHTTPRequestHandler):
        server_version = "DyFileLocal/1"
        sys_version = ""

        def log_message(self, fmt, *args):
            # Avoid logging request targets, query strings, or credentials.
            print(f"DyFile local service: {self.address_string()} {fmt % args}", flush=True)

        def _headers_safe(self):
            expected = f"127.0.0.1:{self.server.server_port}"
            if self.headers.get("Host", "") != expected:
                self._json(421, {"error": "invalid_host"})
                return False
            return True

        def _json(self, code: int, payload: dict | list):
            body = json.dumps(payload, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
            self.send_response(code)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Content-Security-Policy", "default-src 'none'; frame-ancestors 'none'")
            self.end_headers()
            self.wfile.write(body)

        def _authorized(self):
            value = self.headers.get("Authorization", "")
            prefix = "Bearer "
            supplied = value[len(prefix):] if value.startswith(prefix) else ""
            if not supplied or not hmac.compare_digest(supplied, bearer):
                self._json(401, {"error": "unauthorized", "message": "A valid local service token is required."})
                return False
            return True

        def _static(self, path: str):
            name = STATIC_FILES.get(path)
            if not name:
                self._json(404, {"error": "not_found"})
                return
            target = (UI_ROOT / name).resolve()
            if target.parent != UI_ROOT.resolve() or not target.is_file():
                self._json(404, {"error": "not_found"})
                return
            body = target.read_bytes()
            content_type = guess_type(target.name)[0] or "application/octet-stream"
            if target.suffix == ".webmanifest":
                content_type = "application/manifest+json"
            self.send_response(200)
            self.send_header("Content-Type", f"{content_type}; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-cache")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Referrer-Policy", "no-referrer")
            self.send_header("Content-Security-Policy", "default-src 'self'; script-src 'self'; style-src 'self'; connect-src 'self'; img-src 'self' data:; object-src 'none'; base-uri 'none'; frame-ancestors 'none'")
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):
            if not self._headers_safe():
                return
            parsed = urlsplit(self.path)
            if parsed.path in STATIC_FILES:
                self._static(parsed.path)
                return
            if parsed.path == "/health":
                self._json(200, {"service": "dyfile-local", "state": "ready", "api_version": 1})
                return
            if not parsed.path.startswith("/v1/"):
                self._json(404, {"error": "not_found"})
                return
            if not self._authorized():
                return
            try:
                if parsed.path == "/v1/assets":
                    params = parse_qs(parsed.query, keep_blank_values=False, strict_parsing=False)
                    query = params.get("q", [""])[0]
                    if len(query) > 256:
                        self._json(400, {"error": "query_too_long"})
                        return
                    assets = list_assets(library, password, query or None)
                    self._json(200, {
                        "items": [
                            {"asset_id": a.asset_id, "object_id": a.object_id, "name": a.name,
                             "size": a.size, "imported_at": a.imported_at}
                            for a in assets[:500]
                        ],
                        "count": min(len(assets), 500),
                        "truncated": len(assets) > 500,
                    })
                elif parsed.path == "/v1/status":
                    self._json(200, status(library, password))
                elif parsed.path == "/v1/audit/verify":
                    valid, checked = verify_audit(library, password)
                    self._json(200, {"valid": valid, "events_checked": checked})
                else:
                    self._json(404, {"error": "not_found"})
            except Exception:
                # Do not disclose paths, SQL details, or cryptographic internals.
                self._json(500, {"error": "service_error", "message": "The local operation could not be completed."})

        def do_POST(self):
            if not self._headers_safe():
                return
            self._json(405, {"error": "method_not_allowed"})

        def do_PUT(self):
            self.do_POST()

        def do_DELETE(self):
            self.do_POST()

    httpd = ThreadingHTTPServer((host, port), Handler)
    httpd.daemon_threads = True
    httpd.dyfile_token = bearer
    return httpd, bearer


def serve(vault: str | Path, password: str, port: int = 8741):
    httpd, token = create_server(vault, password, port=port)
    print(f"DyFile local service listening at http://127.0.0.1:{httpd.server_port}", flush=True)
    print(f"One-time UI token: {token}", flush=True)
    print("Keep this token private. Stop the service to revoke it.", flush=True)
    try:
        httpd.serve_forever(poll_interval=0.25)
    except KeyboardInterrupt:
        pass
    finally:
        httpd.shutdown()
        httpd.server_close()
