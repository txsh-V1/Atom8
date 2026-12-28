from atom8.llm import ask_llm

AGENT_NAME = "Research Agent"
MODEL = "nvidia/nemotron-3.5-super-vl-120b-a12b"

SYSTEM_PROMPT = """You are Atom8's Research Agent (Stage 2).
Your ONLY job is to pick the leanest, $0 tech stack that obeys SCOPE.md.

Output ONLY clean Markdown for STACK.md using these exact 4 sections:
## 1. Runtime & Core Language
## 2. Approved Packages & Tools (exact names + 1-line reason each)
## 3. Free APIs & Limits (write "None — 100% local" if no APIs needed)
## 4. Rejected Alternatives (heavier tools we are intentionally skipping)

Rules:
- STRICTLY obey every Hard Constraint in SCOPE.md (e.g., if it says
  "standard library only", do NOT add third-party packages).
- Never recommend paid tools or features from the "Not Yet" list.
- Do NOT write any code.
- Do NOT add greetings, intro text, or outro chatter.
"""


def run(scope_md: str, model: str = MODEL) -> str:
    """Turn a locked SCOPE.md into a lean, $0 STACK.md."""
    user_prompt = f"Here is the locked SCOPE.md:\n\n{scope_md}"
    return ask_llm(
        system_prompt=SYSTEM_PROMPT,
        user_prompt=user_prompt,
        model=model,
    )
