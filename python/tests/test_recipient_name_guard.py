"""The generator refuses a recipient name that the receipt stub's ` - ` separator would cut short.

The DANFE receipt stub prints ``DESTINATARIO: <name> - <address>`` and the extraction rule reads the
name up to the first ` - ` (docs/DANFE-MAPPING.md). A drawn name that itself contains the separator,
ends with ` -` or starts with `- ` (the separator then starts inside the name) would make the
ground truth disagree with that rule, so both spec builders raise instead of redrawing (Phase 2
WR-02, DEBT-05, D-04). The negative inputs are synthetic (DECISIONS D-14).
"""

from __future__ import annotations

import json
import xml.etree.ElementTree as ET
from pathlib import Path

import pytest

from carimbo_datagen import spec
from carimbo_datagen.dataset_spec import build_dataset_spec
from carimbo_datagen.quota import plan_cases

_REPO_ROOT = Path(__file__).resolve().parents[2]
_NS = {"n": "http://www.portalfiscal.inf.br/nfe"}
_SEPARATOR = " - "
# U+2013 between spaces: the stub rule does not split on it, so the guard accepts it.
EN_DASH = chr(0x2013)


@pytest.mark.parametrize("directory", ["skeleton", "dataset"])
def test_no_committed_recipient_name_contains_the_stub_separator(directory: str) -> None:
    root = _REPO_ROOT / "data" / directory
    manifest = json.loads((root / "manifest.json").read_text(encoding="utf-8"))
    xml_files = sorted(root.glob("*.xml"))
    assert len(xml_files) == len(manifest["cases"])
    for path in xml_files:
        node = ET.fromstring(path.read_bytes()).find(".//n:dest/n:xNome", _NS)
        assert node is not None and node.text, f"{path.name}: dest/xNome missing"
        assert _SEPARATOR not in node.text, f"{path.name}: recipient name {node.text!r}"


@pytest.mark.parametrize(
    "name",
    ["ACME - COMERCIO LTDA", "ANA - SILVA SINTETICA", " - ", "ACME -", "-", "- ACME"],
)
def test_the_guard_refuses_the_separator_and_names_the_case(name: str) -> None:
    with pytest.raises(ValueError, match="case-x"):
        spec.ensure_recipient_name("case-x", name)


@pytest.mark.parametrize(
    "name",
    [
        "SANTA-RITA COMERCIO LTDA",
        "ACME -COMERCIO LTDA",
        "ACME- COMERCIO LTDA",
        "",
        "-ACME",
        f"ACME {EN_DASH} COMERCIO LTDA",
    ],
)
def test_the_guard_accepts_names_without_the_separator(name: str) -> None:
    spec.ensure_recipient_name("case-x", name)


def test_build_case_spec_refuses_a_drawn_recipient_name_with_the_separator(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(spec, "_person_name", lambda fake: "ACME - COMERCIO LTDA")
    with pytest.raises(ValueError, match="case-003"):
        spec.build_case_spec(spec.MASTER_SEED, "case-003")


def test_build_dataset_spec_refuses_a_drawn_recipient_name_with_the_separator(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # A CPF recipient draws its name from _person_name; the base carries neither text-shaping
    # trait, so the drawn name is the last one written.
    base = next(
        plan
        for plan in plan_cases().bases
        if "cpf_recipient" in plan.traits
        and "long_text" not in plan.traits
        and "confusable" not in plan.traits
    )
    monkeypatch.setattr(spec, "_person_name", lambda fake: "ACME - COMERCIO LTDA")
    with pytest.raises(ValueError, match=base.case_id):
        build_dataset_spec(spec.MASTER_SEED, base)
