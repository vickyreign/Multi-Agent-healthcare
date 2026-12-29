"""Agent 3: Medical Report Analysis Agent.

Extracts text from uploaded PDF medical reports using PyPDF, parses common lab
markers against standard reference ranges, highlights abnormal values, explains
medical terminology in plain language, and generates an easy-to-understand summary.
Also answers chat questions referencing the patient's latest uploaded report.
"""
import re
import time
from typing import Any, Dict, List, Optional, Tuple
from sqlalchemy.orm import Session

from backend.agents.state import HealthcareState
from backend.agents.base_utils import log_agent_activity, make_trace_step
from backend.agents.llm import invoke_llm_or_demo
from backend.models.tables import MedicalReport

# Reference lab catalog: (canonical name, regex aliases, low, high, unit, category, plain-language meaning)
LAB_CATALOG: List[Dict[str, Any]] = [
    {
        "name": "Hemoglobin (Hb)",
        "pattern": r"(?:hemoglobin|haemoglobin|\bhb\b)\s*[:\-]?\s*(\d+(?:\.\d+)?)",
        "low": 12.0,
        "high": 17.5,
        "unit": "g/dL",
        "category": "Complete Blood Count",
        "term_meaning": "An iron-rich protein in red blood cells that carries oxygen throughout your body.",
    },
    {
        "name": "WBC (White Blood Cells)",
        "pattern": r"(?:total\s+leukocyte\s+count|white\s+blood\s+cells?|\bwbc\b|\btlc\b)\s*[:\-]?\s*(\d[\d,]*(?:\.\d+)?)",
        "low": 4000.0,
        "high": 11000.0,
        "unit": "/uL",
        "category": "Complete Blood Count",
        "term_meaning": "Immune cells that help protect the body against infections and inflammation.",
    },
    {
        "name": "RBC (Red Blood Cells)",
        "pattern": r"(?:red\s+blood\s+cells?|\brbc\b)\s*[:\-]?\s*(\d+(?:\.\d+)?)",
        "low": 4.2,
        "high": 5.9,
        "unit": "million/uL",
        "category": "Complete Blood Count",
        "term_meaning": "Blood cells responsible for delivering oxygen from the lungs to tissues.",
    },
    {
        "name": "Platelet Count",
        "pattern": r"(?:platelet\s*count|platelets?)\s*[:\-]?\s*(\d[\d,]*(?:\.\d+)?)",
        "low": 150000.0,
        "high": 450000.0,
        "unit": "/uL",
        "category": "Complete Blood Count",
        "term_meaning": "Tiny blood fragments that help blood clot properly to stop bleeding.",
    },
    {
        "name": "Fasting Blood Glucose",
        "pattern": r"(?:fasting\s+(?:blood\s+)?(?:glucose|sugar)|\bfbs\b|\bfbg\b)\s*[:\-]?\s*(\d+(?:\.\d+)?)",
        "low": 70.0,
        "high": 99.0,
        "unit": "mg/dL",
        "category": "Diabetes / Metabolic",
        "term_meaning": "Blood sugar level measured after an overnight fast (usually 8–12 hours).",
    },
    {
        "name": "HbA1c",
        "pattern": r"(?:hba1c|glycated\s+hemoglobin|a1c)\s*[:\-]?\s*(\d+(?:\.\d+)?)",
        "low": 4.0,
        "high": 5.6,
        "unit": "%",
        "category": "Diabetes / Metabolic",
        "term_meaning": "Reflects average blood sugar levels over the past 2–3 months.",
    },
    {
        "name": "Total Cholesterol",
        "pattern": r"(?:total\s+cholesterol)\s*[:\-]?\s*(\d+(?:\.\d+)?)",
        "low": 120.0,
        "high": 200.0,
        "unit": "mg/dL",
        "category": "Lipid Panel",
        "term_meaning": "The overall amount of cholesterol (LDL + HDL + part of triglycerides) in your blood.",
    },
    {
        "name": "LDL Cholesterol",
        "pattern": r"(?:ldl(?:\s+cholesterol)?)\s*[:\-]?\s*(\d+(?:\.\d+)?)",
        "low": 0.0,
        "high": 100.0,
        "unit": "mg/dL",
        "category": "Lipid Panel",
        "term_meaning": "Often called 'bad' cholesterol; high levels can gradually build up inside blood vessels.",
    },
    {
        "name": "HDL Cholesterol",
        "pattern": r"(?:hdl(?:\s+cholesterol)?)\s*[:\-]?\s*(\d+(?:\.\d+)?)",
        "low": 40.0,
        "high": 100.0,
        "unit": "mg/dL",
        "category": "Lipid Panel",
        "term_meaning": "Often called 'good' cholesterol; helps carry excess cholesterol away from arteries.",
    },
    {
        "name": "Triglycerides",
        "pattern": r"(?:triglycerides?)\s*[:\-]?\s*(\d+(?:\.\d+)?)",
        "low": 0.0,
        "high": 150.0,
        "unit": "mg/dL",
        "category": "Lipid Panel",
        "term_meaning": "A type of fat circulating in the blood used for energy storage.",
    },
    {
        "name": "TSH (Thyroid Stimulating Hormone)",
        "pattern": r"(?:\btsh\b|thyroid\s+stimulating\s+hormone)\s*[:\-]?\s*(\d+(?:\.\d+)?)",
        "low": 0.4,
        "high": 4.0,
        "unit": "mIU/L",
        "category": "Thyroid Panel",
        "term_meaning": "A hormone from the pituitary gland that regulates how active your thyroid gland is.",
    },
    {
        "name": "Serum Creatinine",
        "pattern": r"(?:serum\s+)?creatinine\s*[:\-]?\s*(\d+(?:\.\d+)?)",
        "low": 0.6,
        "high": 1.3,
        "unit": "mg/dL",
        "category": "Kidney Function",
        "term_meaning": "A waste product filtered by the kidneys; helps indicate how well the kidneys are working.",
    },
    {
        "name": "ALT (SGPT)",
        "pattern": r"(?:alt\s*\(?sgpt\)?|sgpt\s*\(?alt\)?|\balt\b|\bsgpt\b)\s*[:\-]?\s*(\d+(?:\.\d+)?)",
        "low": 7.0,
        "high": 56.0,
        "unit": "U/L",
        "category": "Liver Function",
        "term_meaning": "An enzyme primarily found in the liver; elevated levels can indicate liver stress or irritation.",
    },
    {
        "name": "AST (SGOT)",
        "pattern": r"(?:ast\s*\(?sgot\)?|sgot\s*\(?ast\)?|\bast\b|\bsgot\b)\s*[:\-]?\s*(\d+(?:\.\d+)?)",
        "low": 10.0,
        "high": 40.0,
        "unit": "U/L",
        "category": "Liver Function",
        "term_meaning": "An enzyme found in the liver and muscle tissues.",
    },
    {
        "name": "Vitamin D (25-OH)",
        "pattern": r"(?:vitamin\s*d(?:\s*\(?25[\s\-]?oh\)?)?)\s*[:\-]?\s*(\d+(?:\.\d+)?)",
        "low": 30.0,
        "high": 100.0,
        "unit": "ng/mL",
        "category": "Vitamins",
        "term_meaning": "Essential fat-soluble vitamin supporting bone strength, muscles, and immune function.",
    },
    {
        "name": "Vitamin B12",
        "pattern": r"(?:vitamin\s*b[\s\-]?12)\s*[:\-]?\s*(\d+(?:\.\d+)?)",
        "low": 200.0,
        "high": 900.0,
        "unit": "pg/mL",
        "category": "Vitamins",
        "term_meaning": "Important nutrient for nerve health, energy metabolism, and red blood cell production.",
    },
    {
        "name": "Serum Sodium",
        "pattern": r"(?:serum\s+)?sodium\s*[:\-]?\s*(\d+(?:\.\d+)?)",
        "low": 136.0,
        "high": 145.0,
        "unit": "mEq/L",
        "category": "Electrolytes",
        "term_meaning": "A key electrolyte that helps balance body fluids and nerve/muscle function.",
    },
    {
        "name": "Serum Potassium",
        "pattern": r"(?:serum\s+)?potassium\s*[:\-]?\s*(\d+(?:\.\d+)?)",
        "low": 3.5,
        "high": 5.1,
        "unit": "mEq/L",
        "category": "Electrolytes",
        "term_meaning": "A vital mineral supporting heart rhythm, muscle contractions, and nerve signals.",
    },
]

