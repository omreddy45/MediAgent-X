"""
Age Consideration Agent — Dynamic Age-Aware Clinical Reasoning
──────────────────────────────────────────────────────────────
Part of MediAgent-X multi-agent healthcare system.

PURPOSE:
  Generate dynamic, personalized age-based clinical insights by
  combining: age group + patient diseases + medications + symptoms.

RULES:
  • NO fixed templates — every output is uniquely assembled
  • NO generic age advice — always incorporate patient context
  • Output is 2-4 concise, clinically meaningful sentences

PIPELINE:
  Step 1 — Identify age group (child / adult / elderly)
  Step 2 — Add base age logic
  Step 3 — Modify using patient context (diseases, meds, symptoms)
  Step 4 — Generate final personalized output
"""

import time
from typing import Dict, Any, List, Set

from backend.models.schemas import AgentResult
from backend.utils.age_utils import get_age_group


# ─────────────────────────────────────────────
# Disease-specific insight fragments
# ─────────────────────────────────────────────
DISEASE_INSIGHTS: Dict[str, Dict[str, str]] = {
    "diabetes": {
        "child": "Pediatric diabetes requires careful insulin titration; infections may cause rapid glucose instability.",
        "adult": "Diabetes increases infection susceptibility; monitor blood glucose closely during illness.",
        "elderly": "Elderly diabetic patients face heightened hypoglycemia risk; illness may mask low-sugar symptoms.",
    },
    "hypertension": {
        "child": "Pediatric hypertension is uncommon — rule out secondary causes; avoid stimulant medications.",
        "adult": "Monitor blood pressure regularly during illness; some medications (NSAIDs) can elevate BP.",
        "elderly": "Elderly hypertensive patients are sensitive to fluid shifts; avoid rapid BP changes from medications.",
    },
    "asthma": {
        "child": "Respiratory infections can trigger severe asthma exacerbations in children; keep rescue inhaler accessible.",
        "adult": "Asthma patients should monitor peak flow during respiratory illness; avoid beta-blockers.",
        "elderly": "Elderly asthma patients may have reduced lung reserve; respiratory infections carry higher complication risk.",
    },
    "copd": {
        "child": "COPD is rare in children; evaluate for alternative diagnoses such as cystic fibrosis.",
        "adult": "COPD patients should receive prompt treatment for respiratory symptoms to prevent exacerbation.",
        "elderly": "Elderly COPD patients have limited respiratory reserve; even mild infections can cause rapid decompensation.",
    },
    "heart disease": {
        "child": "Congenital heart conditions require specialist-guided medication choices; fever increases cardiac workload.",
        "adult": "Cardiac patients should avoid NSAIDs and decongestants; fever increases myocardial oxygen demand.",
        "elderly": "Elderly cardiac patients face elevated risk of fluid overload; monitor for signs of heart failure exacerbation.",
    },
    "heart failure": {
        "child": "Pediatric heart failure requires specialist management; fluid balance is critical during illness.",
        "adult": "Heart failure patients must maintain strict fluid management; illness may worsen congestion.",
        "elderly": "Elderly heart failure patients are highly vulnerable to decompensation; watch for weight gain and dyspnea.",
    },
    "ckd": {
        "child": "Pediatric kidney disease requires renal-adjusted dosing for all medications.",
        "adult": "CKD patients need renal-dose adjusted medications; avoid nephrotoxic drugs (NSAIDs, aminoglycosides).",
        "elderly": "Elderly CKD patients have reduced drug clearance; even standard doses may accumulate to toxic levels.",
    },
    "hypothyroidism": {
        "child": "Untreated hypothyroidism in children impairs growth; verify thyroid medication compliance during illness.",
        "adult": "Hypothyroidism may amplify fatigue from illness; ensure levothyroxine is taken consistently.",
        "elderly": "Elderly hypothyroid patients may present atypically; fatigue and weakness from illness may overlap with thyroid symptoms.",
    },
    "depression": {
        "child": "Pediatric depression requires careful SSRI selection; monitor for behavioral changes during illness.",
        "adult": "Depression may reduce treatment compliance; ensure mental health support alongside physical treatment.",
        "elderly": "Elderly patients with depression may under-report symptoms; assess pain and function proactively.",
    },
    "obesity": {
        "child": "Pediatric obesity affects drug distribution; weight-based dosing must use ideal body weight.",
        "adult": "Obesity increases risk of metabolic complications; weight may affect drug pharmacokinetics.",
        "elderly": "Elderly obese patients face compounded mobility and recovery challenges; thrombosis risk is elevated.",
    },
    "liver cirrhosis": {
        "child": "Hepatic impairment in children requires specialist-guided dosing; avoid hepatotoxic medications.",
        "adult": "Cirrhosis impairs drug metabolism; avoid acetaminophen overuse and hepatotoxic agents.",
        "elderly": "Elderly cirrhotic patients have severely compromised drug clearance; use minimal effective doses.",
    },
    "epilepsy": {
        "child": "Pediatric epilepsy medications interact heavily; verify anticonvulsant levels during febrile illness.",
        "adult": "Epilepsy patients: fever and illness can lower seizure threshold; maintain anticonvulsant regimen.",
        "elderly": "Elderly epilepsy patients face increased drug interaction risk; some antibiotics may lower seizure threshold.",
    },
}

