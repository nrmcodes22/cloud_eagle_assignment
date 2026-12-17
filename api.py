"""Dependency-free HTTP API for testing the CloudEagle Integration Studio.

Run with::

    python api.py
"""

from __future__ import annotations

import json
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any

from core.code_generator import generate_client
from core.doc_extractor import CALENDLY_URL, ExtractedDocs, extract_docs
from core.sandbox_runner import run_mock_sandbox
from core.security_scanner import static_security_scan

DOCS_HTML = """<!doctype html>
<html lang="en">
<head><meta charset="utf-8"><title>CloudEagle Test API</title>
<style>body{font:16px system-ui;max-width:900px;margin:40px auto;padding:0 20px;color:#142322}code,pre{background:#f1f5f4;padding:3px 6px;border-radius:4px}pre{padding:14px;overflow:auto}li{margin:12px 0}.method{color:#087f5b;font-weight:700}</style>
</head><body><h1>CloudEagle Test API</h1><p>Local API for testing the Integration Builder.</p>
<ul><li><span class="method">GET</span> <code>/health</code> — API status</li>
<li><span class="method">POST</span> <code>/api/v1/integrations/generate</code> — generate a read-only client</li>
<li><span class="method">POST</span> <code>/api/v1/security/scan</code> — scan Python source</li>
<li><span class="method">POST</span> <code>/api/v1/sandbox/run</code> — run the mock sandbox</li></ul>
<h2>Example request</h2><pre>Invoke-RestMethod -Uri http://localhost:8000/api/v1/sandbox/run `
  -Method Post -ContentType 'application/json' `
  -Body '{"simulate_429":true}'</pre>
</body></html>"""


def process_request(path: str, body: dict[str, Any] | None = None) -> tuple[int, dict[str, Any]]:
    """Process an API request and return ``(status_code, JSON payload)``."""
    body = body or {}
    if path == "/health":
        return 200, {"status": "ok", "service": "cloudEagle-integration-builder"}
    if path == "/api/v1/sandbox/run":
        return 200, run_mock_sandbox(bool(body.get("simulate_429", True)))
    if path == "/api/v1/security/scan":
        source = body.get("source")
        if not isinstance(source, str) or not source.strip():
            return 400, {"detail": "source must be a non-empty string"}
        result = static_security_scan(source)
        return 200, {"passed": result.passed, "violations": result.violations}
    if path == "/api/v1/integrations/generate":
        app_name = str(body.get("app_name", "Calendly"))
        base_url = str(body.get("base_url", "https://api.calendly.com"))
        docs_url = str(body.get("docs_url", CALENDLY_URL))
        try:
            docs = extract_docs(docs_url)
        except Exception as exc:
            if "calendly" not in docs_url.lower():
                return 502, {"detail": f"Unable to extract API docs: {exc}"}
            docs = ExtractedDocs(docs_url, "Calendly API Documentation (offline)", "Calendly REST API v2; read-only users and scheduled events endpoints.", "Offline Calendly summary")
        source = generate_client(app_name, base_url, docs, str(body.get("mode", "Built-in Template (Demo Mode)")), body.get("api_key"))
        return 200, {"app_name": app_name, "docs_source": docs.source, "source": source}
    return 404, {"detail": "Not found"}


class ApiHandler(BaseHTTPRequestHandler):
    def _send_json(self, status: int, payload: dict[str, Any]) -> None:
        data = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self) -> None:  # noqa: N802
        if self.path == "/docs":
            data = DOCS_HTML.encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)
            return
        status, payload = process_request(self.path)
        self._send_json(status, payload)

    def do_POST(self) -> None:  # noqa: N802
        try:
            length = int(self.headers.get("Content-Length", "0"))
            body = json.loads(self.rfile.read(length) or b"{}")
            if not isinstance(body, dict):
                raise ValueError("JSON body must be an object")
        except (ValueError, json.JSONDecodeError) as exc:
            self._send_json(400, {"detail": str(exc)})
            return
        status, payload = process_request(self.path, body)
        self._send_json(status, payload)

    def log_message(self, format: str, *args: object) -> None:
        return


if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8000
    server = ThreadingHTTPServer(("127.0.0.1", port), ApiHandler)
    print(f"CloudEagle test API listening on http://localhost:{port}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
