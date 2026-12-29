"""Agent 2: Symptom Information Agent.

Collects symptoms and duration, provides general educational health information,
checks predefined emergency warning signs, and NEVER provides a medical diagnosis
or prescribes medicines.
"""
import time
from typing import Any, Dict, List
from sqlalchemy.orm import Session

from backend.agents.state import HealthcareState
from backend.agents.base_utils import log_agent_activity, make_trace_step
from backend.agents.llm import invoke_llm_or_demo

COMMON_SYMPTOM_INFO: Dict[str, Dict[str, Any]] = {
    "fever": {
        "overview": "Fever is a temporary rise in body temperature (typically above 38°C / 100.4°F), often the body's normal immune response to an infection or inflammation.",
        "general_care": [
            "Stay well hydrated with water, clear broths, or oral rehydration fluids.",
            "Get adequate rest and wear light, breathable clothing.",
            "Track temperature readings along with how long the fever lasts.",
        ],
        "see_doctor": "Fever lasting more than 3 days, returning after improving, or accompanied by stiff neck, rash, confusion, or severe weakness.",
    },
    "headache": {
        "overview": "Headaches commonly relate to tension, dehydration, eye strain, poor sleep, sinus congestion, or migraine patterns.",
        "general_care": [
            "Drink water and rest in a quiet, dimly lit room.",
            "Take breaks from bright screens and check posture/neck tension.",
            "Apply a cool or warm compress to the forehead or neck if comfortable.",
        ],
        "see_doctor": "Frequent or worsening headaches, headaches interfering with daily life, or new headaches after age 50.",
    },
    "cough": {
        "overview": "A cough helps clear airways of mucus or irritants and can be triggered by viral infections, allergies, dry air, asthma, or acid reflux.",
        "general_care": [
            "Sip warm fluids such as warm water or herbal tea to soothe the throat.",
            "Use steam inhalation or a cool-mist humidifier to keep airways moist.",
            "Avoid smoke, dust, and strong chemical fumes.",
        ],
        "see_doctor": "Cough lasting more than 2–3 weeks, producing thick discolored mucus or blood, or occurring with persistent fever or wheezing.",
    },
    "cold": {
        "overview": "Common cold symptoms (runny nose, sneezing, mild sore throat) are usually caused by mild upper respiratory viruses and improve over 7–10 days.",
        "general_care": [
            "Prioritize rest and warm hydration.",
            "Saline nasal rinses or warm salt-water gargles can soothe irritation.",
            "Practice regular handwashing to reduce spread to others.",
        ],
        "see_doctor": "Symptoms worsening after 10 days, severe ear or sinus pain, or high persistent fever.",
    },
    "fatigue": {
        "overview": "Ongoing tiredness or fatigue can stem from inadequate sleep, stress, dehydration, nutritional deficiencies (such as iron, vitamin B12, or vitamin D), or thyroid changes.",
        "general_care": [
            "Keep a consistent sleep schedule targeting 7–9 hours per night.",
            "Eat balanced meals with protein, iron-rich foods, and complex carbohydrates.",
            "Incorporate light daily movement and track when energy dips occur.",
        ],
        "see_doctor": "Unexplained fatigue persisting for more than 2 weeks despite adequate rest.",
    },
    "stomach": {
        "overview": "Mild stomach discomfort, bloating, or nausea is often linked to dietary triggers, indigestion, mild viral gastroenteritis, or stress.",
        "general_care": [
            "Take small, frequent sips of water or ORS to prevent dehydration.",
            "Choose bland, easy-to-digest foods while symptoms settle.",
            "Avoid spicy, oily, caffeinated, or very heavy meals temporarily.",
        ],
        "see_doctor": "Pain lasting more than 48 hours, persistent vomiting, blood in stool/vomit, signs of dehydration, or severe localized pain.",
    },
    "rash": {
        "overview": "Skin rashes can be triggered by contact allergens, heat, dryness, insect bites, eczema, or mild infections.",
        "general_care": [
            "Avoid scratching to lower the risk of skin irritation or infection.",
            "Keep the area clean with mild, fragrance-free soap and lukewarm water.",
            "Note any new soaps, detergents, foods, or fabrics introduced recently.",
        ],
        "see_doctor": "Rapidly spreading rash, fever with rash, blisters, oozing, or pain/swelling.",
    },
    "dizziness": {
        "overview": "Dizziness or lightheadedness may be associated with dehydration, low blood sugar, sudden standing, ear balance changes, fatigue, or blood pressure variations.",
        "general_care": [
            "Sit or lie down safely until the spinning or lightheaded feeling passes.",
            "Hydrate slowly and rise gradually from lying or sitting positions.",
            "Avoid driving or operating machinery while dizzy.",
        ],
        "see_doctor": "Recurrent dizziness, fainting episodes, ringing in the ears, or hearing changes.",
    },
    "sore throat": {
        "overview": "A sore throat frequently results from viral irritation, dry air, voice strain, allergies, or bacterial throat infections.",
        "general_care": [
            "Gargle gently with warm salt water.",
            "Drink warm liquids and stay well hydrated.",
            "Rest your voice and avoid smoky or dusty environments.",
        ],
        "see_doctor": "Severe pain when swallowing, white patches on tonsils, fever above 38.5°C, or symptoms lasting beyond 5–7 days.",
    },
    "joint pain": {
        "overview": "Joint or back discomfort commonly relates to muscle strain, posture, overuse, minor sprains, or inflammatory joint conditions.",
        "general_care": [
            "Rest the affected area and avoid heavy lifting or high-impact movement.",
            "Gentle stretching or warm/cold packs can provide general comfort.",
            "Maintain ergonomic sitting posture during work or study.",
        ],
        "see_doctor": "Noticeable swelling, redness, warmth, inability to bear weight, or stiffness lasting weeks.",
    },
}

