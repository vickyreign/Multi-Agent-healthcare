"""Agent 5: Health Education Agent.

Provides educational guidance on nutrition, exercise, healthy lifestyle habits,
sleep, stress management, preventive healthcare, and general healthcare questions.
"""
import time
from sqlalchemy.orm import Session

from backend.agents.state import HealthcareState
from backend.agents.base_utils import log_agent_activity, make_trace_step
from backend.agents.llm import invoke_llm_or_demo

SYSTEM_PROMPT = (
    "You are the Health Education Agent in a multi-agent healthcare system. "
    "Provide clear, evidence-based, friendly educational guidance on nutrition, exercise, sleep, "
    "stress management, preventive screenings, and healthy lifestyle habits. "
    "NEVER diagnose medical conditions or prescribe medications."
)


def _demo_education_response(query: str) -> str:
    q = query.lower()
    if any(w in q for w in ["diet", "nutrition", "food", "eat", "protein", "vitamin", "meal", "sugar", "salt", "heart"]):
        return (
            "### Nutrition & Balanced Eating Guide\n"
            "A well-balanced diet fuels energy, immunity, and long-term heart and metabolic health:\n"
            "- **Half your plate:** Colorful vegetables and whole fruits (rich in fiber, vitamins, and antioxidants).\n"
            "- **Quarter of your plate:** Lean or plant proteins (dal, lentils, beans, paneer, tofu, eggs, fish, or poultry).\n"
            "- **Quarter of your plate:** Whole grains (oats, brown rice, millets like ragi/jowar, whole wheat roti).\n"
            "- **Healthy fats:** Small portions of nuts, seeds, olive/mustard oil, and avocado.\n"
            "- **Limit:** Ultra-processed snacks, sugary drinks, excess refined flour, and high sodium (<5g salt/day recommended by WHO).\n"
            "- **Hydration:** Drink water steadily across the day (adjusting for climate and physical activity).\n\n"
            "*Tip: Explore detailed nutrition guides inside the **Health Education Centre**!*"
        )
    if any(w in q for w in ["exercise", "workout", "fitness", "walk", "run", "gym", "yoga", "weight", "active"]):
        return (
            "### Exercise & Active Lifestyle Guidelines\n"
            "For most healthy adults, WHO guidelines recommend:\n"
            "- **Aerobic Activity:** At least **150 minutes/week** of moderate activity (brisk walking, cycling, swimming) *or* 75 minutes of vigorous activity.\n"
            "- **Strength Training:** **2+ days/week** targeting major muscle groups (bodyweight exercises, resistance bands, or light weights).\n"
            "- **Mobility & Flexibility:** Daily stretching, yoga, or posture resets—especially if studying or working at a desk.\n"
            "- **Daily Movement:** Aim to break up long sitting periods every 45–60 minutes with a 2–3 minute walk.\n\n"
            "*Always start gradually and check with a doctor before beginning intense workouts if you have existing health conditions.*"
        )
    if any(w in q for w in ["sleep", "insomnia", "rest", "tired", "night"]):
        return (
            "### Healthy Sleep Hygiene\n"
            "Most adults benefit from **7–9 hours** of consistent, restorative sleep each night:\n"
            "- Keep a steady bedtime and wake-up time—even on weekends.\n"
            "- Dim bright lights and step away from phones/laptops 45–60 minutes before sleep.\n"
            "- Avoid caffeine in the late afternoon/evening (usually after 2–3 PM).\n"
            "- Keep your bedroom cool, quiet, and dark; try slow breathing or light reading to wind down.\n"
            "- Morning sunlight exposure helps regulate your natural circadian rhythm."
        )
    if any(w in q for w in ["stress", "anxiety", "mental", "focus", "meditat", "burnout"]):
        return (
            "### Stress Management & Mental Wellness\n"
            "- **Box Breathing (4-4-4-4):** Inhale 4s, hold 4s, exhale 4s, hold 4s to calm your nervous system.\n"
            "- **Regular Movement:** Even a 20-minute outdoor walk lowers perceived stress.\n"
            "- **Social Connection:** Talk regularly with trusted friends, family, or mentors.\n"
            "- **Healthy Boundaries:** Break study/work into focused blocks with short restorative breaks.\n"
            "- **Professional Support:** In India, **Tele-MANAS (`14416`)** offers free, 24/7 confidential mental health support."
        )
    if any(w in q for w in ["prevent", "screening", "checkup", "vaccine", "vaccination", "annual", "immunity"]):
        return (
            "### Preventive Healthcare Essentials\n"
            "Preventive care focuses on catching potential concerns early and staying resilient:\n"
            "- **Routine Checkups:** Annual blood pressure, BMI/waist measurement, and physician review.\n"
            "- **Periodic Screenings (per age/doctor advice):** Blood sugar/HbA1c, lipid profile, CBC, thyroid panel, vitamin D/B12.\n"
            "- **Vaccinations:** Keep adult/child immunizations and seasonal flu vaccines up to date with your clinic.\n"
            "- **Daily Hygiene:** Regular handwashing, dental checkups every 6 months, and sun protection.\n"
            "- **Avoid Tobacco & Limit Alcohol:** Single biggest modifiable step for long-term preventive health."
        )
    return (
        "### Healthy Lifestyle & Preventive Health Overview\n"
        "Building strong everyday health rests on five core pillars:\n"
        "1. **Balanced Nutrition:** Whole foods, fiber, lean/plant proteins, reduced sugar and sodium.\n"
        "2. **Regular Physical Activity:** ~150 min/week moderate aerobic movement + strength training twice weekly.\n"
        "3. **Quality Sleep:** 7–9 hours nightly with a consistent schedule.\n"
        "4. **Stress Resilience:** Mindfulness, breathing exercises, breaks, and social connection.\n"
        "5. **Preventive Checkups:** Routine health screenings and timely doctor consultations.\n\n"
        "*Ask me specifically about **nutrition**, **exercise**, **sleep**, **stress**, or **preventive screenings**!*"
    )


def health_education_node(state: HealthcareState, db: Session) -> HealthcareState:
    t0 = time.perf_counter()
    query = state.get("user_query", "")
    demo_resp = _demo_education_response(query)
    response_text, used_demo, err = invoke_llm_or_demo(SYSTEM_PROMPT, query, demo_resp)
    elapsed_ms = (time.perf_counter() - t0) * 1000

    outputs = dict(state.get("agent_outputs") or {})
    outputs["health_education"] = {
        "agent": "Health Education Agent",
        "content": response_text,
        "is_demo_mode": used_demo,
    }

    trace = list(state.get("workflow_trace") or [])
    status = "warning" if err else "success"
    summary = f"Provided preventive & lifestyle education ({'Demo Mode' if used_demo else 'Gemini API'})."
    trace.append(make_trace_step(len(trace) + 1, "Health Education Agent", "Health & Preventive Education", status, elapsed_ms, summary))

    active = list(state.get("active_agents") or [])
    if "Health Education Agent" not in active:
        active.append("Health Education Agent")

    log_agent_activity(
        db,
        user_id=state.get("user_id"),
        session_id=state.get("session_id"),
        agent_name="Health Education Agent",
        task_description="Provide nutrition, exercise & preventive healthcare guidance",
        status=status,
        processing_time_ms=elapsed_ms,
        is_demo_mode=used_demo,
        input_summary=query,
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
