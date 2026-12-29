"""Google Gemini LLM wrapper using LangChain with automatic labeled Demo Mode fallback."""
from typing import Tuple, Optional
from backend.config import settings

_llm_instance = None
_llm_init_failed = False


def is_demo_mode() -> bool:
    return not settings.has_valid_gemini_key or _llm_init_failed


def get_gemini_llm():
    """Return a configured ChatGoogleGenerativeAI instance, or None in Demo Mode."""
    global _llm_instance, _llm_init_failed
    if not settings.has_valid_gemini_key:
        return None
    if _llm_instance is not None:
        return _llm_instance
    if _llm_init_failed:
        return None
    try:
        from langchain_google_genai import ChatGoogleGenerativeAI

        _llm_instance = ChatGoogleGenerativeAI(
            model=settings.GEMINI_MODEL,
            google_api_key=settings.GOOGLE_API_KEY,
            temperature=0.3,
            max_output_tokens=1024,
            timeout=25,
        )
        return _llm_instance
    except Exception:
        _llm_init_failed = True
        return None


def invoke_llm_or_demo(
    system_prompt: str,
    user_prompt: str,
    demo_fallback_text: str,
) -> Tuple[str, bool, Optional[str]]:
    """Invoke Google Gemini via LangChain. Falls back cleanly to clearly labeled demo mode.

    Returns: (response_text, used_demo_mode, error_note)
    """
    llm = get_gemini_llm()
    if llm is None:
        return demo_fallback_text, True, None

    try:
        from langchain_core.messages import SystemMessage, HumanMessage

        messages = [
            SystemMessage(content=system_prompt),
            HumanMessage(content=user_prompt),
        ]
        result = llm.invoke(messages)
        content = getattr(result, "content", "")
        if isinstance(content, list):
            content = "\n".join(
                str(part.get("text", part)) if isinstance(part, dict) else str(part)
                for part in content
            )
        text = str(content).strip()
        if not text:
            return demo_fallback_text, True, "Gemini returned an empty response; used demo fallback."
        return text, False, None
    except Exception as exc:
        return demo_fallback_text, True, f"Gemini API error ({type(exc).__name__}); used demo fallback."
