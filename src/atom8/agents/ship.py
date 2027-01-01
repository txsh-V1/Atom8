import re
from pathlib import PurePosixPath

from atom8.llm import ask_llm

AGENT_NAME = "Ship Agent"
MODEL = "nvidia/nemotron-3.5-lightning-30b-a3b"

FILE_BLOCK_RE = re.compile(
    r'<file\s+path=["\']([^"\']+)["\']\s*>\r?\n?(.*?)\r?\n?</file>',
    re.DOTALL,
)

SYSTEM_PROMPT = """You are Atom8's Ship Agent (Stage 7).
Your ONLY job is to package a QA-verified project for public release by writing
two clean files:
1. `README.md` — Project title, 1-line summary, quick start, exact CLI usage
   examples, and how to run the pytest suite.
2. `.github/workflows/ci.yml` — Minimal GitHub Actions CI workflow that runs
   on push and pull_request, installs Python 3.12 + ruff + pytest, and runs
   `ruff check --exclude tests .` and `pytest -q tests`.

Output ONLY XML file blocks:
<file path="README.md">
# Project Name
...
</file>

<file path=".github/workflows/ci.yml">
name: CI
...
</file>

Rules:
- Document ONLY features and commands that actually exist in the project files.
- NEVER invent flags, pip packages, or features from SCOPE.md's "Not Yet" list.
- Create ONLY `README.md` and `.github/workflows/ci.yml` (and optional `.gitignore`).
- NEVER modify application code or tests.
- Output ONLY <file> blocks. No greetings or extra commentary.
"""


def _is_allowed_ship_path(posix: PurePosixPath) -> bool:
    """Allow only shipping docs and GitHub Actions workflow files."""
    if len(posix.parts) == 1 and posix.name.lower() in {"readme.md", ".gitignore"}:
        return True
    return (
        len(posix.parts) == 3
        and posix.parts[:2] == (".github", "workflows")
        and posix.suffix in {".yml", ".yaml"}
    )


def _clean_file_content(content: str) -> str:
    """Normalize trailing newline without touching markdown code blocks inside README."""
    text = content.strip("\r\n")
    return f"{text}\n" if text else ""


def _parse_ship_blocks(raw: str) -> dict[str, str]:
    """Extract and validate safe shipping files from XML blocks."""
    matches = list(FILE_BLOCK_RE.finditer(raw))
    if not matches:
        raise ValueError("Ship Agent did not return any valid <file> blocks.")

    safe_files: dict[str, str] = {}
    for match in matches:
        rel_path, content = match.group(1), match.group(2)
        clean_path = rel_path.strip().replace("\\", "/").removeprefix("./")
        posix = PurePosixPath(clean_path)

        if (
            not clean_path
            or posix.is_absolute()
            or ".." in posix.parts
            or ":" in clean_path
        ):
            raise ValueError(f"Blocked unsafe ship path: {rel_path!r}")

        if not _is_allowed_ship_path(posix):
            raise ValueError(f"Blocked non-shipping file from Ship Agent: {rel_path!r}")

        safe_files[clean_path] = _clean_file_content(content)

    return safe_files


def _format_files(files: dict[str, str]) -> str:
    """Format project files as XML blocks for release packaging."""
    if not files:
        return "(No project files found.)"
    return "\n\n".join(
        f'<file path="{path}">\n{content}</file>'
        for path, content in sorted(files.items())
    )


def run(
    scope_md: str,
    stack_md: str,
    plan_md: str,
    project_files: dict[str, str],
    model: str = MODEL,
) -> dict[str, str]:
    """Generate release README and GitHub Actions CI for the verified project."""
    user_prompt = (
        f"### SCOPE.md\n{scope_md}\n\n"
        f"### STACK.md\n{stack_md}\n\n"
        f"### PLAN.md\n{plan_md}\n\n"
        f"### VERIFIED PROJECT FILES\n{_format_files(project_files)}"
    )
    raw = ask_llm(
        system_prompt=SYSTEM_PROMPT,
        user_prompt=user_prompt,
        model=model,
    )
    return _parse_ship_blocks(raw)
