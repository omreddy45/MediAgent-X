"""
Age Utilities
─────────────
Reusable age classification and age-appropriate clinical guidelines.
Used across all agents (ProfileAgent, RiskAgent, TreatmentAgent, etc.).

Rules:
    0–12  → child
    13–59 → adult
    60+   → elderly
"""

from typing import Dict, Any


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# Core Classification
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

def get_age_group(age: int) -> str:
    """
    Classify a patient into an age group.

    Args:
        age: Patient age in years.

    Returns:
        "child"   → 0–12
        "adult"   → 13–59
        "elderly" → 60+
    """
    if age <= 12:
        return "child"
    elif age <= 59:
        return "adult"
    else:
        return "elderly"


# Alias for backward compatibility — all existing imports still work
classify_age_group = get_age_group


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# Age-Specific Guidelines
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

def get_age_guidelines(age_group: str) -> Dict[str, Any]:
    """
    Get age-specific clinical guidelines.

    Args:
        age_group: One of "child", "adult", "elderly".

    Returns:
        Dictionary with label, cautions, monitoring, and dosage_note.
    """
    guidelines = {
        "child": {
            "label": "Pediatric (0–12 years)",
            "cautions": [
                "Avoid aspirin — risk of Reye's syndrome.",
                "Codeine is contraindicated in children under 12.",
                "Tetracycline should be avoided in children under 8.",
                "All doses must be weight-based and physician-prescribed.",
            ],
            "monitoring": [
                "Monitor growth and developmental milestones.",
                "Check weight at each visit for dose adjustments.",
                "Ensure caregiver understands medication administration.",
            ],
            "dosage_note": "Pediatric dosing is weight-based — consult a pediatrician.",
        },
        "adult": {
            "label": "Adult (13–59 years)",
            "cautions": [
                "Consider pregnancy status for women of childbearing age.",
                "Screen for substance use interactions.",
                "Account for occupational exposure risks.",
            ],
            "monitoring": [
                "Annual screening per age and risk-factor guidelines.",
                "Monitor for medication compliance.",
            ],
            "dosage_note": "Standard adult dosing applies — as prescribed by physician.",
        },
        "elderly": {
            "label": "Elderly (60+ years)",
            "cautions": [
                "Start with lowest effective dose ('start low, go slow').",
                "Avoid Beers Criteria medications when possible.",
                "Benzodiazepines increase fall risk.",
                "NSAIDs increase GI bleed and renal risk.",
                "Anticholinergics may cause confusion.",
            ],
            "monitoring": [
                "Regular kidney and liver function tests.",
                "Fall risk assessment.",
                "Cognitive screening if indicated.",
                "Polypharmacy review — aim to reduce unnecessary medications.",
            ],
            "dosage_note": (
                "Elderly patients may need reduced doses — "
                "always have a physician adjust for renal/hepatic function."
            ),
        },
    }
    return guidelines.get(age_group, guidelines["adult"])
