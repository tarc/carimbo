"""D-05 / D-06: every graded field of a text-layer DANFE is printed as the ground truth says.

For each case of ``data/dataset/manifest.json`` with rendering ``text``, the expected value of every
graded Invoice field comes from ``carimbo_evals.ground_truth.invoice_from_xml`` (the graded truth
itself) and is checked as the DANFE prints it, through the pure function ``printed_problems``:

* header fields (number, series, issue date, operation nature, issuer, recipient, access key) next
  to their own label line or inside their own block, in the print forms the renderer uses (the
  number as ``NNN.NNN.NNN``, the date as ``dd/mm/yyyy``, the CNPJ and CPF masks);
* each of the 11 totals on the line right after its own label inside the CÁLCULO DO IMPOSTO block,
  in printed order;
* each item on its own printed row: the item region of every page must equal, in XML order, the
  concatenation of the expected rows, and every row must start a line;
* every installment, in order, as the exact tail of the FATURA / DUPLICATAS region, starting a line.

Both sides are NFC-normalized, and amounts are formatted from the XML ``Decimal`` with Decimal
arithmetic only (thousands ".", decimal ","), independently of the renderer's float-based
formatting (RESEARCH Pitfall 8). Whitespace inside an item row is ignored: a value is proven as a
character sequence in column order, and rows are delimited by line starts. Negative tests feed
doctored page lines to the same function and show it names the field when a value is dropped or
truncated (D-08). No case is excluded, skipped or expected to fail (D-07).
"""

from __future__ import annotations

import json
import re
import unicodedata
from collections.abc import Callable
from decimal import Decimal
from functools import cache
from pathlib import Path
from typing import Any

import pypdfium2 as pdfium
import pytest

from carimbo_evals.ground_truth import invoice_from_xml

DATASET = Path(__file__).resolve().parents[2] / "data" / "dataset"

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


def _collapse(text: str) -> str:
    """NFC-normalize and collapse every whitespace run to one space."""
    return " ".join(unicodedata.normalize("NFC", text).split())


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


@cache
def _invoice(case_id: str) -> dict[str, Any]:
    """The graded truth of one case; shared, so never edited."""
    return invoice_from_xml(DATASET / _TEXT_CASES[case_id]["xml"])


def _find(lines: list[str], label: str, start: int = 0) -> int:
    """The index of the first line equal to ``label`` at or after ``start``, or -1."""
    return next((at for at in range(max(start, 0), len(lines)) if lines[at] == label), -1)


def _date(iso: str) -> str:
    year, month, day = iso.split("-")
    return f"{day}/{month}/{year}"


def _cnpj(digits: str) -> str:
    return f"{digits[:2]}.{digits[2:5]}.{digits[5:8]}/{digits[8:12]}-{digits[12:]}"


def _cpf(digits: str) -> str:
    return f"{digits[:3]}.{digits[3:6]}.{digits[6:9]}-{digits[9:]}"


def _number(value: int) -> str:
    digits = f"{value:09d}"
    return ".".join(digits[at : at + 3] for at in range(0, len(digits), 3))


# ---------------------------------------------------------------------------------------------
# header fields

_RECIPIENT_HEADING = "DESTINATÁRIO / REMETENTE"
_IE_LABEL = "INSCRIÇÃO ESTADUAL"
_IE_HOUR = "HORA DE ENTRADA / SAÍDA"


def _issuer_block(lines: list[str]) -> range:
    """The issuer block of page 1: after the first ``SÉRIE`` line, up to the ``DANFE`` line."""
    series = next((at for at, line in enumerate(lines) if line.startswith("SÉRIE")), -1)
    danfe = _find(lines, "DANFE", series + 1)
    if series < 0 or danfe < 0:
        return range(0)
    return range(series + 1, danfe)