SYSTEM_PROMPT = (
    "You are the Symptom Information Agent inside a multi-agent healthcare assistance system. "
    "STRICT SAFETY RULES:\n"
    "1. NEVER diagnose a disease or claim the user has a specific condition.\n"
    "2. NEVER prescribe medicines, drugs, or dosages.\n"
    "3. Collect/acknowledge symptoms and duration; politely ask clarifying questions if duration or severity is missing.\n"
    "4. Provide general, evidence-based educational health information and comfort measures.\n"
    "5. Clearly list when to consult a qualified doctor and remind users in India to call 112 for emergencies.\n"
    "Format cleanly in Markdown with concise bullet points."
)


def _build_demo_symptom_response(query: str, symptoms: List[str], duration: str, severity: str, entities: Dict[str, Any]) -> str:
    combined_text = " ".join([query] + symptoms).lower()
    matched = []
    alias_map = {
        "stomach": ["stomach", "nausea", "vomit", "diarrhea", "acidity", "gas", "bloating", "abdomen", "belly"],
        "joint pain": ["joint", "knee", "back pain", "shoulder", "muscle ache", "body ache", "neck pain"],
        "fatigue": ["fatigue", "tired", "weakness", "exhausted", "low energy"],
        "cold": ["cold", "runny nose", "sneezing", "nasal", "congestion"],
        "sore throat": ["sore throat", "throat pain", "throat irritation"],
        "headache": ["headache", "head pain", "migraine"],
        "fever": ["fever", "temperature", "chills"],
        "cough": ["cough", "phlegm"],
        "rash": ["rash", "itching", "hives", "skin"],
        "dizziness": ["dizziness", "dizzy", "vertigo", "lightheaded"],
    }
    for key, aliases in alias_map.items():
        if any(a in combined_text for a in aliases):
            matched.append((key, COMMON_SYMPTOM_INFO[key]))

    parts = ["### General Symptom Information"]
    if symptoms:
        parts.append(f"**Reported Symptoms:** {', '.join(symptoms)}")
    if duration:
        parts.append(f"**Duration:** {duration}")
    if severity:
        parts.append(f"**Self-Reported Severity:** {severity.title()}")

    if matched:
        for key, info in matched[:3]:
            parts.append(f"\n#### {key.title()}")
            parts.append(info["overview"])
            parts.append("\n**General supportive measures:**")
            for item in info["general_care"]:
                parts.append(f"- {item}")
            parts.append(f"\n**When to see a doctor:** {info['see_doctor']}")
    else:
        parts.append(
            "\nGeneral symptoms can have many everyday causes such as mild infection, stress, dehydration, "
            "sleep changes, or environmental triggers. Tracking when they started, what makes them better or worse, "
            "and any accompanying signs helps a qualified physician evaluate you safely."
        )

    missing_questions = []
    if not duration and not entities.get("durations"):
        missing_questions.append("How long have you been experiencing these symptoms (hours, days, or weeks)?")
    if not severity:
        missing_questions.append("Would you describe the severity as mild, moderate, or severe?")
    missing_questions.append("Are there any additional symptoms (e.g., fever, rash, dizziness, or changes in appetite)?")
    missing_questions.append("Do you have any known allergies or ongoing health conditions to share with your doctor?")

    parts.append("\n#### Helpful Details to Note")
    for q in missing_questions:
        parts.append(f"- {q}")

    parts.append(
        "\n#### Red-Flag Warning Signs (India Emergency: `112`)\n"
        "- Seek immediate emergency medical help (call **112** or **108**) if you develop chest pain, "
        "severe trouble breathing, sudden weakness/numbness, slurred speech, confusion, fainting, or uncontrolled bleeding."
    )
    parts.append(
        "\n**Next Step:** You can book a consultation with a General Physician (or relevant specialist) in the **Appointments** module. "
        "*I do not provide medical diagnoses or prescribe medications.*"
    )
    return "\n".join(parts)


