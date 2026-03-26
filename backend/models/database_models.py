"""
MediAgent-X Database Models
Firestore document builders for patients, consultations, and reports.
"""

from typing import Dict, Any, Optional, List
from datetime import datetime


def patient_document(
    user_id: str,
    name: str,
    age: int,
    age_group: str,
    gender: str = "other",
    conditions: List[str] = None,
    medications: List[str] = None,
    allergies: List[str] = None,
    lab_values: Dict[str, Any] = None,
) -> Dict[str, Any]:
    """Build a Firestore-ready patient document."""
    return {
        "user_id": user_id,
        "name": name,
        "age": age,
        "age_group": age_group,
        "gender": gender,
        "conditions": conditions or [],
        "medications": medications or [],
        "allergies": allergies or [],
        "lab_values": lab_values or {},
        "created_at": datetime.utcnow().isoformat(),
        "updated_at": datetime.utcnow().isoformat(),
    }


def consultation_document(
    consultation_id: str,
    user_id: str,
    symptoms: List[str],
    diagnosis: str = "",
    recommendations: str = "",
    risk_factors: List[str] = None,
    follow_up_questions: List[str] = None,
    agent_reports: List[Dict[str, Any]] = None,
    confidence: float = 0.0,
) -> Dict[str, Any]:
    """Build a Firestore-ready consultation document."""
    return {
        "consultation_id": consultation_id,
        "user_id": user_id,
        "symptoms": symptoms,
        "diagnosis": diagnosis,
        "recommendations": recommendations,
        "risk_factors": risk_factors or [],
        "follow_up_questions": follow_up_questions or [],
        "agent_reports": agent_reports or [],
        "confidence": confidence,
        "timestamp": datetime.utcnow().isoformat(),
        "disclaimer": (
            "This is NOT a medical diagnosis. "
            "Always consult a qualified healthcare professional."
        ),
    }


def report_document(
    user_id: str,
    consultation_id: str,
    pdf_path: Optional[str] = None,
    emailed: bool = False,
) -> Dict[str, Any]:
    """Build a Firestore-ready report metadata document."""
    return {
        "user_id": user_id,
        "consultation_id": consultation_id,
        "pdf_path": pdf_path,
        "emailed": emailed,
        "created_at": datetime.utcnow().isoformat(),
    }