def _graded_strings(invoice: dict[str, Any]) -> list[tuple[str, str, str]]:
    """One entry per graded header field path: (path, anchor, expected printed value).

    The anchor is the label line the value is printed next to, or the block it is printed in. A
    null recipient IE is expected as the empty string.
    """
    issuer, recipient = invoice["issuer"], invoice["recipient"]
    tax_id = recipient["tax_id"]
    mask = _cnpj(tax_id) if recipient["tax_id_kind"] == "cnpj" else _cpf(tax_id)
    return [
        ("number", "Nº", _number(invoice["number"])),
        ("series", "SÉRIE", str(invoice["series"])),
        ("issue_date", "DATA DA EMISSÃO", _date(invoice["issue_date"])),
        ("operation_nature", "NATUREZA DA OPERAÇÃO", _collapse(invoice["operation_nature"])),
        ("issuer.cnpj", "INSCRIÇÃO ESTADUAL DO SUBST. TRIB CNPJ / CPF", _cnpj(issuer["cnpj"])),
        ("issuer.ie", _IE_LABEL, _collapse(issuer["ie"])),
        ("issuer.uf", "issuer block", issuer["uf"]),
        ("issuer.name", "RECEBEMOS DE", _collapse(issuer["name"])),
        ("recipient.tax_id", "CNPJ / CPF", mask),
        ("recipient.ie", _IE_LABEL, _collapse(recipient["ie"] or "")),
        ("recipient.uf", "FONE / FAX UF", recipient["uf"]),
        ("recipient.name", "DESTINATARIO:", _collapse(recipient["name"])),
        ("access_key", "CHAVE DE ACESSO", invoice["access_key"]),
    ]


def _is_line_after(lines: list[str], anchor: str, expected: str, start: int = 0) -> bool:
    at = _find(lines, anchor, start)
    return at >= 0 and at + 1 < len(lines) and lines[at + 1] == expected


def _recipient_ie_printed(lines: list[str], expected: str) -> bool:
    """The IE between its two labels on three lines; one label line when the IE is null."""
    heading = _find(lines, _RECIPIENT_HEADING)
    if heading < 0:
        return False
    single = f"{_IE_LABEL} {_IE_HOUR}"
    at = next(
        (at for at in range(heading, len(lines)) if lines[at] in {_IE_LABEL, single}),
        -1,
    )
    if at < 0:
        return False
    if not expected:
        return lines[at] == single
    return lines[at : at + 3] == [_IE_LABEL, expected, _IE_HOUR]


def _is_header_value_printed(path: str, anchor: str, expected: str, lines: list[str]) -> bool:
    page = strip("".join(lines))
    match path:
        case "number":
            return f"{anchor}{expected}" in lines and f"{anchor} {expected}" in lines
        case "series":
            return lines.count(f"{anchor} {expected}") >= 2
        case "access_key":
            at = _find(lines, anchor)
            return at >= 0 and at + 1 < len(lines) and strip(lines[at + 1]) == expected
        case "issuer.ie":
            return _is_line_after(lines, anchor, expected)
        case "issuer.uf":
            return any(lines[at].endswith(f" - {expected}") for at in _issuer_block(lines))
        case "issuer.name":
            block = strip("".join(lines[at] for at in _issuer_block(lines)))
            return strip(expected) in block and strip(f"RECEBEMOSDE{expected}OSPRODUTOS") in page
        case "recipient.tax_id":
            heading = _find(lines, _RECIPIENT_HEADING)
            return heading >= 0 and _is_line_after(lines, anchor, expected, heading)
        case "recipient.ie":
            return _recipient_ie_printed(lines, expected)
        case "recipient.name":
            return strip(f"{anchor}{expected}-") in page
        case _:
            return _is_line_after(lines, anchor, expected)


def _header_problems(invoice: dict[str, Any], pages: list[list[str]]) -> list[str]:
    lines = pages[0]
    return [
        f"{path}: {expected!r} is not printed as the DANFE prints it (anchor {anchor!r})"
        for path, anchor, expected in _graded_strings(invoice)
        if not _is_header_value_printed(path, anchor, expected, lines)
    ]


# ---------------------------------------------------------------------------------------------
# totals

_TOTALS_HEADING = "CÁLCULO DO IMPOSTO"
_TOTALS_END = "TRANSPORTADOR"