def symptom_info_node(state: HealthcareState, db: Session) -> HealthcareState:
    t0 = time.perf_counter()
    query = state.get("user_query", "")
    ctx = state.get("input_context") or {}
    entities = (state.get("interaction_analysis") or {}).get("entities", {})

    symptoms = ctx.get("symptoms") or []
    duration = ctx.get("duration") or (", ".join(entities.get("durations", [])) if entities.get("durations") else "")
    severity = ctx.get("severity") or ""
    notes = ctx.get("additional_notes") or ""

    demo_text = _build_demo_symptom_response(query, symptoms, duration, severity, entities)
    user_prompt = (
        f"Patient Query: {query}\n"
        f"Symptoms listed: {', '.join(symptoms) if symptoms else 'Extract from query'}\n"
        f"Duration: {duration or 'Not specified yet'}\n"
        f"Severity: {severity or 'Not specified yet'}\n"
        f"Additional notes: {notes or 'None'}\n"
        "Remember: NO diagnosis and NO medication prescriptions."
    )

    response_text, used_demo, err = invoke_llm_or_demo(SYSTEM_PROMPT, user_prompt, demo_text)
    elapsed_ms = (time.perf_counter() - t0) * 1000

    outputs = dict(state.get("agent_outputs") or {})
    outputs["symptom_info"] = {
        "agent": "Symptom Information Agent",
        "content": response_text,
        "collected_symptoms": symptoms,
        "duration": duration,
        "severity": severity,
        "is_demo_mode": used_demo,
    }

    trace = list(state.get("workflow_trace") or [])
    status = "warning" if err else "success"
    summary = (
        f"Generated non-diagnostic symptom guidance "
        f"({'Demo Mode' if used_demo else 'Gemini API'})."
    )
    trace.append(make_trace_step(len(trace) + 1, "Symptom Information Agent", "Symptom Guidance & Red-Flag Check", status, elapsed_ms, summary))

    active = list(state.get("active_agents") or [])
    if "Symptom Information Agent" not in active:
        active.append("Symptom Information Agent")

    log_agent_activity(
        db,
        user_id=state.get("user_id"),
        session_id=state.get("session_id"),
        agent_name="Symptom Information Agent",
        task_description="Collect symptom details & provide general non-diagnostic info",
        status=status,
        processing_time_ms=elapsed_ms,
        is_demo_mode=used_demo,
        input_summary=f"{query} | duration={duration} | severity={severity}",
        output_summary=summary,
        error_message=err,
    )

    return {
        **state,
        "agent_outputs": outputs,
        "active_agents": active,
        "workflow_trace": trace,
        "is_demo_mode": state.get("is_demo_mode", False) or used_demo,
    }
