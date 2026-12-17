# cloudeagle-integration-builder

An AI-generated SaaS Integration Builder that extracts API documentation, creates a modular **read-only** Python client, scans it for unsafe behavior, runs a deterministic mock sandbox, and gates production promotion behind both checks.

## Setup

```bash
python --version  # Python 3.11+
python -m venv .venv
# Windows: .venv\Scripts\activate
pip install -r requirements.txt
python -m streamlit run app.py
```

## Test API

Start the HTTP API in a second terminal:

```bash
python api.py
```

Then open `http://localhost:8000/docs` for interactive Swagger testing. The available endpoints are:

- `GET /health` — verify the API is running.
- `POST /api/v1/integrations/generate` — generate a read-only client from API docs.
- `POST /api/v1/security/scan` — run the static safety scan against Python source.
- `POST /api/v1/sandbox/run` — run the deterministic mock sandbox.

Example smoke test:

```bash
curl http://localhost:8000/health
curl -X POST http://localhost:8000/api/v1/sandbox/run -H "Content-Type: application/json" -d "{\"simulate_429\":true}"
```

The pinned Streamlit/Pillow versions include a Windows wheel for current Python 3.15 installations. If pip still attempts to compile Pillow, use Python 3.11–3.14 or upgrade pip before installing.

Demo Mode needs no API key. Copy `.env.example` if you want to document provider credentials; the UI accepts an optional provider key for OpenAI or Anthropic generation. No Docker is required.

## Architecture

- `app.py` — wide two-column Streamlit studio, editable generated code, download, scan, sandbox, and promotion gate.
- `core/doc_extractor.py` — Jina Reader first, BeautifulSoup direct HTML fallback, and offline Calendly summary fallback.
- `core/code_generator.py` — deterministic template or optional OpenAI/Anthropic HTTP generation with syntax-checked fallback.
- `core/security_scanner.py` — AST policy scanner for `eval`, `exec`, `os.system`, `popen`, DELETE/PUT/PATCH methods, and hardcoded bearer/token secrets.
- `core/sandbox_runner.py` — two-page mock users/usage execution with timestamped 429/Retry-After logs and normalized records.

Generated clients use `API_TOKEN` from the environment, redact `API_TOKEN`, `CLIENT_SECRET`, and `ACCESS_TOKEN` in logs, use GET-only requests, cursor pagination, and exponential backoff for 429/5xx responses.

## Demo

1. Start Streamlit and keep the default Calendly URL and **Built-in Template (Demo Mode)**.
2. Click **Analyze Docs & Generate Code**. Network failure still works via the offline Calendly summary.
3. Inspect or edit the generated client in tab 2.
4. Confirm the static scan is PASS, then click **Run in Mock Sandbox**.
5. After both checks pass, the production promotion toggle becomes enabled.

## Verification

```bash
pytest
python -m py_compile app.py
```

