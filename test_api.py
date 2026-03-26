import requests
import os

pdf_path = "test_report.pdf"
URL = "http://127.0.0.1:8000/api/v1/upload-report"

# We'll just grab any existing PDF from uploads to try
test_pdf = None
for root, dirs, files in os.walk("uploads"):
    for f in files:
        if f.endswith(".pdf"):
            test_pdf = os.path.join(root, f)
            break
    if test_pdf: break

if test_pdf:
    print(f"Uploading {test_pdf} to API...")
    with open(test_pdf, "rb") as f:
        files = {"file": (os.path.basename(test_pdf), f.read(), "application/pdf")}
    data = {"user_id": "TEST_DB_FIX"}
    
    resp = requests.post(URL, files=files, data=data)
    print("Response Code:", resp.status_code)
    import json
    print("Response Body:", json.dumps(resp.json(), indent=2))
else:
    print("No PDFs found to test.")
