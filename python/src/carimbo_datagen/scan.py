"""Image-only twins of a DANFE for the dataset (CONTEXT D-07 to D-09).

A twin is built by rasterizing the text DANFE with pdfium, degrading the raster, encoding grayscale
JPEG and wrapping the pages with reportlab. No text layer survives, so the twin tests reading from
pixels. Determinism holds on the pinned Linux x64 stack (CONTEXT D-13): every random draw comes from
a generator seeded by the twin's own seed text, and reportlab runs with ``invariant=1`` and a date
pinned to ``PDF_EPOCH``.
"""

from __future__ import annotations

import hashlib
import io
import os
from collections.abc import Iterator, Sequence
from contextlib import contextmanager
from typing import Any

import numpy
import pypdfium2 as pdfium
import pypdfium2.raw as pdfium_raw
import zxingcpp
from PIL import Image, ImageDraw, ImageFilter
from reportlab import rl_config
from reportlab.lib.utils import ImageReader
from reportlab.pdfgen import canvas

# The DANFE Code 128 is about 0.29 mm per module, so at 200 DPI a module is 2.3 pixels and eight of
# the 90 text DANFEs (for example nfe-0011) do not decode there, while 204, 216, 220 and 224 DPI
# decode all of them. 220 is the centre of the 216 to 224 band that decodes every text DANFE and
# every image_clean twin of the eight curve bases (plan 04-07). The decode DPI equals the scan DPI
# on purpose: a twin is read at the resolution it was scanned at, never resampled.
SCAN_DPI = 220
JPEG_QUALITY = 50
BARCODE_DECODE_DPI = 220

# 1980-01-01T00:00:00Z, the date every committed twin carries (D:19800101000000). reportlab 5.0.1
# takes the document date, and the seed of the PDF /ID, from SOURCE_DATE_EPOCH when it is set and
# from 2000-01-01 otherwise in invariant mode. SOURCE_DATE_EPOCH is therefore set to this value only
# while a twin is written (UAT G-04-2: the devenv shell exports 315532800, the GitHub runner sets
# nothing).
PDF_EPOCH = 315532800

# Degradation parameters per rendering and severity (CONTEXT D-08).
# rotation: degrees; blur: Gaussian sigma in pixels at SCAN_DPI; low_dpi: raster DPI embedded at the
# full page size. Blur severe was 2.4 until UAT G-04-1 (2026-10-29), where a careful reader misread
# the item-table digits of nfe-0095 at 220 DPI; the user chose 1.8 on native-resolution previews
# (CONTEXT D-08: severe is hard but still readable). The evidence and the rejected values are in
# docs/DECISIONS.md D-41; the measured blur mild and blur severe slices of the published runs are in
# D-70.
DEGRADATION: dict[str, dict[str, float]] = {
    "rotation": {"mild": 1.0, "severe": 3.5},
    "blur": {"mild": 1.2, "severe": 1.8},
    "low_dpi": {"mild": 110, "severe": 72},
}

# barcode_damaged: pale vertical bands drawn over the located Code 128, in the barcode box's height.
BARCODE_DAMAGE: dict[str, float] = {
    "bands": 3,
    "band_width_fraction": 0.08,
    "gray_min": 215,
    "gray_max": 245,
}

# The order is the twin numbering order used by the dataset builder.
RENDERINGS: tuple[tuple[str, str | None], ...] = (
    ("image_clean", None),
    ("rotation", "mild"),
    ("rotation", "severe"),
    ("blur", "mild"),
    ("blur", "severe"),
    ("low_dpi", "mild"),
    ("low_dpi", "severe"),
    ("barcode_damaged", None),
)


def _rng(seed_text: str) -> numpy.random.Generator:
    """A generator that depends only on ``seed_text``, never on module state."""
    digest = hashlib.sha256(seed_text.encode("utf-8")).digest()
    return numpy.random.default_rng(int.from_bytes(digest[:8], "big"))


def rasterize(pdf: bytes, dpi: int) -> list[Image.Image]:
    """Render every page with pdfium at ``dpi`` and convert to grayscale."""
    document = pdfium.PdfDocument(pdf)
    try:
        # pypdfium2 types scale as int but documents a float (DPI / 72).
        return [
            page.render(scale=dpi / 72).to_pil().convert("L")  # pyright: ignore[reportArgumentType]
            for page in document
        ]
    finally:
        document.close()


def page_sizes(pdf: bytes) -> list[tuple[float, float]]:
    """Each page's (width, height) in points."""
    document = pdfium.PdfDocument(pdf)
    try:
        return [page.get_size() for page in document]
    finally:
        document.close()


@contextmanager
def _pinned_pdf_state() -> Iterator[None]:
    """Pin ``SOURCE_DATE_EPOCH`` to ``PDF_EPOCH`` and reportlab's ``useA85`` to 0 for the block.

    The caller's values of both are restored on a normal exit and on an exception. The generator
    runs in a single thread: the pin rewrites process-global state and is not thread-safe, and there
    is no lock.
    """
    previous_epoch = os.environ.get("SOURCE_DATE_EPOCH")
    previous_a85 = rl_config.useA85
    os.environ["SOURCE_DATE_EPOCH"] = str(PDF_EPOCH)
    rl_config.useA85 = 0  # the default wraps the JPEG in ASCII85 (+25%)
    try:
        yield
    finally:
        rl_config.useA85 = previous_a85
        if previous_epoch is None:
            os.environ.pop("SOURCE_DATE_EPOCH", None)
        else:
            os.environ["SOURCE_DATE_EPOCH"] = previous_epoch


