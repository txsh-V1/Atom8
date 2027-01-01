# Atom8

**7 Specialist Agents + 1 Armored Overseer.**

Atom8 is a modular, CLI-driven autonomous engineering pipeline built in Python. Give it a one-line project idea, and it chains stateless specialist agents to scope the MVP, pick a `$0` stack, blueprint atomic tasks, audit the plan before writing code, scaffold a path-jailed workspace, build task-by-task, run hostile QA with an auto-repair loop, and package the finished project for release.

## Pipeline Architecture

```text
Idea ──► 1. Scope (SCOPE.md) ──► [CEO Edit Pause]
     ──► 2. Research (STACK.md)
     ──► 3. Blueprint (PLAN.md)
     ──► 8. Armored Overseer [Gate 1 Audit + CEO Sign-off]
     ──► 4. Scaffold (XML Skeleton in jailed workspace/project/)
     ──► 5. Build (Checkbox-by-checkbox loop with crash-proof resume)
     ──► 6. Hostile QA (Adversarial pytest + isolated ruff + Repair Mode)
     ──► 7. Ship (README.md + GitHub Actions CI)
```

### Key Guardrails
* **Stateless & Headless Agents:** Every agent lives in `src/atom8/agents/` with zero direct filesystem access or terminal prints—making the engine easy to wire into any CLI or TUI.
* **Path-Traversal Jail:** All generated files are strictly validated against `workspace/project/` (`..`, absolute paths, and drive-letter escapes are blocked).
* **XML File Blocks:** Code generation uses `<file path="...">` blocks instead of JSON to avoid newline and quote-escaping corruption.
* **Anti-Cheat QA Loop:** During Repair Mode, the Build Agent is explicitly blocked from editing `tests/`, forcing real application fixes until `ruff` and `pytest` pass.

## Tech Stack
* **CLI & UI:** Python 3.12+, `uv`, Typer, Rich
* **Verification:** Ruff, Pytest
* **LLM Routing:** OpenAI-compatible NVIDIA NIM API
  * Reasoning / Coding / QA: `nvidia/nemotron-3.5-super-vl-120b-a12b`
  * Fast Scaffolding / Shipping: `nvidia/nemotron-3.5-lightning-30b-a3b`

## Quick Start

1. **Clone the repository:**
   ```bash
   git clone [https://github.com/](https://github.com/)txsh-V1/Atom8.git
   cd Atom8
   ```

2. **Install dependencies with `uv`:**
   ```bash
   uv sync
   ```

3. **Configure your API key:**
   Copy `.env.example` to `.env` and add your NVIDIA NIM API key.

4. **Check agent readiness:**
   ```bash
   uv run atom8 status
   ```

## Commands

| Command | Description |
| :--- | :--- |
| `uv run atom8 new "<idea>"` | Run the full 7-stage pipeline from a one-line idea |
| `uv run atom8 build` | Resume or re-run Stage 5 (Build Loop) on an existing workspace |
| `uv run atom8 qa` | Run Stage 6 (Hostile QA + Auto-Fix Loop) on `workspace/project/` |
| `uv run atom8 ship` | Run Stage 7 (Generate `README.md` and CI workflow) |
| `uv run atom8 status` | Display pipeline stages and agent states |
| `uv run atom8 version` | Print current Atom8 version |

## Roadmap (v0.2+)
* Interactive CEO Control Loop (`[y / r / e / n]`) for AI-assisted `SCOPE.md` revisions
* Cross-model Armored Overseer (independent model family auditing)
* Live documentation retrieval during Stage 2 Research
* Split-screen Terminal HUD built with Textual

## License
MIT — see [LICENSE](LICENSE).