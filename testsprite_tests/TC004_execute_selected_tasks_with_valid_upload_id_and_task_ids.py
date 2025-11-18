import requests
import uuid

BASE_URL = "http://localhost:3000"
TIMEOUT = 30

def test_execute_selected_tasks_with_valid_upload_id_and_task_ids():
    # Step 1: Upload a minimal valid file to get a valid upload_id
    upload_url = f"{BASE_URL}/api/upload"
    # Use a minimal valid plain text assignment content
    file_content = b"Question 1:\nprint('Hello, world!')\nrequires screenshot"
    files = {
        "file": ("test_assignment.txt", file_content, "text/plain")
    }
    upload_resp = requests.post(upload_url, files=files, timeout=TIMEOUT)
    assert upload_resp.status_code == 200, f"Upload failed: {upload_resp.text}"

    try:
        upload_data = upload_resp.json()
    except Exception as e:
        assert False, f"Upload response is not valid JSON: {upload_resp.text}"

    assert "id" in upload_data, f"upload_id not found in upload response: {upload_data}"
    upload_id = upload_data["id"]
    assert isinstance(upload_id, int), "upload_id is not an integer"

    try:
        # Step 2: Parse the uploaded file to get task IDs
        parse_url = f"{BASE_URL}/api/parse/{upload_id}"
        parse_resp = requests.get(parse_url, timeout=TIMEOUT)
        assert parse_resp.status_code == 200, f"Parse failed: {parse_resp.text}"
        parse_data = parse_resp.json()
        tasks = parse_data.get("tasks")
        assert isinstance(tasks, list) and len(tasks) > 0, "No tasks extracted from parse"

        # Select task IDs for execution
        task_ids = [task["id"] for task in tasks if "id" in task]
        assert len(task_ids) > 0, "No valid task ids found"

        # Step 3: Run selected tasks with theme "idle"
        run_url = f"{BASE_URL}/api/run"
        run_payload = {
            "upload_id": upload_id,
            "task_ids": task_ids,
            "theme": "idle"
        }
        run_resp = requests.post(run_url, json=run_payload, timeout=TIMEOUT)
        assert run_resp.status_code == 200, f"Run request failed: {run_resp.text}"

        run_data = run_resp.json()
        # The response should include execution job statuses - validate some keys or at least that it is a dict
        assert isinstance(run_data, dict), "Run response is not JSON object/dict"

        # Basic validation of execution job statuses
        # Assuming keys like 'job_statuses' or similar; but as per PRD just check non-empty dict
        assert len(run_data) > 0, "Execution job statuses empty"

        # Step 4: Test error handling for invalid upload_id
        invalid_payload = {
            "upload_id": 999999999,  # presumably invalid upload id
            "task_ids": task_ids,
            "theme": "idle"
        }
        invalid_resp = requests.post(run_url, json=invalid_payload, timeout=TIMEOUT)
        assert invalid_resp.status_code == 404, "Invalid upload_id did not yield 404 status"

        # Step 5: Test error handling for execution errors
        # To trigger execution error: submit a task_id list likely invalid or code causing execution error
        # We can attempt a task ID that does not exist or submit empty task_ids
        exec_error_payload = {
            "upload_id": upload_id,
            "task_ids": [-1],  # invalid task id likely triggers exec error or 404
            "theme": "idle"
        }
        exec_error_resp = requests.post(run_url, json=exec_error_payload, timeout=TIMEOUT)
        # Execution error response can be 500 or 404
        assert exec_error_resp.status_code in (404, 500), "Execution error not properly handled"

    finally:
        # Cleanup: delete uploaded resource if such endpoint exists; Not specified in PRD, so skip cleanup.
        pass

test_execute_selected_tasks_with_valid_upload_id_and_task_ids()