import requests
from requests.auth import HTTPBasicAuth

BASE_URL = "http://localhost:8000"
USERNAME = "pillaivivek200@gmail.com"
PASSWORD = "Vivek123$"
TIMEOUT = 30

def test_execute_code_blocks_and_generate_screenshots_with_theme():
    auth = HTTPBasicAuth(USERNAME, PASSWORD)
    headers = {"Content-Type": "application/json"}

    # Step 1: Create a dummy upload resource to have a valid upload_id and tasks to run
    # We do this by uploading a small valid file for test purpose (e.g. a simple DOCX)
    # Since file upload requires multipart/form-data, but the PRD requires file and optionally user_id,
    # we must upload a file first

    # Use a minimal valid docx binary (empty docx minimal content)
    dummy_docx_content = (
        b"PK\x03\x04\x14\x00\x06\x00\x08\x00\x00\x00!\x00\x9f\x81\x8f"
        b"\x88\x00\x00\x00\x88\x00\x00\x00\x13\x00\x00\x00[Content_Types].xml"
    )
    files = {'file': ('dummy.docx', dummy_docx_content, 'application/vnd.openxmlformats-officedocument.wordprocessingml.document')}
    upload_id = None
    try:
        upload_resp = requests.post(f"{BASE_URL}/api/upload", files=files, auth=auth, timeout=TIMEOUT)
        assert upload_resp.status_code == 200, f"Upload failed with status {upload_resp.status_code}"
        upload_data = upload_resp.json()
        upload_id = upload_data.get("id")
        assert isinstance(upload_id, int), "Upload ID not found or invalid"

        # Step 2: Parse the uploaded file to retrieve tasks with code blocks
        parse_resp = requests.get(f"{BASE_URL}/api/parse/{upload_id}", auth=auth, timeout=TIMEOUT)
        assert parse_resp.status_code == 200, f"Parse failed with status {parse_resp.status_code}"
        parse_data = parse_resp.json()
        tasks = parse_data.get("tasks", [])
        assert isinstance(tasks, list), "Tasks data missing or invalid"

        if not tasks:
            # No tasks found, skip execution steps
            print("No tasks found to execute - skipping run tests.")
            return

        # Select some task IDs with requires_screenshot True or at least some tasks for test
        selected_task_ids = [t["id"] for t in tasks if t.get("requires_screenshot") is True]
        # If no tasks require screenshots, select any available tasks
        if not selected_task_ids and tasks:
            selected_task_ids = [tasks[0]["id"]]

        assert selected_task_ids, "No tasks available for execution"

        # Step 3: Test success scenario: send execution request with selected tasks and a valid theme
        payload = {
            "upload_id": upload_id,
            "task_ids": selected_task_ids,
            "theme": "vscode"  # Use a valid theme per PRD enum
        }
        run_resp = requests.post(f"{BASE_URL}/api/run", json=payload, headers=headers, auth=auth, timeout=TIMEOUT)
        assert run_resp.status_code == 200, f"/api/run returned unexpected status {run_resp.status_code}"
        run_data = run_resp.json()
        jobs = run_data.get("jobs")
        assert isinstance(jobs, list) and jobs, "Jobs list missing or empty in response"

        # Validate each job object in the response
        for job in jobs:
            assert "id" in job and isinstance(job["id"], int), "Job id missing or invalid"
            assert job.get("task_id") in selected_task_ids, "Job task_id mismatch"
            assert job.get("status") in ("success", "failed", "running", "queued"), "Invalid job status"
            if job.get("status") == "success":
                # On success, output_text and screenshot_url should be non-empty strings
                assert isinstance(job.get("output_text"), str), "Missing or invalid output_text"
                assert isinstance(job.get("screenshot_url"), str) and job["screenshot_url"], "Missing or empty screenshot_url"
                # error_message should be None or empty on success
                assert not job.get("error_message"), "Error message should be empty on success"
            else:
                # On failure status, error_message might be present
                # output_text might be empty or missing
                assert isinstance(job.get("error_message"), (str, type(None))), "error_message missing or invalid type"
            # execution_time should be integer or None
            assert isinstance(job.get("execution_time"), (int, type(None))), "execution_time missing or invalid"

        # Step 4: Test failure scenarios

        # 4a: Missing required fields
        resp_missing_fields = requests.post(f"{BASE_URL}/api/run", json={}, headers=headers, auth=auth, timeout=TIMEOUT)
        assert resp_missing_fields.status_code in (400, 422), "Expected 400 or 422 for missing fields"

        # 4b: Invalid upload_id
        invalid_payload = {
            "upload_id": 999999999,
            "task_ids": selected_task_ids,
            "theme": "vscode"
        }
        resp_invalid_upload = requests.post(f"{BASE_URL}/api/run", json=invalid_payload, headers=headers, auth=auth, timeout=TIMEOUT)
        assert resp_invalid_upload.status_code == 404, "Expected 404 for invalid upload_id"

        # 4c: Invalid theme value
        invalid_theme_payload = {
            "upload_id": upload_id,
            "task_ids": selected_task_ids,
            "theme": "invalid_theme_name"
        }
        resp_invalid_theme = requests.post(f"{BASE_URL}/api/run", json=invalid_theme_payload, headers=headers, auth=auth, timeout=TIMEOUT)
        assert resp_invalid_theme.status_code in (400, 422), "Expected 400 or 422 for invalid theme"

        # 4d: Unauthorized access (no authentication)
        payload_auth_fail = {
            "upload_id": upload_id,
            "task_ids": selected_task_ids,
            "theme": "vscode"
        }
        resp_no_auth = requests.post(f"{BASE_URL}/api/run", json=payload_auth_fail, headers=headers, timeout=TIMEOUT)
        assert resp_no_auth.status_code in (401, 403), "Expected 401 or 403 for missing auth"

    finally:
        # Cleanup uploaded resource if applicable (assuming an endpoint to delete upload exists)
        # Not in the PRD, so skipping actual delete; placeholder if available
        pass


test_execute_code_blocks_and_generate_screenshots_with_theme()
