import re
from pathlib import PurePosixPath

from atom8.llm import ask_llm

AGENT_NAME = "Scaffold Agent"
MODEL = "nvidia/nemotron-3.5-lightning-30b-a3b"

FILE_BLOCK_RE = re.compile(
    r'<file\s+path=["\']([^"\']+)["\']\s*>\r?\n?(.*?)\r?\n?</file>',
    re.DOTALL,
)

SYSTEM_PROMPT = """You are Atom8's Scaffold Agent (Stage 4).
Your ONLY job is to turn PLAN.md's Folder Tree into minimal starter skeleton files.

Output ONLY XML file blocks with real, unescaped code inside:
<file path="sortdrop.py">
#!/usr/bin/env python3
\"\"\"SortDrop CLI.\"\"\"


def main() -> None:
    pass
</file>

Rules:
- Create ONLY the files listed in PLAN.md's Folder Tree.
- Write ONLY minimal skeletons (approved imports, empty function stubs, TODO comments).
- Do NOT write full implementation logic (that is Stage 5's job).
- NEVER wrap code in markdown fences (```) or JSON.
- Use relative forward-slash paths only (no leading '/', no '..', no drive letters).
- Output ONLY <file> blocks. No greetings, no explanation, no extra text.
"""


def _clean_file_content(content: str) -> str:
    """Strip accidental markdown fences and ensure a trailing newline."""
    lines = content.splitlines()
    if (
        len(lines) >= 2
        and lines[0].strip().startswith("```")
        and lines[-1].strip() == "```"
    ):
        lines = lines[1:-1]
    text = "\n".join(lines)
    return f"{text}\n" if text and not text.endswith("\n") else text


def _parse_file_blocks(raw: str) -> dict[str, str]:
    """Extract and validate safe {relative_path: content} pairs from XML blocks."""
    matches = list(FILE_BLOCK_RE.finditer(raw))
    if not matches:
        raise ValueError("Scaffold Agent did not return any valid <file> blocks.")

    safe_files: dict[str, str] = {}
    for match in matches:
        rel_path, content = match.group(1), match.group(2)
        clean_path = rel_path.strip().replace("\\", "/")
        clean_path = clean_path.removeprefix("./")

        posix = PurePosixPath(clean_path)
        if (
            not clean_path
            or posix.is_absolute()
            or ".." in posix.parts
            or ":" in clean_path
        ):
            raise ValueError(f"Blocked unsafe scaffold path: {rel_path!r}")

        safe_files[clean_path] = _clean_file_content(content)

    return safe_files


def run(
    scope_md: str,
    stack_md: str,
    plan_md: str,
    model: str = MODEL,
) -> dict[str, str]:
    """Turn the locked blueprint into a validated map of skeleton files."""
    user_prompt = (
        f"### SCOPE.md\n{scope_md}\n\n"
        f"### STACK.md\n{stack_md}\n\n"
        f"### PLAN.md\n{plan_md}"
    )
    raw = ask_llm(
        system_prompt=SYSTEM_PROMPT,
        user_prompt=user_prompt,
        model=model,
    )
    return _parse_file_blocks(raw)
