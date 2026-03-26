"""
Consult Route — POST /consult
Accepts symptoms + user_id, runs the multi-agent pipeline,
saves consultation to Firestore, and returns results.
"""

import os
import uuid
import base64
from datetime import datetime
from fastapi import APIRouter, HTTPException, BackgroundTasks
import sys
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

from backend.models.schemas import ConsultRequest, ConsultResponse, ConsultResponseData
from backend.utils.firebase import get_doc, create_doc, is_firestore_available
from backend.agents.orchestrator import AgentOrchestrator
from backend.routes.register import _fallback_store
from backend.utils.pdf_generator import generate_consultation_pdf

router = APIRouter()

async def send_email_via_mcp(to_email: str, pdf_path: str, patient_name: str):
    """Spawns the MCP server via stdio and invokes the email tool."""
    server_params = StdioServerParameters(
        command=sys.executable,
        args=["-m", "backend.mcp_server.email_mcp"]
    )
    try:
        async with stdio_client(server_params) as (read, write):
            async with ClientSession(read, write) as session:
                await session.initialize()
                result = await session.call_tool(
                    "send_email_report", 
                    {"to_email": to_email, "pdf_path": pdf_path, "patient_name": patient_name}
                )
                print(f"MCP Tool Execute Result: {result}")
    except Exception as e:
        print(f"MCP Client Communication Error: {str(e)}")


