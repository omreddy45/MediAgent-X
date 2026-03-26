"""
Profile Agent
─────────────
Part of MediAgent-X multi-agent healthcare system.

RULES:
  • Always consider patient history, medications, allergies, and age
  • Never provide exact medication dosage — use "age-appropriate dosage"
  • Prioritize patient safety above all
  • If uncertain, ask follow-up questions
  • Provide structured JSON output only
  • Be concise but medically logical

INPUT:  Patient data (context dict)
TASK:   Extract key details + classify age group
OUTPUT: Structured JSON →
        {
          "age": int,
          "age_group": "child" | "adult" | "elderly",
          "conditions": [],
          "medications": [],
          "allergies": []
        }

Age Classification:
  0–12  → child
  13–59 → adult
  60+   → elderly
"""

import time
import json
from typing import Dict, Any, List

from backend.models.schemas import AgentResult
from backend.utils.age_utils import get_age_group


class ProfileAgent:
    """
    Patient Profile Agent — extracts, validates, and structures
    patient data into a standardized profile.

    Enriches the shared context with age_group and a structured
    patient_profile JSON for downstream agents to consume.
    """

    name = "ProfileAgent"

    async def run(self, context: Dict[str, Any]) -> AgentResult:
        start = time.time()

        findings: List[str] = []
        warnings: List[str] = []
        follow_ups: List[str] = []

        # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
        # 1. Extract key details from context
        # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

        age = context.get("age", 0)
        conditions = context.get("medical_history", []) or context.get("conditions", [])
        medications = context.get("current_medications", []) or context.get("medications", [])
        allergies = context.get("allergies", [])

        # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
        # 2. Classify age group (0–12 child, 13–59 adult, 60+ elderly)
        # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

        age_group = get_age_group(age)

        # Enrich shared context for downstream agents
        context["age_group"] = age_group

        # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
        # 3. Build structured profile JSON
        # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

        patient_profile = {
            "age": age,
            "age_group": age_group,
            "conditions": conditions,
            "medications": medications,
            "allergies": allergies,
        }

        # Store structured profile in context for other agents
        context["patient_profile"] = patient_profile

        # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
        # 4. Validate & flag missing data
        # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

        # Age
        findings.append(f"Age: {age} → classified as '{age_group}'")

        if age == 0:
            warnings.append("Age is 0 or missing — verify patient age.")
            follow_ups.append("What is the patient's exact age?")

        # Conditions
        if conditions:
            findings.append(f"Conditions: {', '.join(conditions)}")
        else:
            warnings.append("No medical conditions listed.")
            follow_ups.append("Do you have any past or current medical conditions?")

        # Medications
        if medications:
            findings.append(f"Medications: {', '.join(medications)}")
            # Safety: flag that dosages are NOT tracked
            findings.append(
                "Note: No exact dosages stored — "
                "all treatment uses age-appropriate dosage only."
            )
        else:
            warnings.append("No current medications listed.")
            follow_ups.append(
                "Are you currently taking any medications, "
                "including over-the-counter or supplements?"
            )

        # Allergies
        if allergies:
            findings.append(f"Allergies: {', '.join(allergies)}")
        else:
            warnings.append("No allergies listed — confirm with patient.")
            follow_ups.append("Do you have any known drug, food, or environmental allergies?")

        # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
        # 5. Age-group-specific safety notes
        # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

        if age_group == "child":
            warnings.append(
                "Pediatric patient (0–12): Use only child-safe formulations. "
                "All dosing must be weight-based and prescribed by a pediatrician."
            )
        elif age_group == "elderly":
            warnings.append(
                "Elderly patient (60+): Start low, go slow. "
                "Monitor for fall risk, renal/hepatic function, and polypharmacy."
            )

        # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
        # 6. Compute confidence
        # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

        data_completeness = sum([
            bool(age > 0),
            bool(conditions),
            bool(medications),
            bool(allergies),
        ])
        # 4/4 = 0.95, 3/4 = 0.80, 2/4 = 0.65, 1/4 = 0.50, 0/4 = 0.30
        confidence = min(0.30 + (data_completeness * 0.1625), 0.95)

        elapsed = round(time.time() - start, 3)

        return AgentResult(
            agent_name=self.name,
            findings=findings,
            recommendations=[
                "Patient profile structured and ready for analysis.",
                f"Age-appropriate care protocol: {age_group}.",
            ],
            confidence=round(confidence, 2),
            follow_up_questions=follow_ups,
            warnings=warnings,
            metadata={
                "patient_profile": patient_profile,
                "execution_time_seconds": elapsed,
            },
        )