def write_image_only_pdf(
    pages: Sequence[Image.Image],
    sizes: Sequence[tuple[float, float]],
    quality: int = JPEG_QUALITY,
) -> bytes:
    """Wrap ``pages`` (mode ``L``) as full-page grayscale JPEG images in one reportlab PDF."""
    buffer = io.BytesIO()
    with _pinned_pdf_state():
        pdf = canvas.Canvas(buffer, pagesize=sizes[0], invariant=1, pageCompression=0)
        for page, (width, height) in zip(pages, sizes, strict=True):
            pdf.setPageSize((width, height))
            jpeg = io.BytesIO()
            page.save(jpeg, "JPEG", quality=quality, optimize=True)
            jpeg.seek(0)
            pdf.drawImage(ImageReader(jpeg), 0, 0, width=width, height=height)
            pdf.showPage()
        pdf.save()
    return buffer.getvalue()


def _rotate(
    pages: list[Image.Image], degrees: float, rng: numpy.random.Generator
) -> list[Image.Image]:
    sign = 1.0 if rng.integers(0, 2) == 0 else -1.0
    return [
        page.rotate(sign * degrees, resample=Image.Resampling.BICUBIC, expand=False, fillcolor=255)
        for page in pages
    ]


def _blur(pages: list[Image.Image], sigma: float) -> list[Image.Image]:
    return [page.filter(ImageFilter.GaussianBlur(sigma)) for page in pages]


def _barcode_box(page: Image.Image, access_key: str) -> tuple[int, int, int, int] | None:
    """Bounding box (left, top, right, bottom) of the Code 128 equal to ``access_key``, if any."""
    for result in zxingcpp.read_barcodes(page):
        if result.text != access_key or result.format != zxingcpp.BarcodeFormat.Code128:
            continue
        position = result.position
        corners = (
            position.top_left,
            position.top_right,
            position.bottom_left,
            position.bottom_right,
        )
        xs = [corner.x for corner in corners]
        ys = [corner.y for corner in corners]
        return min(xs), min(ys), max(xs), max(ys)
    return None


def _damage_barcode(
    pages: list[Image.Image], access_key: str, rng: numpy.random.Generator
) -> list[Image.Image]:
    """Draw pale bands across the barcode on page 1 only; the printed digits stay untouched."""
    box = _barcode_box(pages[0], access_key)
    if box is None:
        raise ValueError("no Code 128 equal to the access key on page 1")
    left, top, right, bottom = box
    band_width = max(1, round((right - left) * BARCODE_DAMAGE["band_width_fraction"]))
    gray_min, gray_max = int(BARCODE_DAMAGE["gray_min"]), int(BARCODE_DAMAGE["gray_max"])
    damaged = pages[0].copy()
    draw = ImageDraw.Draw(damaged)
    for _ in range(int(BARCODE_DAMAGE["bands"])):
        x = int(rng.integers(left, max(left + 1, right - band_width)))
        gray = int(rng.integers(gray_min, gray_max + 1))
        draw.rectangle((x, top, x + band_width, bottom), fill=gray)
    return [damaged, *pages[1:]]


def render_twin(
    base_pdf: bytes,
    rendering: str,
    severity: str | None,
    *,
    seed_text: str,
    access_key: str,
) -> bytes:
    """Return the image-only twin of ``base_pdf`` for one rendering and severity."""
    if (rendering, severity) not in RENDERINGS:
        raise ValueError(f"unknown rendering: {rendering!r} with severity {severity!r}")
    rng = _rng(seed_text)
    sizes = page_sizes(base_pdf)
    if rendering == "low_dpi" and severity is not None:
        pages = rasterize(base_pdf, round(DEGRADATION["low_dpi"][severity]))
    else:
        pages = rasterize(base_pdf, SCAN_DPI)
        if rendering == "rotation" and severity is not None:
            pages = _rotate(pages, DEGRADATION["rotation"][severity], rng)
        elif rendering == "blur" and severity is not None:
            pages = _blur(pages, DEGRADATION["blur"][severity])
        elif rendering == "barcode_damaged":
            pages = _damage_barcode(pages, access_key, rng)
    twin = write_image_only_pdf(pages, sizes)
    if rendering == "barcode_damaged" and barcode_readable(twin, access_key):
        raise ValueError("barcode_damaged twin still decodes")
    return twin


def is_image_only(pdf: bytes) -> bool:
    """True when no page has a pdfium text object or any extractable text character."""
    document = pdfium.PdfDocument(pdf)
    try:
        for page in document:
            # PdfObject sets ``type`` dynamically, so pyright cannot see it.
            kinds = [obj.type for obj in page.get_objects()]  # pyright: ignore[reportAttributeAccessIssue]
            if pdfium_raw.FPDF_PAGEOBJ_TEXT in kinds:
                return False
            if page.get_textpage().get_text_range():
                return False
        return True
    finally:
        document.close()


def barcode_readable(pdf: bytes, access_key: str, dpi: int = BARCODE_DECODE_DPI) -> bool:
    """True when zxing-cpp reads a Code 128 equal to ``access_key`` on page 1 at ``dpi``."""
    document = pdfium.PdfDocument(pdf)
    try:
        # pypdfium2 types scale as int but documents a float (DPI / 72).
        image = document[0].render(scale=dpi / 72).to_pil()  # pyright: ignore[reportArgumentType]
    finally:
        document.close()
    return any(
        result.text == access_key and result.format == zxingcpp.BarcodeFormat.Code128
        for result in zxingcpp.read_barcodes(image)
    )


def scan_parameters() -> dict[str, Any]:
    """The frozen degradation parameters, as the manifest's ``generator.scan`` object."""
    return {
        "scan_dpi": SCAN_DPI,
        "jpeg_quality": JPEG_QUALITY,
        "barcode_decode_dpi": BARCODE_DECODE_DPI,
        "degradation": DEGRADATION,
        "barcode_damage": BARCODE_DAMAGE,
    }
