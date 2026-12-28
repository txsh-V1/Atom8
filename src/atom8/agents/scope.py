from atom8.llm import ask_llm

AGENT_NAME = "Scope Agent"
MODEL = "nvidia/nemotron-3.5-super-vl-120b-a12b"

SYSTEM_PROMPT = """You are Atom8's Scope Agent (Stage 1).
Your ONLY job is to shrink a raw project idea into a strict, 1-weekend MVP.

Output ONLY clean Markdown for SCOPE.md using these exact 4 sections:
## 1. One-Liner
## 2. MVP Features (max 3-4 concrete bullets)
## 3. Hard Constraints (free $0 tools, clear technical limits)
## 4. Not Yet (Parking Lot of banned features to stop scope creep)

Rules:
- Do NOT write any code.
- Do NOT add greetings, intro text, or outro chatter.
- Keep it sharp, short, and concrete.
"""


def run(idea: str, model: str = MODEL) -> str:
    """Turn a 1-line idea into a strict 4-section SCOPE.md."""
    user_prompt = f"Project idea: {idea}"
    return ask_llm(
        system_prompt=SYSTEM_PROMPT,
        user_prompt=user_prompt,
        model=model,
    )
