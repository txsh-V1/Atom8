from pathlib import Path

import typer
from rich.console import Console
from rich.markdown import Markdown
from rich.panel import Panel
from rich.table import Table

from atom8 import overseer
from atom8.agents import blueprint, research, scaffold, scope

app = typer.Typer(help="Atom8: 7 specialist agents + 1 Armored Overseer.")
console = Console()

PIPELINE = [
    ("1", "Scope", "SCOPE.md", "READY"),
    ("2", "Research", "STACK.md", "READY"),
    ("3", "Blueprint", "PLAN.md + AGENTS.md", "READY"),
    ("4", "Scaffold", "Repo + uv + Commit #1", "READY"),
    ("5", "Build", "Task-by-task MVP", "READY"),
    ("6", "Hostile QA", "pytest + ruff", "READY"),
    ("7", "Ship", "README + CI + v1.0.0", "READY"),
    ("8", "Armored Overseer", "Stateless Gatekeeper", "ARMED"),
]


@app.command()
def status() -> None:
    """Display the Atom8 pipeline and agent readiness."""
    console.print(
        Panel.fit(
            "[bold cyan]ATOM8[/bold cyan] [dim]v0.1.0[/dim]\n"
            "[white]7 Specialist Agents + 1 Armored Overseer[/white]",
            border_style="cyan",
        )
    )

    table = Table(show_header=True, header_style="bold magenta")
    table.add_column("#", style="dim", width=3)
    table.add_column("Agent", style="bold white")
    table.add_column("Artifact / Role", style="cyan")
    table.add_column("State", justify="right")

    for num, name, role, state in PIPELINE:
        badge = (
            "[bold green]ARMED[/bold green]"
            if state == "ARMED"
            else "[yellow]READY[/yellow]"
        )
        table.add_row(num, name, role, badge)

    console.print(table)


@app.command()
def new(idea: str, out_dir: str = "workspace") -> None:
    """Start a new Atom8 project from a one-line idea."""
    console.print(
        f"[bold cyan]Atom8[/bold cyan] locked target: [bold white]{idea}[/bold white]"
    )

    target_dir = Path(out_dir)
    target_dir.mkdir(parents=True, exist_ok=True)

    # Stage 1: Scope
    with console.status(
        "[bold cyan]Stage 1: Scope Agent is locking the MVP...[/bold cyan]"
    ):
        scope_md = scope.run(idea)

    scope_file = target_dir / "SCOPE.md"
    scope_file.write_text(scope_md, encoding="utf-8")
    console.print(Panel(Markdown(scope_md), title="SCOPE.md", border_style="green"))
    typer.confirm("Edit workspace/SCOPE.md if needed. Ready for Stage 2?", abort=True)
    final_scope = scope_file.read_text(encoding="utf-8")

    # Stage 2: Research
    with console.status(
        "[bold cyan]Stage 2: Research Agent is picking the $0 stack...[/bold cyan]"
    ):
        stack_md = research.run(final_scope)

    stack_file = target_dir / "STACK.md"
    stack_file.write_text(stack_md, encoding="utf-8")
    console.print(Panel(Markdown(stack_md), title="STACK.md", border_style="cyan"))

    # Stage 3: Blueprint
    with console.status(
        "[bold cyan]Stage 3: Blueprint Agent is drawing the build plan...[/bold cyan]"
    ):
        plan_md = blueprint.run(final_scope, stack_md)

    plan_file = target_dir / "PLAN.md"
    plan_file.write_text(plan_md, encoding="utf-8")
    console.print(Panel(Markdown(plan_md), title="PLAN.md", border_style="magenta"))

    # Gate 1: Armored Overseer
    with console.status(
        "[bold yellow]Gate 1: Armored Overseer is auditing PLAN vs SCOPE...[/bold yellow]"
    ):
        audit = overseer.audit_gate1(final_scope, stack_md, plan_md)

    if audit.passed:
        console.print(
            Panel(
                Markdown(audit.ai_review),
                title="Gate 1: Armored Overseer [PASS]",
                border_style="bold green",
            )
        )
    else:
        report = audit.ai_review
        if audit.deterministic_issues:
            bullets = "\n".join(f"- {item}" for item in audit.deterministic_issues)
            report = f"**Deterministic Check Failures:**\n{bullets}\n\n{report}"
        console.print(
            Panel(
                Markdown(report),
                title="Gate 1: Armored Overseer [FAIL]",
                border_style="bold red",
            )
        )
        console.print("[bold red]Build blocked by Armored Overseer.[/bold red]")
        raise typer.Exit(code=1)

    console.print(
        f"[bold green]Saved pipeline docs to:[/bold green] {target_dir.resolve()}"
    )
    typer.confirm("CEO Gate: Approve blueprint and lock for build?", abort=True)
    console.print(
        "[bold cyan]Blueprint LOCKED. Starting Stage 4 (Scaffold)...[/bold cyan]"
    )

    # Stage 4: Scaffold
    with console.status(
        "[bold cyan]Stage 4: Scaffold Agent is building the project skeleton...[/bold cyan]"
    ):
        scaffold_files = scaffold.run(final_scope, stack_md, plan_md)

    project_dir = target_dir / "project"
    project_dir.mkdir(parents=True, exist_ok=True)
    project_root = project_dir.resolve()

    created_paths: list[str] = []
    for rel_path, content in scaffold_files.items():
        dest = (project_dir / rel_path).resolve()
        if not dest.is_relative_to(project_root):
            raise ValueError(f"Blocked path escape: {rel_path}")
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(content, encoding="utf-8")
        created_paths.append(rel_path)

    file_list = "\n".join(f"- `{path}`" for path in created_paths)
    console.print(
        Panel(
            Markdown(file_list),
            title="Stage 4: Scaffold Created",
            border_style="blue",
        )
    )
    console.print(f"[bold green]Project skeleton ready at:[/bold green] {project_root}")


@app.command()
def version() -> None:
    """Display the current version of Atom8."""
    console.print("[bold cyan]Atom8[/bold cyan] [dim]v0.1.0[/dim]")
