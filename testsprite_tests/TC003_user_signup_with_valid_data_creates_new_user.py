import requests
import string
import random
from requests.auth import HTTPBasicAuth

BASE_URL = "http://localhost:8000"
SIGNUP_ENDPOINT = "/api/basic-auth/signup"
TIMEOUT = 30

# Authentication credentials for the API (basic token auth)
AUTH_USERNAME = "pillaivivek200@gmail.com"
AUTH_PASSWORD = "Vivek123$"

def random_email():
    return (
        ''.join(random.choices(string.ascii_lowercase + string.digits, k=8)) +
        "@example.com"
    )

def random_name():
    return ''.join(random.choices(string.ascii_letters + " ", k=10)).strip()

def random_password():
    # Create a password fulfilling criteria: min 8 chars, uppercase, lowercase, digit, special char
    specials = "!@#$%^&*()-_=+"
    upper = random.choice(string.ascii_uppercase)
    lower = random.choice(string.ascii_lowercase)
    digit = random.choice(string.digits)
    special = random.choice(specials)
    others = ''.join(random.choices(string.ascii_letters + string.digits + specials, k=4))
    password = upper + lower + digit + special + others
    # Shuffle to remove predictable pattern
    p_list = list(password)
    random.shuffle(p_list)
    return ''.join(p_list)

def test_user_signup_with_valid_data_creates_new_user():
    url = BASE_URL + SIGNUP_ENDPOINT
    headers = {
        "Content-Type": "application/json"
    }
    # Generate valid data
    email = random_email()
    name = random_name()
    password = random_password()
    payload = {
        "email": email,
        "name": name,
        "password": password
    }

    # Success scenario: valid signup
    response = requests.post(url, json=payload, headers=headers, timeout=TIMEOUT)
    assert response.status_code == 200, f"Expected 200 success but got {response.status_code} with content {response.text}"
    data = response.json()
    # Validate response fields
    assert isinstance(data.get("id"), int), "Expected integer 'id' in response"
    assert data.get("email") == email, "Returned email does not match signup email"
    assert data.get("name") == name, "Returned name does not match signup name"
    assert "created_at" in data and isinstance(data["created_at"], str), "Missing or invalid 'created_at'"
    assert "last_login" in data and (data["last_login"] is None or isinstance(data["last_login"], str)), "Missing or invalid 'last_login'"

    # Failure scenarios

    # 1. Try signing up with the same email again -> expect 400 Email already registered
    duplicate_resp = requests.post(url, json=payload, headers=headers, timeout=TIMEOUT)
    assert duplicate_resp.status_code == 400, f"Expected 400 on duplicate email but got {duplicate_resp.status_code}"

    # 2. Validation error: invalid email format
    invalid_email_payload = {
        "email": "invalid-email-format",
        "name": name,
        "password": password
    }
    invalid_email_resp = requests.post(url, json=invalid_email_payload, headers=headers, timeout=TIMEOUT)
    assert invalid_email_resp.status_code == 422, f"Expected 422 validation error for invalid email but got {invalid_email_resp.status_code}"

    # 3. Validation error: name too short
    invalid_name_payload = {
        "email": random_email(),
        "name": "A",  # less than minLength 2
        "password": password
    }
    invalid_name_resp = requests.post(url, json=invalid_name_payload, headers=headers, timeout=TIMEOUT)
    assert invalid_name_resp.status_code == 422, f"Expected 422 validation error for short name but got {invalid_name_resp.status_code}"

    # 4. Validation error: password missing complexity
    invalid_password_payloads = [
        # No uppercase
        {"email": random_email(), "name": "Valid Name", "password": "lowercase1!"},
        # No lowercase
        {"email": random_email(), "name": "Valid Name", "password": "UPPERCASE1!"},
        # No digit
        {"email": random_email(), "name": "Valid Name", "password": "Upperlower!"},
        # No special char
        {"email": random_email(), "name": "Valid Name", "password": "Upperlower1"},
        # Too short
        {"email": random_email(), "name": "Valid Name", "password": "S1!a"}
    ]
    for ipw in invalid_password_payloads:
        resp = requests.post(url, json=ipw, headers=headers, timeout=TIMEOUT)
        assert resp.status_code == 422, f"Expected 422 for invalid password '{ipw['password']}' but got {resp.status_code}"

    # 5. Input validation: missing fields -> should return 422
    missing_fields_payloads = [
        {"name": name, "password": password},       # missing email
        {"email": random_email(), "password": password}, # missing name
        {"email": random_email(), "name": name},    # missing password
        {}                                           # empty
    ]
    for mp in missing_fields_payloads:
        resp = requests.post(url, json=mp, headers=headers, timeout=TIMEOUT)
        assert resp.status_code == 422, f"Expected 422 for missing fields payload {mp} but got {resp.status_code}"

test_user_signup_with_valid_data_creates_new_user()