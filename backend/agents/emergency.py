"""Immediate deterministic emergency warning detector (zero AI/LLM latency).

Never diagnoses or provides treatment instructions.
Displays India emergency number 112 immediately when red-flag phrases are detected.
"""
import re
from typing import Any, Dict, List, Optional
from backend.config import settings

EMERGENCY_RULES: List[Dict[str, Any]] = [
    {
        "category": "Cardiac Emergency Warning",
        "severity": "CRITICAL",
        "patterns": [
            r"\bchest\s*(pain|pressure|tightness|heaviness|crushing|squeezing)\b",
            r"\bheart\s*attack\b",
            r"\bpain\s*(radiating|spreading)\s*to\s*(left\s*)?arm\b",
            r"\bcardiac\s*arrest\b",
        ],
        "warning": "Severe chest pain, pressure, or squeezing can be a life-threatening cardiac emergency warning sign.",
        "extra_helpline": None,
    },
    {
        "category": "Breathing Emergency Warning",
        "severity": "CRITICAL",
        "patterns": [
            r"\b(can'?t|cannot|unable\s+to|difficulty|trouble|struggling\s+to)\s*breath(e|ing)\b",
            r"\bshortness\s+of\s+breath\b.*\b(severe|sudden|rest|worsening)\b",
            r"\bsevere\s+(shortness\s+of\s+breath|breathlessness|wheezing|asthma\s+attack)\b",
            r"\bchoking\b",
            r"\bturning\s+blue\b|\bblue\s+lips\b|\bcyanosis\b",
        ],
        "warning": "Sudden or severe difficulty breathing or choking requires immediate emergency medical attention.",
        "extra_helpline": None,
    },
    {
        "category": "Stroke Warning Signs",
        "severity": "CRITICAL",
        "patterns": [
            r"\bstroke\b",
            r"\bface\s*droop(ing)?\b",
            r"\bslurred\s*speech\b",
            r"\bsudden\s*(weakness|numbness)\b.*\b(one\s*side|arm|leg|face)\b",
            r"\bsudden\s*(confusion|vision\s*loss|severe\s*headache)\b",
        ],
        "warning": "Sudden facial drooping, arm weakness, slurred speech, or sudden numbness/confusion are critical emergency warning signs.",
        "extra_helpline": None,
    },
    {
        "category": "Mental Health Crisis Warning",
        "severity": "CRITICAL",
        "patterns": [
            r"\bsuicid(e|al)\b",
            r"\bkill\s*(my\s*self|myself)\b",
            r"\bwant\s+to\s+die\b",
            r"\bend\s+my\s+life\b",
            r"\bself[\s-]*harm\b",
            r"\bcut(ting)?\s+myself\b",
        ],
        "warning": "If you are feeling overwhelmed or having thoughts of self-harm, please reach out for immediate human support right away. You are not alone.",
        "extra_helpline": {
            "name": "Tele-MANAS (India 24/7 Mental Health Helpline)",
            "number": settings.MENTAL_HEALTH_HELPLINE,
        },
    },
    {
        "category": "Severe Allergic Reaction (Anaphylaxis) Warning",
        "severity": "CRITICAL",
        "patterns": [
            r"\banaphylaxis\b|\banaphylactic\b",
            r"\bswelling\s+of\s+(throat|tongue|lips|face)\b",
            r"\bthroat\s+(closing|tightening|swelling)\b",
        ],
        "warning": "Swelling of the lips, tongue, face, or throat can indicate a life-threatening allergic emergency.",
        "extra_helpline": None,
    },
    {
        "category": "Severe Trauma / Bleeding / Neurological Warning",
        "severity": "CRITICAL",
        "patterns": [
            r"\buncontrolled\s+bleeding\b|\bheavy\s+bleeding\b|\bbleeding\s+won'?t\s+stop\b|\bcoughing\s+(up\s+)?blood\b|\bvomiting\s+blood\b",
            r"\bunconscious\b|\bunresponsive\b|\bpassed\s+out\b|\bcollapsed\b",
            r"\bseizure\b|\bconvulsion(s)?\b|\bfits\b",
            r"\bpoison(ing|ed)?\b|\boverdose\b|\bswallowed\s+(chemicals|bleach|pills)\b",
            r"\bsevere\s+(head\s+injury|burn|burns|abdominal\s+pain)\b",
        ],
        "warning": "Heavy bleeding, loss of consciousness, seizures, poisoning, overdose, or severe trauma require immediate emergency services.",
        "extra_helpline": None,
    },
]


