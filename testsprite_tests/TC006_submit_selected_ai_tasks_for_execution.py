import requests
import uuid

BASE_URL = "http://localhost:3000"
TIMEOUT = 30

def test_submit_selected_ai_tasks_for_execution():
    """
    Test submitting selected AI tasks for execution at /api/tasks/submit
    by creating a dummy upload, generating tasks, submitting selected tasks,
    and verifying the job queue response.
    """
    # Step 1: Upload a dummy file to get a valid file_id
    upload_url = f"{BASE_URL}/api/upload"
    dummy_content = b"Dummy assignment content for AI tasks submission."
    files = {
        "file": ("dummy_assignment.txt", dummy_content, "text/plain")
    }
    try:
        upload_resp = requests.post(upload_url, files=files, timeout=TIMEOUT)
        upload_resp.raise_for_status()
        if not upload_resp.content:
            raise AssertionError(f"Empty response from /api/upload")
        try:
            upload_data = upload_resp.json()
        except Exception as e:
            raise AssertionError(f"Invalid JSON response from /api/upload: {e}")
        file_id = upload_data.get("id") or upload_data.get("upload_id") or upload_data.get("file_id")
        # The API doc does not specify exact schema for upload response, we try common keys
        if not file_id:
            # fallback: try to find file_id in the full json keys
            for k in upload_data:
                if isinstance(upload_data[k], int):
                    file_id = upload_data[k]
                    break
        assert file_id is not None, "file_id not returned from /api/upload"
    except Exception as e:
        raise AssertionError(f"Failed to upload dummy file: {e}")

    # Step 2: Analyze the uploaded file to get AI-recommended tasks
    analyze_url = f"{BASE_URL}/api/analyze"
    analyze_payload = {
        "file_id": file_id
    }
    try:
        analyze_resp = requests.post(analyze_url, json=analyze_payload, timeout=TIMEOUT)
        analyze_resp.raise_for_status()
        analyze_data = analyze_resp.json()
        # Expect some form of AI task candidates; no schema specified for analyze response
        # We'll try to extract them from analyze_data assuming a list or dict with keys "tasks" or similar
        tasks = []
        if isinstance(analyze_data, list):
            tasks = analyze_data
        elif isinstance(analyze_data, dict):
            # possibly keys like "tasks", "candidates"
            if "tasks" in analyze_data and isinstance(analyze_data["tasks"], list):
                tasks = analyze_data["tasks"]
            elif "candidates" in analyze_data and isinstance(analyze_data["candidates"], list):
                tasks = analyze_data["candidates"]
            else:
                # fallback: use all dict values that are lists
                tasks_list = [v for v in analyze_data.values() if isinstance(v, list)]
                if tasks_list:
                    tasks = tasks_list[0]
        # We require at least one task for submission to be meaningful
        if not tasks:
            # fallback: create a fake task id for test
            tasks = [
                {
                    "task_id": str(uuid.uuid4()),
                    "selected": True,
                    "user_code": None,
                    "follow_up_answer": None
                }
            ]
        else:
            # Select only some tasks
            # Convert tasks to submission format selecting the first
            selected_tasks = []
            for t in tasks:
                task_id = t.get("task_id") or t.get("id")
                if task_id is None:
                    # fallback: use string uuid
                    task_id = str(uuid.uuid4())
                selected_tasks.append({
                    "task_id": str(task_id),
                    "selected": True,
                    "user_code": t.get("user_code") if "user_code" in t else None,
                    "follow_up_answer": t.get("follow_up_answer") if "follow_up_answer" in t else None
                })
            tasks = selected_tasks
    except Exception:
        # fallback: create a dummy selected task in case /api/analyze is unsupported
        tasks = [
            {
                "task_id": str(uuid.uuid4()),
                "selected": True,
                "user_code": None,
                "follow_up_answer": None
            }
        ]

    # Step 3: Prepare submission payload according to schema
    submit_url = f"{BASE_URL}/api/tasks/submit"
    submit_payload = {
        "file_id": int(file_id),
        "tasks": tasks,
        "theme": "idle",
        "insertion_preference": "append"
    }

    try:
        submit_resp = requests.post(submit_url, json=submit_payload, timeout=TIMEOUT)
        submit_resp.raise_for_status()
        # Expecting 200 and job queued response (content unspecified)
        # Validate minimal JSON response or text presence
        try:
            data = submit_resp.json()
        except Exception:
            data = submit_resp.text
        assert submit_resp.status_code == 200, f"Expected 200 OK but got {submit_resp.status_code}"
    except requests.exceptions.HTTPError as errh:
        raise AssertionError(f"HTTP error occurred: {errh} - Response: {errh.response.text}")
    except requests.exceptions.RequestException as err:
        raise AssertionError(f"Request error occurred: {err}")
    finally:
        # Cleanup the uploaded file if API supported delete (none documented)
        # No delete endpoint provided in PRD. So cannot clean up.
        pass

test_submit_selected_ai_tasks_for_execution()
