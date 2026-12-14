"""Printed-label facts from the committed skeleton DANFEs, checked against the schema descriptions.

The prompt, the model-facing schema descriptions and docs/DANFE-MAPPING.md quote the labels the
BrazilFiscalReport 1.2.0 renderer prints. These tests read the committed PDFs and XMLs so the quotes
stay honest when the renderer or the generator changes (UAT gaps G-02-1 and G-02-2).
The totals labels are checked in printed order, each followed by its own value (D-09).
"""

from __future__ import annotations

import json
import re
import unicodedata
import xml.etree.ElementTree as ET
from decimal import Decimal
from functools import cache
from pathlib import Path
from typing import Any, cast

import pypdfium2 as pdfium
import pytest

from carimbo_datagen.danfe import render_danfe

_REPO_ROOT = Path(__file__).resolve().parents[2]
_SKELETON = _REPO_ROOT / "data" / "skeleton"
_SCHEMA_DIR = _REPO_ROOT / "schema"
_MAPPING_DOC = _REPO_ROOT / "docs" / "DANFE-MAPPING.md"
_PROMPT_CATALOG = _REPO_ROOT / "dotnet" / "src" / "Carimbo.Extraction" / "PromptCatalog.cs"
_NS = {"n": "http://www.portalfiscal.inf.br/nfe"}

_NOTICE = "NF-E EMITIDA EM AMBIENTE DE HOMOLOGACAO - SEM VALOR FISCAL"

# Totals field -> label printed in the CÁLCULO DO IMPOSTO block, the same on every skeleton case.
_TOTALS_LABELS: dict[str, str] = {
    "icms_base": "BASE DE CÁLCULO DO ICMS",
    "icms_amount": "VALOR DO ICMS",
    "icms_st_base": "BASE DE CÁLCULO DO ICMS ST",
    "icms_st_amount": "VALOR DO ICMS ST",
    "products_total": "VALOR TOTAL DOS PRODUTOS",
    "freight": "VALOR DO FRETE",
    "insurance": "VALOR DO SEGURO",
    "discount": "DESCONTO",
    "other_expenses": "OUTRAS DESPESAS ACESSÓRIAS",
    "ipi_amount": "VALOR DO IPI",
    "invoice_total": "VALOR TOTAL DA NOTA",
}

_MANIFEST = json.loads((_SKELETON / "manifest.json").read_text(encoding="utf-8"))
_CASE_IDS: list[str] = [str(case["case_id"]) for case in _MANIFEST["cases"]]
_CASES: dict[str, dict[str, Any]] = {str(case["case_id"]): case for case in _MANIFEST["cases"]}


def _collapse(text: str) -> str:
    """NFC-normalize and collapse every whitespace run to one space; the case is kept."""
    return " ".join(unicodedata.normalize("NFC", text).split())


@cache
def _page_texts(case_id: str) -> tuple[str, ...]:
    pdf = pdfium.PdfDocument(str(_SKELETON / _CASES[case_id]["pdf"]))
    try:
        return tuple(_collapse(page.get_textpage().get_text_range()) for page in pdf)
    finally:
        pdf.close()


@cache
def _xml_root(case_id: str) -> ET.Element:
    return ET.fromstring((_SKELETON / _CASES[case_id]["xml"]).read_bytes())


def _xml_text(case_id: str, path: str) -> str:
    node = _xml_root(case_id).find(path, _NS)
    assert node is not None and node.text is not None, f"{case_id}: {path} missing in the XML"
    return node.text


def _simples_header(case_id: str) -> bool:
    """CSOSN heads the items column when emit/CRT is 1 or 4."""
    return _xml_text(case_id, ".//n:emit/n:CRT") in {"1", "4"}


# One printed amount: "." thousands, "," decimals, two places.
_AMOUNT = r"-?\d{1,3}(?:\.\d{3})*,\d{2}"

# The printed order of the CÁLCULO DO IMPOSTO block; None is VALOR APROX. TRIBUTOS (not graded).
_TOTALS_ORDER: list[str | None] = [
    "icms_base",
    "icms_amount",
    "icms_st_base",
    "icms_st_amount",
    None,
    "products_total",
    "freight",
    "insurance",
    "discount",
    "other_expenses",
    "ipi_amount",
    "invoice_total",
]
_APPROX_LABEL = "VALOR APROX. TRIBUTOS"

