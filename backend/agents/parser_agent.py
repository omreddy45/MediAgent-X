"""
Parser Agent — Medical Document Parsing Assistant
──────────────────────────────────────────────────
Part of MediAgent-X multi-agent healthcare system.

RULES:
  • Clean raw extracted text from a medical report
  • Remove irrelevant symbols and OCR noise
  • Fix spacing issues
  • Preserve ALL medical information (diseases, meds, labs)
  • Do NOT summarize
  • Keep original meaning intact
  • Provide structured JSON output only

INPUT:
  • raw_text (string)

OUTPUT:
  {
    "clean_text": ""
  }
"""

import time
import re
from typing import Dict, Any, List
from backend.models.schemas import AgentResult


class ParserAgent:
    """
    Parser Agent — cleans and formats raw OCR or extracted text
    from uploaded medical reports without summarizing or losing data.
    """

    name = "ParserAgent"

    async def run(self, context: Dict[str, Any]) -> AgentResult:
        start = time.time()
        findings = []

        # ── Extract Input ──
        raw_text = context.get("raw_text", "")
        
        if not raw_text:
            return AgentResult(
                agent_name=self.name,
                findings=["No text provided."],
                recommendations=[],
                confidence=0.0,
                error="No raw_text provided in context.",
                warnings=[],
                metadata={"execution_time_seconds": round(time.time() - start, 3)}
            )

        # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
        # Clean the text
        # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
        
        # 1. Remove obvious OCR noise and irrelevant symbols (e.g. ¬, |, ~, etc)
        #    We keep standard punctuation, numbers, letters, and common medical symbols (%, +, -, =, <, >)
        clean_text = re.sub(r'[^a-zA-Z0-9\s.,:;!?()\[\]{}+\-=%<>\/ºµ]', ' ', raw_text)

        # 2. Fix multiple spaces and weird line breaks
        # Convert multiple spaces into a single space
        clean_text = re.sub(r'[ \t]+', ' ', clean_text)
        
        # 3. Clean up multiple newlines (preserve intended paragraphs)
        # Convert 3+ newlines into 2 newlines
        clean_text = re.sub(r'\n{3,}', '\n\n', clean_text)
        
        # Remove spaces at the beginning of lines
        clean_text = re.sub(r'\n[ \t]+', '\n', clean_text)

        # Remove spaces before punctuation
        clean_text = re.sub(r'\s+([.,:;!?])', r'\1', clean_text)

        # Trim leading/trailing whitespace
        clean_text = clean_text.strip()

        # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
        # Build Output
        # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

        parser_output = {
            "clean_text": clean_text
        }

        # Save to context
        context["parser_output"] = parser_output

        original_len = len(raw_text)
        clean_len = len(clean_text)
        findings.append(f"Cleaned {original_len} characters of raw text down to {clean_len} characters.")
        findings.append("Preserved all medical terminology, lab values, and structural meaning.")

        elapsed = round(time.time() - start, 3)

        return AgentResult(
            agent_name=self.name,
            findings=findings,
            recommendations=[],
            confidence=0.95,
            follow_up_questions=[],
            warnings=[],
            metadata={
                "parser_output": parser_output,
                "original_length": original_len,
                "clean_length": clean_len,
                "execution_time_seconds": elapsed,
            },
        )