# Printed order of the CÁLCULO DO IMPOSTO block; None is VALOR APROX. TRIBUTOS (not graded). The
# labels are the ones of python/tests/test_danfe_labels.py, copied rather than imported across test
# modules.
_TOTALS_PRINTED: list[tuple[str | None, str]] = [
    ("icms_base", "BASE DE CÁLCULO DO ICMS"),
    ("icms_amount", "VALOR DO ICMS"),
    ("icms_st_base", "BASE DE CÁLCULO DO ICMS ST"),
    ("icms_st_amount", "VALOR DO ICMS ST"),
    (None, "VALOR APROX. TRIBUTOS"),
    ("products_total", "VALOR TOTAL DOS PRODUTOS"),
    ("freight", "VALOR DO FRETE"),
    ("insurance", "VALOR DO SEGURO"),
    ("discount", "DESCONTO"),
    ("other_expenses", "OUTRAS DESPESAS ACESSÓRIAS"),
    ("ipi_amount", "VALOR DO IPI"),
    ("invoice_total", "VALOR TOTAL DA NOTA"),
]
_AMOUNT = re.compile(r"-?\d{1,3}(?:\.\d{3})*,\d{2}")


def _totals_problems(invoice: dict[str, Any], pages: list[list[str]]) -> list[str]:
    """Each label of the totals block is followed by its own amount, in printed order."""
    block: list[str] | None = None
    for lines in pages:
        start = _find(lines, _TOTALS_HEADING)
        if start < 0:
            continue
        end = next(
            (at for at in range(start + 1, len(lines)) if lines[at].startswith(_TOTALS_END)), -1
        )
        if end < 0:
            return [f"totals: no {_TOTALS_END} line after {_TOTALS_HEADING}"]
        block = lines[start + 1 : end]
        break
    if block is None:
        return [f"totals: no page prints {_TOTALS_HEADING}"]
    position = 0
    for field, label in _TOTALS_PRINTED:
        path = f"totals.{field or 'approx_taxes'}"
        if block[position : position + 1] != [label]:
            return [f"{path}: label {label!r} is not printed here, next: {block[position:][:1]!r}"]
        amount = block[position + 1] if position + 1 < len(block) else ""
        if field is None:
            printed = _AMOUNT.fullmatch(amount) is not None
            expected = "an amount"
        else:
            expected = pt_br(Decimal(invoice["totals"][field]), 2)
            printed = amount == expected
        if not printed:
            return [f"{path}: expected {expected!r} after {label!r}, the DANFE prints {amount!r}"]
        position += 2
    if position != len(block):
        return [f"totals: text follows the last label: {block[position]!r}"]
    return []


# ---------------------------------------------------------------------------------------------
# items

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


def _item_row(item: dict[str, Any]) -> str:
    return " ".join(text for _, text in _item_columns(item))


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


# ---------------------------------------------------------------------------------------------
# installments


def _installment_problems(invoice: dict[str, Any], pages: list[list[str]]) -> list[str]:
    """Prove the installments as the exact ordered tail of the FATURA / DUPLICATAS region.

    The stripped region must end with the concatenation of the expected triples, and that
    concatenation must start at a line start, so a renderer that prefixes characters to a number, a
    date or an amount (``0001`` for ``001``) does not pass as a substring match. Nothing is asserted
    when there are no installments.
    """
    installments = invoice["installments"]
    if not installments:
        return []
    lines: list[str] | None = None
    for page in pages:
        start = _find(page, "FATURA / DUPLICATAS")
        if start >= 0:
            end = _find(page, _TOTALS_HEADING, start)
            lines = [strip(line) for line in page[start + 1 : len(page) if end < 0 else end]]
            break
    if lines is None:
        return ["installments: no page prints FATURA / DUPLICATAS"]
    starts: set[int] = set()
    offset = 0
    for line in lines:
        starts.add(offset)
        offset += len(line)
    printed = "".join(lines)
    triples = [
        strip(
            f"{installment['number']} {_date(installment['due_date'])} "
            f"{pt_br(Decimal(installment['amount']), 2)}"
        )
        for installment in installments
    ]
    expected = "".join(triples)
    if printed.endswith(expected) and len(printed) - len(expected) in starts:
        return []
    # Name the first triple that is not printed in order; when every one is found in order, the
    # departure is extra text before, between or after the triples, or a first triple that does not
    # start its line.
    cursor = 0
    for position, triple in enumerate(triples):
        found = printed.find(triple, cursor)
        if found < 0:
            return [f"installments[{position}]: {triple!r} is not printed in order"]
        cursor = found + len(triple)
    return [
        "installments[0]: the printed installments are not the exact tail of the "
        "FATURA / DUPLICATAS region"
    ]


