"""
Progression Agent — Untreated Risk Timeline
─────────────────────────────────────────────
Part of MediAgent-X multi-agent healthcare system.

RULES:
  • Always consider patient history, medications, allergies, and age
  • Predict progression if untreated
  • Create a timeline: Day 1, Day 3, Day 5
  • Highlight risk escalation
  • Provide structured JSON output only

INPUT:
  • conditions (from ResearchAgent and patient history)
  • patient profile (age, age_group, conditions)

OUTPUT:
  {
    "timeline": [
      {"day": "Day 1", "status": ""},
      {"day": "Day 3", "status": ""},
      {"day": "Day 5", "status": ""}
    ],
    "warning": ""
  }
"""

import time
from typing import Dict, Any, List

from backend.models.schemas import AgentResult
from backend.utils.age_utils import get_age_group


class ProgressionAgent:
    """
    Progression Agent — predicts the clinical course of identified
    conditions if left untreated, emphasizing risk escalation over a 5-day timeline.
    """

    name = "ProgressionAgent"

    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    # Disease Progression Knowledge Base
    # Maps condition keywords to their untreated 5-day timeline
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

    PROGRESSION_MAP = {
        "infection": {
            "keywords": ["infection", "fever", "pneumonia", "sepsis", "flu", "covid"],
            "timeline": [
                {"day": "Day 1", "status": "Symptoms escalate; persistent fever and fatigue."},
                {"day": "Day 3", "status": "Infection spreads or deepens; dehydration risk increases."},
                {"day": "Day 5", "status": "High risk of systemic complication, severe weakness, or respiratory distress."}
            ],
            "escalation_note": "Infection without treatment rapidly drains systemic reserves."
        },
        "cardiac": {
            "keywords": ["chest pain", "heart", "myocardial", "cardiac"],
            "timeline": [
                {"day": "Day 1", "status": "Ongoing ischemia (reduced blood flow); tissue damage begins."},
                {"day": "Day 3", "status": "Irreversible myocardium damage; severe arrhythmia risk."},
                {"day": "Day 5", "status": "Heart failure onset; risk of cardiogenic shock or sudden cardiac arrest."}
            ],
            "escalation_note": "Cardiac symptoms are time-critical; risk escalates rapidly within hours, not days."
        },
        "respiratory": {
            "keywords": ["cough", "asthma", "bronchitis", "shortness of breath", "respiratory"],
            "timeline": [
                {"day": "Day 1", "status": "Airway inflammation worsens; breathing effort increases."},
                {"day": "Day 3", "status": "Significant airway narrowing; oxygen saturation may drop."},
                {"day": "Day 5", "status": "Severe respiratory distress, exhaustion, potential hospital admission required."}
            ],
            "escalation_note": "Untreated respiratory restriction leads to systemic hypoxia."
        },
        "neurological": {
            "keywords": ["migraine", "headache", "dizziness", "vertigo", "stroke"],
            "timeline": [
                {"day": "Day 1", "status": "Pain/symptoms interfere with daily activities and sleep."},
                {"day": "Day 3", "status": "Chronic pain cycle established; severe fatigue and dehydration."},
                {"day": "Day 5", "status": "Debilitating symptoms; secondary risks (falls, malnutrition) peak."}
            ],
            "escalation_note": "Chronic untreated pain/dizziness significantly impacts quality of life and safety."
        },
        "metabolic": {
            "keywords": ["diabetes", "blood sugar", "glucose", "hypertension", "blood pressure"],
            "timeline": [
                {"day": "Day 1", "status": "Metabolic levels remain uncontrolled; organ stress continues."},
                {"day": "Day 3", "status": "Silent microvascular damage accelerates; risk of acute crisis (e.g., DKA, hypertensive emergency)."},
                {"day": "Day 5", "status": "Progressive end-organ strain (kidneys, eyes, heart); compounding long-term risk."}
            ],
            "escalation_note": "Metabolic conditions cause silent but severe systemic damage when uncontrolled."
        },
        "gastrointestinal": {
            "keywords": ["nausea", "vomiting", "diarrhea", "pain", "gastro"],
            "timeline": [
                {"day": "Day 1", "status": "Fluid loss continues; mild electrolyte imbalance begins."},
                {"day": "Day 3", "status": "Moderate to severe dehydration; extreme lethargy and weakness."},
                {"day": "Day 5", "status": "Critical electrolyte depletion; risk of renal failure or cardiac arrhythmia."}
            ],
            "escalation_note": "Uncontrolled GI symptoms lead directly to severe systemic dehydration."
        },
    }

    # Generic progression if no specific condition matches
    GENERIC_PROGRESSION = [
        {"day": "Day 1", "status": "Symptoms persist without improvement; immune system taxed."},
        {"day": "Day 3", "status": "Condition deepens; secondary symptoms (e.g., fatigue, loss of appetite) emerge."},
        {"day": "Day 5", "status": "Potential for symptom chronicity or acute complication requiring urgent care."}
    ]

    async def run(self, context: Dict[str, Any]) -> AgentResult:
        start = time.time()
        findings = []

        # ── Extract Inputs ──
        age = context.get("age", 30)
        age_group = context.get("age_group") or get_age_group(age)
        
        # Clinical state
        symptoms = context.get("symptoms", [])
        history = context.get("medical_history", []) or context.get("conditions", [])
        
        # Identified conditions from Research Agent
        research_data = context.get("research_output", {})
        research_conditions = [
            c.get("name", "").lower() for c in research_data.get("conditions", [])
        ]

        # Combine all relevant terms to map the progression
        all_terms = [s.lower() for s in symptoms] + [h.lower() for h in history] + research_conditions

        # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
        # Map Progression Timeline
        # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
        
        selected_timeline = []
        escalation_notes = []
        matched_categories = set()

        # Find all matching progression pathways
        for category, data in self.PROGRESSION_MAP.items():
            if any(any(kw in term for kw in data["keywords"]) for term in all_terms):
                matched_categories.add(category)
                escalation_notes.append(data["escalation_note"])
                
                # We blend the timelines if multiple match, or just take the most severe
                # For simplicity, we merge the status text for Day 1, 3, 5
                if not selected_timeline:
                    selected_timeline = [{"day": t["day"], "status": t["status"]} for t in data["timeline"]]
                else:
                    for i, t in enumerate(data["timeline"]):
                        selected_timeline[i]["status"] += f" | {t['status']}"

        if not selected_timeline:
            selected_timeline = self.GENERIC_PROGRESSION
            escalation_notes.append("Untreated symptoms generally lead to compounded physiological stress.")

        # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
        # Build Warning based on Age
        # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

        if age_group == "child":
            age_warning = "CHILD ALERT: Disease progression is often much faster in pediatric patients. Dehydration and respiratory compromise can occur rapidly within 24-48 hours."
        elif age_group == "elderly":
            age_warning = "ELDERLY ALERT: Diminished physiological reserves mean that an untreated condition can quickly cascade into multi-organ stress or severe functional decline."
        else:
            age_warning = "Ongoing lack of treatment increases the likelihood of an acute medical crisis."

        final_warning = f"⚠️ ESCALATION WARNING: {' '.join(escalation_notes)} {age_warning}"

        # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
        # Build Output
        # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

        progression_output = {
            "timeline": selected_timeline,
            "warning": final_warning
        }

        context["progression_output"] = progression_output
        findings.append(f"Generated untreated disease progression timeline for {age_group} patient.")

        elapsed = round(time.time() - start, 3)

        return AgentResult(
            agent_name=self.name,
            findings=findings,
            recommendations=[
                "Review the untreated progression timeline to understand the urgency of treatment."
            ],
            confidence=0.85 if matched_categories else 0.50,
            follow_up_questions=[],
            warnings=[final_warning],
            metadata={
                "progression_output": progression_output,
                "matched_categories": list(matched_categories),
                "execution_time_seconds": elapsed,
            },
        )
