# Typer-based CLI with a 'scrape' subcommand
from pathlib import Path
from typing import Optional
import typer
from rich import print
from mercurycart.orchestrator.runner import run_scrape

# no_args_is_help: show help if no args are passed
app = typer.Typer(add_completion=False, no_args_is_help=True)

@app.command(help="Run a scrape job and optionally save to CSV/Parquet.")
def scrape(
    source: str = typer.Option(..., "--source", help="market: ebay"),
    q: str = typer.Option(..., "--q", help="search query"),
    limit: int = typer.Option(30, "--limit", help="max items to collect"),
    out: Optional[Path] = typer.Option(None, "--out", help="path ending with .csv or .parquet"),
):
    items = run_scrape(source=source, query=q, limit=limit)
    print(f"[bold green]Collected[/] {len(items)} items from [bold]{source}[/].")
    if out:
        if out.suffix.lower() == ".csv":
            from mercurycart.storage.csv import save_csv
            save_csv(items, out)
        elif out.suffix.lower() == ".parquet":
            from mercurycart.storage.parquet import save_parquet
            save_parquet(items, out)
        else:
            print("[yellow]Unknown output format; use .csv or .parquet[/]")
            raise typer.Exit(code=2)
        print(f"Saved -> {out}")

if __name__ == "__main__":
    app()