import requests
import uuid
import time

BASE_URL = "http://localhost:3000"
TIMEOUT = 30

def test_fetch_current_user_profile_with_valid_user_id():
    session = requests.Session()
    email = f"testuser_{uuid.uuid4().hex[:8]}@example.com"
    name = "Test User"
    password = "Password123!"
    user_id = None

    try:
        # Signup new user
        signup_resp = session.post(
            f"{BASE_URL}/api/basic-auth/signup",
            json={"email": email, "name": name, "password": password},
            timeout=TIMEOUT
        )
        assert signup_resp.status_code == 200, f"Signup failed: {signup_resp.text}"

        # Login to get user profile and auth (if any)
        login_resp = session.post(
            f"{BASE_URL}/api/basic-auth/login",
            json={"email": email, "password": password},
            timeout=TIMEOUT
        )
        assert login_resp.status_code == 200, f"Login failed: {login_resp.text}"
        content_type = login_resp.headers.get('Content-Type', '')
        assert 'application/json' in content_type, f"Login response not JSON: {login_resp.text}"
        profile_data = login_resp.json()
        assert isinstance(profile_data, dict), "Login response is not a JSON object"
        assert "email" in profile_data and profile_data["email"] == email, "Returned user email mismatch"
        # Extract user_id from profile (try 'id' or 'user_id')
        user_id = profile_data.get("id") or profile_data.get("user_id")
        assert user_id is not None, "user_id not found in login response"

        # Fetch current user profile with valid user_id
        fetch_resp = session.get(
            f"{BASE_URL}/api/basic-auth/me",
            params={"user_id": user_id},
            timeout=TIMEOUT
        )
        assert fetch_resp.status_code == 200, f"Fetching user profile failed: {fetch_resp.text}"
        fetch_content_type = fetch_resp.headers.get('Content-Type', '')
        assert 'application/json' in fetch_content_type, f"Fetch response not JSON: {fetch_resp.text}"
        user_profile = fetch_resp.json()
        assert isinstance(user_profile, dict), "User profile response is not a JSON object"
        assert user_profile.get("email") == email, "Fetched user email does not match"
        fetched_user_id = user_profile.get("id") or user_profile.get("user_id")
        assert fetched_user_id == user_id, "Fetched user_id does not match"

        # Fetch profile with non-existent user_id to test 404
        invalid_user_id = 9999999999
        if invalid_user_id == user_id:
            invalid_user_id += 1
        error_resp = session.get(
            f"{BASE_URL}/api/basic-auth/me",
            params={"user_id": invalid_user_id},
            timeout=TIMEOUT
        )
        assert error_resp.status_code == 404, f"Expected 404 for non-existent user_id, got {error_resp.status_code}"

    finally:
        # Cleanup: no delete endpoint provided so nothing to clean here
        pass

test_fetch_current_user_profile_with_valid_user_id()
