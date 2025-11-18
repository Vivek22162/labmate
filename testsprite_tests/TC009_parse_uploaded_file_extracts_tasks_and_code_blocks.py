import requests
from requests.auth import HTTPBasicAuth
import io

BASE_URL = "http://localhost:8000"
USERNAME = "pillaivivek200@gmail.com"
PASSWORD = "Vivek123$"
TIMEOUT = 30

def test_parse_uploaded_file_extracts_tasks_and_code_blocks():
    session = requests.Session()
    session.auth = HTTPBasicAuth(USERNAME, PASSWORD)

    uploaded_file_id = None

    # Step 1: Upload a valid docx file to get a file_id
    # Using a minimal valid docx file binary content to upload for test
    # The content below is a minimal DOCX file header content for test purposes.
    docx_content = (
        b'PK\x03\x04\x14\x00\x06\x00\x08\x00\x00\x00!\x00\xad\x83'
        b'\x81J\x0b\x00\x00\x00\x0b\x00\x00\x00[Content_Types].xml'
        b'PK\x03\x04\x14\x00\x06\x00\x08\x00\x00\x00!\x00I\xd4\xce'
        b'P/\x00\x00\x00\r\x00\x00\x00_rels/.relsPK\x03\x04\x14\x00'
        b'\x06\x00\x08\x00\x00\x00!\x00\\\x91fQ\x17\x01\x00\x00\x00'
        b'\x05\x00\x00\x00word/document.xmlPK\x01\x02\x14\x03\x14\x00'
        b'\x06\x00\x08\x00\x00\x00!\x00\xad\x83\x81J\x0b\x00\x00\x00'
        b'\x0b\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00'
        b'\x00\x00[Content_Types].xmlPK\x01\x02\x14\x03\x14\x00\x06'
        b'\x00\x08\x00\x00\x00!\x00I\xd4\xceP/\x00\x00\x00\r\x00\x00'
        b'\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00'
        b'_rels/.relsPK\x01\x02\x14\x03\x14\x00\x06\x00\x08\x00\x00'
        b'\x00!\x00\\\x91fQ\x17\x01\x00\x00\x00\x05\x00\x00\x00\x00'
        b'\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00word/document.xmlPK'
        b'\x05\x06\x00\x00\x00\x00\x03\x00\x03\x00\xe8\x00\x00\x00\xa6'
        b'\x00\x00\x00\x00\x00'
    )

    files = {'file': ('test.docx', io.BytesIO(docx_content), 'application/vnd.openxmlformats-officedocument.wordprocessingml.document')}
    try:
        upload_resp = session.post(f"{BASE_URL}/api/upload", files=files, timeout=TIMEOUT)
        assert upload_resp.status_code == 200, f"File upload failed with status {upload_resp.status_code}"
        upload_data = upload_resp.json()
        assert "id" in upload_data, "Upload response missing file ID"
        uploaded_file_id = upload_data["id"]

        # Step 2: Success scenario - parse the uploaded file
        parse_resp = session.get(f"{BASE_URL}/api/parse/{uploaded_file_id}", timeout=TIMEOUT)
        assert parse_resp.status_code == 200, f"Parse endpoint failed with status {parse_resp.status_code}"
        parse_data = parse_resp.json()
        assert "tasks" in parse_data, "Parse response missing tasks field"
        assert isinstance(parse_data["tasks"], list), "Tasks should be a list"

        # Check each task structure and content types
        for task in parse_data["tasks"]:
            assert isinstance(task, dict), "Each task should be a dictionary"
            assert "id" in task and isinstance(task["id"], int), "Task missing valid id"
            assert "question_text" in task and isinstance(task["question_text"], str), "Task missing question_text string"
            assert "code_snippet" in task and isinstance(task["code_snippet"], str), "Task missing code_snippet string"
            assert "requires_screenshot" in task and isinstance(task["requires_screenshot"], bool), "Task missing requires_screenshot boolean"

        # Step 3: Failure scenario - parse with invalid file_id
        invalid_file_id = 99999999
        fail_resp = session.get(f"{BASE_URL}/api/parse/{invalid_file_id}", timeout=TIMEOUT)
        assert fail_resp.status_code == 404, f"Expected 404 for invalid file_id, got {fail_resp.status_code}"

        # Step 4: Failure scenario - parse with malicious input (non-numeric)
        malicious_file_id = "abc; DROP TABLE uploads;"
        fail_resp2 = session.get(f"{BASE_URL}/api/parse/{malicious_file_id}", timeout=TIMEOUT)
        # Expect 404 or 422 for invalid input,
        assert fail_resp2.status_code in (404, 422), f"Expected 404 or 422 for invalid file_id input, got {fail_resp2.status_code}"

    finally:
        # Cleanup - delete uploaded file if API supports deletion
        if uploaded_file_id is not None:
            try:
                del_resp = session.delete(f"{BASE_URL}/api/upload/{uploaded_file_id}", timeout=TIMEOUT)
                # If delete endpoint not implemented, ignore failure
            except Exception:
                pass

test_parse_uploaded_file_extracts_tasks_and_code_blocks()