TERMINOLOGY_GLOSSARY = {
    "cbc": "Complete Blood Count — a routine blood panel measuring red cells, white cells, hemoglobin, and platelets.",
    "lipid profile": "A blood test measuring cholesterol types (LDL, HDL, Total) and triglycerides to assess heart-health risk factors.",
    "anemia": "A general term meaning red blood cell count or hemoglobin is lower than the typical reference range.",
    "hyperlipidemia": "Elevated fat/cholesterol levels in the blood.",
    "euthyroid": "Normal thyroid hormone function within the standard reference range.",
    "reference range": "The statistical range of values typically seen in healthy individuals; lab ranges vary slightly by laboratory.",
    "fasting": "Measured after not eating or drinking calories for 8–12 hours prior to sample collection.",
}

REPORT_SYSTEM_PROMPT = (
    "You are the Medical Report Analysis Agent. Explain lab report results clearly in simple, "
    "patient-friendly language. Highlight values outside reference ranges and explain medical terms. "
    "NEVER provide a definitive medical diagnosis or prescribe medicines. "
    "Always advise reviewing results with a qualified doctor."
)


def parse_lab_values(text: str) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]], List[Dict[str, str]]]:
    """Parse structured lab parameters and highlight values outside standard reference ranges."""
    lab_values: List[Dict[str, Any]] = []
    abnormal: List[Dict[str, Any]] = []
    terminology: List[Dict[str, str]] = []
    seen_terms = set()

    for spec in LAB_CATALOG:
        match = re.search(spec["pattern"], text, flags=re.IGNORECASE)
        if not match:
            continue
        raw_val = match.group(1).replace(",", "")
        try:
            value = float(raw_val)
        except ValueError:
            continue

        # Handle shorthand values like WBC 7.2 (thousands) or Platelets 2.5 (lakhs) safely
        low, high = spec["low"], spec["high"]
        if spec["name"].startswith("WBC") and value < 100:
            value *= 1000
        elif spec["name"].startswith("Platelet") and value < 50:
            value *= 100000
        elif spec["name"].startswith("Platelet") and 50 <= value < 1000:
            value *= 1000

        if value < low:
            flag = "LOW"
        elif value > high:
            flag = "HIGH"
        else:
            flag = "NORMAL"

        entry = {
            "name": spec["name"],
            "value": round(value, 2),
            "unit": spec["unit"],
            "reference_low": low,
            "reference_high": high,
            "reference_range": f"{low:g} - {high:g} {spec['unit']}",
            "status": flag,
            "category": spec["category"],
            "explanation": spec["term_meaning"],
        }
        lab_values.append(entry)

        if flag != "NORMAL":
            direction = "below" if flag == "LOW" else "above"
            abnormal.append(
                {
                    **entry,
                    "note": f"{spec['name']} ({entry['value']} {spec['unit']}) is {direction} the typical reference range ({entry['reference_range']}).",
                }
            )

        if spec["name"] not in seen_terms:
            seen_terms.add(spec["name"])
            terminology.append({"term": spec["name"], "meaning": spec["term_meaning"]})

    # Add detected general terminology glossary items
    lower = text.lower()
    for term, meaning in TERMINOLOGY_GLOSSARY.items():
        if term in lower and term.upper() not in seen_terms:
            seen_terms.add(term.upper())
            terminology.append({"term": term.title(), "meaning": meaning})

    return lab_values, abnormal, terminology


