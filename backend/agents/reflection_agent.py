"""
Reflection Agent — Reflection & Validation Agent
─────────────────────────────────────────────────
Part of MediAgent-X multi-agent healthcare system.

RULES:
  • Always consider patient history, medications, allergies, and age
  • Never provide exact medication dosage — use "age-appropriate dosage"
  • Prioritize patient safety above all
  • If uncertain, ask follow-up questions
  • Provide structured JSON output only
  • Be concise but medically logical

INPUT:
  • conditions (from ResearchAgent)
  • treatment  (from TreatmentAgent)

TASK:
  1. Check: contradictions, missing data, low confidence
  2. If confidence < 60%: ask follow-up questions

OUTPUT:
  {
    "status": "ok" | "uncertain",
    "questions": []
  }
"""

import time
import re
from typing import Dict, Any, List

from backend.models.schemas import AgentResult


class ReflectionAgent:
    """
    Reflection & Validation Agent — final quality gate.

    Validates all upstream agent outputs for contradictions,
    missing data, dosage safety, and confidence thresholds.
    If overall confidence < 60%, generates follow-up questions.
    """

    name = "ReflectionAgent"

    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    # Exact dosage patterns — must NEVER appear in output
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

    DOSAGE_PATTERNS = [
        r'\b\d+\.?\d*\s*(?:mg|mcg|µg|g|ml|mL|cc|IU|units?|tablets?|caps?|capsules?)\b',
        r'\b\d+\.?\d*\s*(?:milligrams?|micrograms?|grams?|milliliters?)\b',
        r'\b\d+\s*(?:times?\s+(?:a|per)\s+day|daily|twice|thrice)\b',
    ]

    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    # Follow-up question bank — used when confidence < 60%
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

    FOLLOW_UP_BANK = {
        "symptom_detail": [
            "When exactly did your symptoms begin?",
            "Have your symptoms been getting worse, better, or staying the same?",
            "On a scale of 1-10, how would you rate your symptom severity?",
        ],
        "history": [
            "Have you experienced similar symptoms before?",
            "Do you have any chronic conditions not yet mentioned?",
            "Have you had any recent surgeries or hospitalizations?",
        ],
        "lifestyle": [
            "Have you recently traveled to a different region or country?",
            "Have you been in contact with anyone who is sick?",
            "Have there been any recent changes in your diet, sleep, or stress levels?",
        ],
        "medication": [
            "Are you taking any over-the-counter medications or supplements?",
            "Have you recently started or stopped any medication?",
            "Are you using any herbal or alternative remedies?",
        ],
    }

    async def run(self, context: Dict[str, Any]) -> AgentResult:
        start = time.time()

        findings: List[str] = []
        warnings: List[str] = []
        questions: List[str] = []

        agent_reports = context.get("agent_reports", [])
        research_data = context.get("research_output", {})
        treatment_data = context.get("treatment_output", {})
        safety_data = context.get("safety_output", {})

        # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
        # CHECK 1: Contradictions
        # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

        contradictions = self._check_contradictions(
            research_data, treatment_data, safety_data
        )
        if contradictions:
            for c in contradictions:
                warnings.append(f"⚠️ CONTRADICTION: {c}")
            findings.append(f"Found {len(contradictions)} contradiction(s) in agent outputs.")
        else:
            findings.append("Contradiction check: PASSED — no conflicting outputs.")

        # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
        # CHECK 2: Missing Data
        # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

        missing = self._check_missing_data(context)
        if missing:
            for m in missing:
                warnings.append(f"📋 MISSING DATA: {m}")
            findings.append(f"Found {len(missing)} missing data point(s).")
        else:
            findings.append("Data completeness check: PASSED — all key fields present.")

        # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
        # CHECK 3: Dosage Safety Scan
        # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

        all_text = self._collect_all_text(agent_reports, treatment_data)
        dosage_violations = self._check_dosages(all_text)
        if dosage_violations:
            warnings.append(
                f"🚨 SAFETY VIOLATION: Found {len(dosage_violations)} exact dosage(s): "
                f"{', '.join(dosage_violations[:5])}. These MUST be removed."
            )
            findings.append("Dosage safety: FAILED — exact dosages detected.")
        else:
            findings.append("Dosage safety: PASSED — no exact dosages in output.")

        # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
        # CHECK 4: Confidence Assessment
        # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

        confidences = [
            r.get("confidence", 0)
            for r in agent_reports
            if isinstance(r, dict) and r.get("confidence") is not None
        ]
        avg_confidence = (
            sum(confidences) / len(confidences) if confidences else 0
        )
        confidence_pct = round(avg_confidence * 100, 1)

        findings.append(f"Average agent confidence: {confidence_pct}%")

        # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
        # CHECK 5: Error Detection
        # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

        error_agents = [
            r.get("agent_name", "unknown")
            for r in agent_reports
            if isinstance(r, dict) and r.get("error")
        ]
        if error_agents:
            warnings.append(f"Agent errors in: {', '.join(error_agents)}")
            findings.append(f"{len(error_agents)} agent(s) reported errors.")

        # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
        # DECISION: Status + Follow-Up Questions
        # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

        is_safe = len(dosage_violations) == 0
        has_contradictions = len(contradictions) > 0
        has_errors = len(error_agents) > 0
        low_confidence = avg_confidence < 0.60

        if low_confidence or has_contradictions or has_errors or not is_safe:
            status = "uncertain"
        else:
            status = "ok"

        # If confidence < 60%, generate follow-up questions
        if low_confidence:
            questions = self._generate_follow_ups(context, missing, avg_confidence)
            findings.append(
                f"Confidence {confidence_pct}% is below 60% threshold — "
                f"generated {len(questions)} follow-up question(s)."
            )

        # Also ask questions for missing data
        if missing and not low_confidence:
            questions = self._missing_data_questions(missing)

        # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
        # Build structured output
        # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

        reflection_output = {
            "status": status,
            "questions": questions,
        }

        context["reflection_output"] = reflection_output

        findings.append(f"Reflection verdict: **{status.upper()}**")

        elapsed = round(time.time() - start, 3)

        return AgentResult(
            agent_name=self.name,
            findings=findings,
            recommendations=[
                "All agent outputs have been validated.",
                "This is NOT a medical diagnosis — consult a healthcare professional.",
            ],
            confidence=0.95 if status == "ok" else 0.50,
            follow_up_questions=questions,
            warnings=warnings,
            metadata={
                "reflection_output": reflection_output,
                "avg_confidence_pct": confidence_pct,
                "is_safe": is_safe,
                "contradictions_found": len(contradictions),
                "missing_data_points": len(missing),
                "dosage_violations": len(dosage_violations),
                "error_agents": error_agents,
                "execution_time_seconds": elapsed,
            },
        )

    # ──────────────────────────────────────────────────────────
    # Contradiction Detection
    # ──────────────────────────────────────────────────────────

    def _check_contradictions(
        self,
        research_data: Dict,
        treatment_data: Dict,
        safety_data: Dict,
    ) -> List[str]:
        """Check for logical contradictions between agents."""
        contradictions = []

        # 1. Treatment suggests a drug that safety says to avoid
        avoid_list = [d.lower() for d in safety_data.get("avoid", [])]
        treatments = treatment_data.get("treatment", [])

        for t in treatments:
            if isinstance(t, dict):
                t_name = t.get("name", "").lower()
                for avoided in avoid_list:
                    if avoided in t_name:
                        contradictions.append(
                            f"Treatment suggests '{t.get('name')}' but "
                            f"RiskAgent flagged '{avoided}' as unsafe to use."
                        )

        # 2. Emergency declared but no emergency treatment
        if safety_data.get("emergency", False):
            has_emergency_treatment = any(
                "emergency" in str(t).lower() or "ambulance" in str(t).lower()
                for t in treatments
            )
            if not has_emergency_treatment:
                contradictions.append(
                    "RiskAgent detected EMERGENCY but TreatmentAgent did not "
                    "include emergency response instructions."
                )

        # 3. High-risk but low-urgency doctor recommendation
        risk_level = safety_data.get("risk_level", "")
        doc_rec = treatment_data.get("doctor_recommendation", "").lower()
        if risk_level in ("CRITICAL", "HIGH") and "monitor" in doc_rec and "routine" in doc_rec:
            contradictions.append(
                f"Risk level is {risk_level} but doctor recommendation suggests "
                f"routine monitoring — urgency mismatch."
            )

        return contradictions

    # ──────────────────────────────────────────────────────────
    # Missing Data Detection
    # ──────────────────────────────────────────────────────────

    def _check_missing_data(self, context: Dict[str, Any]) -> List[str]:
        """Check for critically missing patient data."""
        missing = []

        if not context.get("symptoms"):
            missing.append("No symptoms provided — cannot generate meaningful analysis.")

        if context.get("age", 0) == 0:
            missing.append("Patient age is missing or zero — age-based safety cannot be applied.")

        if not context.get("allergies") and not context.get("allergies_confirmed"):
            missing.append("Allergy information not provided — drug safety checks are incomplete.")

        conditions = context.get("medical_history", []) or context.get("conditions", [])
        medications = context.get("current_medications", []) or context.get("medications", [])

        if not conditions:
            missing.append("No medical history provided — risk assessment may be incomplete.")

        if not medications and conditions:
            missing.append(
                "Patient has conditions but no medications listed — "
                "verify if patient is untreated or data is missing."
            )

        return missing

    # ──────────────────────────────────────────────────────────
    # Dosage Safety Scan
    # ──────────────────────────────────────────────────────────

    def _collect_all_text(
        self, reports: List[Any], treatment_data: Dict
    ) -> str:
        """Flatten all agent output into a single string for scanning."""
        parts = []
        for r in reports:
            if isinstance(r, dict):
                parts.extend(str(x) for x in r.get("findings", []))
                parts.extend(str(x) for x in r.get("recommendations", []))
                parts.extend(str(x) for x in r.get("warnings", []))

        # Also scan treatment notes
        for t in treatment_data.get("treatment", []):
            if isinstance(t, dict):
                parts.append(str(t.get("name", "")))
                parts.append(str(t.get("note", "")))

        return " ".join(parts)

    def _check_dosages(self, text: str) -> List[str]:
        """Scan for exact dosage patterns that must not appear."""
        violations = []
        for pattern in self.DOSAGE_PATTERNS:
            matches = re.findall(pattern, text, re.IGNORECASE)
            violations.extend(matches)
        return list(set(violations))

    # ──────────────────────────────────────────────────────────
    # Follow-Up Question Generation (confidence < 60%)
    # ──────────────────────────────────────────────────────────

    def _generate_follow_ups(
        self,
        context: Dict[str, Any],
        missing: List[str],
        avg_confidence: float,
    ) -> List[str]:
        """Generate targeted follow-up questions based on gaps."""
        questions = []

        # Always ask for symptom detail when uncertain
        questions.append(self.FOLLOW_UP_BANK["symptom_detail"][0])
        questions.append(self.FOLLOW_UP_BANK["symptom_detail"][1])

        # If no history, ask about it
        conditions = context.get("medical_history", []) or context.get("conditions", [])
        if not conditions:
            questions.append(self.FOLLOW_UP_BANK["history"][0])
            questions.append(self.FOLLOW_UP_BANK["history"][1])

        # If no allergies
        if not context.get("allergies"):
            questions.append(self.FOLLOW_UP_BANK["medication"][0])

        # If very low confidence, add lifestyle questions
        if avg_confidence < 0.40:
            questions.append(self.FOLLOW_UP_BANK["lifestyle"][0])
            questions.append(self.FOLLOW_UP_BANK["lifestyle"][1])
            questions.append(self.FOLLOW_UP_BANK["medication"][1])

        # Deduplicate
        return list(dict.fromkeys(questions))

    def _missing_data_questions(self, missing: List[str]) -> List[str]:
        """Convert missing data flags into targeted questions."""
        question_map = {
            "age": "What is the patient's exact age?",
            "allergy": "Do you have any known drug, food, or environmental allergies?",
            "symptoms": "What symptoms are you currently experiencing?",
            "medical history": "Do you have any past or current medical conditions?",
            "medications": "Are you currently taking any medications (including over-the-counter)?",
        }
        questions = []
        for m in missing:
            m_lower = m.lower()
            for key, question in question_map.items():
                if key in m_lower and question not in questions:
                    questions.append(question)
        return questions
