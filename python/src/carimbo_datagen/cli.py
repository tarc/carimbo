"""Command line for the seeded datasets: ``build`` writes the skeleton, ``check`` proves it current.

``dataset-build`` and ``dataset-check`` do the same for the quota-driven ``data/dataset``. They
import ``carimbo_datagen.dataset`` (and with it ``quota`` and ``scan``) only inside their own
bodies, so ``build`` and ``check`` never load pypdfium2, zxing-cpp or reportlab, which only the
dataset twins need (python/tests/test_datagen_imports.py shows it). fpdf2, which renders the DANFE
itself, loads numpy and Pillow, so no command avoids those two.

``build`` renders every case through ``build_nfe_xml`` and ``render_danfe`` and writes a manifest
of per-file SHA-256 values. ``check`` regenerates into a temporary directory and compares bytes
with the committed directory, so silent drift (a dependency bump, another interpreter) is loud
(D-07).

The manifest holds no timestamps, hostnames, absolute paths or interpreter patch versions, so it is
identical on every machine that has the pinned generator packages.
"""

from __future__ import annotations

import json
import tempfile
from collections.abc import Sequence
from importlib.metadata import version
from pathlib import Path
from typing import Annotated, Any

import typer

from carimbo_datagen.common import (
    DATASET_SEED,
    GENERATOR_PACKAGES,
    MANIFEST_NAME,
    PYTHON_MAJOR_MINOR,
    compare_directories,
    expected_block,
    file_sha256,
    render_pdf_atomic,
    write_atomic,
)
from carimbo_datagen.nfe_xml import build_nfe_xml
from carimbo_datagen.spec import CASE_IDS, MASTER_SEED, build_case_spec

DATASET = "skeleton"
DATASET_VERSION = "skeleton-002"
# The eval reference date defaults to this (D-11). It is later than every issue date, which stay
# within 2026-01-01 .. 2026-09-30, so no case trips the future-date rule.
AS_OF_DATE = "2026-10-01"
DEFAULT_DIR = Path("data/skeleton")
_TAGS = {
    "case-001": ["csosn_101", "numeric_cnpj", "simples_nacional", "single_page"],
    "case-002": [
        "freight_discount",
        "installments",
        "ipi",
        "numeric_cnpj",
        "regime_normal",
        "single_page",
    ],
    "case-003": [
        "alphanumeric_cnpj",
        "cpf_recipient",
        "many_items",
        "multi_page",
        "simples_nacional",
    ],
}

app = typer.Typer(
    no_args_is_help=True,
    add_completion=False,
    help="Seeded synthetic NF-e dataset generator: build the skeleton cases and check them.",
)


def _existing_cases(manifest_path: Path, header: dict[str, Any]) -> list[dict[str, Any]]:
    """The cases of an existing manifest a subset build must keep, or refuse (``ValueError``)."""
    try:
        existing = json.loads(manifest_path.read_text(encoding="utf-8"))
    except ValueError as error:
        raise ValueError(f"{manifest_path} is not valid JSON: {error}") from error
    cases = existing.get("cases") if isinstance(existing, dict) else None
    if not isinstance(cases, list) or not all(
        isinstance(entry, dict) and isinstance(entry.get("case_id"), str) for entry in cases
    ):
        raise ValueError(f"{manifest_path} does not hold a list of cases with a case_id")
    for key in sorted(existing.keys() | header.keys()):
        if key != "cases" and existing.get(key) != header.get(key):
            raise ValueError(
                f"{manifest_path} differs from this build in {key!r}; run build without --case "
                "to rebuild every case"
            )
    return cases


def build_dataset(seed: int, out_dir: Path, case_ids: Sequence[str]) -> dict[str, Any]:
    """Write each case's XML+PDF pair and ``manifest.json`` to ``out_dir``; return the manifest.

    A subset of the cases is merged into the manifest already in ``out_dir``, so the other cases
    stay listed; a manifest with another header or a malformed case list is refused before any
    write. The full set replaces the manifest.
    """
    selected = sorted(set(case_ids))
    for case_id in selected:
        if case_id not in _TAGS:
            raise ValueError(f"unknown case {case_id!r}; known cases: {', '.join(CASE_IDS)}")
    header: dict[str, Any] = {
        "dataset": DATASET,
        "dataset_version": DATASET_VERSION,
        "as_of_date": AS_OF_DATE,
        "master_seed": seed,
        "python": PYTHON_MAJOR_MINOR,
        "generator": {name: version(name) for name in GENERATOR_PACKAGES},
    }
    manifest_path = out_dir / MANIFEST_NAME
    kept: list[dict[str, Any]] = []
    if set(selected) != set(CASE_IDS) and manifest_path.is_file():
        kept = [
            entry
            for entry in _existing_cases(manifest_path, header)
            if entry["case_id"] not in selected
        ]
    out_dir.mkdir(parents=True, exist_ok=True)
    built: list[dict[str, Any]] = []
    for case_id in selected:
        spec = build_case_spec(seed, case_id)
        xml = build_nfe_xml(spec)
        xml_name, pdf_name = f"{case_id}.xml", f"{case_id}.pdf"
        write_atomic(out_dir / xml_name, xml)
        pages = render_pdf_atomic(xml, out_dir / pdf_name)
        built.append(
            {
                "case_id": case_id,
                "xml": xml_name,
                "xml_sha256": file_sha256(out_dir / xml_name),
                "pdf": pdf_name,
                "pdf_sha256": file_sha256(out_dir / pdf_name),
                "pages": pages,
                "tags": _TAGS[case_id],
                "expected": expected_block(spec),
            }
        )
    cases = sorted(kept + built, key=lambda entry: str(entry["case_id"]))
    manifest: dict[str, Any] = {**header, "cases": cases}
    text = json.dumps(manifest, indent=2, sort_keys=True, ensure_ascii=False) + "\n"
    write_atomic(manifest_path, text.encode("utf-8"))
    return {**header, "cases": built}


