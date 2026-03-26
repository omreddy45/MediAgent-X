"""
Questioning Agent — Iterative Reflection Loop
─────────────────────────────────────────────
Part of MediAgent-X multi-agent healthcare system.

PURPOSE:
  Evaluate the current context when the overall confidence is below
  the threshold (0.75). Identifies missing data and asks the most
  valuable next question to narrow down the conditions.

RULES:
  • Do NOT ask generic questions
  • Do NOT repeat known info
  • Generate ONE precise question designed to increase confidence
"""

import time
from typing import Dict, Any, List

from backend.models.schemas import AgentResult

class QuestioningAgent:
    """
    Intelligent Medical Questioning Agent.
    Triggered when the pipeline confidence is too low.
    """

    name = "QuestioningAgent"

    # Pre-defined follow-up question banks targeting specific missing dimensions
    QUESTION_BANK = {
        "Symptom duration (how long it has been happening)": [
            "Exactly how many days or weeks have you been experiencing these symptoms?",
            "When did you first notice these symptoms starting?",
            "Has this been going on for less than a week, or longer than a month?"
        ],
        "Pain severity and quality (e.g., sharp, dull, 1-10 scale)": [
            "On a scale of 1 to 10, how severe is the pain you are experiencing?",
            "How would you describe the pain? Is it sharp, dull, throbbing, or burning?",
            "Does the pain constantly stay the same, or does it come and go in waves?"
        ],
        "Specific location of the pain": [
            "Where exactly on your body is the pain located?",
            "Does the pain stay in one specific spot, or does it radiate to other areas?",
            "Can you pinpoint the exact location of the discomfort?"
        ]
    }

    async def run(self, context: Dict[str, Any]) -> AgentResult:
        start = time.time()
        findings: List[str] = []

        # ── 1. Extract inputs ──
        symptoms = context.get("symptoms", [])
        research_output = context.get("research_output", {})
        conditions = research_output.get("conditions", [])
        missing_data = research_output.get("missing_data", [])
        asked_questions = {q.strip().lower() for q in context.get("answered_questions", []) if isinstance(q, str)}

        # Identify most probable condition
        top_condition = conditions[0]["name"] if conditions else "Unknown Condition"
        
        # ── 2. Identify Question ──
        question = ""
        
        # Priority 1: Missing Data from Research Agent
        if missing_data:
            most_important_missing = missing_data[0]
            findings.append(f"Identified critical missing data: {most_important_missing}")
            
            # Select a question from the bank
            bank = self.QUESTION_BANK.get(most_important_missing, [])
            if bank:
                question = next((q for q in bank if q.lower() not in asked_questions), "")
            else:
                question = f"Could you provide more details regarding: {most_important_missing.lower()}?"

        # Priority 2: Clarify Top Condition
        elif top_condition != "Unknown Condition":
            findings.append(f"No specific missing data flagged; probing top condition '{top_condition}' for clarity.")
            if "Infection" in top_condition or "COVID" in top_condition or "Flu" in top_condition:
                question = "Have you checked your temperature recently? If so, what was the highest reading?"
            elif "Heart" in top_condition or "Cardio" in top_condition:
                question = "Does the discomfort get worse with physical exertion or change when you take a deep breath?"
            elif "Gastro" in top_condition or "Ulcer" in top_condition:
                question = "Are your symptoms worse before or after eating certain foods?"
            else:
                question = f"Have you noticed any other symptoms that might be related to {top_condition}?"

        # Priority 3: Fallback
        else:
            findings.append("Fallback to general system symptom review.")
            question = "Are there any other symptoms you are experiencing that you haven't mentioned yet?"

        if question and question.lower() in asked_questions:
            question = "Since symptoms started, are they getting better, worse, or staying the same?"

        # ── 3. Output ──
        question_output = {
            "question": question,
            "targeted_condition": top_condition,
            "targeted_missing_data": missing_data[0] if missing_data else None
        }

        context["question_output"] = question_output
        findings.append(f"Generated follow-up question: '{question}'")

        elapsed = round(time.time() - start, 3)

        return AgentResult(
            agent_name=self.name,
            findings=findings,
            recommendations=[],
            confidence=0.95,
            follow_up_questions=[question],
            warnings=[],
            metadata={
                "question": question,
                "execution_time_seconds": elapsed,
            },
        )
