"""
Research Agent — Autonomous Medical Research Agent
───────────────────────────────────────────────────
Part of MediAgent-X multi-agent healthcare system.

RULES:
  • Always consider patient history, medications, allergies, and age
  • Never provide exact medication dosage — use "age-appropriate dosage"
  • Prioritize patient safety above all
  • If uncertain, ask follow-up questions
  • Provide structured JSON output only
  • Be concise but medically logical

INPUT:  Clinical summary (from ContextAgent)

TASK:
  1. PLAN     → Identify possible conditions, prioritize life-threatening first
  2. ANALYZE  → Generate at least 3 possible conditions, rank by probability
  3. EVALUATE → Check if results are sufficient; if not, refine reasoning
  4. OUTPUT   → Ranked conditions with reasoning

OUTPUT:
  {
    "conditions": [
      { "name": "", "confidence": "", "reason": "" }
    ]
  }
"""

import time
from typing import Dict, Any, List

from backend.models.schemas import AgentResult
from backend.utils.api_clients import MedlinePlusClient

class ResearchAgent:
    """
    Autonomous Medical Research Agent.

    Performs a 4-step reasoning pipeline:
      PLAN → ANALYZE → EVALUATE → OUTPUT

    Uses a comprehensive symptom-to-condition knowledge base to
    generate ranked differential diagnoses. Prioritizes life-threatening
    conditions first, then ranks by symptom match probability.
    """

    name = "ResearchAgent"

    def __init__(self):
        self.medline_client = MedlinePlusClient()

    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    # Medical Knowledge Base
    # Symptom → possible conditions with base confidence and
    # whether the condition is life-threatening (prioritized)
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

    CONDITION_DB: List[Dict[str, Any]] = [
        # ── Life-threatening (prioritized) ──
        {
            "name": "Myocardial Infarction (Heart Attack)",
            "symptoms": ["chest pain", "shortness of breath", "arm pain", "sweating", "nausea", "jaw pain"],
            "risk_factors": ["hypertension", "diabetes", "smoking", "obesity", "heart disease"],
            "age_bias": "elderly",
            "life_threatening": True,
            "base_confidence": 0.85,
            "reason_template": "Chest pain with {overlap} in a patient with {risks} is highly suggestive of acute coronary syndrome.",
        },
        {
            "name": "Stroke / Transient Ischemic Attack",
            "symptoms": ["headache", "dizziness", "blurred vision", "numbness", "confusion", "difficulty speaking", "weakness"],
            "risk_factors": ["hypertension", "diabetes", "atrial fibrillation", "heart disease"],
            "age_bias": "elderly",
            "life_threatening": True,
            "base_confidence": 0.80,
            "reason_template": "Neurological symptoms ({overlap}) with {risks} warrant urgent stroke evaluation.",
        },
        {
            "name": "Pulmonary Embolism",
            "symptoms": ["shortness of breath", "chest pain", "rapid heartbeat", "cough", "leg swelling"],
            "risk_factors": ["surgery", "immobility", "cancer", "obesity"],
            "age_bias": None,
            "life_threatening": True,
            "base_confidence": 0.75,
            "reason_template": "Acute dyspnea with {overlap} raises concern for pulmonary embolism.",
        },
        {
            "name": "Diabetic Emergency (DKA / Hypoglycemia)",
            "symptoms": ["fatigue", "nausea", "vomiting", "confusion", "blurred vision", "thirst", "frequent urination"],
            "risk_factors": ["diabetes", "insulin", "metformin"],
            "age_bias": None,
            "life_threatening": True,
            "base_confidence": 0.80,
            "reason_template": "Diabetic patient with {overlap} — evaluate for DKA or hypoglycemic episode.",
        },
        {
            "name": "Severe Allergic Reaction / Anaphylaxis",
            "symptoms": ["rash", "swelling", "difficulty breathing", "hives", "throat tightness", "dizziness"],
            "risk_factors": ["allergy", "new medication"],
            "age_bias": None,
            "life_threatening": True,
            "base_confidence": 0.85,
            "reason_template": "Allergic symptoms ({overlap}) in patient with known allergies — anaphylaxis risk.",
        },

        # ── Common conditions ──
        {
            "name": "Hypertensive Crisis",
            "symptoms": ["headache", "blurred vision", "dizziness", "chest pain", "nosebleed", "shortness of breath"],
            "risk_factors": ["hypertension"],
            "age_bias": None,
            "life_threatening": False,
            "base_confidence": 0.75,
            "reason_template": "Hypertensive patient with {overlap} — blood pressure evaluation recommended.",
        },
        {
            "name": "Migraine",
            "symptoms": ["headache", "nausea", "blurred vision", "sensitivity to light", "aura"],
            "risk_factors": [],
            "age_bias": "adult",
            "life_threatening": False,
            "base_confidence": 0.70,
            "reason_template": "Headache with {overlap} is consistent with migraine presentation.",
        },
        {
            "name": "Upper Respiratory Infection",
            "symptoms": ["cough", "fever", "sore throat", "congestion", "runny nose", "fatigue", "body aches"],
            "risk_factors": [],
            "age_bias": None,
            "life_threatening": False,
            "base_confidence": 0.75,
            "reason_template": "Respiratory symptoms ({overlap}) suggest upper respiratory tract infection.",
        },
        {
            "name": "Gastroenteritis",
            "symptoms": ["nausea", "vomiting", "diarrhea", "abdominal pain", "fever", "fatigue"],
            "risk_factors": [],
            "age_bias": None,
            "life_threatening": False,
            "base_confidence": 0.70,
            "reason_template": "GI symptoms ({overlap}) are consistent with gastroenteritis.",
        },
        {
            "name": "Anemia",
            "symptoms": ["fatigue", "dizziness", "pale skin", "shortness of breath", "weakness", "cold hands"],
            "risk_factors": ["kidney disease", "chronic disease"],
            "age_bias": None,
            "life_threatening": False,
            "base_confidence": 0.65,
            "reason_template": "Fatigue with {overlap} — consider anemia workup (CBC, iron studies).",
        },
        {
            "name": "Thyroid Disorder",
            "symptoms": ["fatigue", "weight change", "cold intolerance", "hair loss", "anxiety", "palpitations"],
            "risk_factors": [],
            "age_bias": None,
            "life_threatening": False,
            "base_confidence": 0.60,
            "reason_template": "Symptoms of {overlap} may indicate thyroid dysfunction — check TSH.",
        },
        {
            "name": "Urinary Tract Infection",
            "symptoms": ["painful urination", "frequent urination", "fever", "back pain", "cloudy urine"],
            "risk_factors": ["diabetes"],
            "age_bias": None,
            "life_threatening": False,
            "base_confidence": 0.70,
            "reason_template": "Urinary symptoms ({overlap}) suggest UTI — urinalysis recommended.",
        },
        {
            "name": "Anxiety / Panic Disorder",
            "symptoms": ["palpitations", "shortness of breath", "dizziness", "chest tightness", "trembling", "sweating"],
            "risk_factors": [],
            "age_bias": "adult",
            "life_threatening": False,
            "base_confidence": 0.55,
            "reason_template": "Symptoms of {overlap} may be anxiety-related after ruling out cardiac causes.",
        },
        {
            "name": "Musculoskeletal Pain",
            "symptoms": ["back pain", "joint pain", "muscle pain", "stiffness", "swelling"],
            "risk_factors": ["arthritis", "osteoporosis"],
            "age_bias": "elderly",
            "life_threatening": False,
            "base_confidence": 0.65,
            "reason_template": "Musculoskeletal symptoms ({overlap}) in patient — consider orthopedic evaluation.",
        },
    ]

    async def run(self, context: Dict[str, Any]) -> AgentResult:
        start = time.time()

        symptoms = context.get("symptoms", [])
        conditions = context.get("medical_history", []) or context.get("conditions", [])
        medications = context.get("current_medications", []) or context.get("medications", [])
        allergies = context.get("allergies", [])
        age_group = context.get("age_group", "adult")
        additional_notes = context.get("additional_notes", "")

        symptoms_lower = [s.lower() for s in symptoms]
        conditions_lower = [c.lower() for c in conditions]
        medications_lower = [m.lower() for m in medications]

        # ━━━━ STEP 1: PLAN ━━━━
        # Identify all candidate conditions based on symptom overlap
        candidates = self._plan(symptoms_lower, conditions_lower, medications_lower, age_group)

        # ━━━━ STEP 2: ANALYZE ━━━━
        # Score and rank candidates, ensure at least 3
        ranked = self._analyze(candidates, symptoms_lower, conditions_lower, age_group)

        # ━━━━ STEP 3: EVALUATE ━━━━
        # Refine if insufficient results
        ranked = self._evaluate(ranked, symptoms_lower, age_group)

        # ━━━━ STEP 4: OUTPUT ━━━━
        import asyncio
        async def fetch_details(c_name: str, c: dict):
            details = await self.medline_client.get_condition_details(c_name)
            return {
                "name": c_name,
                "confidence": c["confidence"],
                "reason": c["reason"],
                "medline_summary": details.get("summary", ""),
                "source_url": details.get("source_url", "")
            }
            
        tasks = [fetch_details(c["name"], c) for c in ranked]
        structured_conditions = await asyncio.gather(*tasks)

        structured_output = {
            "conditions": structured_conditions,
            "missing_data": self._identify_missing_data(symptoms_lower, additional_notes)
        }

        # Store in context for downstream agents
        context["research_output"] = structured_output

        # Build findings
        findings = [
            f"Identified {len(ranked)} possible condition(s) ranked by probability.",
        ]
        for i, c in enumerate(ranked, 1):
            findings.append(
                f"#{i} {c['name']} (confidence: {c['confidence']}) — {c['reason']}"
            )

        # Warnings for life-threatening conditions
        warnings = []
        for c in ranked:
            if c.get("life_threatening"):
                warnings.append(
                    f"🔴 LIFE-THREATENING: {c['name']} (confidence: {c['confidence']}) — "
                    f"prioritize immediate evaluation."
                )

        follow_ups = []
        if len(ranked) < 3:
            follow_ups.append("Can you provide more details about your symptoms to narrow the diagnosis?")
        if any(c["confidence"] == "low" for c in ranked):
            follow_ups.append("Are there any other symptoms you haven't mentioned?")

        elapsed = round(time.time() - start, 3)

        return AgentResult(
            agent_name=self.name,
            findings=findings,
            recommendations=[
                "Conditions ranked by probability — life-threatening conditions prioritized.",
                "Further diagnostic testing recommended to confirm.",
                "This is NOT a medical diagnosis — consult a qualified healthcare professional.",
            ],
            confidence=self._avg_confidence_numeric(ranked),
            follow_up_questions=follow_ups,
            warnings=warnings,
            metadata={
                "research_output": structured_output,
                "total_candidates_screened": len(self.CONDITION_DB),
                "conditions_matched": len(ranked),
                "execution_time_seconds": elapsed,
            },
        )

    # ──────────────────────────────────────────────────────────
    # STEP 1: PLAN — identify candidate conditions
    # ──────────────────────────────────────────────────────────

    def _plan(
        self,
        symptoms: List[str],
        conditions: List[str],
        medications: List[str],
        age_group: str,
    ) -> List[Dict[str, Any]]:
        """Screen all conditions and find those with symptom overlap."""
        candidates = []

        for entry in self.CONDITION_DB:
            entry_symptoms = entry["symptoms"]

            # Count symptom matches
            overlapping = [
                s for s in symptoms
                if any(es in s or s in es for es in entry_symptoms)
            ]

            if not overlapping:
                continue

            # Check risk factor matches
            risk_matches = [
                rf for rf in entry.get("risk_factors", [])
                if any(rf in c for c in conditions) or any(rf in m for m in medications)
            ]

            candidates.append({
                **entry,
                "overlapping_symptoms": overlapping,
                "risk_matches": risk_matches,
                "overlap_count": len(overlapping),
                "risk_count": len(risk_matches),
            })

        return candidates

    # ──────────────────────────────────────────────────────────
    # STEP 2: ANALYZE — score, rank, build reasons
    # ──────────────────────────────────────────────────────────

    def _analyze(
        self,
        candidates: List[Dict[str, Any]],
        symptoms: List[str],
        conditions: List[str],
        age_group: str,
    ) -> List[Dict[str, Any]]:
        """Score candidates with calibrated confidence.

        Confidence rules:
          - Strong symptom match (≥2 overlaps + risk factor) → 60-80%
          - Partial match (1-2 overlaps) → 20-40%
          - Weak / no evidence → <15%
          - Require ≥2 overlapping symptoms for 'high'
        """
        scored = []

        for c in candidates:
            total_symptoms = len(c["symptoms"])
            overlap_count = c["overlap_count"]
            overlap_ratio = overlap_count / total_symptoms if total_symptoms else 0

            # Base score scaled by overlap ratio
            score = c["base_confidence"] * overlap_ratio

            # Risk-factor bonus (capped)
            if c["risk_count"] > 0:
                score += 0.05 * min(c["risk_count"], 2)

            # Age match bonus
            if c.get("age_bias") and c["age_bias"] == age_group:
                score += 0.03

            # Hard cap: single-symptom match can never exceed 40%
            if overlap_count <= 1:
                score = min(score, 0.40)

            # Clamp to realistic range
            score = round(min(score, 0.80), 2)

            # Confidence label (calibrated)
            if score >= 0.60 and overlap_count >= 2:
                confidence_label = "high"
            elif score >= 0.20:
                confidence_label = "moderate"
            else:
                confidence_label = "low"

            # Percentage for display
            confidence_pct = int(score * 100)

            # Build reason from template
            overlap_text = ", ".join(c["overlapping_symptoms"])
            risk_text = ", ".join(c["risk_matches"]) if c["risk_matches"] else "general risk factors"
            reason = c["reason_template"].format(overlap=overlap_text, risks=risk_text)

            scored.append({
                "name": c["name"],
                "confidence": confidence_label,
                "confidence_score": score,
                "confidence_pct": confidence_pct,
                "reason": reason,
                "life_threatening": c["life_threatening"],
            })

        # Sort: life-threatening first, then by score descending
        scored.sort(key=lambda x: (-x["life_threatening"], -x["confidence_score"]))

        # ── Cap to max 3 results ──
        return scored[:3]

    # ──────────────────────────────────────────────────────────
    # STEP 3: EVALUATE — ensure sufficient results, refine
    # ──────────────────────────────────────────────────────────

    def _evaluate(
        self,
        ranked: List[Dict[str, Any]],
        symptoms: List[str],
        age_group: str,
    ) -> List[Dict[str, Any]]:
        """Ensure at least 2 conditions. Add ONE general fallback if needed.

        Never pad with irrelevant filler conditions. Only add a single
        'Unspecified Viral Illness' fallback when fewer than 2 matches.
        """
        if len(ranked) >= 2:
            return ranked

        # Only ONE meaningful fallback — no filler
        existing_names = {c["name"] for c in ranked}
        if "Unspecified Viral Illness" not in existing_names:
            ranked.append({
                "name": "Unspecified Viral Illness",
                "confidence": "low",
                "confidence_score": 0.12,
                "confidence_pct": 12,
                "reason": f"General symptoms ({', '.join(symptoms)}) may indicate a mild viral illness — monitor and follow up if symptoms persist.",
                "life_threatening": False,
            })

        return ranked

    # ──────────────────────────────────────────────────────────
    # Helpers
    # ──────────────────────────────────────────────────────────

    def _avg_confidence_numeric(self, ranked: List[Dict[str, Any]]) -> float:
        """Compute average confidence score for the AgentResult."""
        if not ranked:
            return 0.0
        scores = [c.get("confidence_score", 0.0) for c in ranked]
        return round(sum(scores) / len(scores), 2)

    def _identify_missing_data(self, symptoms: List[str], additional_notes: str = "") -> List[str]:
        """Identify missing dimensions in the provided symptoms."""
        missing = []
        combined_symptoms = " ".join(symptoms).lower()
        if additional_notes:
            combined_symptoms = f"{combined_symptoms} {additional_notes.lower()}"
        
        # Check for duration
        if not any(word in combined_symptoms for word in ["day", "days", "week", "weeks", "month", "months", "year", "years", "hour", "hours", "since", "ago"]):
            missing.append("Symptom duration (how long it has been happening)")
            
        # Check for severity if pain is mentioned
        if "pain" in combined_symptoms or "ache" in combined_symptoms:
            if not any(word in combined_symptoms for word in ["mild", "moderate", "severe", "sharp", "dull", "throbbing"]):
                missing.append("Pain severity and quality (e.g., sharp, dull, 1-10 scale)")
                
        # Check for location if general pain is mentioned without a body part
        if "pain" in combined_symptoms and not any(part in combined_symptoms for part in ["head", "chest", "back", "stomach", "abdomen", "joint", "muscle", "leg", "arm"]):
            missing.append("Specific location of the pain")
            
        return missing
