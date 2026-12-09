"""D-05: every graded string of a text-layer DANFE is printed exactly as the ground truth says.

For each case of ``data/dataset/manifest.json`` with rendering ``text``, the XML supplies the graded
strings and the PDF the printed text. Both sides are NFC-normalized and stripped of every whitespace
character, so a wrapped line, a grouped access key or a column break does not matter, while a
truncated or reformatted string fails naming the case and the string. Amounts are formatted from the
XML ``Decimal`` with Decimal arithmetic only (thousands ".", decimal ","), independently of the
renderer's float-based formatting (RESEARCH Pitfall 8).
"""

from __future__ import annotations

import json
import unicodedata
import xml.etree.ElementTree as ET
from decimal import Decimal
from functools import cache
from pathlib import Path
from typing import Any

import pypdfium2 as pdfium
import pytest

from carimbo_evals.ground_truth import invoice_from_xml

DATASET = Path(__file__).resolve().parents[2] / "data" / "dataset"
_NS = {"n": "http://www.portalfiscal.inf.br/nfe"}

_MANIFEST: dict[str, Any] = json.loads((DATASET / "manifest.json").read_text(encoding="utf-8"))
_TEXT_CASES: dict[str, dict[str, Any]] = {
    entry["case_id"]: entry for entry in _MANIFEST["cases"] if entry["rendering"] == "text"
}


def pt_br(value: Decimal, places: int) -> str:
    """Format ``value`` at ``places`` decimals with "." thousands and "," decimal separators."""
    quantized = value.quantize(Decimal(1).scaleb(-places))
    integer, _, fraction = f"{abs(quantized):f}".partition(".")
    groups: list[str] = []
    while len(integer) > 3:
        groups.insert(0, integer[-3:])
        integer = integer[:-3]
    groups.insert(0, integer)
    sign = "-" if quantized < 0 else ""
    text = sign + ".".join(groups)
    return f"{text},{fraction}" if places else text


def strip(text: str) -> str:
    """NFC-normalize and remove every whitespace character."""
    return "".join(unicodedata.normalize("NFC", text).split())


def test_pt_br_formats_with_dot_thousands_and_comma_decimals() -> None:
    assert pt_br(Decimal("1234567.5"), 2) == "1.234.567,50"
    assert pt_br(Decimal("0.1235"), 4) == "0,1235"
    assert pt_br(Decimal("999999.9999"), 4) == "999.999,9999"
    assert pt_br(Decimal("12"), 2) == "12,00"
    assert pt_br(Decimal("1000000000.00"), 2) == "1.000.000.000,00"


def test_strip_removes_whitespace_after_nfc() -> None:
    assert (
        strip("A\N{COMBINING ACUTE ACCENT} B\r\n C\N{NO-BREAK SPACE}D")
        == "\N{LATIN CAPITAL LETTER A WITH ACUTE}BCD"
    )


@cache
def _printed(case_id: str) -> str:
    document = pdfium.PdfDocument(str(DATASET / _TEXT_CASES[case_id]["pdf"]))
    try:
        return strip("\n".join(page.get_textpage().get_text_range() for page in document))
    finally:
        document.close()


@cache
def _pages(case_id: str) -> list[list[str]]:
    """Per page, the printed lines: NFC-normalized, each whitespace run collapsed to one space.

    The result is cached and shared: a caller that edits lines copies them first.
    """
    document = pdfium.PdfDocument(str(DATASET / _TEXT_CASES[case_id]["pdf"]))
    try:
        return [
            [_collapse(line) for line in page.get_textpage().get_text_range().split("\r\n")]
            for page in document
        ]
    finally:
        document.close()


def _collapse(text: str) -> str:
    """NFC-normalize and collapse every whitespace run to one space."""
    return " ".join(unicodedata.normalize("NFC", text).split())


_ITEM_HEADER = (
    "CÓDIGO DESCRIÇÃO DOS PRODUTOS / SERVIÇOS NCM/SH {code} CFOP UN. QTD. V.UNIT. V.TOTAL "
    "BC.ICMS V.ICMS V.IPI %ICMS %IPI"
)
_ITEM_HEADERS = frozenset(_collapse(_ITEM_HEADER.format(code=code)) for code in ("CST", "CSOSN"))
_ITEMS_END = "DADOS ADICIONAIS"

# Item columns in printed order, each with its decimal places when it prints as an amount.
_ITEM_COLUMNS: tuple[tuple[str, int | None], ...] = (
    ("code", None),
    ("description", None),
    ("ncm", None),
    ("cst_csosn", None),
    ("cfop", None),
    ("unit", None),
    ("quantity", 4),
    ("unit_price", 4),
    ("total", 2),
    ("icms_base", 2),
    ("icms_amount", 2),
    ("ipi_amount", 2),
    ("icms_rate", 2),
    ("ipi_rate", 2),
)


