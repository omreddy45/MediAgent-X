from backend.routes.upload import extract_text_from_pdf
import os

# Find a PDF to test
found = False
for root, dirs, files in os.walk("uploads"):
    for f in files:
        if f.endswith(".pdf"):
            path = os.path.join(root, f)
            with open(path, "rb") as fp:
                data = fp.read()
            print(f"Testing: {path} ({len(data)} bytes)")
            text = extract_text_from_pdf(data)
            print(f"Extracted: {len(text)} chars")
            if text:
                print(f"Preview:\n{text[:500]}")
            else:
                print("NO TEXT EXTRACTED!")
            found = True
            break
    if found:
        break