@app.command()
def build(
    seed: Annotated[int, typer.Option(help="Master seed; each case derives its own RNG.")] = (
        MASTER_SEED
    ),
    out: Annotated[Path, typer.Option(help="Output directory.")] = DEFAULT_DIR,
    case: Annotated[
        list[str] | None,
        typer.Option(help="Case id to build; repeat for several. Default: all cases."),
    ] = None,
) -> None:
    """Write the skeleton XML+PDF pairs and manifest.json from the seed."""
    try:
        manifest = build_dataset(seed, out, case or CASE_IDS)
    except ValueError as error:
        typer.echo(f"error: {error}", err=True)
        raise typer.Exit(2) from error
    for entry in manifest["cases"]:
        typer.echo(
            f"{entry['case_id']}: {entry['pages']} page(s) "
            f"xml {entry['xml_sha256'][:12]} pdf {entry['pdf_sha256'][:12]}"
        )
    typer.echo(f"wrote {len(manifest['cases'])} case(s) and {MANIFEST_NAME} to {out}")


@app.command()
def check(
    seed: Annotated[int, typer.Option(help="Master seed to regenerate with.")] = MASTER_SEED,
    directory: Annotated[
        Path, typer.Option("--dir", help="Committed directory to compare against.")
    ] = DEFAULT_DIR,
) -> None:
    """Regenerate into a temporary directory and compare every file byte for byte with --dir."""
    with tempfile.TemporaryDirectory() as tmp:
        fresh_dir = Path(tmp)
        try:
            build_dataset(seed, fresh_dir, CASE_IDS)
        except ValueError as error:
            typer.echo(f"error: {error}", err=True)
            raise typer.Exit(2) from error
        differing = compare_directories(fresh_dir, directory)
    if differing:
        for line in differing:
            typer.echo(line, err=True)
        raise typer.Exit(1)
    typer.echo(f"ok: {directory} matches a regeneration from seed {seed}")


@app.command("dataset-build")
def dataset_build(
    seed: Annotated[int, typer.Option(help="Master seed; each case derives its own RNG.")] = (
        DATASET_SEED
    ),
    out: Annotated[Path, typer.Option(help="Output directory.")] = Path("data/dataset"),
) -> None:
    """Write the quota-driven dataset (XML+PDF per case) and manifest.json from the seed."""
    from carimbo_datagen.dataset import build_dataset_files

    try:
        manifest = build_dataset_files(seed, out)
    except ValueError as error:
        typer.echo(f"error: {error}", err=True)
        raise typer.Exit(2) from error
    for entry in manifest["cases"]:
        typer.echo(
            f"{entry['case_id']}: {entry['pages']} page(s) {entry['rendering']} "
            f"xml {entry['xml_sha256'][:12]} pdf {entry['pdf_sha256'][:12]}"
        )
    typer.echo(f"wrote {len(manifest['cases'])} case(s) and {MANIFEST_NAME} to {out}")


@app.command("dataset-check")
def dataset_check(
    seed: Annotated[int, typer.Option(help="Master seed to regenerate with.")] = DATASET_SEED,
    directory: Annotated[
        Path, typer.Option("--dir", help="Committed directory to compare against.")
    ] = Path("data/dataset"),
) -> None:
    """Regenerate into a temporary directory and compare every file byte for byte with --dir."""
    from carimbo_datagen import dataset

    try:
        differing = dataset.check_dataset(seed, directory)
    except ValueError as error:
        typer.echo(f"error: {error}", err=True)
        raise typer.Exit(2) from error
    if differing:
        for line in differing:
            typer.echo(line, err=True)
        raise typer.Exit(1)
    typer.echo(f"ok: {directory} matches a regeneration from seed {seed}")