def printed_problems(invoice: dict[str, Any], pages: list[list[str]]) -> list[str]:
    """Every way the printed ``pages`` depart from the graded ``invoice``; empty when none.

    Pure: no file, no PDF library. Each problem starts with its field path (``issuer.cnpj``,
    ``totals.icms_amount``, ``items[3].unit_price``, ``installments[1]``).
    """
    return [
        *_header_problems(invoice, pages),
        *_totals_problems(invoice, pages),
        *_item_problems(invoice, pages),
        *_installment_problems(invoice, pages),
    ]


def test_the_manifest_has_ninety_text_layer_cases() -> None:
    assert len(_TEXT_CASES) == 90


@pytest.mark.parametrize("case_id", sorted(_TEXT_CASES))
def test_every_graded_string_is_printed_exactly_as_the_xml_says(case_id: str) -> None:
    problems = printed_problems(_invoice(case_id), _pages(case_id))
    assert problems == [], f"{case_id}: " + "; ".join(problems)


# ---------------------------------------------------------------------------------------------
# negative tests (D-08): the same pure function, fed doctored page lines

# A mutation edits a copy of the pages and returns the field path a problem must name.
type Pages = list[list[str]]
type Mutation = Callable[[dict[str, Any], Pages], str]

_HEADER_CASE = "nfe-0001"


def _truncate_after(path: str, label: str, after: str | None = None) -> Mutation:
    """Truncate the printed value on the line after ``label`` (searched after ``after``)."""

    def mutate(invoice: dict[str, Any], pages: Pages) -> str:
        lines = pages[0]
        at = lines.index(label, 0 if after is None else lines.index(after))
        lines[at + 1] = lines[at + 1][:-1]
        return path

    return mutate


def _truncate_number(invoice: dict[str, Any], pages: Pages) -> str:
    lines = pages[0]
    at = lines.index(f"Nº {_number(invoice['number'])}")
    lines[at] = lines[at][:-1]
    return "number"


def _truncate_series(invoice: dict[str, Any], pages: Pages) -> str:
    lines = pages[0]
    printed = [at for at, line in enumerate(lines) if line == f"SÉRIE {invoice['series']}"]
    assert len(printed) == 2
    lines[printed[1]] = lines[printed[1]][:-1]
    return "series"


def _truncate_issuer_uf(invoice: dict[str, Any], pages: Pages) -> str:
    lines = pages[0]
    at = next(
        at for at in _issuer_block(lines) if lines[at].endswith(f" - {invoice['issuer']['uf']}")
    )
    lines[at] = lines[at][:-1]
    return "issuer.uf"


def _drop_issuer_name_head(invoice: dict[str, Any], pages: Pages) -> str:
    lines = pages[0]
    block = _issuer_block(lines)
    lines[block.start] = lines[block.start][1:]
    joined = strip("".join(lines[at] for at in block))
    assert strip(invoice["issuer"]["name"]) not in joined, "the mutation missed a wrapped name"
    return "issuer.name"


def _drop_recipient_name_head(invoice: dict[str, Any], pages: Pages) -> str:
    lines = pages[0]
    name = invoice["recipient"]["name"]
    at = next(at for at, line in enumerate(lines) if f"DESTINATARIO: {name[0]}" in line)
    lines[at] = lines[at].replace(f"DESTINATARIO: {name[0]}", "DESTINATARIO: ", 1)
    assert strip(f"DESTINATARIO:{name}-") not in strip("".join(lines)), "the mutation missed"
    return "recipient.name"


def _drop_recipient_tax_id(invoice: dict[str, Any], pages: Pages) -> str:
    lines = pages[0]
    at = lines.index("CNPJ / CPF", lines.index(_RECIPIENT_HEADING))
    del lines[at + 1]
    return "recipient.tax_id"


def _drop_icms_amount(invoice: dict[str, Any], pages: Pages) -> str:
    lines = pages[0]
    del lines[lines.index("VALOR DO ICMS") + 1]
    return "totals.icms_amount"