def detect_report_type(text: str, lab_values: List[Dict[str, Any]]) -> str:
    categories = {lv["category"] for lv in lab_values}
    if len(categories) >= 3:
        return "Comprehensive Health Checkup Panel"
    if len(categories) == 1:
        return f"{next(iter(categories))} Report"
    lower = text.lower()
    if "cbc" in lower or "complete blood count" in lower:
        return "Complete Blood Count (CBC)"
    if "lipid" in lower:
        return "Lipid Profile Report"
    if "thyroid" in lower or "tsh" in lower:
        return "Thyroid Function Report"
    if "glucose" in lower or "hba1c" in lower:
        return "Metabolic / Diabetes Screening"
    return "General Medical Report"


def analyze_medical_report_text(
    text: str,
    filename: str,
    db: Optional[Session] = None,
    user_id: Optional[int] = None,
    session_id: Optional[str] = None,
) -> Dict[str, Any]:
    """Run full Medical Report Analysis Agent logic on extracted PDF text."""
    t0 = time.perf_counter()
    lab_values, abnormal, terminology = parse_lab_values(text)
    report_type = detect_report_type(text, lab_values)

    total_markers = len(lab_values)
    normal_count = total_markers - len(abnormal)

    # Build deterministic, crystal-clear demo summary
    lines = [
        f"### Report Summary: {filename}",
        f"**Detected Type:** {report_type}",
        f"**Markers Extracted:** {total_markers} ({normal_count} within range, {len(abnormal)} outside reference range)",
    ]
    if not text.strip():
        lines.append(
            "\n*No selectable text could be extracted from this PDF (it may be a scanned image). "
            "Please upload a text-based lab report PDF for automatic parameter extraction.*"
        )
    elif abnormal:
        lines.append("\n#### Values Outside Reference Range")
        for item in abnormal:
            lines.append(f"- **{item['name']}:** `{item['value']} {item['unit']}` (**{item['status']}**, ref: {item['reference_range']})")
        lines.append(
            "\n*Note: Values slightly outside standard reference ranges can be influenced by hydration, fasting state, "
            "laboratory methods, age, or recent illness. Always review flagged items with a licensed physician.*"
        )
    elif total_markers > 0:
        lines.append("\nAll automatically parsed markers appear within standard adult reference ranges.")
    else:
        lines.append(
            "\nText was extracted successfully, though no standard numerical lab markers matched our structured parser. "
            "Please review the extracted text below and discuss it with your doctor."
        )

    demo_summary = "\n".join(lines)

    user_prompt = (
        f"Filename: {filename}\n"
        f"Parsed markers: {lab_values}\n"
        f"Abnormal markers: {abnormal}\n"
        f"Extracted text excerpt:\n{text[:3000]}\n\n"
        "Summarize this medical report in plain English, explain key medical terms, highlight out-of-range values, "
        "and remind the patient NOT to self-diagnose or change medication without their doctor."
    )
    summary_text, used_demo, err = invoke_llm_or_demo(REPORT_SYSTEM_PROMPT, user_prompt, demo_summary)

    recommendations = [
        "Share this full original PDF report with a qualified doctor for proper clinical interpretation.",
        "Keep previous lab reports to help your physician track trends over time.",
    ]
    if abnormal:
        recommendations.append(
            f"Ask your doctor specifically about the {len(abnormal)} highlighted marker(s) outside standard reference ranges."
        )
    recommendations.append("Do not start, stop, or alter any medication based solely on an automated summary.")

    elapsed_ms = (time.perf_counter() - t0) * 1000
    log_agent_activity(
        db,
        user_id=user_id,
        session_id=session_id or f"report-{filename[:24]}",
        agent_name="Medical Report Analysis Agent",
        task_description=f"Extract & analyze PDF report: {filename}",
        status="warning" if err else "success",
        processing_time_ms=elapsed_ms,
        is_demo_mode=used_demo,
        input_summary=f"PDF '{filename}' ({len(text)} chars extracted)",
        output_summary=f"Parsed {total_markers} markers; {len(abnormal)} outside reference range.",
        error_message=err,
    )

    return {
        "report_type": report_type,
        "summary": summary_text,
        "lab_values": lab_values,
        "abnormal_findings": abnormal,
        "terminology_explanations": terminology,
        "recommendations": recommendations,
        "is_demo_mode": used_demo,
        "processing_time_ms": round(elapsed_ms, 2),
    }


