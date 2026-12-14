"""DEBT-06 (Phase 4 WR-04): a case's ``barcode_unreadable`` tag follows its own measured flag.

A twin never inherits its base's tag: the base's decode result says nothing about the twin's pixels
(Phase 4 D-09 measures the flag per case), so the tag is set or cleared from the case's own flag.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from carimbo_datagen import dataset, dataset_spec
from carimbo_datagen.spec import MASTER_SEED, build_case_spec


def test_a_readable_twin_of_an_unreadable_base_is_not_tagged_barcode_unreadable() -> None:
    base = {"short", "st_deferral", "text_layer", "barcode_unreadable"}
    tags = dataset._with_barcode_tag(dataset._twin_tags(base, "image_clean", None), True)
    assert tags == {"short", "st_deferral", "image_only", "image_clean"}


def test_an_unreadable_twin_of_a_readable_base_is_tagged_barcode_unreadable() -> None:
    base = {"short", "text_layer"}
    tags = dataset._with_barcode_tag(dataset._twin_tags(base, "blur", "severe"), False)
    assert tags == {"short", "image_only", "blur", "severe", "barcode_unreadable"}


@pytest.mark.parametrize("flag", [True, False])
@pytest.mark.parametrize("incoming_has_tag", [True, False])
def test_entry_sets_and_clears_barcode_unreadable_from_its_own_flag(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, incoming_has_tag: bool, flag: bool
) -> None:
    (tmp_path / "case-001.xml").write_bytes(b"<x/>")
    (tmp_path / "case-001.pdf").write_bytes(b"%PDF")
    monkeypatch.setattr(dataset, "barcode_readable", lambda _pdf, _key: flag)
    incoming = {"short", "image_only"} | ({"barcode_unreadable"} if incoming_has_tag else set())

    entry = dataset._entry(
        "case-001",
        tmp_path,
        build_case_spec(MASTER_SEED, "case-001"),
        1,
        incoming,
        "dev",
        "case-001",
        "text",
        None,
    )

    assert entry["barcode_readable"] is flag
    assert ("barcode_unreadable" in entry["tags"]) is (not flag)


@pytest.mark.parametrize(
    ("item_count", "tag"),
    [
        (1, "short"),
        (8, "short"),
        (9, "medium"),
        (25, "medium"),
        (26, "many_items"),
        (80, "many_items"),
    ],
)
def test_length_tag_follows_the_quota_band_boundaries(item_count: int, tag: str) -> None:
    assert dataset._length_tag(item_count) == tag


def test_the_st_code_set_is_the_ordered_tuple_the_spec_rng_samples_from() -> None:
    assert dataset_spec.ST_CODES == ("10", "30", "51", "70")
    assert isinstance(dataset_spec.ST_CODES, tuple)
    assert not hasattr(dataset, "_ST_CODES")
