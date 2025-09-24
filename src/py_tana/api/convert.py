# python
from __future__ import annotations

from pathlib import Path
from typing import Optional, List

import typer

from py_tana.utils.supertag_generator import generate_supertag_from_ts

app = typer.Typer(help="Generate Python SuperTag classes from Tana TypeScript definitions.")


@app.command("generate")
def generate_cmd(
        ts_paths: List[Path] = typer.Argument(
            ...,
            exists=True,
            readable=True,
            file_okay=True,
            dir_okay=False,
            resolve_path=True,
            help="Path(s) to TypeScript supertag file(s).",
        ),
        out_dir: Optional[Path] = typer.Option(
            None,
            "--out-dir",
            "-o",
            exists=False,
            file_okay=False,
            dir_okay=True,
            writable=True,
            resolve_path=True,
            help="Output directory for generated .py files (defaults to each TS file's directory).",
        ),
        validate_types: bool = typer.Option(
            True,
            "--validate/--no-validate",
            help="Interactively validate inferred field types (requires 'questionary').",
        ),
):
    """
    Generate Python SuperTag subclass files from one or more TypeScript files.
    """
    any_error = False
    for ts in ts_paths:
        try:
            result_path = generate_supertag_from_ts(
                ts_path=str(ts),
                out_dir=str(out_dir) if out_dir else None,
                validate_types=validate_types,
            )
            typer.echo(f"Wrote: {result_path}")
        except Exception as e:  # noqa: BLE001
            any_error = True
            typer.echo(f"Error processing {ts}: {e}", err=True)
    raise typer.Exit(code=1 if any_error else 0)


def main() -> None:
    app()


if __name__ == "__main__":
    main()