def medical_report_node(state: HealthcareState, db: Session) -> HealthcareState:
    """LangGraph node for Agent 3 when invoked through the AI Healthcare Chatbot."""
    t0 = time.perf_counter()
    user_id = state.get("user_id")
    query = state.get("user_query", "")
    ctx = state.get("input_context") or {}
    report_id = ctx.get("report_id")

    report = None
    if report_id:
        report = (
            db.query(MedicalReport)
            .filter(MedicalReport.id == report_id, MedicalReport.user_id == user_id)
            .first()
        )
    if report is None:
        report = (
            db.query(MedicalReport)
            .filter(MedicalReport.user_id == user_id)
            .order_by(MedicalReport.uploaded_at.desc())
            .first()
        )

    if report is None:
        response_text = (
            "### Medical Report Analysis\n"
            "You haven't uploaded any PDF medical reports yet. Please go to the **Medical Report Analysis** page "
            "and upload a PDF lab report so I can:\n"
            "- Extract the report text using **PyPDF**\n"
            "- Highlight values outside standard reference ranges\n"
            "- Explain medical terminology in plain language\n"
            "- Generate an easy-to-understand summary"
        )
        used_demo = state.get("is_demo_mode", True)
        err = None
        summary_note = "No uploaded PDF report found; guided user to upload."
    else:
        abnormal_lines = ""
        if report.abnormal_findings:
            abnormal_lines = "\n".join(
                f"- **{a.get('name')}:** `{a.get('value')} {a.get('unit')}` ({a.get('status')}, ref: {a.get('reference_range')}) — {a.get('explanation', '')}"
                for a in report.abnormal_findings
            )
        else:
            abnormal_lines = "- No parsed lab values fell outside standard reference ranges."

        demo_resp = (
            f"### Analysis of Your Latest Report: `{report.filename}`\n"
            f"**Report Type:** {report.report_type}\n"
            f"**Parsed Values:** {len(report.lab_values or [])} total | **{len(report.abnormal_findings or [])} flagged**\n\n"
            f"#### Highlighted Findings\n{abnormal_lines}\n\n"
            f"{report.summary or ''}\n\n"
            f"*To upload a new report or view full visual reference range bars, open the **Medical Report Analysis** tab.*"
        )
        user_prompt = (
            f"Patient question about their medical report '{report.filename}': {query}\n"
            f"Report lab values: {report.lab_values}\n"
            f"Flagged abnormal values: {report.abnormal_findings}\n"
            f"Summary: {report.summary}\n"
            "Answer clearly without diagnosing or prescribing."
        )
        response_text, used_demo, err = invoke_llm_or_demo(REPORT_SYSTEM_PROMPT, user_prompt, demo_resp)
        summary_note = f"Analyzed report '{report.filename}' ({len(report.abnormal_findings or [])} flagged)."

    elapsed_ms = (time.perf_counter() - t0) * 1000
    outputs = dict(state.get("agent_outputs") or {})
    outputs["medical_report"] = {
        "agent": "Medical Report Analysis Agent",
        "content": response_text,
        "report_id": report.id if report else None,
        "is_demo_mode": used_demo,
    }

    trace = list(state.get("workflow_trace") or [])
    status = "warning" if err else "success"
    trace.append(make_trace_step(len(trace) + 1, "Medical Report Analysis Agent", "Lab Report Explanation", status, elapsed_ms, summary_note))

    active = list(state.get("active_agents") or [])
    if "Medical Report Analysis Agent" not in active:
        active.append("Medical Report Analysis Agent")

    log_agent_activity(
        db,
        user_id=user_id,
        session_id=state.get("session_id"),
        agent_name="Medical Report Analysis Agent",
        task_description="Explain uploaded medical report in chat",
        status=status,
        processing_time_ms=elapsed_ms,
        is_demo_mode=used_demo,
        input_summary=query,
        output_summary=summary_note,
        error_message=err,
    )

    return {
        **state,
        "agent_outputs": outputs,
        "active_agents": active,
        "workflow_trace": trace,
        "is_demo_mode": state.get("is_demo_mode", False) or used_demo,
    }