# Totals field -> ICMSTot element of the NF-e XML.
_TOTALS_XML: dict[str, str] = {
    "icms_base": "vBC",
    "icms_amount": "vICMS",
    "icms_st_base": "vBCST",
    "icms_st_amount": "vST",
    "products_total": "vProd",
    "freight": "vFrete",
    "insurance": "vSeg",
    "discount": "vDesc",
    "other_expenses": "vOutro",
    "ipi_amount": "vIPI",
    "invoice_total": "vNF",
}


def _pt_br_amount(text: str) -> str:
    """Format an XML decimal string at two places with "." thousands and "," decimals."""
    value = Decimal(text).quantize(Decimal("0.01"))
    return f"{value:,.2f}".replace(",", "_").replace(".", ",").replace("_", ".")


def _label_pattern(label: str) -> re.Pattern[str]:
    return re.compile(re.escape(label) + " (" + _AMOUNT + ")(?: |$)")


def _totals_block(page: str) -> tuple[str | None, str]:
    """The text between the CÁLCULO DO IMPOSTO heading and TRANSPORTADOR, or a problem."""
    text = _collapse(page)
    heading = _collapse("CÁLCULO DO IMPOSTO")
    start = text.find(heading)
    if start < 0:
        return None, f"the page has no {heading} heading"
    start += len(heading)
    end = text.find("TRANSPORTADOR", start)
    if end < 0:
        return None, f"the page has no TRANSPORTADOR after {heading}"
    return text[start:end].strip(), ""


def totals_block_problems(page: str, expected: dict[str, str]) -> list[str]:
    """Walk the totals block in printed order; each label is followed by its own value (D-09).

    Each label is matched at a cursor, never searched for, so VALOR DO ICMS cannot be satisfied by
    VALOR DO ICMS ST. Returns the first problem found, or an empty list.
    """
    block, problem = _totals_block(page)
    if block is None:
        return [problem]
    pos = 0
    for field in _TOTALS_ORDER:
        label = _APPROX_LABEL if field is None else _collapse(_TOTALS_LABELS[field])
        name = "approx_taxes" if field is None else field
        found = _label_pattern(label).match(block, pos)
        if found is None:
            upcoming = block[pos : pos + 40]
            return [f"{name} ({label}) not printed at its position, next: {upcoming!r}"]
        if field is not None and found.group(1) != expected[field]:
            return [f"{name} ({label}) prints {found.group(1)}, the XML says {expected[field]}"]
        pos = found.end()
    if block[pos:].strip():
        return [f"text remains after the last totals label: {block[pos : pos + 40]!r}"]
    return []


def _expected_totals(case_id: str) -> dict[str, str]:
    return {
        field: _pt_br_amount(_xml_text(case_id, f".//n:ICMSTot/n:{element}"))
        for field, element in _TOTALS_XML.items()
    }


@pytest.mark.parametrize("case_id", _CASE_IDS)
def test_every_totals_label_is_printed(case_id: str) -> None:
    problems = totals_block_problems(_page_texts(case_id)[0], _expected_totals(case_id))
    assert problems == [], f"{case_id}: " + "; ".join(problems)


_MUTATED_FIELDS = ["icms_amount", "icms_base", "discount"]
_RENAMES = {
    "icms_amount": "VALOR DE ICMS",
    "icms_base": "BASE DE CALCULO ICMS",
    "discount": "DESCONT",
}


def _doctor(case_id: str, field: str, mutation: str, amount: str | None = None) -> str:
    """Page 1 with the first printed `label amount` of the block dropped, renamed or re-valued."""
    page = _page_texts(case_id)[0]
    heading = page.index(_collapse("CÁLCULO DO IMPOSTO"))
    label = _collapse(_TOTALS_LABELS[field])
    found = _label_pattern(label).search(page, heading)
    assert found is not None, f"{case_id}: {label} not found in the block"
    start, end = found.start(), found.end(1)
    if mutation == "drop":
        replacement = ""
    elif mutation == "rename":
        replacement = f"{_RENAMES[field]} {found.group(1)}"
    else:
        assert amount is not None and amount != found.group(1)
        replacement = f"{label} {amount}"
    return page[:start] + replacement + page[end:]


