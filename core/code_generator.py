"""Client code generation using providers or a deterministic Demo Mode template."""

from __future__ import annotations

import json
import os
import urllib.request
from typing import Any

from .doc_extractor import ExtractedDocs


DEMO_TEMPLATE = '''"""Read-only generated client for {app_name}."""
import logging
import os
import time
from typing import Any, Iterator

import requests


class RedactingFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        message = super().format(record)
        for secret_name in ("API_TOKEN", "CLIENT_SECRET", "ACCESS_TOKEN"):
            secret = os.getenv(secret_name)
            if secret:
                message = message.replace(secret, "***REDACTED***")
        return message


class {class_name}Client:
    """Minimal read-only API client with safe authentication and retries."""
    def __init__(self, base_url: str = "{base_url}", api_token: str | None = None) -> None:
        self.base_url = base_url.rstrip("/")
        self.api_token = api_token or os.getenv("API_TOKEN")
        if not self.api_token:
            raise ValueError("Set API_TOKEN in the environment; tokens are never accepted as literals.")
        self.session = requests.Session()
        self.session.headers.update({{"Authorization": f"Bearer {{self.api_token}}", "Accept": "application/json"}})

    def _get(self, path: str, params: dict[str, Any] | None = None) -> dict[str, Any]:
        """Perform GET only, retrying 429 and transient 5xx responses."""
        for attempt in range(4):
            response = self.session.get(f"{{self.base_url}}{{path}}", params=params, timeout=20)
            if response.status_code == 429 or 500 <= response.status_code < 600:
                retry_after = response.headers.get("Retry-After")
                delay = float(retry_after) if retry_after and retry_after.isdigit() else 2 ** attempt
                if attempt == 3:
                    response.raise_for_status()
                time.sleep(delay)
                continue
            response.raise_for_status()
            return response.json()
        raise RuntimeError("GET retry budget exhausted")

    def _pages(self, path: str, params: dict[str, Any] | None = None) -> Iterator[dict[str, Any]]:
        query = dict(params or {{}})
        while True:
            payload = self._get(path, query)
            for item in payload.get("collection", payload.get("data", [])):
                yield item
            next_page_token = payload.get("pagination", {{}}).get("next_page_token")
            if not next_page_token:
                break
            query["page_token"] = next_page_token

    def fetch_users(self) -> Iterator[dict[str, Any]]:
        return self._pages("/users")

    def fetch_usage_events(self) -> Iterator[dict[str, Any]]:
        return self._pages("/usage_events")
'''


def _class_name(app_name: str) -> str:
    return "".join(part.capitalize() for part in app_name.replace("-", " ").split()) or "SaaS"


def _provider_prompt(app_name: str, base_url: str, docs: str) -> str:
    return f"Generate only valid Python source for a read-only {app_name} client. Base URL: {base_url}. Include env-var API_TOKEN auth, RedactingFormatter, GET-only retry/backoff for 429/5xx, cursor pagination, fetch_users and fetch_usage_events. Documentation: {docs[:12000]}"


def _call_provider(mode: str, api_key: str, prompt: str) -> str:
    if mode.startswith("OpenAI"):
        body = {"model": "gpt-4o", "messages": [{"role": "user", "content": prompt}], "temperature": 0}
        request = urllib.request.Request("https://api.openai.com/v1/chat/completions", data=json.dumps(body).encode(), headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"})
        with urllib.request.urlopen(request, timeout=45) as response:
            return json.loads(response.read())["choices"][0]["message"]["content"]
    body = {"model": "claude-5-6-sonnet-20250219", "max_tokens": 6000, "messages": [{"role": "user", "content": prompt}]}
    request = urllib.request.Request("https://api.anthropic.com/v1/messages", data=json.dumps(body).encode(), headers={"x-api-key": api_key, "anthropic-version": "2023-06-01", "Content-Type": "application/json"})
    with urllib.request.urlopen(request, timeout=45) as response:
        return json.loads(response.read())["content"][0]["text"]


def generate_client(app_name: str, base_url: str, docs: ExtractedDocs, mode: str = "Built-in Template (Demo Mode)", api_key: str | None = None) -> str:
    """Generate source code. Provider failures intentionally fall back to Demo Mode."""
    if mode.startswith("Built-in") or not api_key:
        return DEMO_TEMPLATE.format(app_name=app_name, class_name=_class_name(app_name), base_url=base_url)
    try:
        source = _call_provider(mode, api_key, _provider_prompt(app_name, base_url, docs.content))
        if "```" in source:
            source = source.split("```python", 1)[-1].split("```", 1)[0]
        compile(source, "generated_client.py", "exec")
        return source.strip()
    except Exception:
        return DEMO_TEMPLATE.format(app_name=app_name, class_name=_class_name(app_name), base_url=base_url)