def _case_where(description: str, wanted: Callable[[dict[str, Any]], bool]) -> str:
    """The first text case whose graded truth satisfies ``wanted``; fails when there is none."""
    for case_id in sorted(_TEXT_CASES):
        if wanted(_invoice(case_id)):
            return case_id
    raise AssertionError(f"no text-layer case has {description}")


def _two_installments_case() -> str:
    return _case_where("two installments", lambda invoice: len(invoice["installments"]) >= 2)


def _null_recipient_ie_case() -> str:
    return _case_where("a null recipient IE", lambda invoice: invoice["recipient"]["ie"] is None)


def _drop_an_installment(invoice: dict[str, Any], pages: Pages) -> str:
    installment = invoice["installments"][1]
    amount = pt_br(Decimal(installment["amount"]), 2)
    triple = f"{installment['number']} {_date(installment['due_date'])} {amount}"
    for lines in pages:
        for at, line in enumerate(lines):
            if triple in line:
                lines[at] = _collapse(line.replace(triple, "", 1))
                return "installments[1]"
    raise AssertionError(f"{triple!r} is not printed on any page")


def _fill_the_null_recipient_ie(invoice: dict[str, Any], pages: Pages) -> str:
    lines = pages[0]
    at = lines.index(f"{_IE_LABEL} {_IE_HOUR}", lines.index(_RECIPIENT_HEADING))
    lines[at : at + 1] = [_IE_LABEL, "123456789", _IE_HOUR]
    return "recipient.ie"


def _row_line(pages: Pages, item: dict[str, Any]) -> tuple[list[str], int] | None:
    """The page lines and index of the line that prints the whole row of ``item``, if any."""
    row = _item_row(item)
    return next(
        ((lines, at) for lines in pages for at, line in enumerate(lines) if line == row), None
    )


def _single_line_item(
    pages: Pages, invoice: dict[str, Any], position: int
) -> tuple[list[str], int]:
    found = _row_line(pages, invoice["items"][position])
    assert found is not None, f"item {position} does not print on one line"
    return found


def _truncate_a_unit_price(invoice: dict[str, Any], pages: Pages) -> str:
    lines, at = _single_line_item(pages, invoice, 1)
    price = pt_br(Decimal(invoice["items"][1]["unit_price"]), 4)
    lines[at] = lines[at].replace(price, price[:-1], 1)
    return "items[1]"


def _drop_a_repeated_unit(invoice: dict[str, Any], pages: Pages) -> str:
    units = [item["unit"] for item in invoice["items"]]
    assert units.count(units[1]) > 1, "no other row prints the same unit"
    lines, at = _single_line_item(pages, invoice, 1)
    columns = [text for _, text in _item_columns(invoice["items"][1])]
    lines[at] = " ".join(columns[:5] + columns[6:])
    return "items[1]"


def _repeated_quantity_case() -> tuple[str, int]:
    """A case and the position of a one-line item whose quantity text another item prints too."""
    for case_id in sorted(_TEXT_CASES):
        invoice, pages = _invoice(case_id), _pages(case_id)
        quantities = [item["quantity"] for item in invoice["items"]]
        for position, item in enumerate(invoice["items"]):
            if quantities.count(item["quantity"]) > 1 and _row_line(pages, item) is not None:
                return case_id, position
    raise AssertionError("no text-layer case repeats a quantity on a one-line item")


def _change_a_repeated_quantity(invoice: dict[str, Any], pages: Pages) -> str:
    position = _repeated_quantity_case()[1]
    lines, at = _single_line_item(pages, invoice, position)
    quantity = pt_br(Decimal(invoice["items"][position]["quantity"]), 4)
    changed = quantity[:-1] + ("1" if quantity[-1] != "1" else "2")
    lines[at] = lines[at].replace(f" {quantity} ", f" {changed} ", 1)
    return f"items[{position}]"


def _scenario(
    case: str | Callable[[], str], mutation: Mutation
) -> Callable[[], tuple[dict[str, Any], Pages, Pages, str]]:
    def build() -> tuple[dict[str, Any], Pages, Pages, str]:
        case_id = case if isinstance(case, str) else case()
        assert case_id in _TEXT_CASES, f"{case_id} is not a text-layer case"
        invoice, original = _invoice(case_id), _pages(case_id)
        mutated = [list(lines) for lines in original]
        return invoice, original, mutated, mutation(invoice, mutated)

    return build


