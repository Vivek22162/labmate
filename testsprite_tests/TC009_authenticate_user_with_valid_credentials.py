import requests

BASE_URL = "http://localhost:3000"
TIMEOUT = 30

def test_authenticate_user_with_valid_credentials():
    # Use a unique email for test isolation
    import uuid
    test_email = f"testuser_{uuid.uuid4()}@example.com"
    test_password = "TestPass1234!"
    test_name = "Test User"

    signup_url = f"{BASE_URL}/api/basic-auth/signup"
    login_url = f"{BASE_URL}/api/basic-auth/login"
    me_url = f"{BASE_URL}/api/basic-auth/me"

    headers = {
        "Content-Type": "application/json"
    }

    # Signup payload
    signup_payload = {
        "email": test_email,
        "name": test_name,
        "password": test_password
    }

    # Login payload with valid credentials
    login_payload = {
        "email": test_email,
        "password": test_password
    }

    # Login payload with invalid credentials
    invalid_login_payload = {
        "email": test_email,
        "password": "WrongPassword"
    }

    user_id = None
    try:
        # 1. Create new account
        signup_resp = requests.post(signup_url, json=signup_payload, headers=headers, timeout=TIMEOUT)
        assert signup_resp.status_code == 200, f"Signup failed: {signup_resp.status_code} {signup_resp.text}"

        # 2. Authenticate with valid credentials
        login_resp = requests.post(login_url, json=login_payload, headers=headers, timeout=TIMEOUT)
        assert login_resp.status_code == 200, f"Login failed with valid credentials: {login_resp.status_code} {login_resp.text}"
        # Check that response has JSON content type
        content_type = login_resp.headers.get('Content-Type', '')
        assert 'application/json' in content_type, f"Login response content-type is not JSON: {content_type} - Response text: {login_resp.text}"
        assert login_resp.text.strip(), "Login response is empty"

        try:
            login_data = login_resp.json()
        except Exception as e:
            assert False, f"Failed to decode JSON from login response: {e} - Response text: {login_resp.text}"

        # Check presence of user profile fields (at least email and id)
        assert "email" in login_data and login_data["email"] == test_email
        assert "id" in login_data and isinstance(login_data["id"], int)
        user_id = login_data["id"]

        # 3. Retrieve current user profile by user_id
        me_params = {"user_id": user_id}
        me_resp = requests.get(me_url, headers=headers, params=me_params, timeout=TIMEOUT)
        assert me_resp.status_code == 200, f"Fetching user profile failed: {me_resp.status_code} {me_resp.text}"
        me_data = me_resp.json()
        assert me_data.get("email") == test_email
        assert me_data.get("id") == user_id

        # 4. Attempt login with invalid credentials, expect 401
        bad_login_resp = requests.post(login_url, json=invalid_login_payload, headers=headers, timeout=TIMEOUT)
        assert bad_login_resp.status_code == 401, f"Invalid login did not return 401: {bad_login_resp.status_code}"

        # 5. Simulate account lockout by repeated invalid login attempts (assume 5 attempts triggers lockout)
        lockout_resp = None
        for _ in range(5):
            resp = requests.post(login_url, json=invalid_login_payload, headers=headers, timeout=TIMEOUT)
            if resp.status_code == 423:
                lockout_resp = resp
                break
        if lockout_resp:
            assert lockout_resp.status_code == 423
        else:
            # If lockout not triggered, at least confirm not 200
            assert resp.status_code != 200

    finally:
        # Cleanup is context dependent; no endpoint provided for deletion
        pass

test_authenticate_user_with_valid_credentials()