@pytest.mark.parametrize("mutation", ["drop", "rename"])
@pytest.mark.parametrize("field", _MUTATED_FIELDS)
def test_the_totals_walk_fails_when_a_label_is_dropped_or_renamed(
    field: str, mutation: str
) -> None:
    doctored = _doctor("case-001", field, mutation)
    # the ST labels stay, so the walk must not accept them in place of the plain labels
    assert _TOTALS_LABELS["icms_st_base"] in doctored
    assert _TOTALS_LABELS["icms_st_amount"] in doctored
    problems = totals_block_problems(doctored, _expected_totals("case-001"))
    assert len(problems) == 1
    assert problems[0].startswith(f"{field} ("), problems[0]


def test_the_totals_walk_checks_each_value() -> None:
    doctored = _doctor("case-001", "icms_amount", "value", amount="9.999,99")
    problems = totals_block_problems(doctored, _expected_totals("case-001"))
    assert len(problems) == 1
    assert problems[0].startswith("icms_amount ("), problems[0]
    assert "9.999,99" in problems[0]


def test_the_totals_walk_reports_a_missing_block() -> None:
    page = _page_texts("case-001")[0]
    expected = _expected_totals("case-001")
    no_heading = page.replace(_collapse("CÁLCULO DO IMPOSTO"), "CALCULO")
    no_carrier = page[: page.index("TRANSPORTADOR")]
    no_heading_message = "heading"
    no_carrier_message = "no TRANSPORTADOR after"
    cases = (
        (no_heading, no_heading_message, no_carrier_message),
        (no_carrier, no_carrier_message, no_heading_message),
    )
    for doctored, expected_message, other_message in cases:
        problems = totals_block_problems(doctored, expected)
        assert len(problems) == 1
        assert expected_message in problems[0], problems[0]
        assert other_message not in problems[0], problems[0]


def test_the_totals_walk_accepts_a_decomposed_accent() -> None:
    page = unicodedata.normalize("NFD", _page_texts("case-001")[0])
    assert totals_block_problems(page, _expected_totals("case-001")) == []


def test_the_label_table_equals_the_extract_003_prompt_pairs() -> None:
    source = _PROMPT_CATALOG.read_text(encoding="utf-8")
    literal = re.search(r'const string Extract003 = """\n(.*?)\n\s*""";', source, re.S)
    assert literal is not None, "the Extract003 raw string literal is not found in PromptCatalog.cs"
    lines = [line for line in literal.group(1).splitlines() if "- totals:" in line]
    assert len(lines) == 1, f"expected one '- totals:' line in Extract003, found {len(lines)}"
    pairs = re.findall(r"\b([a-z_]+) \(([^()]+)\)", lines[0])
    assert len(pairs) == 11, (
        f"expected 11 field (LABEL) pairs in the totals line, found {len(pairs)}"
    )
    parsed = {field: unicodedata.normalize("NFC", label) for field, label in pairs}
    table = {field: unicodedata.normalize("NFC", label) for field, label in _TOTALS_LABELS.items()}
    assert parsed == table


def test_a_production_danfe_prints_the_recipient_name_in_its_box(tmp_path: Path) -> None:
    xml = (_SKELETON / _CASES["case-001"]["xml"]).read_bytes()
    assert xml.count(b"<tpAmb>2</tpAmb>") == 2
    production = xml.replace(b"<tpAmb>2</tpAmb>", b"<tpAmb>1</tpAmb>")
    out = tmp_path / "case-001-tpamb1.pdf"
    render_danfe(production, out)
    pdf = pdfium.PdfDocument(str(out))
    try:
        page = _collapse(pdf[0].get_textpage().get_text_range())
    finally:
        pdf.close()
    recipient = _collapse(_xml_text("case-001", ".//n:dest/n:xNome"))
    assert f"NOME / RAZÃO SOCIAL {recipient}" in page
    assert _NOTICE not in page