_NEGATIVE_CASES = [
    pytest.param(_scenario(_HEADER_CASE, mutation), id=path)
    for path, mutation in [
        ("number", _truncate_number),
        ("series", _truncate_series),
        ("issue_date", _truncate_after("issue_date", "DATA DA EMISSÃO")),
        ("operation_nature", _truncate_after("operation_nature", "NATUREZA DA OPERAÇÃO")),
        (
            "issuer.cnpj",
            _truncate_after("issuer.cnpj", "INSCRIÇÃO ESTADUAL DO SUBST. TRIB CNPJ / CPF"),
        ),
        ("issuer.ie", _truncate_after("issuer.ie", _IE_LABEL)),
        ("issuer.uf", _truncate_issuer_uf),
        ("issuer.name", _drop_issuer_name_head),
        ("recipient.tax_id", _drop_recipient_tax_id),
        (
            "recipient.ie",
            _truncate_after("recipient.ie", _IE_LABEL, after=_RECIPIENT_HEADING),
        ),
        ("recipient.uf", _truncate_after("recipient.uf", "FONE / FAX UF")),
        ("recipient.name", _drop_recipient_name_head),
        ("access_key", _truncate_after("access_key", "CHAVE DE ACESSO")),
    ]
] + [
    pytest.param(
        _scenario(_null_recipient_ie_case, _fill_the_null_recipient_ie), id="recipient.ie-null"
    ),
    pytest.param(_scenario(_HEADER_CASE, _drop_icms_amount), id="totals.icms_amount"),
    pytest.param(_scenario(_two_installments_case, _drop_an_installment), id="installments"),
    pytest.param(_scenario(_HEADER_CASE, _truncate_a_unit_price), id="items-unit_price"),
    pytest.param(_scenario(_HEADER_CASE, _drop_a_repeated_unit), id="items-unit-repeated"),
    pytest.param(
        _scenario(lambda: _repeated_quantity_case()[0], _change_a_repeated_quantity),
        id="items-quantity-repeated",
    ),
]


@pytest.mark.parametrize("scenario", _NEGATIVE_CASES)
def test_printed_problems_names_the_field_when_a_value_is_dropped_or_truncated(
    scenario: Callable[[], tuple[dict[str, Any], Pages, Pages, str]],
) -> None:
    invoice, original, mutated, path = scenario()
    assert mutated != original, "the mutation changed nothing"
    assert printed_problems(invoice, original) == []
    problems = printed_problems(invoice, mutated)
    assert any(problem.startswith((f"{path}:", f"{path}.")) for problem in problems), (
        f"no problem names {path}: {problems}"
    )


def test_the_negative_tests_cover_the_thirteen_header_paths() -> None:
    header = {path for path, _, _ in _graded_strings(_invoice(_HEADER_CASE))}
    covered = {param.id for param in _NEGATIVE_CASES}
    assert len(header) == 13
    assert header <= covered


def test_a_case_without_installments_asserts_no_installment_text() -> None:
    case_id = _case_where("no installments", lambda invoice: not invoice["installments"])
    pages = [list(lines) for lines in _pages(case_id)]
    pages[0].append("001 01/01/2030 1,00")
    assert _installment_problems(_invoice(case_id), pages) == []


def _installment_triple(installment: dict[str, Any]) -> str:
    amount = pt_br(Decimal(installment["amount"]), 2)
    return f"{installment['number']} {_date(installment['due_date'])} {amount}"


@pytest.mark.parametrize("which", [0, 1], ids=["first-number", "second-number"])
def test_an_extra_leading_character_on_an_installment_is_a_problem(which: int) -> None:
    case_id = _two_installments_case()
    invoice = _invoice(case_id)
    pages = [list(lines) for lines in _pages(case_id)]
    assert _installment_problems(invoice, pages) == []

    triple = _installment_triple(invoice["installments"][which])
    for lines in pages:
        for at, line in enumerate(lines):
            if triple in line:
                lines[at] = line.replace(triple, "0" + triple, 1)
                problems = _installment_problems(invoice, pages)
                assert len(problems) == 1
                assert problems[0].startswith("installments["), problems[0]
                return
    raise AssertionError(f"{triple!r} is not printed on any page")
