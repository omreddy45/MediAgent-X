"""
Validation Agent — Advanced Medical Logic Layer
─────────────────────────────────────────────────
Sits between ResearchAgent and Risk/Treatment Agents.

PURPOSE:
  • Validate and refine LLM / knowledge-base outputs
  • Enforce medical realism and safety
  • Recalibrate confidence using evidence-based scoring

PIPELINE (7 Steps):
  1. Symptom-Condition Validation
  2. Confidence Recalibration
  3. Chronic Disease Adjustment
  4. Remove Invalid Conditions
  5. Limit to Top 3
  6. Add Justification
  7. Prepare Clean Output
"""

import time
from typing import Dict, Any, List

from backend.models.schemas import AgentResult


# ─────────────────────────────────────────────
# Canonical symptom-condition mapping
# Used for evidence-based validation
# ─────────────────────────────────────────────
SYMPTOM_CONDITION_MAP: Dict[str, List[str]] = {
    "fever": [
        "Influenza", "Dengue Fever", "Malaria", "Typhoid Fever",
        "Upper Respiratory Infection", "Urinary Tract Infection",
        "Pneumonia", "COVID-19", "Meningitis", "Sepsis",
        "Unspecified Viral Illness", "Tuberculosis",
    ],
    "headache": [
        "Migraine", "Tension Headache", "Meningitis", "Sinusitis",
        "Hypertensive Crisis", "Influenza", "Dengue Fever",
        "COVID-19", "Dehydration", "Anemia",
    ],
    "cough": [
        "Upper Respiratory Infection", "Pneumonia", "Bronchitis",
        "Asthma Exacerbation", "COPD Exacerbation", "COVID-19",
        "Tuberculosis", "Influenza", "Allergic Rhinitis",
    ],
    "fatigue": [
        "Anemia", "Hypothyroidism", "Diabetes (uncontrolled)",
        "Depression", "Chronic Fatigue Syndrome", "Influenza",
        "COVID-19", "Heart Failure", "Kidney Disease",
        "Unspecified Viral Illness",
    ],
    "shortness of breath": [
        "Asthma Exacerbation", "COPD Exacerbation", "Pneumonia",
        "Heart Failure", "Pulmonary Embolism", "COVID-19",
        "Anemia", "Anxiety / Panic Attack",
    ],
    "chest pain": [
        "Angina / ACS", "Myocardial Infarction", "Pulmonary Embolism",
        "GERD", "Costochondritis", "Pneumonia", "Anxiety / Panic Attack",
    ],
    "nausea": [
        "Gastroenteritis", "GERD", "Peptic Ulcer", "Appendicitis",
        "Migraine", "Pancreatitis", "Hepatitis", "Food Poisoning",
    ],
    "vomiting": [
        "Gastroenteritis", "Food Poisoning", "Appendicitis",
        "Pancreatitis", "Migraine", "Meningitis", "Hepatitis",
    ],
    "body ache": [
        "Influenza", "Dengue Fever", "COVID-19", "Fibromyalgia",
        "Unspecified Viral Illness", "Malaria",
    ],
    "dizziness": [
        "Dehydration", "Anemia", "Hypotension", "Vertigo (BPPV)",
        "Hypoglycemia", "Cardiac Arrhythmia",
    ],
    "sore throat": [
        "Upper Respiratory Infection", "Streptococcal Pharyngitis",
        "Tonsillitis", "Influenza", "COVID-19", "Mononucleosis",
    ],
    "back pain": [
        "Muscle Strain", "Herniated Disc", "Kidney Infection",
        "Kidney Stones", "Ankylosing Spondylitis", "Osteoarthritis",
    ],
    "abdominal pain": [
        "Appendicitis", "Gastroenteritis", "Peptic Ulcer", "IBS",
        "Pancreatitis", "Cholecystitis", "Kidney Stones",
    ],
    "diarrhea": [
        "Gastroenteritis", "Food Poisoning", "IBS", "Crohn's Disease",
        "Ulcerative Colitis", "Celiac Disease",
    ],
    "joint pain": [
        "Osteoarthritis", "Rheumatoid Arthritis", "Gout",
        "Lupus", "Dengue Fever", "Influenza",
    ],
    "rash": [
        "Allergic Reaction", "Eczema", "Psoriasis", "Dengue Fever",
        "Measles", "Drug Reaction", "Lupus",
    ],
    "swelling": [
        "Heart Failure", "Kidney Disease", "DVT", "Cellulitis",
        "Allergic Reaction", "Lymphedema",
    ],
}

