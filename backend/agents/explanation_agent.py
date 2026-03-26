"""
Explanation Agent — Treatment Rationale & Safety Justification
──────────────────────────────────────────────────────────────
Part of MediAgent-X multi-agent healthcare system.

RULES:
  • Always consider patient history, medications, allergies, and age
  • Explain why recommended treatments are safe
  • Explain why some treatments are avoided
  • Include age reasoning and disease reasoning
  • Provide structured JSON output only

INPUT:
  • treatment (from TreatmentAgent)
  • avoided medications (from RiskAgent)
  • patient context (from ProfileAgent/ContextAgent)

OUTPUT:
  {
    "why": [
      {"treatment": "", "reason": ""}
    ],
    "why_not": [
      {"treatment": "", "reason": ""}
    ]
  }
"""

import time
from typing import Dict, Any, List

from backend.models.schemas import AgentResult
from backend.utils.age_utils import get_age_group


class ExplanationAgent:
    """
    Explanation Agent — provides transparent, medically logical
    explanations for all treatment decisions.

    Outputs structured reasoning for why a treatment was chosen
    (including age/disease context) and why unsafe drugs were rejected.
    """

    name = "ExplanationAgent"

    async def run(self, context: Dict[str, Any]) -> AgentResult:
        start = time.time()

        findings = []

        # ── Extract Inputs ──
        age = context.get("age", 30)
        age_group = context.get("age_group") or get_age_group(age)
        conditions = context.get("medical_history", []) or context.get("conditions", [])
        symptoms = context.get("symptoms", [])

        safety_output = context.get("safety_output", {})
        avoid_list = safety_output.get("avoid", [])
        safety_warnings = safety_output.get("warnings", [])

        treatment_output = context.get("treatment_output", {})
        treatments = treatment_output.get("treatment", [])

        research_output = context.get("research_output", {})
        research_conditions = research_output.get("conditions", [])

        why_list: List[str] = []

        # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
        # 1. Symptom → Condition links (from research output)
        # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

        for cond in research_conditions[:3]:
            if isinstance(cond, dict) and cond.get("reason"):
                why_list.append(cond["reason"])

        # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
        # 2. Disease → Risk impact
        # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

        DISEASE_RISK_STATEMENTS = {
            "diabetes": "Diabetes increases susceptibility to infections and slows healing.",
            "hypertension": "Hypertension elevates cardiovascular event risk during illness.",
            "heart": "Cardiac history requires careful medication selection to avoid cardiovascular stress.",
            "kidney": "Renal impairment affects drug clearance — dose adjustments may be needed.",
            "asthma": "Asthma restricts use of beta-blockers and certain anti-inflammatory drugs.",
        }

        conditions_lower = [c.lower() for c in conditions]
        for key, statement in DISEASE_RISK_STATEMENTS.items():
            if any(key in c for c in conditions_lower):
                why_list.append(statement)

        # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
        # 3. Why-not (avoided medications) — concise
        # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

        why_not_list: List[str] = []
        for drug in avoid_list[:3]:
            # Find the matching warning
            reason = "Flagged as unsafe based on safety rules."
            for w in safety_warnings:
                if drug.lower() in w.lower():
                    reason = w.split(":")[-1].strip() if ":" in w else w
                    break
            why_not_list.append(f"WHY AVOID {drug}: {reason}")

        # ── Cap to max 5 total explanation lines ──
        all_explanations = why_list[:3] + why_not_list[:2]

        explanation_output = {
            "why": all_explanations,
            "why_not": why_not_list
        }

        context["explanation_output"] = explanation_output

        findings.append(f"Generated {len(all_explanations)} focused explanations.")

        elapsed = round(time.time() - start, 3)

        return AgentResult(
            agent_name=self.name,
            findings=findings,
            recommendations=[
                "Review the rationale for all treatment decisions.",
            ],
            confidence=0.90,
            follow_up_questions=[],
            warnings=[],
            metadata={
                "explanation_output": explanation_output,
                "total_explanations": len(all_explanations),
                "execution_time_seconds": elapsed,
            },
        )
