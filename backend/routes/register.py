"""
Register Route — POST /register
Saves a new patient profile to Firestore with auto age-group classification.
"""

import uuid
from datetime import datetime
from fastapi import APIRouter, HTTPException

from backend.models.schemas import RegisterRequest, APIResponse
from backend.utils.firebase import create_doc, get_doc, is_firestore_available
from backend.utils.age_utils import classify_age_group

router = APIRouter()

# In-memory fallback when Firestore is unavailable
_fallback_store = {}


@router.post("/register", response_model=APIResponse)
async def register_patient(req: RegisterRequest):
    """
    Register a new patient.

    Saves patient profile to Firestore 'patients' collection.
    Auto-classifies age group (child / adult / elderly).
    Falls back to in-memory store if Firestore is unavailable.
    """
    try:
        # Generate unique user_id
        user_id = str(uuid.uuid4())[:8]

        # Auto-classify age group
        age_group = classify_age_group(req.age)

        # Build patient document
        patient_data = {
            "user_id": user_id,
            "name": req.name,
            "email": req.email or "",
            "age": req.age,
            "age_group": age_group,
            "gender": req.gender or "other",
            "conditions": req.conditions,
            "medications": req.medications,
            "allergies": req.allergies,
            "lab_values": req.lab_values,
            "created_at": datetime.utcnow().isoformat(),
            "updated_at": datetime.utcnow().isoformat(),
        }

        # Save to Firestore
        if is_firestore_available():
            doc_id = await create_doc("patients", patient_data, doc_id=user_id)
            if not doc_id:
                raise HTTPException(
                    status_code=500,
                    detail="Failed to save patient to Firestore."
                )
        else:
            # Fallback: in-memory
            _fallback_store[user_id] = patient_data

        return APIResponse(
            success=True,
            message=f"Patient '{req.name}' registered successfully.",
            data={
                "user_id": user_id,
                "name": req.name,
                "age": req.age,
                "age_group": age_group,
                "conditions": req.conditions,
                "medications": req.medications,
                "allergies": req.allergies,
                "lab_values": req.lab_values,
                "storage": "firestore" if is_firestore_available() else "in-memory",
            },
        )

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Registration failed: {str(e)}"
        )
