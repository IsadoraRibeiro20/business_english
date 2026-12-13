"""CLI called by Hermes. Output on stdout is JSON; diagnostics go to stderr."""

import json
import logging
import sys

import typer

from bizeng.config import Settings
from bizeng.store import Store

app = typer.Typer(help="Business English: meeting debriefs in English.", no_args_is_help=True)
log = logging.getLogger("bizeng")


@app.callback()
def _main() -> None:
    logging.basicConfig(level=logging.INFO, stream=sys.stderr, format="%(levelname)s %(message)s")


@app.command()
def debrief(
    stdin: bool = typer.Option(False, "--stdin", help="Read meeting notes from stdin"),
    text: str | None = typer.Option(None, "--text", help="Meeting notes as an argument"),
    title: str | None = typer.Option(None, "--title"),
) -> None:
    """Generate (or re-send, if already processed) the debrief of a meeting."""
    import anthropic

    from bizeng.debrief import DebriefError, generate_debrief
    from bizeng.sources.manual import ManualSource

    if stdin == (text is not None):
        raise typer.BadParameter("Use exactly one of --stdin or --text")
    raw = sys.stdin.read() if stdin else text
    settings = Settings()
    try:
        meeting = ManualSource(raw or "", title=title).latest()
    except ValueError as e:
        typer.echo(json.dumps({"error": str(e)}))
        raise typer.Exit(1) from e

    store = Store(settings.bizeng_db_path)
    try:
        result = generate_debrief(
            meeting, store=store, client=anthropic.Anthropic(),
            model=settings.anthropic_model_debrief, english_level=settings.english_level,
        )
    except DebriefError as e:
        log.error("debrief failed meeting_id=%s: %s", meeting.id, e)
        typer.echo(json.dumps({"error": str(e), "meeting_id": meeting.id}))
        raise typer.Exit(1) from e

    # Log ids/flags only, never meeting content (spec §10).
    log.info("debrief meeting_id=%s cached=%s warnings=%d",
             meeting.id, result.cached, len(result.warnings))
    typer.echo(json.dumps(
        {"cached": result.cached, "warnings": result.warnings,
         "debrief": result.debrief.model_dump()},
        ensure_ascii=False, indent=2,
    ))


@app.command()
def cost(month: str | None = typer.Option(None, help="YYYY-MM (default: current month)")) -> None:
    """Accumulated cost for the month, by provider."""
    settings = Settings()
    totals = Store(settings.bizeng_db_path).month_costs(month)
    total = sum(totals.values())
    out: dict[str, object] = {"by_provider": totals, "total_usd": round(total, 4)}
    if settings.monthly_budget_usd:
        out["budget_pct"] = round(100 * total / settings.monthly_budget_usd, 1)
    typer.echo(json.dumps(out, indent=2))


if __name__ == "__main__":
    app()