@router.post("/consult", response_model=ConsultResponse)
async def consult(req: ConsultRequest, background_tasks: BackgroundTasks):
    """
    Accept symptoms + user_id, fetch patient context,
    run the 6-agent pipeline, store results, and return.
    """
    try:
        # ── 1. Fetch patient data ──
        patient = getattr(req, "patient_profile_override", None)
        
        if not patient:
            if is_firestore_available():
                patient = await get_doc("patients", req.user_id)
            if not patient and req.user_id in _fallback_store:
                patient = _fallback_store[req.user_id]

        if not patient:
            raise HTTPException(
                status_code=404,
                detail=f"Patient '{req.user_id}' not found. Please register first via POST /register."
            )

        # Integrate extra_answers from previous loop iterations into additional notes
        extra_notes = req.additional_notes or ""
        if req.extra_answers:
            extra_notes += "\n\nFollow-up Answers:\n"
            for q, a in req.extra_answers.items():
                extra_notes += f"- Q: {q}\n  A: {a}\n"

        context = {
            "patient_id": req.user_id,
            "symptoms": req.symptoms,
            "age": patient.get("age", 30),
            "gender": patient.get("gender", "other"),
            "age_group": patient.get("age_group", "adult"),
            "medical_history": patient.get("conditions", []),
            "current_medications": patient.get("medications", []),
            "allergies": patient.get("allergies", []),
            "lab_values": patient.get("lab_values", {}),
            "additional_notes": extra_notes,
            "answered_questions": list(req.extra_answers.keys()),
        }

        # ── 2b. Merge uploaded report data into context ──
        if req.report_data:
            rd = req.report_data
            # Merge conditions
            report_conditions = rd.get("conditions", [])
            if report_conditions:
                existing = context.get("medical_history", [])
                merged = list(set(existing + report_conditions))
                context["medical_history"] = merged

            # Merge medications
            report_meds = rd.get("medications", [])
            if report_meds:
                existing = context.get("current_medications", [])
                merged = list(set(existing + report_meds))
                context["current_medications"] = merged

            # Merge allergies
            report_allergies = rd.get("allergies", [])
            if report_allergies:
                existing = context.get("allergies", [])
                merged = list(set(existing + report_allergies))
                context["allergies"] = merged

            # Merge lab values
            report_labs = rd.get("lab_values", {})
            if report_labs:
                existing = context.get("lab_values", {})
                existing.update(report_labs)
                context["lab_values"] = existing

            # Append raw text as additional notes
            report_text = rd.get("raw_text_preview", "")
            if report_text:
                context["additional_notes"] = context.get("additional_notes", "") + f"\n\n[From uploaded report]\n{report_text}"

        # ── 3. Determine if patient has meaningful profile ──
        has_profile = bool(
            patient.get("conditions") or
            patient.get("medications") or
            patient.get("allergies") or
            req.report_data
        )

        # ── 4. Run multi-agent pipeline with SMART RETRY LOOP ──
        MAX_ITERATIONS = 3
        CONFIDENCE_THRESHOLD = 0.75
        iteration_logs = []
        profile_suggestion = ""
        
        orchestrator = AgentOrchestrator()
        result = None
        avg_confidence = 0.0
        agent_reports = []
        
        # First run — always execute
        result = await orchestrator.run(context)
        agent_reports = result.get("agent_reports", [])
        confidences = [r.get("confidence", 0) for r in agent_reports if isinstance(r, dict)]
        avg_confidence = round(sum(confidences) / len(confidences), 3) if confidences else 0.0
        conf_pct = int(avg_confidence * 100)
        
        if avg_confidence >= CONFIDENCE_THRESHOLD:
            iteration_logs.append(f"Iteration 1: Confidence = {conf_pct}% ✅ — Threshold met")
        else:
            iteration_logs.append(f"Iteration 1: Confidence = {conf_pct}% ❌ — Below {int(CONFIDENCE_THRESHOLD*100)}% threshold")
            
            if not has_profile:
                # No profile → don't loop, suggest user to add profile
                profile_suggestion = (
                    "Your confidence score is low because no medical history, "
                    "medications, or allergies were provided. Please go to the "
                    "Profile page and add your medical conditions, current "
                    "medications, and known allergies for significantly more "
                    "accurate and personalised results."
                )
                iteration_logs.append("Skipped re-run: No patient profile detected — add your medical history for better accuracy")
            else:
                # Profile exists → loop to improve confidence
                for iteration in range(2, MAX_ITERATIONS + 1):
                    # Enrich context with previous findings
                    prev_findings = result.get("findings", [])
                    prev_recommendations = result.get("recommendations", "")
                    research_output = context.get("research_output", {})
                    prev_conditions = [c.get("name", "") for c in research_output.get("conditions", [])]
                    
                    enrichment = f"\n\n[Iteration {iteration-1} Context Enrichment]\n"
                    if prev_conditions:
                        enrichment += f"Previously identified conditions: {', '.join(prev_conditions)}\n"
                    if prev_findings:
                        enrichment += f"Previous findings: {'; '.join(prev_findings[:5])}\n"
                    if prev_recommendations:
                        enrichment += f"Previous recommendations: {prev_recommendations}\n"
                    
                    context["additional_notes"] = context.get("additional_notes", "") + enrichment
                    iteration_logs.append(f"Iteration {iteration-1}: Re-running pipeline with enriched context...")
                    
                    # Reset context keys so agents run fresh
                    for key in ["research_output", "validated_research", "risk_output",
                                "progression_output", "treatment_output", "age_consideration_output",
                                "explanation_output", "report_payload"]:
                        context.pop(key, None)
                    
                    result = await orchestrator.run(context)
                    agent_reports = result.get("agent_reports", [])
                    confidences = [r.get("confidence", 0) for r in agent_reports if isinstance(r, dict)]
                    avg_confidence = round(sum(confidences) / len(confidences), 3) if confidences else 0.0
                    conf_pct = int(avg_confidence * 100)
                    
                    if avg_confidence >= CONFIDENCE_THRESHOLD:
                        iteration_logs.append(f"Iteration {iteration}: Confidence = {conf_pct}% ✅ — Threshold met after re-run")
                        break
                    else:
                        iteration_logs.append(f"Iteration {iteration}: Confidence = {conf_pct}% ❌ — Still below threshold")
                        if iteration == MAX_ITERATIONS:
                            iteration_logs.append(f"Iteration {iteration}: Max iterations reached — returning best result")

        # ── 4. Build consultation record ──
        consultation_id = str(uuid.uuid4())[:12]
        consultation_data = {
            "consultation_id": consultation_id,
            "user_id": req.user_id,
            "symptoms": req.symptoms,
            "diagnosis": "; ".join(result.get("findings", [])[:5]),
            "recommendations": result.get("recommendations", ""),
            "risk_factors": result.get("risk_factors", []),
            "follow_up_questions": result.get("follow_up_questions", []),
            "agent_reports": agent_reports,
            "confidence": avg_confidence,
            "timestamp": datetime.utcnow().isoformat(),
            "disclaimer": (
                "This is NOT a medical diagnosis. "
                "Always consult a qualified healthcare professional."
            ),
        }

        # ── 5. Save to Firestore ──
        if is_firestore_available():
            await create_doc(f"patients/{req.user_id}/consultations", consultation_data, doc_id=consultation_id)

        # ── 6. Generate PDF Base64 & Send Email ──
        report_payload = context.get("report_payload", {})
        pdf_b64 = None
        if report_payload:
            pdf_path = generate_consultation_pdf(report_payload, req.user_id)
            if pdf_path and os.path.exists(pdf_path):
                with open(pdf_path, "rb") as f:
                    pdf_b64 = base64.b64encode(f.read()).decode("utf-8")
                
                # Check for email and dispatch async delivery task
                to_email = None
                if req.patient_profile_override and req.patient_profile_override.get("email"):
                    to_email = req.patient_profile_override.get("email")
                elif isinstance(patient, dict) and patient.get("email"):
                    to_email = patient.get("email")
                
                patient_name = report_payload.get("patient_summary", {}).get("name", "Patient")
                if to_email:
                    background_tasks.add_task(send_email_via_mcp, to_email, pdf_path, patient_name)

        # ── 7. Return response with iteration logs ──
        response_data = ConsultResponseData(
            patient_summary=report_payload.get("patient_summary", {}),
            conditions=report_payload.get("conditions", []),
            treatment=report_payload.get("treatment", []),
            avoid=report_payload.get("avoid", []),
            risk_level=report_payload.get("risk_level", "UNKNOWN"),
            confidence=f"{int(avg_confidence * 100)}%",
            explanation=report_payload.get("explanation", []),
            age_consideration=report_payload.get("age_consideration", ""),
            timeline=[],
            questions=result.get("follow_up_questions", []),
            report_pdf=pdf_b64
        )

        return ConsultResponse(
            status="success",
            data=response_data,
            iteration_logs=iteration_logs,
            profile_suggestion=profile_suggestion,
            logs=agent_reports
        )

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Consultation failed: {str(e)}"
        )
