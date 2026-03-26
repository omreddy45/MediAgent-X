"""
MediAgent-X Schemas
All Pydantic models for routes, agents, and Firestore documents.
"""

from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any
from datetime import datetime
from enum import Enum


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# Enums
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

class Gender(str, Enum):
    MALE = "male"
    FEMALE = "female"
    OTHER = "other"


class AgeGroup(str, Enum):
    CHILD = "child"       # 0–17
    ADULT = "adult"       # 18–64
    ELDERLY = "elderly"   # 65+


class Severity(str, Enum):
    MILD = "mild"
    MODERATE = "moderate"
    SEVERE = "severe"


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# Firestore Data Models
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

class PatientDocument(BaseModel):
    """Firestore 'patients' collection document."""
    user_id: str
    name: str
    email: Optional[str] = None
    age: int = Field(ge=0, le=150)
    age_group: str                      # child | adult | elderly
    conditions: List[str] = []          # past / current conditions
    medications: List[str] = []         # current medications (no dosages)
    allergies: List[str] = []           # known allergies
    lab_values: Dict[str, Any] = {}     # key-value lab results
    created_at: str = ""
    updated_at: str = ""


class ConsultationDocument(BaseModel):
    """Firestore 'consultations' collection document."""
    consultation_id: Optional[str] = None
    user_id: str
    symptoms: List[str]
    diagnosis: str = ""                 # high-level diagnosis summary
    recommendations: str = ""
    risk_factors: List[str] = []
    follow_up_questions: List[str] = []
    agent_reports: List[Dict[str, Any]] = []
    confidence: float = 0.0
    timestamp: str = ""
    disclaimer: str = (
        "This is NOT a medical diagnosis. "
        "Always consult a qualified healthcare professional."
    )


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# Agent Result
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

class AgentResult(BaseModel):
    """Standardized result returned by every agent."""
    agent_name: str
    findings: List[str] = Field(default_factory=list)
    recommendations: List[str] = Field(default_factory=list)
    confidence: float = Field(default=0.0, ge=0.0, le=1.0)
    follow_up_questions: List[str] = Field(default_factory=list)
    warnings: List[str] = Field(default_factory=list)
    raw_output: Optional[str] = None
    metadata: Dict[str, Any] = Field(default_factory=dict)
    error: Optional[str] = None


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# API Requests
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

class RegisterRequest(BaseModel):
    """POST /register — register a new patient."""
    name: str = Field(..., min_length=1, max_length=200)
    email: Optional[str] = Field(None, max_length=150)
    age: int = Field(..., ge=0, le=150)
    gender: Optional[str] = "other"
    conditions: List[str] = Field(default_factory=list)
    medications: List[str] = Field(default_factory=list)
    allergies: List[str] = Field(default_factory=list)
    lab_values: Dict[str, Any] = Field(default_factory=dict)

    class Config:
        json_schema_extra = {
            "example": {
                "name": "John Doe",
                "age": 45,
                "gender": "male",
                "conditions": ["Hypertension", "Type 2 Diabetes"],
                "medications": ["Metformin", "Lisinopril"],
                "allergies": ["Penicillin"],
                "lab_values": {"blood_pressure": "140/90", "hba1c": "7.2"}
            }
        }


class ConsultRequest(BaseModel):
    """POST /consult — submit symptoms for agent analysis."""
    user_id: str = Field(..., min_length=1)
    symptoms: List[str] = Field(..., min_length=1)
    additional_notes: Optional[str] = None
    patient_profile_override: Optional[Dict[str, Any]] = None
    extra_answers: Dict[str, str] = Field(default_factory=dict, description="Answers to follow-up questions from the Questioning Agent")
    report_data: Optional[Dict[str, Any]] = Field(default=None, description="Extracted data from uploaded medical report")

    class Config:
        json_schema_extra = {
            "example": {
                "user_id": "abc123",
                "symptoms": ["persistent headache", "blurred vision", "fatigue"],
                "additional_notes": "Symptoms started 3 days ago",
                "patient_profile_override": {
                    "name": "John Doe",
                    "age": 45,
                    "conditions": ["hypertension"],
                    "medications": ["lisinopril"],
                    "allergies": []
                }
            }
        }


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# API Responses
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

class APIResponse(BaseModel):
    """Standard API response wrapper."""
    success: bool
    message: str
    data: Optional[Dict[str, Any]] = None
    error: Optional[str] = None


class ConsultResponseData(BaseModel):
    patient_summary: Dict[str, Any] = {}
    conditions: List[str] = []
    treatment: List[str] = []
    avoid: List[str] = []
    risk_level: str = "UNKNOWN"
    confidence: str = "0%"
    explanation: List[str] = []
    age_consideration: str = ""
    timeline: List[str] = []
    questions: List[str] = []
    report_pdf: Optional[str] = None

from typing import Literal

class ConsultResponse(BaseModel):
    """POST /consult response exactly mimicking user requirements."""
    status: Literal["success", "error", "need_more_info"] = "success"
    data: Optional[ConsultResponseData] = None
    question: Optional[str] = None
    iteration_logs: List[str] = Field(default_factory=list)
    profile_suggestion: str = ""
    logs: List[Dict[str, Any]] = Field(default_factory=list)


class UploadResponse(BaseModel):
    """POST /upload-report response."""
    success: bool
    message: str
    filename: str
    file_path: str
    user_id: Optional[str] = None
