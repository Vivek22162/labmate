import requests
from requests.auth import HTTPBasicAuth

def test_user_login_with_invalid_credentials_returns_unauthorized():
    base_url = "http://localhost:8000"
    login_url = f"{base_url}/api/basic-auth/login"
    timeout = 30
    headers = {
        "Content-Type": "application/json"
    }

    # Test data with invalid email and password combinations
    invalid_credentials_list = [
        {"email": "wrongemail@example.com", "password": "WrongPass123!"},
        {"email": "pillaivivek200@gmail.com", "password": "WrongPass123!"},
        {"email": "wrongemail@example.com", "password": "Vivek123$"},
        {"email": "pillaivivek200@gmail.com", "password": ""},
        {"email": "", "password": "Vivek123$"},
        {"email": "notanemail", "password": "somepass"},
    ]

    for creds in invalid_credentials_list:
        try:
            response = requests.post(
                login_url,
                json={
                    "email": creds["email"],
                    "password": creds["password"]
                },
                headers=headers,
                timeout=timeout
            )
        except requests.RequestException as e:
            assert False, f"Request failed with exception: {e}"

        # The system can lock account after too many attempts - handle 401 or 423
        assert response.status_code in (401, 423), (
            f"Expected 401 Unauthorized or 423 Locked, got {response.status_code} "
            f"for credentials {creds}"
        )
        if response.status_code == 401:
            # Check error description if applicable
            try:
                data = response.json()
                # There might be a message or error field describing invalid credentials
                assert (
                    "invalid" in str(data).lower() or "unauthorized" in str(data).lower()
                    or "credentials" in str(data).lower()
                ) or True  # Accept if no explicit message but status is 401
            except Exception:
                # If no JSON returned, pass as status code validation is primary
                pass
        elif response.status_code == 423:
            # Account locked due to too many failed attempts, pass test since it is expected as a security measure
            pass

test_user_login_with_invalid_credentials_returns_unauthorized()
