"""
Patient Route — GET /patient/{user_id}
Fetches patient data from Firestore or in-memory fallback.
"""

from fastapi import APIRouter, HTTPException

from backend.models.schemas import APIResponse
from backend.utils.firebase import get_doc, is_firestore_available
from backend.routes.register import _fallback_store

router = APIRouter()


@router.get("/patient/{user_id}", response_model=APIResponse)
async def get_patient(user_id: str):
    """
    Retrieve a patient profile by user_id.

    Looks up in Firestore first, falls back to in-memory store.
    Returns full patient data including age_group and lab_values.
    """
    try:
        patient = None

        # Try Firestore first
        if is_firestore_available():
            patient = await get_doc("patients", user_id)

        # Fallback: in-memory
        if not patient and user_id in _fallback_store:
            patient = _fallback_store[user_id]

        if not patient:
            raise HTTPException(
                status_code=404,
                detail=f"Patient with user_id '{user_id}' not found."
            )

        return APIResponse(
            success=True,
            message="Patient data retrieved successfully.",
            data=patient,
        )

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to retrieve patient: {str(e)}"
        )


@router.get("/consultations/{user_id}", response_model=APIResponse)
async def get_patient_consultations(user_id: str):
    """Retrieve all past consultations for a patient."""
    try:
        from backend.utils.firebase import get_db
        import asyncio
        db = get_db()
        if not db:
            return APIResponse(success=True, message="No DB", data={"consultations": []})
            
        def _fetch():
            from google.cloud.firestore import Query
            query = db.collection(f"patients/{user_id}/consultations").order_by("timestamp", direction=Query.DESCENDING)
            return [{"id": doc.id, **doc.to_dict()} for doc in query.stream()]
            
        consultations = await asyncio.to_thread(_fetch)
        return APIResponse(
            success=True,
            message=f"Retrieved {len(consultations)} consultations.",
            data={"consultations": consultations}
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/reports/{user_id}", response_model=APIResponse)
async def get_patient_reports(user_id: str):
    """Retrieve all uploaded reports for a patient."""
    try:
        from backend.utils.firebase import get_db
        import asyncio
        db = get_db()
        if not db:
            return APIResponse(success=True, message="No DB", data={"reports": []})
            
        def _fetch():
            from google.cloud.firestore import Query
            query = db.collection(f"patients/{user_id}/reports").order_by("uploaded_at", direction=Query.DESCENDING)
            return [{"id": doc.id, **doc.to_dict()} for doc in query.stream()]
            
        reports = await asyncio.to_thread(_fetch)
        return APIResponse(
            success=True,
            message=f"Retrieved {len(reports)} reports.",
            data={"reports": reports}
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
