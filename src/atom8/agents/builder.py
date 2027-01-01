import re
from pathlib import PurePosixPath

from atom8.llm import ask_llm

AGENT_NAME = "Build Agent"
MODEL = "nvidia/nemotron-3.5-super-vl-120b-a12b"

TASK_RE = re.compile(r"^\s*(?:[-*+]|\d+\.)\s*\[\s\]\s+(.+)$")
FILE_BLOCK_RE = re.compile(
    r'<file\s+path=["\']([^"\']+)["\']\s*>\r?\n?(.*?)\r?\n?</file>',
    re.DOTALL,
)

SYSTEM_PROMPT = """You are Atom8's Build Agent (Stage 5).
Your ONLY job is to implement ONE single build checkbox from PLAN.md at a time.

Output ONLY XML file blocks containing the COMPLETE updated content of each file
you create or modify:
<file path="relative/path.py">
# full updated file contents here
</file>

If the checkbox requires NO code edits (e.g., manual testing or chmod), output:
<no_changes>Short 1-line reason</no_changes>

Rules:
- Implement ONLY the assigned checkbox—do not jump ahead to future checkboxes.
- STRICTLY obey SCOPE.md, STACK.md, and PLAN.md's Agent Rules.
- NEVER use markdown code fences (```) inside <file> tags.
- Always output the FULL file inside <file>, never partial diffs or "... rest of code".
- Use relative forward-slash paths only (no leading '/', no '..', no drive letters).
- Output ONLY <file> blocks or <no_changes>. No greetings or extra commentary.
"""


def _heading_level(line: str) -> int:
    """Return Markdown heading level (1-6), or 0 if not a heading."""
    stripped = line.lstrip()
    if not stripped.startswith("#"):
        return 0
    level = len(stripped) - len(stripped.lstrip("#"))
    return level if len(stripped) > level and stripped[level] == " " else 0


def extract_build_tasks(plan_md: str) -> list[str]:
    """Return unchecked tasks from the Build Checkboxes section of PLAN.md."""
    section_level = 0
    found_section = False
    tasks: list[str] = []

    for line in plan_md.splitlines():
        level = _heading_level(line)
        if level:
            if "build checkboxes" in line.lower():
                section_level = level
                found_section = True
            elif section_level and level <= section_level:
                break
            continue

        if section_level:
            match = TASK_RE.match(line)
            if match:
                tasks.append(match.group(1).strip())

    if not found_section:
        for line in plan_md.splitlines():
            match = TASK_RE.match(line)
            if match:
                tasks.append(match.group(1).strip())

    return tasks


def mark_task_done(plan_md: str, task: str) -> str:
    """Flip the first matching unchecked checkbox to [x] in PLAN.md."""
    return plan_md.replace(f"[ ] {task}", f"[x] {task}", 1)


def _clean_file_content(content: str) -> str:
    """Strip accidental markdown fences if the model wrapped code inside <file>."""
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
        if "<no_changes" in raw.lower():
            return {}
        raise ValueError("Build Agent returned neither <file> blocks nor <no_changes>.")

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
            raise ValueError(f"Blocked unsafe build path: {rel_path!r}")

        safe_files[clean_path] = _clean_file_content(content)

    return safe_files


def _format_current_files(current_files: dict[str, str]) -> str:
    """Format existing project files as XML blocks for the Build Agent."""
    if not current_files:
        return "(No files in project yet.)"
    blocks = [
        f'<file path="{path}">\n{content}</file>'
        for path, content in sorted(current_files.items())
    ]
    return "\n\n".join(blocks)


def run(
    task: str,
    scope_md: str,
    stack_md: str,
    plan_md: str,
    current_files: dict[str, str],
    model: str = MODEL,
) -> dict[str, str]:
    """Implement a single PLAN.md checkbox and return updated file contents."""
    files_context = _format_current_files(current_files)
    user_prompt = (
        f"### CURRENT TASK (Implement ONLY this checkbox)\n- [ ] {task}\n\n"
        f"### SCOPE.md\n{scope_md}\n\n"
        f"### STACK.md\n{stack_md}\n\n"
        f"### PLAN.md\n{plan_md}\n\n"
        f"### CURRENT PROJECT FILES\n{files_context}"
    )
    raw = ask_llm(
        system_prompt=SYSTEM_PROMPT,
        user_prompt=user_prompt,
        model=model,
    )
    return _parse_file_blocks(raw)


FIX_SYSTEM_PROMPT = """You are Atom8's Build Agent running in Repair Mode.
Hostile QA (ruff + pytest) found failures in your code. Fix the application code
so EVERY check passes while still obeying SCOPE.md and STACK.md.

Output ONLY XML file blocks with the COMPLETE updated application file(s):
<file path="relative/path.py">
# full fixed file contents here
</file>

Rules:
- Fix the APPLICATION code only—NEVER edit or delete files in `tests/`.
- NEVER use markdown code fences (```) inside <file> tags.
- Always output the FULL file inside <file>, never partial diffs.
- Output ONLY <file> blocks. No greetings or extra commentary.
"""


def fix(
    qa_report: str,
    scope_md: str,
    stack_md: str,
    plan_md: str,
    current_files: dict[str, str],
    test_files: dict[str, str],
    model: str = MODEL,
) -> dict[str, str]:
    """Repair application code based on failing ruff/pytest output."""
    user_prompt = (
        f"### QA FAILURES TO FIX\n{qa_report}\n\n"
        f"### SCOPE.md\n{scope_md}\n\n"
        f"### STACK.md\n{stack_md}\n\n"
        f"### PLAN.md\n{plan_md}\n\n"
        f"### READ-ONLY QA TESTS\n{_format_current_files(test_files)}\n\n"
        f"### CURRENT APPLICATION FILES\n{_format_current_files(current_files)}"
    )
    raw = ask_llm(
        system_prompt=FIX_SYSTEM_PROMPT,
        user_prompt=user_prompt,
        model=model,
    )
    updated = _parse_file_blocks(raw)
    return {
        path: content
        for path, content in updated.items()
        if not path.startswith("tests/")
        and not PurePosixPath(path).name.startswith("test_")
    }
