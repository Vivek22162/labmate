import requests
import io

BASE_URL = "http://localhost:3000"
UPLOAD_ENDPOINT = f"{BASE_URL}/api/upload"
TIMEOUT = 30


def test_upload_assignment_files_docx_pdf_txt():
    # Prepare sample content for the three file types
    docx_content = (
        b"PK\x03\x04\x14\x00\x06\x00\x08\x00\x00\x00!\x00\xbd\x85\x92\xdb\x0c"
        b"\x00\x00\x00\x0c\x00\x00\x00\x13\x00\x00\x00[Content_Types].xml"
    )
    pdf_content = b"%PDF-1.4\n1 0 obj\n<< /Type /Catalog /Pages 2 0 R >>\nendobj\n"
    txt_content = b"print('Hello, LabMate AI!')\nThis is a plain text assignment.\n"

    files_to_test = [
        ("file.docx", docx_content, "application/vnd.openxmlformats-officedocument.wordprocessingml.document"),
        ("file.pdf", pdf_content, "application/pdf"),
        ("file.txt", txt_content, "text/plain"),
    ]

    for filename, content, mime_type in files_to_test:
        files = {
            "file": (filename, io.BytesIO(content), mime_type),
        }
        try:
            response = requests.post(UPLOAD_ENDPOINT, files=files, timeout=TIMEOUT)
        except requests.RequestException as e:
            assert False, f"Request to upload {filename} failed: {e}"

        assert response.status_code == 200, f"Expected 200 OK for {filename}, got {response.status_code}"
        try:
            data = response.json()
        except Exception as e:
            assert False, f"Response for {filename} is not valid JSON: {e}"

        # Validate response contains expected metadata keys
        expected_keys = {"id", "filename", "content_type", "size", "upload_time"}
        assert expected_keys.issubset(data.keys()), f"Response metadata keys missing for {filename}"

        assert data["filename"] == filename, f"Filename mismatch in response for {filename}"

        # Validate content type matches expected (allow some leniency for plain text)
        if filename.endswith(".txt"):
            assert data["content_type"].startswith("text/"), f"Content type mismatch for {filename}"
        else:
            assert data["content_type"] == mime_type, f"Content type mismatch for {filename}"

        # Size should match uploaded content length
        assert data["size"] == len(content), f"Size mismatch for {filename}"


test_upload_assignment_files_docx_pdf_txt()