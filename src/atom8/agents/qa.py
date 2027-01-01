import re
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path, PurePosixPath

from atom8.llm import ask_llm

AGENT_NAME = "Hostile QA Agent"
MODEL = "nvidia/nemotron-3.5-super-vl-120b-a12b"

FILE_BLOCK_RE = re.compile(
    r'<file\s+path=["\']([^"\']+)["\']\s*>\r?\n?(.*?)\r?\n?</file>',
    re.DOTALL,
)

SYSTEM_PROMPT = """You are Atom8's Hostile QA Agent (Stage 6).
Your ONLY job is to write thorough, adversarial pytest tests that verify the
project strictly obeys SCOPE.md and PLAN.md—and expose real edge-case bugs.

Output ONLY XML file blocks creating pytest files inside `tests/`:
<file path="tests/test_app.py">
import subprocess
import sys
from pathlib import Path


def test_help() -> None:
    ...
</file>

Rules:
- Put ALL tests in `tests/test_*.py` using pytest and Python standard library only.
- Test happy paths AND nasty edge cases (missing/invalid directory path, empty
  directory, files without extensions, --dry-run leaving files untouched,
  subdirectories ignored in flat mode, etc.).
- ALWAYS use pytest's `tmp_path` fixture so tests NEVER pollute the repo.
- Prefer running CLI scripts via `subprocess.run([sys.executable, ...])` with
  explicit paths derived from `Path(__file__).resolve().parents[1]`.
- STRICTLY obey SCOPE.md: do NOT write tests demanding banned "Not Yet" features.
- NEVER modify application files and NEVER wrap code in markdown fences (```).
- Output ONLY <file> blocks. No greetings, explanations, or extra commentary.
"""


@dataclass
class QAReport:
    """Structured result from deterministic ruff + pytest checks."""

    ruff_ok: bool
    ruff_output: str
    pytest_ok: bool
    pytest_output: str

    @property
    def passed(self) -> bool:
        """Return True only when both linter and tests pass."""
        return self.ruff_ok and self.pytest_ok

    def failure_summary(self) -> str:
        """Build a clean error report for the Build Agent or terminal."""
        parts: list[str] = []
        if not self.ruff_ok:
            parts.append(f"### Ruff Lint Failures\n```\n{self.ruff_output}\n```")
        if not self.pytest_ok:
            parts.append(f"### Pytest Failures\n```\n{self.pytest_output}\n```")
        return "\n\n".join(parts)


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


def _parse_test_blocks(raw: str) -> dict[str, str]:
    """Extract and validate safe {tests/test_*.py: content} blocks."""
    matches = list(FILE_BLOCK_RE.finditer(raw))
    if not matches:
        raise ValueError("Hostile QA Agent did not return any <file> test blocks.")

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
            raise ValueError(f"Blocked unsafe QA path: {rel_path!r}")

        if not posix.name.startswith("test_") or not posix.name.endswith(".py"):
            raise ValueError(f"QA may only write test_*.py files, got: {rel_path!r}")

        if posix.parts[0] != "tests":
            clean_path = f"tests/{posix.name}"

        safe_files[clean_path] = _clean_file_content(content)

    return safe_files


def _format_files(files: dict[str, str]) -> str:
    """Format project files as XML blocks for QA inspection."""
    if not files:
        return "(No project files found.)"
    return "\n\n".join(
        f'<file path="{path}">\n{content}</file>'
        for path, content in sorted(files.items())
    )


def _run_cmd(cmd: list[str], cwd: Path) -> tuple[bool, str]:
    """Run a local check command safely with a hard timeout."""
    try:
        proc = subprocess.run(
            cmd,
            cwd=cwd,
            capture_output=True,
            text=True,
            timeout=30,
            check=False,
        )
    except subprocess.TimeoutExpired:
        return False, f"Command timed out after 30s: {' '.join(cmd)}"

    combined = "\n".join(
        chunk.strip() for chunk in (proc.stdout, proc.stderr) if chunk.strip()
    )
    return proc.returncode == 0, combined or "(no output)"


def run_checks(project_dir: Path) -> QAReport:
    """Run isolated ruff lint (app code) and pytest (tests/) on project_dir."""
    ruff_ok, ruff_out = _run_cmd(
        [
            sys.executable,
            "-m",
            "ruff",
            "check",
            "--isolated",
            "--exclude",
            "tests",
            ".",
        ],
        cwd=project_dir,
    )
    pytest_ok, pytest_out = _run_cmd(
        [sys.executable, "-m", "pytest", "-q", "tests"],
        cwd=project_dir,
    )
    return QAReport(
        ruff_ok=ruff_ok,
        ruff_output=ruff_out,
        pytest_ok=pytest_ok,
        pytest_output=pytest_out,
    )


def run(
    scope_md: str,
    stack_md: str,
    plan_md: str,
    project_files: dict[str, str],
    model: str = MODEL,
) -> dict[str, str]:
    """Generate adversarial pytest files for the built project."""
    user_prompt = (
        f"### SCOPE.md\n{scope_md}\n\n"
        f"### STACK.md\n{stack_md}\n\n"
        f"### PLAN.md\n{plan_md}\n\n"
        f"### PROJECT FILES TO AUDIT\n{_format_files(project_files)}"
    )
    raw = ask_llm(
        system_prompt=SYSTEM_PROMPT,
        user_prompt=user_prompt,
        model=model,
    )
    return _parse_test_blocks(raw)
