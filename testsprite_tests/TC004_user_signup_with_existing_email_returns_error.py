import requests
from requests.auth import HTTPBasicAuth

BASE_URL = "http://localhost:8000"
SIGNUP_ENDPOINT = "/api/basic-auth/signup"
TIMEOUT = 30
AUTH_USERNAME = "pillaivivek200@gmail.com"
AUTH_PASSWORD = "Vivek123$"

def test_user_signup_with_existing_email_returns_error():
    url = BASE_URL + SIGNUP_ENDPOINT
    # Use existing email from AUTH_USERNAME
    payload = {
        "email": AUTH_USERNAME,
        "name": "Existing User",
        "password": "ValidPass1$"
    }
    headers = {
        "Content-Type": "application/json"
    }
    # Authenticate request with basic token auth as per instructions (if required by API)
    auth = HTTPBasicAuth(AUTH_USERNAME, AUTH_PASSWORD)

    try:
        response = requests.post(url, json=payload, headers=headers, auth=auth, timeout=TIMEOUT)
    except requests.RequestException as e:
        assert False, f"Request failed: {e}"

    # Expect 400 error indicating email already registered
    assert response.status_code == 400, f"Expected status code 400, got {response.status_code}"
    # Validate error content if possible (may be empty or have message)
    try:
        resp_json = response.json()
        # Optionally check for a message key with specific error text
        # But since PRD only mentions 400 description without schema, this is optional
    except Exception:
        # Response may not be JSON; ignore
        pass

test_user_signup_with_existing_email_returns_error()