# Chronic conditions that raise infection susceptibility
CHRONIC_INFECTION_BOOSTERS = {
    "diabetes type 1", "diabetes type 2", "diabetes",
    "ckd", "ckd (chronic kidney disease)", "kidney disease",
    "copd", "hiv/aids", "lupus", "heart failure",
    "liver cirrhosis", "cancer",
}


class ValidationAgent:
    """
    Advanced Medical Logic Layer — validates and refines
    ResearchAgent output before it reaches Risk/Treatment agents.
    Behaves like a senior doctor reviewing a junior's differential.
    """

    name = "ValidationAgent"

    async def run(self, context: Dict[str, Any]) -> AgentResult:
        start = time.time()
        findings: List[str] = []
        warnings: List[str] = []

        # ── Gather inputs ──
        research_output = context.get("research_output", {})
        raw_conditions = research_output.get("conditions", [])
        symptoms = [s.lower().strip() for s in context.get("symptoms", [])]
        patient_conditions = [c.lower().strip() for c in context.get("medical_history", []) or []]
        patient_medications = [m.lower().strip() for m in context.get("current_medications", []) or []]
        age = context.get("age", 30)
        age_group = context.get("age_group", "adult")

        # ── STEP 1 & 2: Symptom-Condition Validation + Confidence Recalibration ──
        validated = []
        for cond in raw_conditions:
            name = cond.get("name", "")
            original_score = cond.get("confidence_score", 0.0)

            sympt_score = self._symptom_match_score(name, symptoms)
            context_score = self._context_match_score(name, patient_conditions, patient_medications, age_group)
            data_score = self._data_completeness_score(symptoms, patient_conditions)

            # Weighted recalibration
            new_score = round(
                (sympt_score * 0.5) + (context_score * 0.3) + (data_score * 0.2), 2
            )

            validated.append({
                **cond,
                "original_score": original_score,
                "symptom_match": round(sympt_score, 2),
                "context_match": round(context_score, 2),
                "data_completeness": round(data_score, 2),
                "recalibrated_score": new_score,
            })

        # ── STEP 3: Chronic Disease Adjustment ──
        has_chronic = any(c in CHRONIC_INFECTION_BOOSTERS for c in patient_conditions)
        if has_chronic:
            findings.append("Chronic disease detected — boosted infection-related confidence slightly.")
            for v in validated:
                name_l = v["name"].lower()
                # Boost infection-related conditions
                infection_keywords = ["infection", "pneumonia", "sepsis", "uti", "influenza", "viral", "tuberculosis", "covid"]
                if any(k in name_l for k in infection_keywords):
                    v["recalibrated_score"] = min(round(v["recalibrated_score"] + 0.08, 2), 0.85)

        # ── STEP 4: Remove Invalid Conditions ──
        before_count = len(validated)
        validated = [v for v in validated if v["symptom_match"] > 0.0]
        removed = before_count - len(validated)
        if removed:
            findings.append(f"Removed {removed} condition(s) with zero symptom support.")

        # ── STEP 5: Limit to Top 3 ──
        validated.sort(key=lambda x: -x["recalibrated_score"])
        validated = validated[:3]

        # ── STEP 6: Add Justification ──
        for v in validated:
            pct = int(v["recalibrated_score"] * 100)
            v["confidence_pct"] = pct
            v["confidence_score"] = v["recalibrated_score"]

            # Recalculate label
            if pct >= 60:
                v["confidence"] = "high"
            elif pct >= 25:
                v["confidence"] = "moderate"
            else:
                v["confidence"] = "low"

            v["validation_reason"] = (
                f"Symptom match: {int(v['symptom_match']*100)}% | "
                f"Context match: {int(v['context_match']*100)}% | "
                f"Data completeness: {int(v['data_completeness']*100)}%"
            )

        # ── STEP 7: Write validated output back to context ──
        validated_output = {
            "conditions": validated,
            "validation_notes": findings,
        }
        # Overwrite research_output with validated data
        context["research_output"]["conditions"] = validated
        context["validated_research"] = validated_output

        findings.append(f"Validated {len(validated)} condition(s) through 7-step clinical logic layer.")

        elapsed = round(time.time() - start, 3)

        return AgentResult(
            agent_name=self.name,
            findings=findings,
            recommendations=[],
            confidence=self._avg(validated),
            follow_up_questions=[],
            warnings=warnings,
            metadata={
                "validated_conditions": [
                    {"name": v["name"], "confidence_pct": v["confidence_pct"], "reason": v.get("validation_reason", "")}
                    for v in validated
                ],
                "execution_time_seconds": elapsed,
            },
        )

    # ──────────────────────────────────────────
    # Scoring Helpers
    # ──────────────────────────────────────────

    def _symptom_match_score(self, condition_name: str, symptoms: List[str]) -> float:
        """How well do the patient's symptoms support this condition? (0-1)"""
        if not symptoms:
            return 0.0

        cond_lower = condition_name.lower()
        matched = 0
        total_checked = len(symptoms)

        for symptom in symptoms:
            # Check canonical map
            mapped_conditions = SYMPTOM_CONDITION_MAP.get(symptom, [])
            mapped_lower = [mc.lower() for mc in mapped_conditions]
            if any(cond_lower in mc or mc in cond_lower for mc in mapped_lower):
                matched += 1
                continue

            # Fuzzy: check if symptom word appears in condition name or vice-versa
            if symptom in cond_lower or cond_lower in symptom:
                matched += 0.5

        return min(matched / total_checked, 1.0) if total_checked else 0.0

    def _context_match_score(
        self, condition_name: str,
        patient_conditions: List[str],
        patient_medications: List[str],
        age_group: str,
    ) -> float:
        """How well does the patient's medical context match? (0-1)"""
        score = 0.3  # baseline — any condition starts with mild plausibility

        cond_lower = condition_name.lower()

        # Existing chronic conditions that raise risk
        for pc in patient_conditions:
            if pc in cond_lower or cond_lower in pc:
                score += 0.3  # direct match with existing condition
                break
            # Diabetes + infection link
            if "diabet" in pc and any(w in cond_lower for w in ["infection", "uti", "pneumonia", "sepsis"]):
                score += 0.2
                break
            # COPD + respiratory link
            if "copd" in pc and any(w in cond_lower for w in ["pneumonia", "bronchitis", "respiratory"]):
                score += 0.2
                break

        # Age-based adjustments
        if age_group == "elderly" and any(w in cond_lower for w in ["heart", "stroke", "embolism", "failure"]):
            score += 0.15
        elif age_group == "child" and any(w in cond_lower for w in ["viral", "infection", "pharyngitis", "tonsillitis"]):
            score += 0.10

        return min(score, 1.0)

    def _data_completeness_score(self, symptoms: List[str], patient_conditions: List[str]) -> float:
        """Rate how much clinical data we have to work with. (0-1)"""
        score = 0.0

        # Symptoms provided
        if len(symptoms) >= 3:
            score += 0.5
        elif len(symptoms) >= 1:
            score += 0.3

        # Patient history provided
        if patient_conditions:
            score += 0.3

        # Baseline for having any input at all
        score += 0.2

        return min(score, 1.0)

    def _avg(self, validated: List[Dict[str, Any]]) -> float:
        if not validated:
            return 0.0
        scores = [v.get("recalibrated_score", 0.0) for v in validated]
        return round(sum(scores) / len(scores), 2)
