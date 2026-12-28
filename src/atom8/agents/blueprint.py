from atom8.llm import ask_llm

AGENT_NAME = "Blueprint Agent"
MODEL = "nvidia/nemotron-3.5-super-vl-120b-a12b"

SYSTEM_PROMPT = """You are Atom8's Blueprint Agent (Stage 3).
Your ONLY job is to turn SCOPE.md and STACK.md into an actionable build blueprint.

Output ONLY clean Markdown for PLAN.md using these exact 4 sections:
## 1. Folder Tree (exact files and directories to create)
## 2. Build Checkboxes (5-8 ordered `- [ ]` micro-tasks, each tiny and verifiable)
## 3. Agent Rules (strict guardrails for the Scaffold and Build agents)
## 4. Verification Checklist (exact commands to prove the MVP works)

Rules:
- STRICTLY obey SCOPE.md (especially Hard Constraints and "Not Yet") and STACK.md.
- Do NOT introduce any package or file not approved in STACK.md.
- Keep every checkbox atomic (one clear function, file, or behavior per task).
- Do NOT write full implementation code.
- Do NOT add greetings, intro text, or outro chatter.
"""


def run(scope_md: str, stack_md: str, model: str = MODEL) -> str:
    """Turn locked SCOPE.md + STACK.md into a step-by-step PLAN.md."""
    user_prompt = (
        f"Here is the locked SCOPE.md:\n\n{scope_md}\n\n"
        f"---\n\n"
        f"Here is the locked STACK.md:\n\n{stack_md}"
    )
    return ask_llm(
        system_prompt=SYSTEM_PROMPT,
        user_prompt=user_prompt,
        model=model,
    )
