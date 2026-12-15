"""The committed inputs of the eval CLI, resolved from the repository root (D-14).

These are the schema and the case directories under ``data/``. They do not depend on the working
directory, so the CLI works from anywhere. Output and evidence roots under ``evals/`` (runs,
reports, fixtures, the gate baseline) stay relative to the working directory on purpose.
"""

from __future__ import annotations

from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[3]
SCHEMA_PATH = REPO_ROOT / "schema" / "invoice.schema.json"
SKELETON_DIR = REPO_ROOT / "data" / "skeleton"
DATASET_DIR = REPO_ROOT / "data" / "dataset"
DECISION_DIR = REPO_ROOT / "data" / "decision"
