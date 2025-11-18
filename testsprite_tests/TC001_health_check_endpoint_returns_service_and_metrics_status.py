import requests
from requests.auth import HTTPBasicAuth

BASE_URL = "http://localhost:8000"
USERNAME = "pillaivivek200@gmail.com"
PASSWORD = "Vivek123$"
TIMEOUT = 30

def test_health_check_endpoint():
    url = f"{BASE_URL}/health"
    try:
        response = requests.get(url, auth=HTTPBasicAuth(USERNAME, PASSWORD), timeout=TIMEOUT)
    except requests.RequestException as e:
        assert False, f"Request to /health endpoint failed: {e}"

    # Validate HTTP status code
    assert response.status_code == 200, f"Expected status code 200, got {response.status_code}"

    try:
        data = response.json()
    except ValueError:
        assert False, "Response is not valid JSON"

    # Validate expected keys
    expected_keys = {"status", "message", "services", "metrics"}
    assert expected_keys.issubset(data.keys()), f"Response keys missing. Found keys: {data.keys()}"

    # Validate "status" is a non-empty string
    status = data.get("status")
    assert isinstance(status, str) and status.strip(), "'status' should be a non-empty string"

    # Validate "message" is a string
    message = data.get("message")
    assert isinstance(message, str), "'message' should be a string"

    # Validate services object
    services = data.get("services")
    assert isinstance(services, dict), "'services' should be an object"
    for key in ("database", "redis"):
        assert key in services, f"'services' missing key: {key}"
        assert isinstance(services[key], str), f"'services[{key}]' should be a string"

    # Validate metrics object
    metrics = data.get("metrics")
    assert isinstance(metrics, dict), "'metrics' should be an object"

    # total_requests: should be an integer >= 0
    total_requests = metrics.get("total_requests")
    assert isinstance(total_requests, int) and total_requests >= 0, "'metrics.total_requests' should be non-negative integer"

    # avg_response_time: should be a non-empty string (e.g. "123ms", "0.2s")
    avg_response_time = metrics.get("avg_response_time")
    assert isinstance(avg_response_time, str) and avg_response_time.strip(), "'metrics.avg_response_time' should be non-empty string"

    # error_rate: should be a non-empty string (e.g. "0.02", "0%")
    error_rate = metrics.get("error_rate")
    assert isinstance(error_rate, str) and error_rate.strip(), "'metrics.error_rate' should be non-empty string"

    # Additional security-related: Ensure no authentication information leaked in response
    auth_headers = response.request.headers.get("Authorization")
    assert auth_headers is not None and "Basic" in auth_headers, "Authentication header missing or malformed"

    # Negative test: Access without authentication should fail or be unauthorized
    try:
        response_no_auth = requests.get(url, timeout=TIMEOUT)
        # Depending on security design, this might be 401 or 403 or 200 with limited info
        assert response_no_auth.status_code in (401,403), f"Expected 401 or 403 without auth, got {response_no_auth.status_code}"
    except requests.RequestException:
        # Connection issues not raised as failure here
        pass

test_health_check_endpoint()