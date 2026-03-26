"""
Extraction Agent — Medical Entity Extraction
─────────────────────────────────────────────
Part of MediAgent-X multi-agent healthcare system.

RULES:
  • Extract medical conditions, medications, lab values, and allergies
  • Interpret lab values (normal, high, low)
  • Do NOT hallucinate — extract only what is present
  • Be precise with extraction
  • Provide structured JSON output only

INPUT:
  • clean_text (string from ParserAgent)

OUTPUT:
  {
    "conditions": [],
    "medications": [],
    "lab_values": {
      "test_name": {
        "value": "",
        "interpretation": ""
      }
    },
    "allergies": []
  }
"""

import time
import re
from typing import Dict, Any, List

from backend.models.schemas import AgentResult


class ExtractionAgent:
    """
    Extraction Agent — analyzes cleaned medical text to extract
    structured entities (conditions, medications, allergies, labs).
    In a full production environment, this would wrap an LLM call.
    Here we use robust regex and dictionary matching to simulate
    high-precision extraction.
    """

    name = "ExtractionAgent"

    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    # Knowledge Bases for Extraction
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

    KNOWN_CONDITIONS = [
        # Common conditions
        "diabetes", "diabetes mellitus", "type 2 diabetes", "type 1 diabetes",
        "hypertension", "high blood pressure", "hypotension",
        "asthma", "bronchial asthma", "copd", "chronic obstructive",
        "cancer", "carcinoma", "tumor", "malignancy", "neoplasm",
        "arthritis", "osteoarthritis", "rheumatoid arthritis",
        "migraine", "headache", "chronic headache",
        "flu", "influenza", "covid", "coronavirus", "sars",
        "pneumonia", "bronchitis", "tuberculosis",
        "sepsis", "infection", "uti", "urinary tract infection",
        "tachycardia", "bradycardia", "arrhythmia", "atrial fibrillation",
        "obesity", "overweight", "underweight",
        "anemia", "iron deficiency", "b12 deficiency",
        "kidney disease", "renal failure", "ckd", "chronic kidney",
        "heart disease", "coronary artery", "heart failure", "myocardial",
        "stroke", "cerebrovascular", "tia",
        "thyroid", "hypothyroidism", "hyperthyroidism", "goiter",
        "liver disease", "hepatitis", "cirrhosis", "fatty liver",
        "depression", "anxiety", "bipolar", "schizophrenia",
        "epilepsy", "seizure", "convulsion",
        "gerd", "acid reflux", "gastritis", "peptic ulcer", "ibs",
        "osteoporosis", "gout", "lupus", "psoriasis", "eczema",
        "glaucoma", "cataract", "macular degeneration",
        "dvt", "deep vein thrombosis", "pulmonary embolism",
        "pcos", "endometriosis", "fibroids",
        "sleep apnea", "insomnia",
        "cholesterol", "dyslipidemia", "hyperlipidemia",
        "jaundice", "dengue", "malaria", "typhoid",
    ]

    KNOWN_MEDICATIONS = [
        "metformin", "glimepiride", "glipizide", "insulin", "sitagliptin",
        "lisinopril", "enalapril", "ramipril", "losartan", "valsartan", "telmisartan",
        "amlodipine", "nifedipine", "diltiazem",
        "atorvastatin", "rosuvastatin", "simvastatin", "pravastatin",
        "amoxicillin", "azithromycin", "ciprofloxacin", "doxycycline", "cephalexin",
        "metronidazole", "clindamycin", "levofloxacin",
        "ibuprofen", "naproxen", "diclofenac", "celecoxib", "meloxicam",
        "acetaminophen", "paracetamol", "aspirin",
        "warfarin", "heparin", "apixaban", "rivaroxaban", "clopidogrel",
        "omeprazole", "pantoprazole", "ranitidine", "famotidine", "esomeprazole",
        "albuterol", "salbutamol", "montelukast", "fluticasone", "budesonide",
        "levothyroxine", "methimazole",
        "sertraline", "fluoxetine", "escitalopram", "venlafaxine", "duloxetine",
        "gabapentin", "pregabalin", "carbamazepine", "phenytoin", "valproate",
        "prednisone", "dexamethasone", "methylprednisolone", "hydrocortisone",
        "furosemide", "hydrochlorothiazide", "spironolactone",
        "metoprolol", "atenolol", "propranolol", "bisoprolol",
        "tramadol", "codeine", "morphine",
        "clonazepam", "lorazepam", "diazepam", "alprazolam",
        "multivitamin", "vitamin d", "vitamin b12", "folic acid", "iron",
        "calcium", "magnesium", "potassium",
    ]

    KNOWN_ALLERGIES = [
        "penicillin", "amoxicillin", "ampicillin", "cephalosporin",
        "sulfa", "sulfamethoxazole", "sulfonamide",
        "peanuts", "peanut", "tree nuts", "shellfish", "fish",
        "latex", "rubber",
        "aspirin", "nsaids", "ibuprofen", "naproxen",
        "dairy", "milk", "lactose", "eggs", "egg", "soy", "wheat", "gluten",
        "codeine", "morphine", "opioid",
        "contrast dye", "iodine",
        "bee sting", "insect", "wasp",
        "dust", "pollen", "mold", "pet dander",
        "lidocaine", "anesthetic",
        "tetracycline", "fluoroquinolone", "erythromycin",
    ]

    # Standard reference ranges for common lab tests
    LAB_REFERENCE_RANGES = {
        "hba1c": {"low": 0.0, "high": 5.6, "unit": "%"},
        "wbc": {"low": 4.5, "high": 11.0, "unit": "x10^3/uL"},
        "rbc": {"low": 4.2, "high": 5.9, "unit": "x10^6/uL"},
        "hemoglobin": {"low": 12.0, "high": 17.5, "unit": "g/dL"},
        "hgb": {"low": 12.0, "high": 17.5, "unit": "g/dL"},
        "platelets": {"low": 150.0, "high": 450.0, "unit": "x10^3/uL"},
        "creatinine": {"low": 0.74, "high": 1.35, "unit": "mg/dL"},
        "glucose": {"low": 70.0, "high": 99.0, "unit": "mg/dL"},
        "cholesterol": {"low": 0.0, "high": 199.0, "unit": "mg/dL"},
        "triglycerides": {"low": 0.0, "high": 149.0, "unit": "mg/dL"},
        "hdl": {"low": 40.0, "high": 60.0, "unit": "mg/dL"},
        "ldl": {"low": 0.0, "high": 99.0, "unit": "mg/dL"},
        "esr": {"low": 0.0, "high": 20.0, "unit": "mm/hr"},
        "alt": {"low": 7.0, "high": 56.0, "unit": "U/L"},
        "ast": {"low": 10.0, "high": 40.0, "unit": "U/L"},
        "bilirubin": {"low": 0.1, "high": 1.2, "unit": "mg/dL"},
        "tsh": {"low": 0.4, "high": 4.0, "unit": "mIU/L"},
        "urea": {"low": 7.0, "high": 20.0, "unit": "mg/dL"},
        "bun": {"low": 7.0, "high": 20.0, "unit": "mg/dL"},
        "sodium": {"low": 136.0, "high": 145.0, "unit": "mEq/L"},
        "potassium": {"low": 3.5, "high": 5.0, "unit": "mEq/L"},
        "albumin": {"low": 3.5, "high": 5.5, "unit": "g/dL"},
    }

    async def run(self, context: Dict[str, Any]) -> AgentResult:
        start = time.time()
        findings = []

        clean_text = context.get("clean_text", "")
        if not clean_text:
            # Fallback if text is passed directly in another key
            clean_text = context.get("text", "")
            
        if not clean_text:
            return AgentResult(
                agent_name=self.name,
                findings=["No clean text provided for extraction."],
                recommendations=[],
                confidence=0.0,
                error="No clean text found.",
                warnings=[],
                metadata={"execution_time_seconds": round(time.time() - start, 3)}
            )

        text_lower = clean_text.lower()
        
        # Create a normalized version of text for dictionary matching to handle OCR Leetspeak
        # e.g., '0'->'o', '!'->'i', '3'->'e', '@'->'a', '1'->'i'
        search_text = text_lower.replace('0', 'o').replace('!', 'i').replace('3', 'e').replace('@', 'a').replace('1', 'i')
        
        # Remove spaces in search_text to catch "hyper tension" -> "hypertension"
        search_text_no_spaces = search_text.replace(' ', '')

        # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
        # 1. Extract Conditions
        # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
        
        extracted_conditions = []
        for condition in self.KNOWN_CONDITIONS:
            # Match in normalized text or normalized unspaced text
            if condition in search_text or condition in search_text_no_spaces:
                extracted_conditions.append(condition.title())

        # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
        # 2. Extract Medications
        # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
        
        extracted_medications = []
        for med in self.KNOWN_MEDICATIONS:
            if med in search_text or med in search_text_no_spaces:
                extracted_medications.append(med.title())

        # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
        # 3. Extract Allergies
        # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
        
        extracted_allergies = []
        # Check specifically around the word "allergy" or "allergic"
        allergy_context = re.search(r'allerg(?:y|ies|ic)[\s:tto]+([^.\n]+)', search_text)
        if allergy_context:
            context_str = allergy_context.group(1)
            for alg in self.KNOWN_ALLERGIES:
                if alg in context_str:
                    extracted_allergies.append(alg.title())
        else:
            # Global search as fallback if 'allergy' keyword isn't explicitly right next to it
            if "allerg" in text_lower:
                for alg in self.KNOWN_ALLERGIES:
                    if re.search(rf'\b{alg}\b', text_lower):
                        extracted_allergies.append(alg.title())

        # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
        # 4. Extract and Interpret Lab Values
        # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
        
        extracted_labs = {}
        
        # Regex to find: [Test Name] [:=] [Number]
        # Example: HbA1c = 7.5% or WBC: 8.5
        lab_pattern = r'([a-zA-Z0-9]+)[\s:=]+([0-9]+\.?[0-9]*)'
        matches = re.finditer(lab_pattern, clean_text)
        
        for match in matches:
            test_name_raw = match.group(1).lower()
            val_str = match.group(2)
            
            # Map raw test name to standard test name
            std_test = None
            for known_test in self.LAB_REFERENCE_RANGES.keys():
                if known_test in test_name_raw or test_name_raw in known_test:
                    std_test = known_test
                    break
            
            if std_test:
                try:
                    val_float = float(val_str)
                    
                    # Interpret
                    ref = self.LAB_REFERENCE_RANGES[std_test]
                    if val_float < ref["low"]:
                        interpretation = "low"
                    elif val_float > ref["high"]:
                        interpretation = "high"
                    else:
                        interpretation = "normal"
                        
                    extracted_labs[std_test.upper()] = {
                        "value": f"{val_float} {ref['unit']}",
                        "interpretation": interpretation
                    }
                except ValueError:
                    continue

        # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
        # Build Output
        # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

        extraction_output = {
            "conditions": extracted_conditions,
            "medications": extracted_medications,
            "lab_values": extracted_labs,
            "allergies": extracted_allergies
        }

        context["extraction_output"] = extraction_output

        # Build findings
        findings.append(f"Extracted {len(extracted_conditions)} conditions.")
        findings.append(f"Extracted {len(extracted_medications)} medications.")
        findings.append(f"Extracted {len(extracted_labs)} lab values with interpretation.")
        if extracted_allergies:
            findings.append(f"Extracted {len(extracted_allergies)} allergies.")

        elapsed = round(time.time() - start, 3)

        return AgentResult(
            agent_name=self.name,
            findings=findings,
            recommendations=[
                "Review extracted entities to verify patient history."
            ],
            confidence=0.90 if (extracted_conditions or extracted_labs) else 0.40,
            follow_up_questions=[],
            warnings=[],
            metadata={
                "extraction_output": extraction_output,
                "execution_time_seconds": elapsed,
            },
        )