def _item_columns(item: dict[str, Any]) -> list[tuple[str, str]]:
    """The (column, printed text) pairs of one item row, amounts formatted from the XML Decimal."""
    return [
        (name, _collapse(item[name]) if places is None else pt_br(Decimal(item[name]), places))
        for name, places in _ITEM_COLUMNS
    ]


def _item_region(pages: list[list[str]]) -> list[str] | None:
    """The item table lines: after each column header, up to the next section or the page end."""
    region: list[str] | None = None
    for lines in pages:
        for number, line in enumerate(lines):
            if line in _ITEM_HEADERS:
                region = [] if region is None else region
                end = next(
                    (at for at in range(number + 1, len(lines)) if lines[at] == _ITEMS_END),
                    len(lines),
                )
                region += lines[number + 1 : end]
                break
    return region


def _item_problems(invoice: dict[str, Any], pages: list[list[str]]) -> list[str]:
    """Prove every item on its own printed row, in XML order (D-06, RESEARCH Pattern 3).

    The stripped item region must equal the ordered concatenation of the expected rows, and every
    row must start at a line start, so a short value (a unit, a quantity) cannot be proven by the
    text of another row. Whitespace inside a row is ignored: a value is a character sequence in
    column order, rows are delimited by line starts. Returns the first problem, or an empty list.
    """
    region = _item_region(pages)
    if region is None:
        return ["items: no page prints the items column header"]
    lines = [strip(line) for line in region]
    starts: set[int] = set()
    offset = 0
    for line in lines:
        starts.add(offset)
        offset += len(line)
    printed = "".join(lines)
    cursor = 0
    for position, item in enumerate(invoice["items"]):
        if cursor not in starts:
            return [f"items[{position}]: the row does not start a printed line"]
        for name, text in _item_columns(item):
            value = strip(text)
            if not printed.startswith(value, cursor):
                found = printed[cursor : cursor + len(value) + 8]
                return [
                    f"items[{position}].{name}: expected {text!r}, the printed row reads {found!r}"
                ]
            cursor += len(value)
        if cursor not in starts and cursor != len(printed):
            return [f"items[{position}]: more text follows the row on its printed line"]
    if cursor != len(printed):
        return [f"items: text follows the last XML row: {printed[cursor:][:40]!r}"]
    return []


def printed_problems(invoice: dict[str, Any], pages: list[list[str]]) -> list[str]:
    """Every way the printed ``pages`` depart from the graded ``invoice``; empty when none.

    Pure: no file, no PDF library. Each problem names its field path.
    """
    return _item_problems(invoice, pages)


def _text(root: ET.Element, path: str) -> str:
    node = root.find(path, _NS)
    assert node is not None and node.text is not None, f"{path} missing in the XML"
    return node.text


def _graded_strings(root: ET.Element) -> list[tuple[str, str]]:
    inf = root.find(".//n:infNFe", _NS)
    assert inf is not None, "infNFe missing in the XML"
    graded = [
        ("issuer name", _text(root, ".//n:emit/n:xNome")),
        ("recipient name", _text(root, ".//n:dest/n:xNome")),
        ("natOp", _text(root, ".//n:ide/n:natOp")),
        ("invoice total", pt_br(Decimal(_text(root, ".//n:ICMSTot/n:vNF")), 2)),
        ("access key", inf.attrib["Id"].removeprefix("NFe")),
    ]
    for position, det in enumerate(root.findall(".//n:det", _NS), start=1):
        prod = det.find("n:prod", _NS)
        assert prod is not None
        label = f"item {position}"
        graded += [
            (f"{label} code", _text(prod, "n:cProd")),
            (f"{label} description", _text(prod, "n:xProd")),
            (f"{label} NCM", _text(prod, "n:NCM")),
            (f"{label} unit", _text(prod, "n:uCom")),
            (f"{label} quantity", pt_br(Decimal(_text(prod, "n:qCom")), 4)),
            (f"{label} unit price", pt_br(Decimal(_text(prod, "n:vUnCom")), 4)),
            (f"{label} total", pt_br(Decimal(_text(prod, "n:vProd")), 2)),
        ]
    return graded


def test_the_manifest_has_ninety_text_layer_cases() -> None:
    assert len(_TEXT_CASES) == 90


@pytest.mark.parametrize("case_id", sorted(_TEXT_CASES))
def test_every_graded_string_is_printed_exactly_as_the_xml_says(case_id: str) -> None:
    xml = DATASET / _TEXT_CASES[case_id]["xml"]
    problems = printed_problems(invoice_from_xml(xml), _pages(case_id))
    assert problems == [], f"{case_id}: " + "; ".join(problems)
    root = ET.parse(xml).getroot()
    printed = _printed(case_id)
    for label, value in _graded_strings(root):
        assert strip(value) in printed, f"{case_id}: {label} {value!r} is not printed in the PDF"
