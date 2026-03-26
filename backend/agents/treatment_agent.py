"""
Treatment Agent — Treatment Planning Agent
───────────────────────────────────────────
Part of MediAgent-X multi-agent healthcare system.

RULES:
  • Always consider patient history, medications, allergies, and age
  • NEVER provide exact medication dosage
  • Use "age-appropriate dosage" instead
  • Prioritize patient safety above all
  • If uncertain, ask follow-up questions
  • Provide structured JSON output only
  • Be concise but medically logical

INPUT:
  • patient profile (age, age_group, medications, allergies)
  • conditions (from ResearchAgent)
  • risk data (from RiskAgent — warnings, avoid list, risk_level)

TASK:
  1. Suggest safe treatments
  2. Adapt based on age group:
       child   → safer options
       elderly → reduced intensity
  3. Avoid unsafe drugs (from RiskAgent avoid list)
  4. NEVER provide exact dosage

OUTPUT:
  {
    "treatment": [],
    "age_note": "",
    "doctor_recommendation": ""
  }
"""

import time
from typing import Dict, Any, List, Set

from backend.models.schemas import AgentResult
from backend.utils.age_utils import get_age_group


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# SAFETY — this constant replaces ALL dosage language
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
DOSAGE = "age-appropriate dosage as prescribed by a healthcare professional"


