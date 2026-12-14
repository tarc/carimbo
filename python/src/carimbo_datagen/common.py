"""What the skeleton CLI and the dataset build share, kept light on purpose.

This module has no CLI code and must never import the scan stack (pypdfium2, zxing-cpp,
reportlab) or a module that loads it (``quota``, ``scan``, ``dataset``, ``dataset_spec``), so that
``carimbo-datagen build`` and ``check`` stay free of it (python/tests/test_datagen_imports.py). It
imports only the standard library, ``danfe`` and ``spec``.

It holds:

- the constants both manifests are written with: ``DATASET_SEED``, ``MANIFEST_NAME``,
  ``PYTHON_MAJOR_MINOR`` and the generator package lists ``GENERATOR_PACKAGES`` (the skeleton's six)
  and ``SCAN_PACKAGES`` (the five more the dataset's twins load);
- the file helpers ``file_sha256``, ``write_atomic`` and ``render_pdf_atomic``;
- ``expected_block``, the ground truth of a case computed from its spec, and
  ``compare_directories``, the byte comparison behind both ``check`` commands.
"""

from __future__ import annotations

import hashlib
import os
from pathlib import Path
from typing import Any

from carimbo_datagen.danfe import render_danfe
from carimbo_datagen.spec import CaseSpec

# The master seed of dataset-001. It lives here, not in quota.py, so the CLI can name the dataset
# commands' default without loading the scan stack (D-01).
DATASET_SEED = 20261022
MANIFEST_NAME = "manifest.json"
PYTHON_MAJOR_MINOR = "3.12"
# The packages whose versions the skeleton manifest records.
GENERATOR_PACKAGES = (
    "carimbo",
    "brazilfiscalreport",
    "fpdf2",
    "python-barcode",
    "faker",
    "lxml",
)
# The packages the dataset's image-only twins add; its manifest records these after the six above.
SCAN_PACKAGES = (
    "pillow",
    "numpy",
    "reportlab",
    "pypdfium2",
    "zxing-cpp",
)


def file_sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write_atomic(path: Path, data: bytes) -> None:
    """Write via a temporary sibling then ``os.replace``, so no half-written file is ever left."""
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_bytes(data)
    os.replace(tmp, path)


def render_pdf_atomic(xml: bytes, pdf_path: Path) -> int:
    tmp = pdf_path.with_name(pdf_path.name + ".tmp")
    pages = render_danfe(xml, tmp)
    os.replace(tmp, pdf_path)
    return pages


def expected_block(spec: CaseSpec) -> dict[str, Any]:
    """What the extraction of this case must contain, computed from the spec alone.

    Never derived by reading the XML back: tests compare an independent XML reader against it.
    """
    return {
        "item_count": len(spec.items),
        "installment_count": len(spec.installments),
        "invoice_total": f"{spec.invoice_total:.2f}",
        "issuer_cnpj": spec.issuer.tax_id,
        "recipient_tax_id": spec.recipient.tax_id,
        "recipient_tax_id_kind": spec.recipient_tax_id_kind,
        "regime": spec.regime,
    }


def compare_directories(fresh_dir: Path, directory: Path) -> list[str]:
    """One line per file that is missing, extra or byte-different, in sorted name order."""
    fresh = {path.name: path for path in fresh_dir.iterdir() if path.is_file()}
    committed = (
        {path.name: path for path in directory.iterdir() if path.is_file()}
        if directory.is_dir()
        else {}
    )
    differing: list[str] = []
    for name in sorted(fresh.keys() | committed.keys()):
        if name not in committed:
            differing.append(f"{directory / name}: missing from the committed directory")
        elif name not in fresh:
            differing.append(f"{directory / name}: not produced by a regeneration")
        elif fresh[name].read_bytes() != committed[name].read_bytes():
            differing.append(f"{directory / name}: bytes differ from a regeneration")
    return differing