@pytest.mark.parametrize("case_id", _CASE_IDS)
def test_the_name_box_prints_the_homologation_notice_and_the_stub_prints_the_name(
    case_id: str,
) -> None:
    assert _xml_text(case_id, ".//n:ide/n:tpAmb") == "2"
    page = _page_texts(case_id)[0]
    assert f"NOME / RAZÃO SOCIAL {_NOTICE}" in page
    assert "RECEBEMOS DE" in page
    recipient = _collapse(_xml_text(case_id, ".//n:dest/n:xNome"))
    assert f"DESTINATARIO: {recipient} - " in page
    assert " - " not in recipient


@pytest.mark.parametrize("case_id", _CASE_IDS)
def test_the_items_column_header_follows_crt(case_id: str) -> None:
    expected = "NCM/SH CSOSN CFOP" if _simples_header(case_id) else "NCM/SH CST CFOP"
    other = "NCM/SH CST CFOP" if _simples_header(case_id) else "NCM/SH CSOSN CFOP"
    pages = [text for text in _page_texts(case_id) if "DADOS DO PRODUTO / SERVIÇO" in text]
    assert pages, f"{case_id}: no page carries the products table"
    for text in pages:
        assert expected in text
        assert other not in text


def test_the_skeleton_covers_both_headers_and_both_ie_forms() -> None:
    simples = {_simples_header(case_id) for case_id in _CASE_IDS}
    assert simples == {True, False}
    isento = {_xml_text(case_id, ".//n:emit/n:IE") == "ISENTO" for case_id in _CASE_IDS}
    assert isento == {True, False}
    for case_id in _CASE_IDS:
        ie = _xml_text(case_id, ".//n:emit/n:IE")
        assert ie == "ISENTO" or ie.isdigit()


@pytest.mark.parametrize("case_id", _CASE_IDS)
def test_issuer_ie_is_printed_as_in_the_xml(case_id: str) -> None:
    page = _page_texts(case_id)[0]
    assert f"INSCRIÇÃO ESTADUAL {_xml_text(case_id, './/n:emit/n:IE')}" in page


def _definition(schema_file: str, name: str) -> dict[str, Any]:
    text = (_SCHEMA_DIR / schema_file).read_text(encoding="utf-8")
    schema = cast(dict[str, Any], json.loads(text))
    return cast(dict[str, Any], schema["$defs"][name]["properties"])


@pytest.mark.parametrize("schema_file", ["invoice.schema.json", "invoice.model.schema.json"])
def test_schema_descriptions_quote_the_printed_labels(schema_file: str) -> None:
    totals = _definition(schema_file, "Totals")
    for field, label in _TOTALS_LABELS.items():
        assert totals[field]["description"] == f"{label} with two decimals"

    cst = _definition(schema_file, "LineItem")["cst_csosn"]["description"]
    assert "column headed CST or CSOSN" in cst

    name = _definition(schema_file, "Recipient")["name"]["description"]
    assert "RECEBEMOS DE" in name
    assert "DESTINATARIO:" in name


@cache
def _mapping_rows() -> dict[str, list[str]]:
    """Mapping table rows keyed by schema path: the cells after the path, stripped."""
    rows: dict[str, list[str]] = {}
    for line in _MAPPING_DOC.read_text(encoding="utf-8").splitlines():
        if not line.startswith("| `"):
            continue
        cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
        rows[cells[0].strip("`")] = cells[1:]
    return rows


def _label_cell(path: str) -> str:
    return _mapping_rows()[path][0]


@pytest.mark.parametrize("field", list(_TOTALS_LABELS))
def test_the_mapping_doc_quotes_each_totals_label(field: str) -> None:
    cell = _label_cell(f"totals.{field}")
    if cell.endswith(")") and " (" in cell:
        # one trailing block note, for example (CÁLCULO DO IMPOSTO)
        cell = cell[: cell.rindex(" (")]
    assert cell == _TOTALS_LABELS[field]


def test_the_mapping_doc_points_the_recipient_name_at_the_receipt_stub() -> None:
    cell = _label_cell("recipient.name")
    assert "RECEBEMOS DE" in cell
    assert "DESTINATARIO:" in cell
    assert _NOTICE in cell


def test_the_mapping_doc_names_the_csosn_header() -> None:
    cell = _label_cell("items[].cst_csosn")
    assert "CSOSN" in cell
    assert "CST" in cell
