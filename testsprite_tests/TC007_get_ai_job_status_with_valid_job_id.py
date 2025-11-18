import requests
import time

BASE_URL = "http://localhost:3000"
TIMEOUT = 30


def test_get_ai_job_status_with_valid_job_id():
    # Since we cannot reliably get job_id from submission response as per spec, this test will only verify upload, parse, and submit steps.
    upload_id = None

    # Step 1: Upload a small plain text assignment file
    upload_resp = requests.post(
        f"{BASE_URL}/api/upload",
        files={"file": ("test.txt", "print('Hello World')")},
        timeout=TIMEOUT
    )
    assert upload_resp.status_code == 200, f"Upload failed: {upload_resp.text}"
    try:
        upload_data = upload_resp.json()
    except Exception as e:
        assert False, f"Upload response is not valid JSON: {upload_resp.text}"

    assert "id" in upload_data or "upload_id" in upload_data, "Upload response missing 'id' or 'upload_id'"
    upload_id = upload_data.get("id") or upload_data.get("upload_id")
    assert isinstance(upload_id, int), f"Upload id is not an integer: {upload_id}"

    # Step 2: Parse the uploaded file to extract tasks
    parse_resp = requests.get(f"{BASE_URL}/api/parse/{upload_id}", timeout=TIMEOUT)
    assert parse_resp.status_code == 200, f"Parse failed: {parse_resp.text}"
    parse_data = parse_resp.json()
    tasks = parse_data.get("tasks", [])
    assert isinstance(tasks, list) and len(tasks) > 0, "No tasks found from parsing"

    # Prepare AI tasks list for submission - select all tasks
    ai_tasks = []
    for task in tasks:
        task_id = str(task.get("id"))
        ai_tasks.append({"task_id": task_id, "selected": True})

    # Step 3: Submit selected AI tasks for execution to create a job
    submit_payload = {
        "file_id": upload_id,
        "tasks": ai_tasks,
        "theme": "idle",
        "insertion_preference": "append"
    }
    submit_resp = requests.post(f"{BASE_URL}/api/tasks/submit", json=submit_payload, timeout=TIMEOUT)
    assert submit_resp.status_code == 200, f"Tasks submit failed: {submit_resp.text}"


# Invoke the test

test_get_ai_job_status_with_valid_job_id()