def check_emergency_warning(text: str) -> Optional[Dict[str, Any]]:
    """Synchronously evaluate text against predefined emergency red-flag rules.

    Returns structured emergency alert dictionary if triggered, else None.
    Runs in sub-millisecond time without calling any LLM.
    """
    if not text:
        return None
    normalized = text.lower().strip()
    matched_categories: List[str] = []
    matched_phrases: List[str] = []
    warnings: List[str] = []
    extra_helplines: List[Dict[str, str]] = []
    seen_helplines = set()

    for rule in EMERGENCY_RULES:
        for pattern in rule["patterns"]:
            match = re.search(pattern, normalized, flags=re.IGNORECASE)
            if match:
                if rule["category"] not in matched_categories:
                    matched_categories.append(rule["category"])
                    warnings.append(rule["warning"])
                phrase = match.group(0).strip()
                if phrase and phrase not in matched_phrases:
                    matched_phrases.append(phrase)
                extra = rule.get("extra_helpline")
                if extra and extra["number"] not in seen_helplines:
                    seen_helplines.add(extra["number"])
                    extra_helplines.append(extra)
                break

    if not matched_categories:
        return None

    helplines = [
        {"name": f"National Emergency Helpline ({settings.EMERGENCY_COUNTRY})", "number": settings.EMERGENCY_NUMBER},
        {"name": "Ambulance / Medical Emergency (India)", "number": settings.AMBULANCE_NUMBER},
    ] + extra_helplines

    return {
        "emergency": True,
        "severity": "CRITICAL",
        "country": settings.EMERGENCY_COUNTRY,
        "primary_number": settings.EMERGENCY_NUMBER,
        "ambulance_number": settings.AMBULANCE_NUMBER,
        "categories": matched_categories,
        "matched_phrases": matched_phrases,
        "warning_summary": " ".join(warnings),
        "helplines": helplines,
        "safe_actions": [
            f"Call {settings.EMERGENCY_NUMBER} (India National Emergency Number) or {settings.AMBULANCE_NUMBER} immediately.",
            "Do not wait for an AI response or try to drive yourself if you feel faint, weak, or unwell.",
            "Alert a family member, neighbor, or bystander nearby to stay with you and help coordinate emergency transport.",
            "Proceed to the nearest hospital emergency department right away.",
        ],
        "disclaimer": (
            "IMPORTANT: This automated alert is a predefined emergency safety check and NOT a medical diagnosis "
            "or treatment instruction. Always seek immediate professional emergency care."
        ),
    }


def format_emergency_message(info: Dict[str, Any]) -> str:
    """Format an immediate, clear, non-diagnostic emergency alert message."""
    cats = ", ".join(info["categories"])
    helplines_md = "\n".join(f"- **{h['name']}:** `{h['number']}`" for h in info["helplines"])
    actions_md = "\n".join(f"- {a}" for a in info["safe_actions"])
    return (
        f"## EMERGENCY WARNING — SEEK IMMEDIATE HELP\n\n"
        f"**Detected Warning Category:** {cats}\n\n"
        f"{info['warning_summary']}\n\n"
        f"### Emergency Numbers ({info['country']})\n"
        f"{helplines_md}\n\n"
        f"### Immediate Steps\n"
        f"{actions_md}\n\n"
        f"---\n"
        f"*{info['disclaimer']}*"
    )
