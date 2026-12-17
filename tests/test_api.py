from api import process_request


def test_health_endpoint():
    status, payload = process_request("/health")
    assert status == 200
    assert payload["status"] == "ok"


def test_sandbox_endpoint():
    status, payload = process_request("/api/v1/sandbox/run", {"simulate_429": True})
    assert status == 200
    assert payload["passed"] is True


def test_security_scan_endpoint():
    status, payload = process_request("/api/v1/security/scan", {"source": "import os\nos.system('bad')"})
    assert status == 200
    assert payload["passed"] is False
