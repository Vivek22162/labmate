import requests

BASE_URL = "http://localhost:3000"
TIMEOUT = 30

def test_TC005_analyze_file_with_openai():
    upload_url = f"{BASE_URL}/api/upload"
    analyze_url = f"{BASE_URL}/api/analyze"

    test_filename = "test_assignment.docx"
    file_content = b'This is a minimal valid DOCX file content for test purposes.'

    file_data = {
        'file': (test_filename, file_content, 'application/vnd.openxmlformats-officedocument.wordprocessingml.document')
    }

    file_id = None
    try:
        upload_resp = requests.post(upload_url, files=file_data, timeout=TIMEOUT)
        assert upload_resp.status_code == 200, f"Upload failed with status {upload_resp.status_code}"
        content_type = upload_resp.headers.get('Content-Type','')
        assert 'application/json' in content_type, f"Upload response not JSON, got: {content_type}"
        json_resp = upload_resp.json()
        assert isinstance(json_resp, dict), "Upload response JSON is not an object"
        assert any(k in json_resp for k in ("id", "upload_id")), "Response missing file_id"
        file_id = json_resp.get("id") or json_resp.get("upload_id")
        assert isinstance(file_id, int), f"file_id is not int: {file_id}"

        analyze_payload = {
            "file_id": file_id,
            "language": "python"
        }
        analyze_resp = requests.post(analyze_url, json=analyze_payload, timeout=TIMEOUT)
        assert analyze_resp.status_code == 200, f"Analyze failed with status {analyze_resp.status_code}"
        analyze_content_type = analyze_resp.headers.get('Content-Type','')
        assert 'application/json' in analyze_content_type, f"Analyze response not JSON, got: {analyze_content_type}"
        analyze_json = analyze_resp.json()
        assert analyze_json, "Analyze response is empty"
        if isinstance(analyze_json, dict):
            assert any(key in analyze_json for key in ("tasks", "candidates", "ai_tasks")), "No AI task candidates found in response"
        elif isinstance(analyze_json, list):
            assert len(analyze_json) > 0, "AI task candidates list is empty"
        else:
            assert False, "Unexpected analyze response format"

        invalid_payload = {
            "file_id": "invalid_id"
        }
        error_resp = requests.post(analyze_url, json=invalid_payload, timeout=TIMEOUT)
        assert error_resp.status_code == 400, f"Expected 400 for invalid file_id but got {error_resp.status_code}"

        missing_payload = {}
        error_missing_resp = requests.post(analyze_url, json=missing_payload, timeout=TIMEOUT)
        assert error_missing_resp.status_code == 400, f"Expected 400 for missing file_id but got {error_missing_resp.status_code}"

    finally:
        pass

test_TC005_analyze_file_with_openai()
