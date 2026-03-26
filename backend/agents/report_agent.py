"""
Report Generator Agent
──────────────────────
Part of MediAgent-X multi-agent healthcare system.

RULES:
  • Generates the final structured payload for PDF generation.
  • Aggregates data: patient profile, diagnosis, confidence, medications,
    warnings, explainability section, and age considerations.
  • Includes clear explainability ("Why this decision").
  • Adds the mandatory disclaimer.
  • Provide structured JSON output only.

INPUT:
  • context containing all previous agent outputs

OUTPUT:
  {
    "patient_summary": {},
    "symptoms": [],
    "conditions": [],
    "treatment": [],
    "avoid": [],
    "risk_level": "",
    "explanation": [],
    "age_consideration": "",
    "doctor_recommendation": "",
    "disclaimer": "This is not a medical diagnosis. Please consult a doctor."
  }
"""

import time
from typing import Dict, Any, List

from backend.models.schemas import AgentResult
from backend.utils.age_utils import get_age_group


class ReportAgent:
    """
    Report Generator Agent — compiles all clinical data, reasoning,
    and safety warnings into a final structured payload optimized for
    downstream PDF report generation.
    """

    name = "ReportAgent"

    # Mandatory legal disclaimer
    DISCLAIMER = "⚠️ This is not a medical diagnosis. Please consult a doctor."

    async def run(self, context: Dict[str, Any]) -> AgentResult:
        start = time.time()
        findings = []

        # ── 1. Patient Summary ──
        age = context.get("age", "Unknown")
        age_group = context.get("age_group") or get_age_group(age) if isinstance(age, int) else "Unknown"
        symptoms = context.get("symptoms", [])
        history = context.get("medical_history", []) or context.get("conditions", [])
        medications = context.get("current_medications", []) or context.get("medications", [])
        allergies = context.get("allergies", [])
        
        patient_summary = {
            "name": context.get("patient_name", "Patient"),
            "age": age,
            "age_group": age_group,
            "medical_history": history,
            "current_medications": medications,
            "allergies": allergies
        }

        # ── 2. Conditions (Diagnosis) ──
        research_output = context.get("research_output", {})
        conditions = [
            c.get("name", "") for c in research_output.get("conditions", [])
        ]

        # ── 3. Treatment (just names, no notes — clean) ──
        treatment_output = context.get("treatment_output", {})
        treatments = []
        for t in treatment_output.get("treatment", []):
            if isinstance(t, dict):
                treatments.append(t.get("name", ""))
            else:
                treatments.append(str(t))
        doc_rec = treatment_output.get("doctor_recommendation", "")
        # Prefer dynamic AgeConsiderationAgent output over static treatment age_note
        age_consideration = context.get("age_consideration_output", "") or treatment_output.get("age_note", "")

        # ── 4. Risk & Avoid ──
        safety_output = context.get("safety_output", {})
        avoid_list = safety_output.get("avoid", [])
        risk_level = safety_output.get("risk_level", "UNKNOWN")

        # ── 5. Explainability (max 5 concise lines) ──
        explanation_output = context.get("explanation_output", {})
        why_list = explanation_output.get("why", [])
        why_not_list = explanation_output.get("why_not", [])

        explanations = []
        for w in why_list:
            if isinstance(w, str):
                explanations.append(w)
            elif isinstance(w, dict):
                explanations.append(f"WHY {w.get('treatment', '')}: {w.get('reason', '')}")
        for wn in why_not_list:
            if isinstance(wn, str):
                explanations.append(wn)
            elif isinstance(wn, dict):
                explanations.append(f"WHY AVOID {wn.get('treatment', '')}: {wn.get('reason', '')}")
        explanations = explanations[:5]  # Cap to 5

        # ── 6. Follow-up questions (from clinical reasoning) ──
        clinical_reasoning = context.get("clinical_reasoning", {})
        follow_ups = clinical_reasoning.get("follow_ups", [])
        # Also gather from agent reports
        for r in context.get("agent_reports", []):
            if isinstance(r, dict):
                follow_ups.extend(r.get("follow_up_questions", []))
        # Deduplicate and cap to 5
        follow_ups = list(dict.fromkeys(follow_ups))[:5]

        # ── 7. Risk factors (from context agent) ──
        risk_flags = clinical_reasoning.get("risk_flags", [])

        # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
        # Build Output Structure
        # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

        report_payload = {
            "patient_summary": patient_summary,
            "symptoms": symptoms,
            "conditions": conditions,
            "treatment": treatments,
            "avoid": avoid_list,
            "risk_level": risk_level,
            "explanation": explanations,
            "age_consideration": age_consideration,
            "questions": follow_ups,
            "doctor_recommendation": doc_rec,
            "disclaimer": self.DISCLAIMER
        }

        context["report_payload"] = report_payload
        findings.append("Successfully compiled final report payload.")

        elapsed = round(time.time() - start, 3)

        return AgentResult(
            agent_name=self.name,
            findings=findings,
            recommendations=["Generate PDF report using this payload."],
            confidence=0.99,
            follow_up_questions=[],
            warnings=[],
            metadata={
                "report_payload": report_payload,
                "execution_time_seconds": elapsed,
            },
        )
