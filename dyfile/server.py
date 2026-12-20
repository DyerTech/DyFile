from __future__ import annotations

import hmac
import json
import os
import re
import secrets
import shutil
import threading
import tempfile
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from mimetypes import guess_type
from pathlib import Path
from urllib.parse import parse_qs, quote, unquote, urlsplit

from .core import export_asset, import_file, list_assets, status, verify_audit

UI_ROOT = Path(__file__).resolve().parent.parent / "ui"
STATIC_FILES = {
    "/": "index.html",
    "/index.html": "index.html",
    "/app.js": "app.js",
    "/styles.css": "styles.css",
    "/manifest.webmanifest": "manifest.webmanifest",
}
class BoundedLocalHTTPServer(ThreadingHTTPServer):
    """Bound local request concurrency so a local client cannot spawn unbounded threads."""
    daemon_threads = True
    request_queue_size = 32

    def __init__(self, server_address, handler_class):
        self._request_slots = threading.BoundedSemaphore(16)
        super().__init__(server_address, handler_class)

    def process_request(self, request, client_address):
        if not self._request_slots.acquire(blocking=False):
            self.shutdown_request(request)
            return
        try:
            super().process_request(request, client_address)
        except Exception:
            self._request_slots.release()
            raise

    def process_request_thread(self, request, client_address):
        try:
            super().process_request_thread(request, client_address)
        finally:
            self._request_slots.release()


MAX_UPLOAD_BYTES = 256 * 1024 * 1024
MIN_FREE_BYTES = 256 * 1024 * 1024
ASSET_ID_RE = re.compile(r"^[0-9a-f]{32}$")


def _safe_filename(value: str) -> str:
    name = unquote(value)
    if (not name or len(name) > 255 or name in {".", ".."} or
            any(ord(ch) < 32 or ord(ch) == 127 for ch in name) or
            "/" in name or "\\\\" in name or "\x00" in name):
        raise ValueError("A safe filename is required.")
    return name


