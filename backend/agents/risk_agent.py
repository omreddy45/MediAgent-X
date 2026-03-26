"""
Risk Agent — Medical Safety Agent
──────────────────────────────────
Part of MediAgent-X multi-agent healthcare system.

RULES:
  • Always consider patient history, medications, allergies, and age
  • Never provide exact medication dosage — use "age-appropriate dosage"
  • Prioritize patient safety above all
  • If uncertain, ask follow-up questions
  • Provide structured JSON output only
  • Be concise but medically logical

INPUT:
  • patient profile (age, medications, allergies)
  • conditions (from ResearchAgent)

TASK:
  1. Check: drug interactions, allergies, disease risks, age-based safety
  2. Identify unsafe medications
  3. Detect emergency conditions
  4. Escalate risk if multiple factors (age + disease + symptoms)

OUTPUT:
  {
    "warnings": [],
    "avoid": [],
    "risk_level": "",
    "emergency": false
  }
"""

import time
from typing import Dict, Any, List, Tuple

from backend.models.schemas import AgentResult
from backend.utils.age_utils import get_age_group
from backend.utils.api_clients import OpenFDAClient


class RiskAgent:
    """
    Medical Safety Agent — the safety gatekeeper of MediAgent-X.

    Performs 4 safety checks, identifies unsafe medications,
    detects emergencies, and escalates risk on multi-factor overlap.
    """

    name = "RiskAgent"

    def __init__(self):
        self.fda_client = OpenFDAClient()

    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    # 1. Drug-Drug Interaction Database
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

    DRUG_INTERACTIONS: List[Dict[str, Any]] = [
        {"drugs": ("warfarin", "aspirin"),        "severity": "high",   "warning": "Severely increased bleeding risk. Avoid combining."},
        {"drugs": ("warfarin", "nsaid"),           "severity": "high",   "warning": "NSAIDs increase bleeding risk with warfarin. Avoid."},
        {"drugs": ("warfarin", "ibuprofen"),       "severity": "high",   "warning": "Ibuprofen + warfarin = major bleeding risk. Avoid."},
        {"drugs": ("metformin", "alcohol"),         "severity": "high",   "warning": "Risk of fatal lactic acidosis. Avoid alcohol."},
        {"drugs": ("lisinopril", "potassium"),      "severity": "moderate","warning": "Risk of hyperkalemia (dangerously high potassium)."},
        {"drugs": ("lisinopril", "spironolactone"), "severity": "moderate","warning": "Both raise potassium — hyperkalemia risk. Monitor levels."},
        {"drugs": ("ssri", "maoi"),                 "severity": "critical","warning": "Risk of serotonin syndrome — potentially fatal. NEVER combine."},
        {"drugs": ("ssri", "tramadol"),             "severity": "high",   "warning": "Serotonin syndrome risk. Avoid combination."},
        {"drugs": ("statin", "fibrate"),            "severity": "high",   "warning": "Increased risk of rhabdomyolysis (muscle breakdown)."},
        {"drugs": ("statin", "grapefruit"),         "severity": "moderate","warning": "Grapefruit inhibits statin metabolism — toxicity risk."},
        {"drugs": ("methotrexate", "nsaid"),        "severity": "high",   "warning": "NSAIDs reduce methotrexate clearance — toxicity risk."},
        {"drugs": ("digoxin", "amiodarone"),        "severity": "high",   "warning": "Amiodarone increases digoxin levels — toxicity risk."},
        {"drugs": ("insulin", "beta-blocker"),      "severity": "moderate","warning": "Beta-blockers mask hypoglycemia symptoms in diabetics."},
        {"drugs": ("opioid", "benzodiazepine"),     "severity": "critical","warning": "Combined CNS depression — respiratory arrest risk. AVOID."},
        {"drugs": ("ace inhibitor", "potassium"),   "severity": "moderate","warning": "Risk of hyperkalemia. Monitor potassium levels."},
        {"drugs": ("ciprofloxacin", "theophylline"), "severity": "high",  "warning": "Ciprofloxacin raises theophylline levels — seizure/toxicity risk."},
    ]

    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    # 2. Allergy Cross-Reference Groups
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

    ALLERGY_GROUPS = {
        "penicillin": ["amoxicillin", "ampicillin", "penicillin", "piperacillin"],
        "sulfa": ["sulfamethoxazole", "sulfasalazine", "dapsone"],
        "cephalosporin": ["cephalexin", "cefuroxime", "ceftriaxone"],
        "nsaid": ["ibuprofen", "naproxen", "aspirin", "diclofenac", "celecoxib"],
        "opioid": ["morphine", "codeine", "tramadol", "oxycodone", "fentanyl"],
        "statin": ["atorvastatin", "rosuvastatin", "simvastatin"],
    }

    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    # 3. Age-Unsafe Medications
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

    AGE_UNSAFE: Dict[str, List[Dict[str, str]]] = {
        "child": [
            {"drug": "aspirin",          "reason": "Reye's syndrome risk in children."},
            {"drug": "codeine",          "reason": "Respiratory depression risk — contraindicated under 12."},
            {"drug": "tetracycline",     "reason": "Causes permanent tooth discoloration in children under 8."},
            {"drug": "fluoroquinolone",  "reason": "Risk of tendon/cartilage damage in growing children."},
            {"drug": "bismuth",          "reason": "Contains salicylate — Reye's syndrome risk."},
        ],
        "elderly": [
            {"drug": "benzodiazepine",   "reason": "Fall risk, cognitive impairment, paradoxical agitation."},
            {"drug": "nsaid",            "reason": "GI bleed, renal failure, cardiovascular risk in elderly."},
            {"drug": "anticholinergic",  "reason": "Confusion, urinary retention, constipation in elderly."},
            {"drug": "opioid",           "reason": "Respiratory depression, falls, confusion in elderly."},
            {"drug": "muscle relaxant",  "reason": "Sedation and fall risk — avoid in patients 60+."},
            {"drug": "diphenhydramine",  "reason": "Anticholinergic effects — confusion, fall risk in elderly."},
            {"drug": "diazepam",         "reason": "Long half-life benzodiazepine — prolonged sedation in elderly."},
        ],
    }

    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    # 4. Disease-Drug Contraindications
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

    DISEASE_CONTRAINDICATIONS = [
        {"disease": "kidney",    "drugs": ["nsaid", "metformin", "lithium"],           "warning": "Renal-cleared drugs require dose adjustment or avoidance."},
        {"disease": "liver",     "drugs": ["acetaminophen", "statin", "methotrexate"], "warning": "Hepatotoxic drugs — risk of liver failure."},
        {"disease": "asthma",    "drugs": ["beta-blocker", "aspirin", "nsaid"],         "warning": "May trigger bronchospasm in asthma patients."},
        {"disease": "heart",     "drugs": ["nsaid", "stimulant", "decongestant"],       "warning": "Cardiovascular stress — avoid in cardiac patients."},
        {"disease": "diabetes",  "drugs": ["steroid", "thiazide"],                      "warning": "May worsen blood glucose control."},
        {"disease": "ulcer",     "drugs": ["nsaid", "aspirin", "steroid"],              "warning": "GI bleed risk in patients with ulcer history."},
        {"disease": "glaucoma",  "drugs": ["anticholinergic", "steroid"],               "warning": "May increase intraocular pressure."},
    ]

    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    # 5. Emergency Symptom Patterns
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

    EMERGENCY_PATTERNS = [
        {"keywords": ["chest pain", "arm pain", "jaw pain", "sweating"],         "condition": "Possible Myocardial Infarction"},
        {"keywords": ["sudden headache", "confusion", "numbness", "slurred"],    "condition": "Possible Stroke"},
        {"keywords": ["difficulty breathing", "throat swelling", "anaphylaxis"], "condition": "Possible Anaphylaxis"},
        {"keywords": ["seizure", "loss of consciousness", "unresponsive"],       "condition": "Neurological Emergency"},
        {"keywords": ["severe bleeding", "blood in stool", "vomiting blood"],    "condition": "GI Hemorrhage Emergency"},
        {"keywords": ["suicidal", "self-harm", "overdose"],                      "condition": "Psychiatric Emergency"},
    ]

    async def run(self, context: Dict[str, Any]) -> AgentResult:
        start = time.time()

        # Extract patient data
        age = context.get("age", 30)
        age_group = context.get("age_group") or get_age_group(age)
        medications = context.get("current_medications", []) or context.get("medications", [])
        allergies = context.get("allergies", [])
        conditions = context.get("medical_history", []) or context.get("conditions", [])
        symptoms = context.get("symptoms", [])

        meds_lower = [m.lower() for m in medications]
        allergies_lower = [a.lower() for a in allergies]
        conditions_lower = [c.lower() for c in conditions]
        symptoms_lower = [s.lower() for s in symptoms]

        # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
        # CHECK 1: Drug-Drug Interactions
        # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

        warnings: List[str] = []
        avoid: List[str] = []
        risk_score = 0

        for interaction in self.DRUG_INTERACTIONS:
            d1, d2 = interaction["drugs"]
            has_d1 = any(d1 in m for m in meds_lower)
            has_d2 = any(d2 in m for m in meds_lower)
            if has_d1 and has_d2:
                sev = interaction["severity"]
                warnings.append(
                    f"DRUG INTERACTION [{sev.upper()}]: {interaction['warning']}"
                )
                if sev == "critical":
                    risk_score += 3
                elif sev == "high":
                    risk_score += 2
                else:
                    risk_score += 1

        # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
        # CHECK 2: Allergy Conflicts
        # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

        for allergy in allergies_lower:
            # Direct match
            for med in meds_lower:
                if allergy in med or med in allergy:
                    warnings.append(
                        f"ALLERGY CONFLICT: Patient allergic to '{allergy}' "
                        f"— currently taking '{med}'. STOP immediately."
                    )
                    avoid.append(med)
                    risk_score += 3

            # Cross-reactivity check
            for group_name, group_drugs in self.ALLERGY_GROUPS.items():
                if allergy in group_name or any(allergy in gd for gd in group_drugs):
                    for med in meds_lower:
                        if any(gd in med for gd in group_drugs) and med not in avoid:
                            warnings.append(
                                f"CROSS-REACTIVITY: Allergy to '{allergy}' — "
                                f"'{med}' is in the same drug class ({group_name}). Avoid."
                            )
                            avoid.append(med)
                            risk_score += 2

        # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
        # CHECK 3: Disease-Drug Contraindications
        # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

        for contra in self.DISEASE_CONTRAINDICATIONS:
            has_disease = any(contra["disease"] in c for c in conditions_lower)
            if has_disease:
                for drug_key in contra["drugs"]:
                    for med in meds_lower:
                        if drug_key in med and med not in avoid:
                            warnings.append(
                                f"DISEASE RISK: {contra['warning']} "
                                f"('{med}' contraindicated with {contra['disease']} history)"
                            )
                            avoid.append(med)
                            risk_score += 2

        # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
        # CHECK 4: Age-Based Safety
        # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

        unsafe_by_age = self.AGE_UNSAFE.get(age_group, [])
        for entry in unsafe_by_age:
            for med in meds_lower:
                if entry["drug"] in med and med not in avoid:
                    warnings.append(
                        f"AGE SAFETY [{age_group.upper()}]: "
                        f"'{med}' — {entry['reason']}"
                    )
                    avoid.append(med)
                    risk_score += 2

        # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
        # DETECT: Emergency Conditions
        # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

        emergency = False
        emergency_conditions: List[str] = []

        for pattern in self.EMERGENCY_PATTERNS:
            matched = [
                kw for kw in pattern["keywords"]
                if any(kw in s for s in symptoms_lower)
            ]
            if len(matched) >= 1:
                emergency_conditions.append(pattern["condition"])
                if len(matched) >= 2:
                    emergency = True
                    warnings.append(
                        f"EMERGENCY: {pattern['condition']} detected — "
                        f"matching symptoms: {', '.join(matched)}. "
                        f"Seek immediate medical attention."
                    )
                    risk_score += 5

        # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
        # CHECK 5: OpenFDA Real-Time Safety Warnings
        # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

        import asyncio
        if meds_lower:
            # Fetch adverse effects via OpenFDA
            async def fetch_fda_data(med_name: str):
                eff = await self.fda_client.get_adverse_effects(med_name, limit=3)
                warn = await self.fda_client.get_drug_warnings(med_name)
                return med_name, eff, warn
                
            tasks = [fetch_fda_data(m) for m in meds_lower]
            results = await asyncio.gather(*tasks, return_exceptions=True)
            
            for res in results:
                if isinstance(res, tuple) and not isinstance(res, Exception):
                    med_name, eff, warn = res
                    if eff:
                        warnings.append(f"🌐 OpenFDA Adverse Effects ({med_name.title()}): {', '.join(eff)}")
                    if warn:
                        for w in warn[:1]:  # Just take the top warning to avoid wall-of-text
                            warnings.append(f"🌐 OpenFDA Warning ({med_name.title()}): {w[:250]}...")

        # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
        # ESCALATE: Multi-Factor Risk (age + disease + symptoms)
        # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

        risk_factors_present = sum([
            age_group in ("child", "elderly"),
            len(conditions) > 0,
            len(symptoms) >= 3,
            len(avoid) > 0,
        ])

        if risk_factors_present >= 3:
            risk_score += 3
            warnings.append(
                f"MULTI-FACTOR ESCALATION: {risk_factors_present}/4 risk factors present "
                f"(age={age_group}, conditions={len(conditions)}, symptoms={len(symptoms)}, "
                f"unsafe_meds={len(avoid)}). Elevated risk — close monitoring required."
            )

        # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
        # NEW: Chronic-disease-aware generic cautions
        # Ensure avoid is NEVER empty when chronic disease present
        # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

        CHRONIC_CAUTIONS = {
            "diabetes": ("Sugary fluids and high-glycemic supplements", "May worsen blood glucose control."),
            "hypertension": ("High-sodium foods and decongestants", "Can elevate blood pressure."),
            "heart": ("Stimulants, excessive caffeine, and NSAIDs", "Cardiovascular stress risk."),
            "kidney": ("NSAIDs and nephrotoxic substances", "May worsen renal function."),
            "asthma": ("Beta-blockers and aspirin", "May trigger bronchospasm."),
            "liver": ("Acetaminophen in high doses and alcohol", "Hepatotoxicity risk."),
        }

        for condition_key, (avoid_item, reason) in CHRONIC_CAUTIONS.items():
            if any(condition_key in c for c in conditions_lower):
                if avoid_item not in avoid:
                    avoid.append(avoid_item)
                    warnings.append(f"CHRONIC DISEASE CAUTION: {reason} Avoid {avoid_item.lower()}.")
                    risk_score = max(risk_score, 2)  # Ensure at least MODERATE

        # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
        # Compute risk level (updated logic)
        # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

        # Enforce MEDIUM minimum when symptoms + chronic disease
        has_chronic = len(conditions) > 0
        has_symptoms = len(symptoms) > 0

        if emergency or risk_score >= 8:
            risk_level = "CRITICAL"
        elif risk_score >= 5:
            risk_level = "HIGH"
        elif risk_score >= 2 or (has_chronic and has_symptoms):
            risk_level = "MODERATE"
        else:
            risk_level = "LOW"

        # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
        # Build structured output
        # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

        # Deduplicate
        avoid = list(dict.fromkeys(avoid))

        safety_output = {
            "warnings": warnings,
            "avoid": avoid,
            "risk_level": risk_level,
            "emergency": emergency,
        }

        # Store in context for downstream agents
        context["safety_output"] = safety_output

        # Build findings summary
        findings = []
        findings.append(f"Safety scan complete — risk level: {risk_level}")
        findings.append(f"Warnings: {len(warnings)}, Unsafe medications: {len(avoid)}, Emergency: {emergency}")

        if avoid:
            findings.append(f"Medications to AVOID: {', '.join(avoid)}")

        if emergency:
            findings.append(f"EMERGENCY CONDITIONS DETECTED: {', '.join(emergency_conditions)}")

        if not warnings:
            findings.append("No safety concerns identified.")

        # Follow-up questions if uncertain
        follow_ups = []
        if not medications and conditions:
            follow_ups.append("Are you currently taking any medications for your conditions?")
        if not allergies:
            follow_ups.append("Have you ever had an allergic reaction to any medication?")

        elapsed = round(time.time() - start, 3)

        return AgentResult(
            agent_name=self.name,
            findings=findings,
            recommendations=[
                "Review all flagged warnings before initiating treatment.",
                "Consult a pharmacist for any drug interaction concerns.",
                "This is NOT a medical diagnosis — always consult a healthcare professional.",
            ],
            confidence=0.90 if risk_level in ("LOW", "MODERATE") else 0.95,
            follow_up_questions=follow_ups,
            warnings=warnings,
            metadata={
                "safety_output": safety_output,
                "risk_score": risk_score,
                "risk_factors_present": risk_factors_present,
                "emergency_conditions": emergency_conditions,
                "execution_time_seconds": elapsed,
            },
        )
