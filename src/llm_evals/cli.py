"""CLI de llm-evals — construida con Typer + Rich."""

from __future__ import annotations
from pathlib import Path
from typing import Optional

import typer
from dotenv import load_dotenv
from rich.console import Console
from rich.panel import Panel
from rich.table import Table

from . import __version__
from .core.case import TestSuite
from .core.executor import Executor
from .core.persistence import get_run, list_runs, save_run
from .models import get_client

load_dotenv()

app = typer.Typer(
    name="llm-evals",
    help="Framework de evaluación estadística de LLMs.",
    no_args_is_help=True,
    add_completion=False,
)
console = Console()


def _version_callback(value: bool) -> None:
    if value:
        console.print(f"llm-evals [bold cyan]{__version__}[/bold cyan]")
        raise typer.Exit()


@app.callback()
def _main(
    version: Optional[bool] = typer.Option(
        None, "--version", "-v",
        callback=_version_callback, is_eager=True,
        help="Muestra la versión y sale.",
    ),
) -> None:
    """Framework de evaluación estadística de LLMs."""


@app.command()
def run(
    suite_path: Path = typer.Argument(..., exists=True, dir_okay=False, readable=True),
    model: str = typer.Option("claude-haiku-4-5", "--model", "-m"),
    repetitions: int = typer.Option(1, "--repetitions", "-k"),
    dry_run: bool = typer.Option(False, "--dry-run"),
    db_path: Path = typer.Option(Path("llm_evals.db"), "--db"),
    no_save: bool = typer.Option(False, "--no-save"),
) -> None:
    """Ejecuta una suite contra un modelo."""
    try:
        suite = TestSuite.from_yaml(suite_path)
    except Exception as e:
        console.print(f"[bold red]Error cargando la suite:[/bold red] {e}")
        raise typer.Exit(code=1)

    try:
        client = get_client(model)
    except Exception as e:
        console.print(f"[bold red]Error inicializando el cliente:[/bold red] {e}")
        raise typer.Exit(code=1)

    executor = Executor(client=client, repetitions=repetitions)

    if dry_run:
        estimate = executor.dry_run(suite)
        table = Table(title="Estimación de dry-run", show_header=False)
        table.add_column(style="cyan")
        table.add_column()
        table.add_row("Modelo", estimate.model)
        table.add_row("Suite", suite.name)
        table.add_row("Casos", str(len(suite.cases)))
        table.add_row("Repeticiones/caso", str(repetitions))
        table.add_row("Total llamadas", str(estimate.total_calls))
        table.add_row("Tokens input (est.)", f"{estimate.estimated_input_tokens:,}")
        table.add_row("Tokens output (est.)", f"{estimate.estimated_output_tokens:,}")
        table.add_row("[bold]Coste estimado[/bold]", f"[bold]${estimate.estimated_cost_usd:.4f}[/bold]")
        console.print(table)
        return

    console.print(Panel.fit(
        f"[bold]{suite.name}[/bold]  x  [cyan]{model}[/cyan]  x  {repetitions} reps\n"
        f"{len(suite.cases)} casos, {len(suite.cases) * repetitions} llamadas totales",
        title="Ejecutando",
        border_style="cyan",
    ))

    try:
        result = executor.run(suite)
    except Exception as e:
        console.print(f"[bold red]Error durante la corrida:[/bold red] {e}")
        raise typer.Exit(code=1)

    console.print()
    console.print(f"[bold]{result.summary()}[/bold]")

    success_ci = result.overall_success_ci()
    latency_ci = result.overall_latency_ci()

    table = Table(title="Resumen global", show_header=False)
    table.add_column(style="cyan")
    table.add_column()
    table.add_row("Tasa de éxito", success_ci.summary())
    table.add_row("Latencia media", latency_ci.summary("ms"))
    table.add_row("Coste total", f"${result.total_cost_usd:.4f}")
    console.print(table)

    per_case = Table(title="Por caso", show_lines=False)
    per_case.add_column("Caso", style="cyan")
    per_case.add_column("Aciertos", justify="right")
    per_case.add_column("Tasa", justify="right", style="magenta")
    per_case.add_column("Latencia media", justify="right")

    for cr in result.case_results:
        rate_str = cr.success_ci().summary() if cr.n > 1 else f"{cr.success_rate:.0%}"
        lat_str = cr.latency_ci().summary("ms") if cr.n > 1 else f"{cr.latencies[0]:.1f} ms"
        per_case.add_row(cr.case_id, f"{cr.successes}/{cr.n}", rate_str, lat_str)
    console.print(per_case)

    if not no_save:
        run_id = save_run(result, db_path=db_path)
        console.print(f"\nRun persistida como [bold green]#{run_id}[/bold green] en {db_path}")


@app.command("list")
def list_cmd(
    db_path: Path = typer.Option(Path("llm_evals.db"), "--db"),
    limit: int = typer.Option(20, "--limit", "-n"),
) -> None:
    """Lista las últimas corridas persistidas."""
    runs = list_runs(db_path=db_path, limit=limit)
    if not runs:
        console.print("[dim]No hay runs persistidas.[/dim]")
        return

    table = Table(title=f"Últimas {len(runs)} runs")
    table.add_column("ID", style="cyan", justify="right")
    table.add_column("Suite")
    table.add_column("Modelo", style="magenta")
    table.add_column("Reps", justify="right")
    table.add_column("Fecha", style="dim")
    for r in runs:
        table.add_row(
            str(r.id),
            r.suite_name,
            r.model,
            str(r.repetitions),
            r.started_at.strftime("%Y-%m-%d %H:%M"),
        )
    console.print(table)


@app.command()
def show(
    run_id: int = typer.Argument(..., help="ID de la run a inspeccionar."),
    db_path: Path = typer.Option(Path("llm_evals.db"), "--db"),
) -> None:
    """Muestra el detalle de una run persistida."""
    run = get_run(run_id, db_path=db_path)
    if run is None:
        console.print(f"[bold red]No existe run con id {run_id}[/bold red]")
        raise typer.Exit(code=1)

    total = len(run.executions)
    successes = sum(1 for e in run.executions if e.success)
    total_cost = sum(e.cost_usd for e in run.executions)

    table = Table(title=f"Run #{run.id}", show_header=False)
    table.add_column(style="cyan")
    table.add_column()
    table.add_row("Suite", run.suite_name)
    table.add_row("Modelo", run.model)
    table.add_row("Repeticiones", str(run.repetitions))
    table.add_row("Iniciada", run.started_at.strftime("%Y-%m-%d %H:%M:%S"))
    table.add_row("Terminada", run.finished_at.strftime("%Y-%m-%d %H:%M:%S") if run.finished_at else "-")
    table.add_row("Ejecuciones", str(total))
    table.add_row("Aciertos", f"{successes} / {total}")
    table.add_row("Coste total", f"${total_cost:.4f}")
    console.print(table)


if __name__ == "__main__":
    app()
