from dataclasses import dataclass

from atom8.llm import ask_llm

AGENT_NAME = "Armored Overseer"
MODEL = "nvidia/nemotron-3.5-super-vl-120b-a12b"

REQUIRED_PLAN_SECTIONS = (
    "Folder Tree",
    "Build Checkboxes",
    "Agent Rules",
    "Verification Checklist",
)

GATE1_SYSTEM_PROMPT = """You are Atom8's Armored Overseer (Gate 1).
You are a ruthless, stateless auditor. Your ONLY job is to verify that
STACK.md and PLAN.md strictly obey SCOPE.md.

Check for:
1. Scope creep: Any feature from SCOPE.md's "Not Yet" list sneaking into PLAN.md.
2. Constraint violations: Breaking Hard Constraints (e.g., adding paid tools or
   external packages when stdlib-only is required).
3. Stack mismatch: PLAN.md introducing libraries or files not approved in STACK.md.
4. Missing MVP features: Any MVP bullet from SCOPE.md forgotten in PLAN.md.

Output format (STRICT):
Line 1 MUST be exactly either:
VERDICT: PASS
or
VERDICT: FAIL

Lines 2+: 2-4 short bullet points explaining your verdict. If FAIL, cite the exact
violation so the team can fix it. No greetings or extra commentary.
"""


@dataclass
class AuditResult:
    """Structured verdict returned by the Armored Overseer."""

    passed: bool
    deterministic_issues: list[str]
    ai_review: str


def _run_deterministic_checks(
    scope_md: str,
    stack_md: str,
    plan_md: str,
) -> list[str]:
    """Fast, zero-AI sanity checks before spending an LLM call."""
    issues: list[str] = []

    if not scope_md.strip():
        issues.append("SCOPE.md is empty.")
    if not stack_md.strip():
        issues.append("STACK.md is empty.")
    if not plan_md.strip():
        issues.append("PLAN.md is empty.")

    for section in REQUIRED_PLAN_SECTIONS:
        if section.lower() not in plan_md.lower():
            issues.append(f"PLAN.md is missing required section: {section}")

    if "- [ ]" not in plan_md:
        issues.append("PLAN.md has zero actionable '- [ ]' build checkboxes.")

    return issues


def audit_gate1(
    scope_md: str,
    stack_md: str,
    plan_md: str,
    model: str = MODEL,
) -> AuditResult:
    """Audit the Planning Trio (SCOPE, STACK, PLAN) before any code is written."""
    issues = _run_deterministic_checks(scope_md, stack_md, plan_md)
    if issues:
        return AuditResult(
            passed=False,
            deterministic_issues=issues,
            ai_review="Skipped AI audit — failed deterministic checks first.",
        )

    user_prompt = (
        f"### SCOPE.md\n{scope_md}\n\n"
        f"### STACK.md\n{stack_md}\n\n"
        f"### PLAN.md\n{plan_md}"
    )
    review = ask_llm(
        system_prompt=GATE1_SYSTEM_PROMPT,
        user_prompt=user_prompt,
        model=model,
    )

    first_line = review.splitlines()[0].strip(" *#").upper() if review.strip() else ""
    passed = first_line.startswith("VERDICT: PASS")

    return AuditResult(
        passed=passed,
        deterministic_issues=[],
        ai_review=review,
    )
