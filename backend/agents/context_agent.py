"""
Context Agent — Medical Reasoning Agent
────────────────────────────────────────
Part of MediAgent-X multi-agent healthcare system.

RULES:
  • Always consider patient history, medications, allergies, and age
  • Never provide exact medication dosage — use "age-appropriate dosage"
  • Prioritize patient safety above all
  • If uncertain, ask follow-up questions
  • Provide structured JSON output only
  • Be concise but medically logical

INPUT:
  • patient profile (from ProfileAgent)
  • symptoms

TASK:
  1. Combine: symptoms + medical history + medications + age group
  2. Identify risk signals
  3. Generate a concise clinical summary

OUTPUT:
  {
    "summary": "",
    "risk_flags": []
  }
"""

import time
from typing import Dict, Any, List

from backend.models.schemas import AgentResult


class ContextAgent:
    """
    Medical Reasoning Agent — combines all patient data into a
    clinical summary and identifies risk signals.
    """

    name = "ContextAgent"

    # ── Known risk patterns ──
    # Maps condition keywords to risk flags when combined with symptoms or medications
    CHRONIC_RISK_MAP = {
        "diabetes": {
            "keywords": ["fatigue", "blurred vision", "thirst", "frequent urination", "weight loss"],
            "flag": "Diabetic patient — monitor for hyperglycemia/hypoglycemia complications.",
        },
        "hypertension": {
            "keywords": ["headache", "dizziness", "chest pain", "shortness of breath", "nosebleed"],
            "flag": "Hypertensive patient — symptoms may indicate blood pressure crisis.",
        },
        "heart": {
            "keywords": ["chest pain", "palpitations", "shortness of breath", "swelling", "fatigue"],
            "flag": "Cardiac history — symptoms may indicate cardiac event. Urgent evaluation recommended.",
        },
        "kidney": {
            "keywords": ["swelling", "fatigue", "nausea", "decreased urine", "confusion"],
            "flag": "Renal disease — monitor kidney function. Adjust renally-cleared medications.",
        },
        "liver": {
            "keywords": ["jaundice", "fatigue", "nausea", "abdominal pain", "swelling"],
            "flag": "Hepatic disease — avoid hepatotoxic drugs. Monitor liver enzymes.",
        },
        "asthma": {
            "keywords": ["wheezing", "cough", "shortness of breath", "chest tightness"],
            "flag": "Asthma patient — avoid beta-blockers and NSAIDs where contraindicated.",
        },
        "copd": {
            "keywords": ["cough", "shortness of breath", "wheezing", "sputum"],
            "flag": "COPD patient — respiratory symptoms may indicate exacerbation.",
        },
    }

    # Medication-related risk signals
    MEDICATION_RISKS = {
        "warfarin": "Patient on anticoagulant — bleeding risk. Avoid NSAIDs, monitor INR.",
        "insulin": "Patient on insulin — hypoglycemia risk. Monitor blood glucose.",
        "metformin": "Patient on metformin — monitor renal function. Risk of lactic acidosis.",
        "steroid": "Patient on steroids — immunosuppression risk. Watch for infections.",
        "opioid": "Patient on opioids — respiratory depression risk. Avoid sedating combinations.",
        "benzodiazepine": "Patient on benzodiazepine — sedation/fall risk, especially in elderly.",
    }

    # Age-group-specific baseline risks
    AGE_RISKS = {
        "child": "Pediatric patient (0–12) — weight-based dosing required. Avoid adult formulations.",
        "elderly": "Elderly patient (60+) — increased fall risk, polypharmacy concerns, renal/hepatic decline.",
    }

    async def run(self, context: Dict[str, Any]) -> AgentResult:
        start = time.time()

        findings: List[str] = []
        risk_flags: List[str] = []
        follow_ups: List[str] = []

        # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
        # 1. Extract all patient data
        # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

        symptoms = context.get("symptoms", [])
        conditions = context.get("medical_history", []) or context.get("conditions", [])
        medications = context.get("current_medications", []) or context.get("medications", [])
        allergies = context.get("allergies", [])
        age = context.get("age", 0)
        age_group = context.get("age_group", "adult")
        notes = context.get("additional_notes", "")

        symptoms_lower = [s.lower() for s in symptoms]
        conditions_lower = [c.lower() for c in conditions]
        medications_lower = [m.lower() for m in medications]

        # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
        # 2. Combine into clinical context
        # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

        # ── Build concise clinical summary (1-2 sentences) ──
        symptom_str = ', '.join(symptoms) if symptoms else 'no reported symptoms'
        clinical_summary = f"{age}yo {age_group} presenting with {symptom_str}."
        if conditions:
            clinical_summary += f" Hx: {', '.join(conditions)}."
        if medications:
            clinical_summary += f" On: {', '.join(medications)}."

        findings.append(clinical_summary)

        # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
        # 3. Identify risk signals
        # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

        # 3a. Chronic condition + symptom overlap risks (clean, no emoji)
        for condition_key, risk_info in self.CHRONIC_RISK_MAP.items():
            has_condition = any(condition_key in c for c in conditions_lower)
            if has_condition:
                overlapping = [
                    s for s in symptoms_lower
                    if any(kw in s for kw in risk_info["keywords"])
                ]
                if overlapping:
                    risk_flags.append(risk_info['flag'])

        # 3b. Medication-related risks
        for med_key, med_warning in self.MEDICATION_RISKS.items():
            if any(med_key in m for m in medications_lower):
                risk_flags.append(med_warning)

        # 3c. Age-group-specific risks
        if age_group in self.AGE_RISKS:
            risk_flags.append(self.AGE_RISKS[age_group])

        # 3d. Allergy vs medication conflict
        for allergy in [a.lower() for a in allergies]:
            for med in medications_lower:
                if allergy in med or med in allergy:
                    risk_flags.append(
                        f"CRITICAL: Patient allergic to '{allergy}' "
                        f"but currently taking '{med}' — immediate review required."
                    )

        # 3e. Urgent symptom signals
        urgent_symptoms = ["chest pain", "difficulty breathing", "severe bleeding",
                           "loss of consciousness", "seizure", "stroke", "anaphylaxis"]
        urgent_found = [s for s in symptoms_lower if any(u in s for u in urgent_symptoms)]
        if urgent_found:
            risk_flags.append(
                f"URGENT: Symptoms ({', '.join(urgent_found)}) may require immediate evaluation."
            )

        # 3f. Smart follow-ups — only ask for MISSING critical info
        if not conditions and not medications:
            follow_ups.append("Do you have any existing medical conditions or take any medications?")
        if len(symptoms) == 1:
            follow_ups.append(f"Can you describe '{symptoms[0]}' in more detail — severity, duration, onset?")

        # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
        # 4. Store structured output in context
        # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

        reasoning_output = {
            "summary": clinical_summary,
            "risk_flags": risk_flags,
        }
        context["clinical_reasoning"] = reasoning_output
        context["unified_context"] = clinical_summary

        # Summary finding
        if risk_flags:
            findings.append(f"Identified {len(risk_flags)} risk signal(s) requiring attention.")
        else:
            findings.append("No immediate risk signals identified.")

        elapsed = round(time.time() - start, 3)

        return AgentResult(
            agent_name=self.name,
            findings=findings,
            recommendations=[
                "Clinical summary and risk signals ready for downstream agents.",
                "Review all flagged risks before generating treatment recommendations.",
            ],
            confidence=0.90 if risk_flags else 0.85,
            follow_up_questions=follow_ups,
            warnings=risk_flags,
            metadata={
                "clinical_reasoning": reasoning_output,
                "risk_flag_count": len(risk_flags),
                "execution_time_seconds": elapsed,
            },
        )