# ─────────────────────────────────────────────
# Symptom-specific modifiers
# ─────────────────────────────────────────────
SYMPTOM_MODIFIERS: Dict[str, Dict[str, str]] = {
    "fever": {
        "child": "Monitor temperature every 4 hours; use age-appropriate antipyretics only.",
        "adult": "Persistent fever beyond 3 days warrants medical evaluation.",
        "elderly": "Elderly patients may present with low-grade or absent fever despite serious infection — maintain clinical vigilance.",
    },
    "cough": {
        "child": "Avoid cough suppressants in children under 6; monitor for breathing difficulty.",
        "adult": "Productive cough lasting over 2 weeks may require chest imaging.",
        "elderly": "Chronic cough in elderly patients may indicate underlying cardiac or pulmonary pathology.",
    },
    "chest pain": {
        "child": "Chest pain in children is rarely cardiac but warrants evaluation to rule out structural anomalies.",
        "adult": "Chest pain requires immediate cardiac workup to exclude acute coronary syndrome.",
        "elderly": "Elderly patients may present with atypical chest pain; maintain high suspicion for MI or PE.",
    },
    "shortness of breath": {
        "child": "Respiratory distress in children escalates quickly; assess respiratory rate and oxygen saturation.",
        "adult": "New-onset dyspnea requires evaluation for pulmonary embolism, pneumonia, or cardiac causes.",
        "elderly": "Dyspnea in elderly is often multifactorial; cardiac, pulmonary, and anemia causes must all be considered.",
    },
    "fatigue": {
        "child": "Persistent fatigue in children may signal anemia, thyroid disorder, or viral infection.",
        "adult": "Prolonged fatigue with other symptoms warrants blood work including CBC, thyroid, and metabolic panel.",
        "elderly": "Fatigue in elderly patients often reflects deconditioning, polypharmacy, or occult illness.",
    },
    "dizziness": {
        "child": "Dizziness in children may indicate dehydration or inner ear pathology.",
        "adult": "Evaluate for orthostatic hypotension, particularly if on antihypertensives.",
        "elderly": "Dizziness in elderly significantly increases fall risk; review all medications for hypotensive effects.",
    },
    "nausea": {
        "child": "Maintain hydration aggressively; small frequent sips are better tolerated than large volumes.",
        "adult": "Persistent nausea may indicate GI pathology; assess for medication side effects.",
        "elderly": "Nausea in elderly patients may be a medication adverse effect; review polypharmacy.",
    },
    "headache": {
        "child": "Severe headache with fever in children warrants meningitis screening.",
        "adult": "New severe headache requires evaluation to rule out subarachnoid hemorrhage or hypertensive crisis.",
        "elderly": "New-onset headache in elderly patients raises suspicion for temporal arteritis or intracranial pathology.",
    },
}

# ─────────────────────────────────────────────
# Medication-interaction awareness fragments
# ─────────────────────────────────────────────
MED_INTERACTION_NOTES: Dict[str, str] = {
    "metformin": "Metformin should be held during acute illness with dehydration risk (lactic acidosis).",
    "insulin": "Illness may unpredictably alter insulin requirements; frequent glucose monitoring is essential.",
    "warfarin": "Warfarin levels may fluctuate during illness; monitor INR closely with any new medication.",
    "lisinopril": "ACE inhibitors may worsen renal function during dehydration; monitor fluid status.",
    "atorvastatin": "Statins are generally safe during illness but watch for myalgia if adding certain antibiotics.",
    "aspirin": "Aspirin should be avoided in children (Reye's syndrome risk) and used cautiously with GI symptoms.",
    "ibuprofen": "NSAIDs may worsen kidney function and elevate blood pressure; use with caution during illness.",
    "prednisone": "Corticosteroid use may mask infection symptoms and impair immune response.",
    "levothyroxine": "Ensure consistent timing of levothyroxine during illness; absorption may be affected by GI symptoms.",
    "amlodipine": "Calcium channel blockers may cause hypotension if patient is dehydrated from illness.",
    "losartan": "ARBs carry similar dehydration-related renal risks as ACE inhibitors; monitor fluid intake.",
    "gabapentin": "Gabapentin may enhance sedation risk if combined with other CNS-depressant treatments.",
    "sertraline": "SSRIs may interact with certain pain medications; serotonin syndrome risk with tramadol.",
    "omeprazole": "Long-term PPI use in elderly increases fracture and infection risk; reassess necessity.",
    "furosemide": "Diuretics worsen dehydration risk during febrile illness; monitor electrolytes.",
    "albuterol": "Albuterol overuse may indicate poorly controlled airway disease; step-up therapy may be needed.",
}


