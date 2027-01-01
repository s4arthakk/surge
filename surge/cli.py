"""The surge command."""

from pathlib import Path
from typing import Annotated, NoReturn

import typer

from surge.scenario import Scenario, ScenarioError, load_scenario

app = typer.Typer(no_args_is_help=True, add_completion=False)


@app.callback()
def main() -> None:
    """Load-test an API and find out whether the results can be trusted."""


@app.command()
def run(
    file: Annotated[Path, typer.Argument(help="Scenario file (YAML)")],
    allow_remote: Annotated[
        bool, typer.Option("--allow-remote", help="Allow targets other than localhost")
    ] = False,
) -> None:
    """Run a scenario."""
    try:
        scenario = load_scenario(file)
    except ScenarioError as exc:
        _fail(str(exc))

    if not scenario.is_local and not allow_remote:
        _fail(
            f"{scenario.base_url} is not on this machine. Use --allow-remote if you have "
            "permission to test it."
        )

    _print_plan(scenario)
    typer.echo("\nSending requests is not built yet.")


def _print_plan(scenario: Scenario) -> None:
    typer.echo(f"{scenario.name}: {scenario.base_url}, {scenario.duration:g} seconds")

    typer.echo("\nStages")
    for stage in scenario.stages:
        action = f"hold {stage.rps:g}" if stage.rps is not None else f"ramp to {stage.ramp_to:g}"
        typer.echo(f"  {stage.duration:g}s  {action} requests per second")

    typer.echo("\nRequests")
    total = sum(request.weight for request in scenario.requests)
    for request in scenario.requests:
        share = request.weight / total
        typer.echo(f"  {share:4.0%}  {request.name}: {request.method} {request.path}")


def _fail(message: str) -> NoReturn:
    typer.echo(message, err=True)
    raise typer.Exit(code=2)
