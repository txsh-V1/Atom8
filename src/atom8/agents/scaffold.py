import json
from pathlib import PurePosixPath

from atom8.llm import ask_llm

AGENT_NAME = "Scaffold Agent"
MODEL = "nvidia/nemotron-3.5-lightning-30b-a3b"

SYSTEM_PROMPT = """You are Atom8's Scaffold Agent (Stage 4).
Your ONLY job is to turn PLAN.md's Folder Tree into minimal starter skeleton files.

Return ONLY a valid JSON object mapping each relative file path to its starter content.
Example:
{
  "sortdrop.py": "#!/usr/bin/env python3\\n\\"\\"\\"SortDrop CLI.\\"\\"\\"\\n\\ndef main() -> None:\\n    pass\\n"
}

Rules:
- Create ONLY the files listed in PLAN.md's Folder Tree.
- Write ONLY minimal skeletons (approved imports, empty function stubs, TODO comments).
- Do NOT write full implementation logic (that is Stage 5's job).
- Use relative forward-slash paths only (no leading '/', no '..', no drive letters).
- Output raw JSON ONLY. No greetings, no explanation, no extra text.
"""


def _parse_file_map(raw: str) -> dict[str, str]:
    """Extract and validate a safe {relative_path: content} dict from LLM output."""
    text = raw.strip()
    start = text.find("{")
    end = text.rfind("}")
    if start == -1 or end == -1 or end <= start:
        raise ValueError("Scaffold Agent did not return a valid JSON object.")

    data = json.loads(text[start : end + 1])
    if not isinstance(data, dict) or not data:
        raise ValueError("Scaffold output must be a non-empty JSON object of files.")

    safe_files: dict[str, str] = {}
    for rel_path, content in data.items():
        if not isinstance(rel_path, str) or not isinstance(content, str):
            raise TypeError(f"Invalid file entry in scaffold output: {rel_path!r}")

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

        safe_files[clean_path] = content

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
    return _parse_file_map(raw)
