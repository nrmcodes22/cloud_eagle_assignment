from core.code_generator import generate_client
from core.doc_extractor import ExtractedDocs
from core.sandbox_runner import run_mock_sandbox
from core.security_scanner import static_security_scan


def test_security_scanner_safe_and_unsafe_code():
    assert static_security_scan("def _get():\n    return 1\n").passed
    result = static_security_scan("import os\nos.system('whoami')\nrequests.delete('/x')\nTOKEN = 'Bearer abcdefghijklmnop'\n")
    assert not result.passed
    assert any("system" in item for item in result.violations)
    assert any("DELETE" in item for item in result.violations)
    assert any("secret" in item.lower() or "token" in item.lower() for item in result.violations)


def test_demo_client_is_valid_python_and_read_only():
    docs = ExtractedDocs("https://example.test", "Example", "GET /users", "test")
    source = generate_client("Calendly", "https://api.calendly.com", docs)
    compile(source, "generated.py", "exec")
    assert 'os.getenv("API_TOKEN")' in source
    assert "next_page_token" in source
    assert "fetch_usage_events" in source
    assert static_security_scan(source).passed


def test_sandbox_returns_normalized_records_and_retry_log():
    result = run_mock_sandbox(simulate_429=True)
    assert result["passed"] is True
    assert len(result["users"]) == 3
    assert len(result["usage_events"]) == 2
    assert any("429" in line and "Retry-After" in line for line in result["logs"])

