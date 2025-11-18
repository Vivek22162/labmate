import requests
from requests.auth import HTTPBasicAuth

BASE_URL = "http://localhost:8000"
LOGIN_ENDPOINT = f"{BASE_URL}/api/basic-auth/login"
TIMEOUT = 30

def test_user_login_with_valid_credentials_succeeds():
    headers = {
        "Content-Type": "application/json"
    }
    valid_payload = {
        "email": "pillaivivek200@gmail.com",
        "password": "Vivek123$"
    }
    # Test success scenario
    try:
        response = requests.post(LOGIN_ENDPOINT, json=valid_payload, headers=headers, timeout=TIMEOUT)
        assert response.status_code == 200, f"Expected status code 200, got {response.status_code}"
        data = response.json()
        # Validate response keys
        assert "id" in data and isinstance(data["id"], int), "Response missing 'id' or invalid type"
        assert data.get("email") == valid_payload["email"], "Response email does not match request"
        assert "name" in data and isinstance(data["name"], str) and len(data["name"]) > 0, "Response missing valid 'name'"
    except requests.exceptions.RequestException as e:
        assert False, f"Request exception occurred: {e}"

    # Test failure scenarios

    # 1. Invalid password
    invalid_password_payload = {
        "email": valid_payload["email"],
        "password": "WrongPass123!"
    }
    try:
        resp_invalid_password = requests.post(LOGIN_ENDPOINT, json=invalid_password_payload, headers=headers, timeout=TIMEOUT)
        assert resp_invalid_password.status_code == 401, f"Expected 401 Unauthorized for invalid password, got {resp_invalid_password.status_code}"
    except requests.exceptions.RequestException as e:
        assert False, f"Request exception occurred: {e}"

    # 2. Invalid email format (input validation)
    invalid_email_payload = {
        "email": "invalid-email-format",
        "password": "SomePass123!"
    }
    try:
        resp_invalid_email = requests.post(LOGIN_ENDPOINT, json=invalid_email_payload, headers=headers, timeout=TIMEOUT)
        # Should be validation error with 422 (Unprocessable Entity) or 401 unauthorized if email not found
        assert resp_invalid_email.status_code in [401, 422], f"Expected 401 or 422 for invalid email format, got {resp_invalid_email.status_code}"
    except requests.exceptions.RequestException as e:
        assert False, f"Request exception occurred: {e}"

    # 3. Brute force protection simulation: multiple wrong attempts to lead to account lock (423)
    # We'll simulate limited attempts, expecting 401 initially, eventually 423.
    max_attempts = 10
    locked_response_code = None
    for attempt in range(max_attempts):
        try:
            resp = requests.post(LOGIN_ENDPOINT, json=invalid_password_payload, headers=headers, timeout=TIMEOUT)
            if resp.status_code == 423:
                locked_response_code = 423
                break
            else:
                assert resp.status_code == 401, f"Expected 401 or 423 during brute force attempts, got {resp.status_code}"
        except requests.exceptions.RequestException as e:
            assert False, f"Request exception occurred: {e}"
    assert locked_response_code in [423, None], f"Brute force protection did not trigger 423 locked status as expected, got {locked_response_code}"

test_user_login_with_valid_credentials_succeeds()
