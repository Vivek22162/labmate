import requests
from requests.auth import HTTPBasicAuth
from io import BytesIO

base_url = "http://localhost:8000"
auth = HTTPBasicAuth("pillaivivek200@gmail.com", "Vivek123$")
timeout = 30

def test_file_upload_rejects_invalid_file_types_or_oversized_files():
    url = f"{base_url}/api/upload"
    headers = {}

    # Prepare invalid file types and oversized file scenarios
    test_files = [
        # Invalid file type: .exe file content simulated
        ("file", ("malicious.exe", BytesIO(b"MZFakeExecutableContent"), "application/x-msdownload")),
        # Invalid file type: .txt file (assuming not accepted)
        ("file", ("not_allowed.txt", BytesIO(b"Just some text content"), "text/plain")),
    ]

    # Oversized file simulation (larger than 50MB)
    # 50MB + 1 byte
    oversized_content = BytesIO(b"a" * (50 * 1024 * 1024 + 1))
    test_files.append(("file", ("large_file.pdf", oversized_content, "application/pdf")))

    for file_tuple in test_files:
        files = [file_tuple]
        try:
            response = requests.post(url, auth=auth, files=files, headers=headers, timeout=timeout)
        except requests.exceptions.RequestException as e:
            assert False, f"Request failed: {e}"

        # Assert that the server returns 400 for invalid file or size
        assert response.status_code == 400, f"Expected status 400, got {response.status_code} for file {file_tuple[1][0]}"
        # Optionally check error message contains indication of invalid file type or size
        resp_json = None
        try:
            resp_json = response.json()
        except Exception:
            pass
        if resp_json and "detail" in resp_json:
            detail = resp_json["detail"].lower()
            assert ("invalid" in detail and ("file" in detail or "type" in detail or "size" in detail)) or "error" in detail, \
                f"Unexpected error message: {resp_json['detail']}"

test_file_upload_rejects_invalid_file_types_or_oversized_files()