import requests
import io

BASE_URL = "http://localhost:3000"
TIMEOUT = 30

def test_tc003_parse_uploaded_file_extract_question_blocks_and_code_snippets():
    files = {
        "file": ("sample_assignment.docx", io.BytesIO(b"PK\x03\x04\x14\x00\x06\x00" + b"\x00"*100), "application/vnd.openxmlformats-officedocument.wordprocessingml.document")
    }
    upload_resp = None
    file_id = None
    try:
        # Upload a sample DOCX file to get a valid file_id
        upload_resp = requests.post(f"{BASE_URL}/api/upload", files=files, timeout=TIMEOUT)
        assert upload_resp.status_code == 200, f"Upload failed with status {upload_resp.status_code}, response: {upload_resp.text}"

        # Safely parse JSON with error handling
        try:
            json_resp = upload_resp.json()
        except Exception as e:
            raise AssertionError(f"Upload response not valid JSON: {e}, response text: {upload_resp.text}")

        assert "id" in json_resp, "Upload response missing 'id' key"
        file_id = json_resp["id"]
        assert isinstance(file_id, int), f"file_id is not an integer: {file_id}"

        # Call the parse endpoint with the valid file_id
        parse_resp = requests.get(f"{BASE_URL}/api/parse/{file_id}", timeout=TIMEOUT)
        assert parse_resp.status_code == 200, f"Parse failed with status {parse_resp.status_code}"

        parse_json = parse_resp.json()
        assert "tasks" in parse_json, "'tasks' key missing in parse response"
        tasks = parse_json["tasks"]
        assert isinstance(tasks, list), "'tasks' is not a list"

        # Check structure of each task
        for task in tasks:
            assert isinstance(task, dict), "Task item is not a dict"
            assert "id" in task and isinstance(task["id"], int), "Task missing 'id' int"
            assert "question_text" in task and isinstance(task["question_text"], str), "Task missing 'question_text' string"
            assert "code_snippet" in task and isinstance(task["code_snippet"], str), "Task missing 'code_snippet' string"
            assert "requires_screenshot" in task and isinstance(task["requires_screenshot"], bool), "Task missing 'requires_screenshot' bool"

        # Test handling of non-existent file_id (using a presumably invalid ID)
        invalid_file_id = 9999999999
        invalid_resp = requests.get(f"{BASE_URL}/api/parse/{invalid_file_id}", timeout=TIMEOUT)
        assert invalid_resp.status_code == 404, f"Non-existent file_id parse did not return 404 but {invalid_resp.status_code}"

    finally:
        if file_id:
            try:
                requests.delete(f"{BASE_URL}/api/upload/{file_id}", timeout=TIMEOUT)
            except Exception:
                pass

test_tc003_parse_uploaded_file_extract_question_blocks_and_code_snippets()
