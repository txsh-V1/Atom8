import typer
from rich.console import Console
from rich.panel import Panel
from rich.table import Table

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
def new(idea: str) -> None:
    """Start a new Atom8 project from a one-line idea."""
    console.print(
        f"[bold cyan]Atom8[/bold cyan] locked target: [bold white]{idea}[/bold white]"
    )
    console.print(
        "[dim]Next up: wiring Stage 1 (Scope Agent) + NVIDIA NIM router.[/dim]"
    )


@app.command()
def version() -> None:
    """Display the current version of Atom8."""
    console.print("[bold cyan]Atom8[/bold cyan] [dim]v0.1.0[/dim]")
