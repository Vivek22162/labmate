import requests

BASE_URL = "http://localhost:8000"


def test_api_health_check_returns_status_and_version():
    url = f"{BASE_URL}/api/health"
    headers = {
        "Accept": "application/json"
    }

    # Success scenario
    try:
        response = requests.get(url, headers=headers, timeout=30)
    except requests.RequestException as e:
        assert False, f"Request failed: {e}"

    assert response.status_code == 200, f"Expected status code 200, got {response.status_code}"
    try:
        data = response.json()
    except ValueError:
        assert False, "Response is not valid JSON"

    # Validate presence and types of keys
    assert "status" in data and isinstance(data["status"], str), "'status' not found or not a string"
    assert "service" in data and isinstance(data["service"], str), "'service' not found or not a string"
    assert "version" in data and isinstance(data["version"], str), "'version' not found or not a string"


test_api_health_check_returns_status_and_version()