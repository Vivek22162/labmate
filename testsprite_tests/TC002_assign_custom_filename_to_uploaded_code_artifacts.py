import requests
import uuid

BASE_URL = "http://localhost:3000"
TIMEOUT = 30


def test_assign_custom_filename_to_uploaded_code_artifacts():
    # Step 1: Upload a dummy assignment file to get a valid upload_id
    upload_url = f"{BASE_URL}/api/upload"
    file_content = b"Sample Python code snippet: print('Hello, world!')"
    files = {
        "file": ("sample.txt", file_content, "text/plain")
    }
    upload_id = None
    try:
        upload_resp = requests.post(upload_url, files=files, timeout=TIMEOUT)
        assert upload_resp.status_code == 200, f"Upload failed with status {upload_resp.status_code}"
        assert 'application/json' in upload_resp.headers.get('Content-Type', ''), "Upload response is not JSON"
        upload_data = upload_resp.json()
        assert upload_data, "Upload response JSON is empty"
        # The PRD does not specify 'id' field, retry to find upload ID
        if 'upload_id' in upload_data:
            upload_id = upload_data['upload_id']
        elif 'id' in upload_data:
            upload_id = upload_data['id']
        else:
            assert False, "Upload response missing 'id' or 'upload_id' field"
        assert isinstance(upload_id, int), "upload_id is not an integer"

        # Step 2: Assign a custom filename using the /api/set-filename endpoint with valid upload_id
        set_filename_url = f"{BASE_URL}/api/set-filename"
        custom_filename = f"custom_filename_{uuid.uuid4().hex}.py"
        json_payload = {
            "upload_id": upload_id,
            "filename": custom_filename
        }
        set_filename_resp = requests.post(set_filename_url, json=json_payload, timeout=TIMEOUT)
        assert set_filename_resp.status_code == 200, f"Set filename failed with status {set_filename_resp.status_code}"

        # Step 3: (Optional) to verify, reassign filename to something else and check response
        new_filename = f"new_filename_{uuid.uuid4().hex}.py"
        json_payload["filename"] = new_filename
        reassign_resp = requests.post(set_filename_url, json=json_payload, timeout=TIMEOUT)
        assert reassign_resp.status_code == 200, f"Reassign filename failed with status {reassign_resp.status_code}"

        # Step 4: Test error handling - assign filename with a non-existent upload_id
        invalid_upload_id = 999999999  # Arbitrary large id unlikely to exist
        json_payload_invalid = {
            "upload_id": invalid_upload_id,
            "filename": "whatever.py"
        }
        error_resp = requests.post(set_filename_url, json=json_payload_invalid, timeout=TIMEOUT)
        assert error_resp.status_code == 404, f"Expected 404 for non-existent upload_id, got {error_resp.status_code}"

    except Exception as e:
        assert False, f"Test failed with exception: {e}"


test_assign_custom_filename_to_uploaded_code_artifacts()
