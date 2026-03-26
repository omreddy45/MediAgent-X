"""
Agent Orchestrator
──────────────────
Coordinates all 11 agents in a structured pipeline:
  1.  ProfileAgent          → build patient profile
  2.  ContextAgent          → assemble unified context
  3.  ResearchAgent         → differential diagnosis
  4.  ValidationAgent       → 7-step clinical validation
  5.  RiskAgent             → safety checks
  6.  ProgressionAgent      → untreated risk timeline
  7.  TreatmentAgent        → safe recommendations
  8.  AgeConsiderationAgent → dynamic age-aware insights
  9.  ExplanationAgent      → rationalizes treatment choices
  10. ReflectionAgent       → validates & quality-checks
  11. ReportAgent           → compiles PDF report payload
"""

import asyncio
import time
from typing import Dict, Any, List

from backend.agents.profile_agent import ProfileAgent
from backend.agents.context_agent import ContextAgent
from backend.agents.research_agent import ResearchAgent
from backend.agents.validation_agent import ValidationAgent
from backend.agents.risk_agent import RiskAgent
from backend.agents.progression_agent import ProgressionAgent
from backend.agents.treatment_agent import TreatmentAgent
from backend.agents.age_consideration_agent import AgeConsiderationAgent
from backend.agents.explanation_agent import ExplanationAgent
from backend.agents.reflection_agent import ReflectionAgent
from backend.agents.report_agent import ReportAgent
from backend.models.schemas import AgentResult

class AgentOrchestrator:
    # ... (docstring)
    def __init__(self):
        self.profile_agent = ProfileAgent()
        self.context_agent = ContextAgent()
        self.research_agent = ResearchAgent()
        self.validation_agent = ValidationAgent()
        self.risk_agent = RiskAgent()
        self.progression_agent = ProgressionAgent()
        self.treatment_agent = TreatmentAgent()
        self.age_consideration_agent = AgeConsiderationAgent()
        self.explanation_agent = ExplanationAgent()
        self.reflection_agent = ReflectionAgent()
        self.report_agent = ReportAgent()

    async def run(self, context: Dict[str, Any]) -> Dict[str, Any]:
        """
        Execute the full agent pipeline.

        Args:
            context: Raw patient data from the analysis request.

        Returns:
            Merged results from all agents.
        """
        start = time.time()
        agent_reports: List[Dict[str, Any]] = []

        # ── Phase 1: Profile & Context (sequential — they enrich context) ──
        profile_result = await self.profile_agent.run(context)
        agent_reports.append(profile_result.model_dump())

        context_result = await self.context_agent.run(context)
        agent_reports.append(context_result.model_dump())

        # ── Phase 2: Research (needs context) ──
        research_result = await self.research_agent.run(context)
        agent_reports.append(research_result.model_dump())

        # ── Phase 3: Validation Layer (7-step clinical logic) ──
        validation_result = await self.validation_agent.run(context)
        agent_reports.append(validation_result.model_dump())

        # ── Phase 4: Risk Assessment (uses validated conditions) ──
        risk_result = await self.risk_agent.run(context)
        agent_reports.append(risk_result.model_dump())

        # ── Phase 5: Progression (Untreated Timeline) ──
        progression_result = await self.progression_agent.run(context)
        agent_reports.append(progression_result.model_dump())

        # ── Phase 6: Treatment (needs Research + Risk output) ──
        treatment_result = await self.treatment_agent.run(context)
        agent_reports.append(treatment_result.model_dump())

        # ── Phase 7: Age Consideration (dynamic, context-aware) ──
        age_result = await self.age_consideration_agent.run(context)
        agent_reports.append(age_result.model_dump())

        # ── Phase 8: Explanation (needs Treatment + Risk output) ──
        explanation_result = await self.explanation_agent.run(context)
        agent_reports.append(explanation_result.model_dump())

        # ── Phase 5: Reflection (validates all prior output) ──
        context["agent_reports"] = agent_reports
        reflection_result = await self.reflection_agent.run(context)
        agent_reports.append(reflection_result.model_dump())

        # ── Phase 6: Report Generation ──
        report_result = await self.report_agent.run(context)
        agent_reports.append(report_result.model_dump())

        # ── Merge all results ──
        return self._merge(agent_reports, time.time() - start)

    def _merge(self, reports: List[Dict[str, Any]], total_time: float) -> Dict[str, Any]:
        """Merge all agent reports into a unified response."""
        all_findings = []
        all_recommendations = []
        all_risks = []
        all_follow_ups = []

        for r in reports:
            all_findings.extend(r.get("findings", []))
            all_recommendations.extend(r.get("recommendations", []))
            all_risks.extend(r.get("warnings", []))
            all_follow_ups.extend(r.get("follow_up_questions", []))

        # Deduplicate follow-up questions
        unique_follow_ups = list(dict.fromkeys(all_follow_ups))

        # Format recommendations
        rec_text = "\n".join(f"• {rec}" for rec in all_recommendations) if all_recommendations else (
            "No specific recommendations. Consult a healthcare professional."
        )

        return {
            "findings": all_findings,
            "recommendations": rec_text,
            "risk_factors": all_risks,
            "follow_up_questions": unique_follow_ups,
            "agent_reports": [
                {
                    "agent_name": r.get("agent_name", "Unknown"),
                    "confidence": r.get("confidence", 0),
                    "findings": r.get("findings", []),
                    "warnings": r.get("warnings", []),
                    "error": r.get("error"),
                }
                for r in reports
            ],
            "metadata": {
                "total_agents": len(reports),
                "total_time_seconds": round(total_time, 2),
            },
        }
