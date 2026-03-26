"""
Upload Report Route — POST /upload-report
Accepts PDF or image file uploads, extracts text, runs ParserAgent + ExtractionAgent,
and returns structured medical data alongside the saved file.
"""

import os
import uuid
import asyncio
from datetime import datetime
from fastapi import APIRouter, HTTPException, UploadFile, File, Form
from typing import Optional

from backend.models.schemas import UploadResponse
from config.settings import get_settings

router = APIRouter()

# Allowed file types
ALLOWED_EXTENSIONS = {".pdf", ".png", ".jpg", ".jpeg", ".bmp", ".tiff", ".webp"}
MAX_FILE_SIZE_MB = 20


def extract_text_from_pdf(file_bytes: bytes) -> str:
    """Extract text from PDF bytes using pdfplumber."""
    try:
        import pdfplumber
        import io
        text_parts = []
        with pdfplumber.open(io.BytesIO(file_bytes)) as pdf:
            for page in pdf.pages:
                page_text = page.extract_text()
                if page_text:
                    text_parts.append(page_text)
                # Also try to extract tables
                tables = page.extract_tables()
                for table in tables:
                    for row in table:
                        if row:
                            row_text = " | ".join([cell or "" for cell in row])
                            text_parts.append(row_text)
        result = "\n".join(text_parts)
        # Clean up common PDF rendering artifacts like (cid:127)
        import re
        result = re.sub(r'\(cid:\d+\)', '-', result)
        print(f"📄 PDF extracted: {len(result)} characters from {len(pdf.pages) if 'pdf' in dir() else '?'} pages")
        return result
    except Exception as e:
        print(f"❌ PDF extraction error: {e}")
        return ""


def extract_text_from_image(file_bytes: bytes) -> str:
    """Extract text from image bytes using OCR (pytesseract) if available."""
    try:
        from PIL import Image
        import pytesseract
        import io
        img = Image.open(io.BytesIO(file_bytes))
        text = pytesseract.image_to_string(img)
        return text
    except ImportError:
        # pytesseract not installed — return empty
        return ""
    except Exception as e:
        print(f"OCR extraction error: {e}")
        return ""


@router.post("/upload-report")
async def upload_report(
    file: UploadFile = File(..., description="PDF or image file"),
    user_id: Optional[str] = Form(default=None, description="Patient user_id to link"),
):
    """
    Upload a medical report (PDF or image).
    Extracts text → runs ParserAgent → ExtractionAgent → returns structured data.
    """
    try:
        settings = get_settings()

        # ── Validate extension ──
        _, ext = os.path.splitext(file.filename or "")
        ext = ext.lower()
        if ext not in ALLOWED_EXTENSIONS:
            raise HTTPException(
                status_code=400,
                detail=(
                    f"Unsupported file type '{ext}'. "
                    f"Allowed: {', '.join(sorted(ALLOWED_EXTENSIONS))}"
                ),
            )

        # ── Read file contents ──
        contents = await file.read()
        file_size_mb = len(contents) / (1024 * 1024)

        if file_size_mb > MAX_FILE_SIZE_MB:
            raise HTTPException(
                status_code=400,
                detail=f"File too large ({file_size_mb:.1f} MB). Max: {MAX_FILE_SIZE_MB} MB."
            )

        # ── Build unique filename & save ──
        unique_id = str(uuid.uuid4())[:8]
        timestamp = datetime.utcnow().strftime("%Y%m%d_%H%M%S")
        safe_name = f"{timestamp}_{unique_id}{ext}"

        if user_id:
            user_dir = os.path.join(settings.upload_path, user_id)
            os.makedirs(user_dir, exist_ok=True)
            file_path = os.path.join(user_dir, safe_name)
        else:
            os.makedirs(settings.upload_path, exist_ok=True)
            file_path = os.path.join(settings.upload_path, safe_name)

        with open(file_path, "wb") as f:
            f.write(contents)

        # ── Extract text from the file ──
        raw_text = ""
        if ext == ".pdf":
            raw_text = extract_text_from_pdf(contents)
        elif ext in {".png", ".jpg", ".jpeg", ".bmp", ".tiff", ".webp"}:
            raw_text = extract_text_from_image(contents)

        print(f"📋 Raw text extracted: {len(raw_text)} chars | File: {file.filename} | Size: {file_size_mb:.2f} MB")
        if raw_text:
            print(f"📋 Preview: {raw_text[:200]}...")

        # ── Run ParserAgent + ExtractionAgent on extracted text ──
        extracted_data = {
            "conditions": [],
            "medications": [],
            "lab_values": {},
            "allergies": [],
            "raw_text_preview": raw_text[:500] if raw_text else "",
        }

        if raw_text and len(raw_text.strip()) > 10:
            from backend.agents.parser_agent import ParserAgent
            from backend.agents.extraction_agent import ExtractionAgent

            # Run parser
            parse_context = {"raw_text": raw_text}
            parser = ParserAgent()
            await parser.run(parse_context)
            clean_text = parse_context.get("parser_output", {}).get("clean_text", raw_text)

            # Run extraction
            extract_context = {"clean_text": clean_text}
            extractor = ExtractionAgent()
            await extractor.run(extract_context)
            extraction_output = extract_context.get("extraction_output", {})

            extracted_data = {
                "conditions": extraction_output.get("conditions", []),
                "medications": extraction_output.get("medications", []),
                "lab_values": extraction_output.get("lab_values", {}),
                "allergies": extraction_output.get("allergies", []),
                "raw_text_preview": clean_text[:500],
            }

        # ── Save report data to Firestore ──
        from backend.utils.firebase import create_doc, is_firestore_available
        report_doc_id = None
        if is_firestore_available():
            file_size_kb = len(contents) / 1024
            active_id = user_id or "anonymous"
            report_record = {
                "user_id": active_id,
                "filename": safe_name,
                "file_size_kb": round(file_size_kb, 2),
                "extracted_data": extracted_data,
                "uploaded_at": datetime.utcnow().isoformat(),
            }
            report_doc_id = await create_doc(f"patients/{active_id}/reports", report_record)

        return {
            "success": True,
            "message": f"Report uploaded and analyzed ({file_size_mb:.1f} MB).",
            "filename": safe_name,
            "file_path": file_path,
            "user_id": user_id,
            "report_id": report_doc_id,
            "extracted_data": extracted_data,
            "storage": "firestore" if report_doc_id else "local-only",
        }

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Upload failed: {str(e)}"
        )