class TreatmentAgent:
    """
    Treatment Planning Agent — generates safe, age-adapted,
    explainable treatment suggestions with zero exact dosages.
    """

    name = "TreatmentAgent"

    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    # Treatment Knowledge Base
    # Each condition maps to treatments by age group.
    # Treatments that appear in the RiskAgent's "avoid" list
    # are automatically filtered out at runtime.
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

    CONDITION_TREATMENTS: List[Dict[str, Any]] = [
        {
            "condition_keywords": ["headache", "migraine"],
            "treatments": {
                "child": [
                    {"name": "Acetaminophen (pediatric formulation)", "note": f"At {DOSAGE}. Weight-based dosing by pediatrician."},
                    {"name": "Rest in a dark, quiet room", "note": "Non-pharmacological — first-line for children."},
                    {"name": "Cold compress to forehead", "note": "Safe supportive measure."},
                ],
                "adult": [
                    {"name": "Acetaminophen", "note": f"At {DOSAGE}. Effective for tension-type headache."},
                    {"name": "Ibuprofen", "note": f"At {DOSAGE}. For moderate headache with inflammation."},
                    {"name": "Rest + hydration", "note": "Supportive care — often overlooked."},
                ],
                "elderly": [
                    {"name": "Acetaminophen (reduced intensity)", "note": f"At {DOSAGE}. Preferred over NSAIDs in elderly."},
                    {"name": "Rest + hydration", "note": "Minimize pharmacological intervention."},
                    {"name": "Blood pressure check", "note": "Headache in elderly may indicate hypertensive crisis."},
                ],
            },
        },
        {
            "condition_keywords": ["fever"],
            "treatments": {
                "child": [
                    {"name": "Acetaminophen (pediatric)", "note": f"At {DOSAGE}. Do NOT use aspirin (Reye's syndrome risk)."},
                    {"name": "Tepid sponge bath", "note": "Non-pharmacological fever reduction."},
                    {"name": "Increased fluid intake", "note": "Prevent dehydration — critical in children."},
                ],
                "adult": [
                    {"name": "Acetaminophen or Ibuprofen", "note": f"At {DOSAGE}. Monitor if fever persists >3 days."},
                    {"name": "Increase fluid intake", "note": "Hydration is essential."},
                ],
                "elderly": [
                    {"name": "Acetaminophen (low intensity)", "note": f"At {DOSAGE}. Avoid NSAIDs — renal/GI risk."},
                    {"name": "Monitor for infection source", "note": "Fever in elderly often indicates serious infection."},
                ],
            },
        },
        {
            "condition_keywords": ["cough", "respiratory", "cold", "flu"],
            "treatments": {
                "child": [
                    {"name": "Honey (for children >1 year)", "note": "Evidence-based cough suppression. No honey under 1 year."},
                    {"name": "Warm fluids", "note": "Soothes airway irritation."},
                    {"name": "Humidifier", "note": "Keeps airways moist — safe and effective."},
                ],
                "adult": [
                    {"name": "Dextromethorphan (cough suppressant)", "note": f"At {DOSAGE}. For dry, non-productive cough."},
                    {"name": "Warm fluids + honey + lemon", "note": "Supportive care with evidence-based benefit."},
                    {"name": "Guaifenesin (expectorant)", "note": f"At {DOSAGE}. For productive cough with mucus."},
                ],
                "elderly": [
                    {"name": "Warm fluids + honey", "note": "Gentle supportive care — avoid sedating cough syrups."},
                    {"name": "Humidifier", "note": "Reduce airway dryness without medication."},
                    {"name": "Monitor for pneumonia", "note": "Persistent cough in elderly warrants chest evaluation."},
                ],
            },
        },
        {
            "condition_keywords": ["nausea", "vomiting", "gastro"],
            "treatments": {
                "child": [
                    {"name": "Oral rehydration solution (ORS)", "note": "First-line — prevent dehydration."},
                    {"name": "Small, bland meals (BRAT diet)", "note": "Bananas, rice, applesauce, toast."},
                ],
                "adult": [
                    {"name": "Ondansetron (anti-emetic)", "note": f"At {DOSAGE}. Effective for moderate nausea."},
                    {"name": "Ginger tea or ginger supplements", "note": "Evidence-based natural anti-emetic."},
                    {"name": "Bland diet + small frequent meals", "note": "Avoid fatty, spicy foods."},
                ],
                "elderly": [
                    {"name": "Oral rehydration", "note": "Dehydration risk is higher in elderly."},
                    {"name": "Bland diet", "note": "Minimize GI stress."},
                    {"name": "Monitor electrolytes", "note": "Elderly are prone to electrolyte imbalance with vomiting."},
                ],
            },
        },
        {
            "condition_keywords": ["fatigue", "weakness", "tiredness"],
            "treatments": {
                "child": [
                    {"name": "Adequate sleep (10-12 hours)", "note": "Sleep is the primary treatment for pediatric fatigue."},
                    {"name": "Nutritional assessment", "note": "Rule out iron deficiency, vitamin D deficiency."},
                ],
                "adult": [
                    {"name": "Sleep hygiene optimization", "note": "7-9 hours, consistent schedule, dark room."},
                    {"name": "Check for underlying causes", "note": "CBC, thyroid panel, blood glucose, vitamin B12."},
                    {"name": "Gradual exercise program", "note": "Regular physical activity reduces fatigue."},
                ],
                "elderly": [
                    {"name": "Comprehensive lab workup", "note": "Anemia, thyroid, B12, kidney function, glucose."},
                    {"name": "Medication review", "note": "Fatigue is a common side effect — review polypharmacy."},
                    {"name": "Gentle daily exercise", "note": "Walking or stretching — reduces fatigue without strain."},
                ],
            },
        },
        {
            "condition_keywords": ["chest pain", "cardiac"],
            "treatments": {
                "child": [
                    {"name": "Immediate medical evaluation", "note": "Chest pain in children is rarely cardiac but must be assessed."},
                    {"name": "ECG", "note": "Rule out congenital cardiac abnormalities."},
                ],
                "adult": [
                    {"name": "EMERGENCY — call ambulance", "note": "Assume cardiac until proven otherwise. Do NOT delay."},
                    {"name": "Aspirin (if not allergic)", "note": f"At {DOSAGE}. Chew immediately if MI suspected."},
                    {"name": "ECG + cardiac enzymes", "note": "Standard workup for acute chest pain."},
                ],
                "elderly": [
                    {"name": "EMERGENCY — call ambulance", "note": "Elderly may present with atypical MI symptoms."},
                    {"name": "Aspirin (if not contraindicated)", "note": f"At {DOSAGE}. Check allergy and bleeding risk first."},
                    {"name": "Continuous monitoring", "note": "Keep patient calm, seated, and monitored."},
                ],
            },
        },
        {
            "condition_keywords": ["dizziness", "vertigo"],
            "treatments": {
                "child": [
                    {"name": "Sit or lie down immediately", "note": "Prevent falls. Assess hydration."},
                    {"name": "Check blood sugar", "note": "Hypoglycemia is common cause in children."},
                ],
                "adult": [
                    {"name": "Meclizine (for vertigo)", "note": f"At {DOSAGE}. Effective for vestibular dizziness."},
                    {"name": "Blood pressure + blood sugar check", "note": "Rule out orthostatic hypotension, hypoglycemia."},
                    {"name": "Epley maneuver", "note": "For BPPV — non-pharmacological, highly effective."},
                ],
                "elderly": [
                    {"name": "Sit or lie down — fall prevention", "note": "Falls are the #1 risk with dizziness in elderly."},
                    {"name": "Medication review", "note": "Many medications cause dizziness in elderly — review all."},
                    {"name": "Blood pressure (lying + standing)", "note": "Check for orthostatic hypotension."},
                ],
            },
        },
        {
            "condition_keywords": ["diabetes", "blood sugar", "glucose"],
            "treatments": {
                "child": [
                    {"name": "Pediatric endocrinology referral", "note": "Requires specialist management."},
                    {"name": "Blood glucose monitoring", "note": "Age-appropriate monitoring schedule."},
                ],
                "adult": [
                    {"name": "Blood glucose monitoring", "note": "Regular monitoring — fasting and post-meal."},
                    {"name": "Dietary modification", "note": "Low glycemic index diet. Reduce refined carbs."},
                    {"name": "Exercise program", "note": "150 min/week moderate activity improves insulin sensitivity."},
                ],
                "elderly": [
                    {"name": "Relaxed glucose targets", "note": "Strict control increases hypoglycemia risk in elderly."},
                    {"name": "Medication review", "note": "Simplify regimen — avoid hypoglycemia-prone agents."},
                    {"name": "Fall risk assessment", "note": "Hypoglycemia causes falls — monitor closely."},
                ],
            },
        },
        {
            "condition_keywords": ["hypertension", "blood pressure", "bp"],
            "treatments": {
                "child": [
                    {"name": "Pediatric nephrology/cardiology referral", "note": "Hypertension in children needs specialist evaluation."},
                    {"name": "Dietary sodium restriction", "note": "Reduce processed foods."},
                ],
                "adult": [
                    {"name": "Lifestyle modification", "note": "DASH diet, exercise, weight loss, sodium reduction."},
                    {"name": "ACE inhibitor or ARB", "note": f"At {DOSAGE}. First-line for most adults."},
                    {"name": "Regular BP monitoring", "note": "Home monitoring recommended."},
                ],
                "elderly": [
                    {"name": "Gradual BP reduction", "note": "Avoid rapid lowering — risk of falls and stroke."},
                    {"name": "Low-dose antihypertensive", "note": f"At {DOSAGE}. Start low, go slow. Monitor renal function."},
                    {"name": "Fall risk assessment", "note": "Antihypertensives cause orthostatic hypotension in elderly."},
                ],
            },
        },
    ]

    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    # Age-specific notes
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

    AGE_NOTES = {
        "child": (
            "Pediatric patient (0–12): Use only child-safe formulations. "
            "All dosing is weight-based and must be prescribed by a pediatrician. "
            "Avoid aspirin (Reye's syndrome risk), codeine, and adult formulations."
        ),
        "adult": (
            "Adult patient (13–59): Standard treatment guidelines apply. "
            "Consider lifestyle modifications alongside pharmacological treatment. "
            "Account for pregnancy status, occupational risks, and compliance."
        ),
        "elderly": (
            "Elderly patient (60+): Use lowest effective intensity. "
            "Start low, go slow. Avoid Beers Criteria medications. "
            "Monitor for fall risk, renal/hepatic decline, and polypharmacy interactions. "
            "Simplify medication regimen where possible."
        ),
    }

    async def run(self, context: Dict[str, Any]) -> AgentResult:
        start = time.time()

        # ── Extract inputs ──
        age = context.get("age", 30)
        age_group = context.get("age_group") or get_age_group(age)
        symptoms = context.get("symptoms", [])
        conditions = context.get("medical_history", []) or context.get("conditions", [])
        allergies = [a.lower() for a in context.get("allergies", [])]
        medications = context.get("current_medications", []) or context.get("medications", [])

        # Get RiskAgent's avoid list
        safety_data = context.get("safety_output", {})
        avoid_list: Set[str] = set(
            d.lower() for d in safety_data.get("avoid", [])
        )
        risk_level = safety_data.get("risk_level", "UNKNOWN")
        is_emergency = safety_data.get("emergency", False)

        # Also get ResearchAgent conditions (for reference, not treatment matching)
        research_data = context.get("research_output", {})

        # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
        # 1. Generate safe treatments (MAX 6, symptom-relevant only)
        # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

        treatments: List[Dict[str, str]] = []
        matched_conditions = set()
        seen_names: set = set()  # deduplicate

        # Only match against ACTUAL SYMPTOMS — not conditions from history
        symptom_keywords = [s.lower() for s in symptoms]

        for entry in self.CONDITION_TREATMENTS:
            entry_keywords = entry["condition_keywords"]
            matching = any(
                any(ek in kw for ek in entry_keywords)
                for kw in symptom_keywords
            )

            if not matching:
                continue

            matched_conditions.update(entry_keywords)

            # Get age-appropriate treatments
            age_treatments = entry["treatments"].get(age_group, entry["treatments"].get("adult", []))

            for t in age_treatments:
                drug_name_lower = t["name"].lower()

                # Deduplicate
                if drug_name_lower in seen_names:
                    continue

                # FILTER: Skip if drug is in avoid list
                if any(avoided in drug_name_lower for avoided in avoid_list):
                    continue

                # FILTER: Skip if drug conflicts with allergies
                if any(allergy in drug_name_lower for allergy in allergies):
                    continue

                seen_names.add(drug_name_lower)
                treatments.append({
                    "name": t["name"],
                    "note": t["note"],
                })

        # Only add hydration if fever or vomiting present
        hydration_triggers = ["fever", "vomiting", "diarrhea", "nausea"]
        if any(any(h in s for h in hydration_triggers) for s in symptom_keywords):
            if "adequate hydration" not in seen_names:
                treatments.append({
                    "name": "Adequate hydration",
                    "note": "Increase fluid intake to prevent dehydration.",
                })

        # ── CAP to max 6 treatments ──
        treatments = treatments[:6]

        # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
        # 2. Age note
        # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

        age_note = self.AGE_NOTES.get(age_group, self.AGE_NOTES["adult"])

        # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
        # 3. Doctor recommendation
        # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

        if is_emergency:
            doctor_rec = (
                "🚨 EMERGENCY: Seek immediate emergency medical care. "
                "Do not delay — call ambulance or visit the nearest ER immediately."
            )
        elif risk_level == "CRITICAL":
            doctor_rec = (
                "⚠️ CRITICAL RISK: Schedule an urgent consultation with your doctor within 24 hours. "
                "Multiple safety concerns identified — professional guidance is essential."
            )
        elif risk_level == "HIGH":
            doctor_rec = (
                "Schedule a doctor's appointment within 2-3 days. "
                "Risk factors require professional medical evaluation."
            )
        elif risk_level == "MODERATE":
            doctor_rec = (
                "Schedule a routine appointment with your healthcare provider. "
                "Discuss the findings and treatment options."
            )
        else:
            doctor_rec = (
                "Monitor symptoms at home. See a doctor if symptoms persist "
                "beyond 7 days or worsen at any time."
            )

        # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
        # 4. Build structured output
        # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

        treatment_output = {
            "treatment": treatments,
            "age_note": age_note,
            "doctor_recommendation": doctor_rec,
        }

        # Store in context
        context["treatment_output"] = treatment_output

        # Build findings
        findings = [
            f"Generated {len(treatments)} treatment suggestion(s) for {age_group} patient.",
        ]
        if avoid_list:
            findings.append(f"Filtered out unsafe drugs: {', '.join(avoid_list)}")
        if allergies:
            findings.append(f"Filtered out allergy-conflicting drugs: {', '.join(allergies)}")

        # Build recommendations as strings for AgentResult
        rec_strings = [
            f"{t['name']} — {t['note']}" for t in treatments
        ]

        follow_ups = []
        if not matched_conditions:
            follow_ups.append("Could you describe your symptoms in more detail to help identify treatments?")

        elapsed = round(time.time() - start, 3)

        return AgentResult(
            agent_name=self.name,
            findings=findings,
            recommendations=rec_strings,
            confidence=0.75 if matched_conditions else 0.50,
            follow_up_questions=follow_ups,
            warnings=[
                "These are general treatment suggestions — NOT a prescription.",
                "No exact dosages provided — always consult a healthcare professional.",
                "This is NOT a medical diagnosis.",
            ],
            metadata={
                "treatment_output": treatment_output,
                "matched_symptoms": list(matched_conditions),
                "drugs_filtered_by_risk": list(avoid_list),
                "drugs_filtered_by_allergy": allergies,
                "risk_level_from_safety": risk_level,
                "execution_time_seconds": elapsed,
            },
        )