class AgeConsiderationAgent:
    """
    Dynamic Age-Aware Clinical Reasoning Agent.
    Generates personalized, context-specific age considerations by combining
    age group, patient diseases, current medications, and presenting symptoms.
    """

    name = "AgeConsiderationAgent"

    async def run(self, context: Dict[str, Any]) -> AgentResult:
        start = time.time()
        findings: List[str] = []

        # ── Extract patient data ──
        age = context.get("age", 30)
        age_group = context.get("age_group") or get_age_group(age) if isinstance(age, int) else "adult"
        symptoms = [s.lower().strip() for s in context.get("symptoms", [])]
        patient_conditions = [c.lower().strip() for c in (context.get("medical_history", []) or context.get("conditions", []) or [])]
        patient_medications = [m.lower().strip() for m in (context.get("current_medications", []) or context.get("medications", []) or [])]

        # ── STEP 1: Base age line ──
        age_label = self._age_label(age, age_group)
        lines: List[str] = []

        base = self._base_age_insight(age_group)
        lines.append(f"{age_label}: {base}")

        # ── STEP 2: Disease-specific insights (pick most relevant) ──
        disease_lines = self._disease_insights(age_group, patient_conditions)
        lines.extend(disease_lines[:2])  # max 2 disease lines

        # ── STEP 3: Symptom-specific modifier (pick most critical) ──
        symptom_line = self._symptom_modifier(age_group, symptoms)
        if symptom_line:
            lines.append(symptom_line)

        # ── STEP 4: Medication interaction note (pick most relevant) ──
        med_line = self._medication_note(patient_medications)
        if med_line:
            lines.append(med_line)

        # ── Cap to 4 lines total ──
        lines = lines[:4]

        # ── Build final output ──
        age_consideration = " ".join(lines)

        # Write to context for downstream agents (ReportAgent picks this up)
        context["age_consideration_output"] = age_consideration

        # Also overwrite treatment_output age_note if it exists
        if "treatment_output" in context:
            context["treatment_output"]["age_note"] = age_consideration

        findings.append(f"Generated dynamic age consideration for {age_group} patient (age {age}).")

        elapsed = round(time.time() - start, 3)

        return AgentResult(
            agent_name=self.name,
            findings=findings,
            recommendations=[],
            confidence=0.95,
            follow_up_questions=[],
            warnings=[],
            metadata={
                "age_consideration": age_consideration,
                "age_group": age_group,
                "diseases_considered": len(disease_lines),
                "execution_time_seconds": elapsed,
            },
        )

    # ──────────────────────────────────────────
    # Internal Helpers
    # ──────────────────────────────────────────

    def _age_label(self, age: Any, age_group: str) -> str:
        labels = {"child": "Pediatric", "adult": "Adult", "elderly": "Elderly"}
        group_label = labels.get(age_group, "Adult")
        if isinstance(age, int):
            return f"{group_label} patient (age {age})"
        return f"{group_label} patient"

    def _base_age_insight(self, age_group: str) -> str:
        base_map = {
            "child": "Higher sensitivity to medications; require pediatric-safe formulations and weight-based dosing.",
            "adult": "Standard treatment protocols apply; account for lifestyle factors and compliance.",
            "elderly": "Increased drug sensitivity and complication risk; start low, go slow with all treatments.",
        }
        return base_map.get(age_group, base_map["adult"])

    def _disease_insights(self, age_group: str, conditions: List[str]) -> List[str]:
        """Match patient conditions to disease-specific insights."""
        results: List[str] = []
        matched_keys: Set[str] = set()

        for condition in conditions:
            cond_lower = condition.lower()
            for key, insights in DISEASE_INSIGHTS.items():
                if key in matched_keys:
                    continue
                if key in cond_lower or cond_lower in key:
                    insight = insights.get(age_group, insights.get("adult", ""))
                    if insight:
                        results.append(insight)
                        matched_keys.add(key)
                    break
            # Also try partial matching
            if not any(key in cond_lower for key in matched_keys):
                for key, insights in DISEASE_INSIGHTS.items():
                    if key in matched_keys:
                        continue
                    # Check for keyword overlap
                    key_words = key.split()
                    if any(kw in cond_lower for kw in key_words):
                        insight = insights.get(age_group, insights.get("adult", ""))
                        if insight:
                            results.append(insight)
                            matched_keys.add(key)
                        break

        return results

    def _symptom_modifier(self, age_group: str, symptoms: List[str]) -> str:
        """Pick the most critical symptom modifier."""
        # Priority order for symptom severity
        priority = ["chest pain", "shortness of breath", "fever", "dizziness", "headache", "cough", "fatigue", "nausea"]

        for symptom_key in priority:
            for patient_symptom in symptoms:
                if symptom_key in patient_symptom or patient_symptom in symptom_key:
                    modifier = SYMPTOM_MODIFIERS.get(symptom_key, {}).get(age_group, "")
                    if modifier:
                        return modifier
        return ""

    def _medication_note(self, medications: List[str]) -> str:
        """Pick the most relevant medication interaction note."""
        for med in medications:
            med_lower = med.lower()
            for key, note in MED_INTERACTION_NOTES.items():
                if key in med_lower or med_lower in key:
                    return note
        return ""