def create_server(vault: str | Path, password: str, host: str = "127.0.0.1", port: int = 8741):
    """Create a loopback-only authenticated local file service.

    The process-scoped bearer credential is returned out-of-band. The service
    is single-library and must not be exposed to a network or reverse proxy.
    """
    if host != "127.0.0.1":
        raise ValueError("DyFile local service may bind only to 127.0.0.1.")
    if not isinstance(port, int) or not 0 <= port <= 65535:
        raise ValueError("Port must be between 0 and 65535.")
    library = Path(vault).expanduser().resolve()
    status(library, password)
    bearer = secrets.token_urlsafe(32)
    staging = library / ".staging"
    staging.mkdir(mode=0o700, exist_ok=True)

    class Handler(BaseHTTPRequestHandler):
        server_version = "DyFileLocal/2"
        sys_version = ""

        def setup(self):
            super().setup()
            self.connection.settimeout(30)

        def log_message(self, fmt, *args):
            return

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
            self.send_header("Referrer-Policy", "no-referrer")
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

        def _same_origin(self):
            origin = self.headers.get("Origin")
            expected = f"http://127.0.0.1:{self.server.server_port}"
            if origin is not None and origin != expected:
                self._json(403, {"error": "origin_rejected"})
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

        def _read_upload(self):
            raw_name = self.headers.get("X-DyFile-Filename", "")
            try:
                filename = _safe_filename(raw_name)
            except ValueError:
                self._json(400, {"error": "invalid_filename"})
                return None
            if self.headers.get("Content-Type", "").split(";", 1)[0].strip().lower() != "application/octet-stream":
                self._json(415, {"error": "unsupported_media_type"})
                return None
            if self.headers.get("Transfer-Encoding"):
                self._json(411, {"error": "content_length_required"})
                return None
            raw_length = self.headers.get("Content-Length")
            try:
                length = int(raw_length) if raw_length is not None else -1
            except ValueError:
                length = -1
            if length < 0:
                self._json(411, {"error": "content_length_required"})
                return None
            if length > MAX_UPLOAD_BYTES:
                self._json(413, {"error": "upload_too_large", "maximum_bytes": MAX_UPLOAD_BYTES})
                return None
            if shutil.disk_usage(library).free < length + MIN_FREE_BYTES:
                self._json(507, {"error": "insufficient_storage"})
                return None
            return filename, length

        def do_GET(self):
            if not self._headers_safe():
                return
            parsed = urlsplit(self.path)
            if parsed.path in STATIC_FILES:
                self._static(parsed.path)
                return
            if parsed.path == "/health":
                self._json(200, {"service": "dyfile-local", "state": "ready", "api_version": 2})
                return
            if not parsed.path.startswith("/v1/"):
                self._json(404, {"error": "not_found"})
                return
            if not self._authorized():
                return
            try:
                if parsed.path == "/v1/assets":
                    if len(parsed.query) > 1024:
                        self._json(414, {"error": "request_target_too_long"})
                        return
                    params = parse_qs(parsed.query, keep_blank_values=False, strict_parsing=False)
                    query = params.get("q", [""])[0]
                    if len(query) > 256:
                        self._json(400, {"error": "query_too_long"})
                        return
                    assets = list_assets(library, password, query or None, limit=501)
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
                elif parsed.path.startswith("/v1/assets/") and parsed.path.endswith("/export"):
                    asset_id = parsed.path[len("/v1/assets/"):-len("/export")].strip("/")
                    if not ASSET_ID_RE.fullmatch(asset_id):
                        self._json(404, {"error": "not_found"})
                        return
                    assets = list_assets(library, password, limit=5000)
                    asset = next((item for item in assets if item.asset_id == asset_id), None)
                    if asset is None:
                        self._json(404, {"error": "asset_not_found"})
                        return
                    with tempfile.TemporaryDirectory(prefix="export-", dir=staging) as temp:
                        target = Path(temp) / "verified-export"
                        export_asset(library, asset_id, target, password)
                        self.send_response(200)
                        self.send_header("Content-Type", guess_type(asset.name)[0] or "application/octet-stream")
                        self.send_header("Content-Length", str(target.stat().st_size))
                        self.send_header("Content-Disposition", "attachment; filename*=UTF-8''" + quote(asset.name, safe=""))
                        self.send_header("Cache-Control", "no-store")
                        self.send_header("X-Content-Type-Options", "nosniff")
                        self.end_headers()
                        with target.open("rb") as stream:
                            shutil.copyfileobj(stream, self.wfile, length=1024 * 1024)
                else:
                    self._json(404, {"error": "not_found"})
            except Exception:
                self._json(500, {"error": "service_error", "message": "The local operation could not be completed."})

        def do_POST(self):
            if not self._headers_safe():
                return
            parsed = urlsplit(self.path)
            if parsed.path != "/v1/import":
                self._json(405, {"error": "method_not_allowed"})
                return
            if not self._authorized() or not self._same_origin():
                return
            upload = self._read_upload()
            if upload is None:
                return
            filename, length = upload
            try:
                with tempfile.TemporaryDirectory(prefix="import-", dir=staging) as temp:
                    target = Path(temp) / filename
                    remaining = length
                    with target.open("xb") as out:
                        while remaining:
                            block = self.rfile.read(min(1024 * 1024, remaining))
                            if not block:
                                raise ConnectionError("Upload ended before Content-Length bytes arrived.")
                            out.write(block)
                            remaining -= len(block)
                        out.flush()
                        os.fsync(out.fileno())
                    asset = import_file(library, target, password)
                self._json(201, {"asset_id": asset.asset_id, "object_id": asset.object_id,
                                 "name": asset.name, "size": asset.size, "imported_at": asset.imported_at,
                                 "source_policy": "copy-only"})
            except (ConnectionError, OSError):
                self._json(400, {"error": "upload_incomplete"})
            except Exception:
                self._json(500, {"error": "import_failed", "message": "The file was not committed to the library."})

        def do_PUT(self):
            self._json(405, {"error": "method_not_allowed"})

        def do_DELETE(self):
            self._json(405, {"error": "method_not_allowed"})

    httpd = BoundedLocalHTTPServer((host, port), Handler)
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
