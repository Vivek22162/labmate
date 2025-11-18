import requests
import uuid

BASE_URL = "http://localhost:3000"
SIGNUP_ENDPOINT = "/api/basic-auth/signup"
TIMEOUT = 30

def test_create_new_account_with_valid_email_name_and_password():
    unique_email = f"testuser_{uuid.uuid4().hex}@example.com"
    user_data = {
        "email": unique_email,
        "name": "Test User",
        "password": "ValidPass123"
    }
    headers = {"Content-Type": "application/json"}

    response = requests.post(
        url=BASE_URL + SIGNUP_ENDPOINT,
        json=user_data,
        headers=headers,
        timeout=TIMEOUT
    )
    assert response.status_code == 200, f"Expected 200 OK but got {response.status_code}"

    duplicate_response = requests.post(
        url=BASE_URL + SIGNUP_ENDPOINT,
        json=user_data,
        headers=headers,
        timeout=TIMEOUT
    )
    assert duplicate_response.status_code == 400, f"Expected 400 Bad Request for duplicate email but got {duplicate_response.status_code}"

test_create_new_account_with_valid_email_name_and_password()
