"""Unit tests for Theme, Chrome, media objects, Slide/Container IR, and validation."""

import struct
import zlib
from pathlib import Path

import pytest

from plumette import Background, Deck, Image, Slide, Svg, Theme
from plumette.model import BulletListBlock, ColumnSplit, CompareSplit, NumberedListBlock, RowSplit


def _make_png() -> bytes:
    """Create a valid 1x1 RGB white PNG using only stdlib."""
    def _chunk(tag: bytes, data: bytes) -> bytes:
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    ihdr = struct.pack(">IIBBBBB", 1, 1, 8, 2, 0, 0, 0)
    raw = b"\x00\xff\xff\xff"
    return b"\x89PNG\r\n\x1a\n" + _chunk(b"IHDR", ihdr) + _chunk(b"IDAT", zlib.compress(raw)) + _chunk(b"IEND", b"")


_TINY_PNG = _make_png()


def test_default_theme_is_flat_white_calibri_16_9() -> None:
    t = Theme()
    assert t.width_in == pytest.approx(13.333)
    assert t.height_in == pytest.approx(7.5)
    assert t.background == Background(color="#FFFFFF", image=None, fit="cover")
    assert t.body_font == "Calibri"
    assert t.title_font == "Calibri Light"
    assert t.autofit is True


def test_theme_with_overrides() -> None:
    t = Theme().with_(aspect="4:3", font="Arial", background="#F4F4F4")
    assert (t.width_in, t.height_in) == (10.0, 7.5)
    assert t.body_font == "Arial"
    assert t.title_font == "Arial"
    assert t.background.color == "#F4F4F4"


def test_typed_media_objects(tmp_path: Path) -> None:
    svg_obj = Svg('<svg xmlns="http://www.w3.org/2000/svg" width="10" height="10"></svg>')
    assert svg_obj.extension() == ".svg"
    assert b"<svg" in svg_obj.read_bytes()

    with pytest.raises(ValueError):
        Svg("not actually svg markup")

    img_mem = Image.from_bytes(_TINY_PNG)
    assert img_mem.fmt == "png"
    assert img_mem.extension() == ".png"

    png_file = tmp_path / "pic.png"
    png_file.write_bytes(_TINY_PNG)
    img_disk = Image.from_file(png_file)
    assert img_disk.validate_exists() is None
    assert img_disk.read_bytes() == _TINY_PNG

    with pytest.raises(ValueError):
        Image.from_file("vector.svg")


def test_standalone_slide_and_composable_splits() -> None:
    deck = Deck(aspect="16:9", footer="CS101", slide_numbers=True)
    slide = Slide("Steps")
    slide.paragraph("Intro sentence.")
    left, right = slide.split(30)
    left.numbered(["Step 1", "Step 2"])
    top_r, bot_r = right.rows(40, 60)
    top_r.heading("Diagram")
    bot_r.svg(Svg('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 10 10"></svg>'))
    deck.add(slide)

    assert len(deck.slides) == 1
    assert isinstance(slide.blocks[1], ColumnSplit)
    col_split = slide.blocks[1]
    assert col_split.ratios == pytest.approx((0.30, 0.70))
    assert isinstance(col_split.columns[0].blocks[0], NumberedListBlock)
    assert isinstance(col_split.columns[1].blocks[0], RowSplit)

    snap = deck.to_dict()
    assert snap["chrome"]["footer"] == "CS101"
    assert snap["chrome"]["slide_numbers"] is True
    assert len(snap["slides"]) == 1


def test_list_normalization_nested_structures() -> None:
    s = Slide("Nested")
    s.bullets(
        [
            ("Parent", ["Child A", ("Child B", ["Grandchild"])]),
            "- Plain dashed item",
            "  Indented child",
        ]
    )
    blk = s.blocks[0]
    assert isinstance(blk, BulletListBlock)
    assert [(it.text, it.level) for it in blk.items] == [
        ("Parent", 0),
        ("Child A", 1),
        ("Child B", 1),
        ("Grandchild", 2),
        ("Plain dashed item", 0),
        ("Indented child", 1),
    ]


def test_compare_split_default_top_valign() -> None:
    s = Slide()
    left, right = s.compare()
    assert isinstance(s.blocks[0], CompareSplit)
    assert s.blocks[0].arrow is True
    assert s.blocks[0].valign == "top"
    left.text("Before")
    right.text("After")


def test_validation_calibrated_to_lecture_slides() -> None:
    deck = Deck()
    s = deck.add_slide("Normal Lecture Title")
    # 28-word full sentence bullet (like 07-01 / 07-02) should produce ZERO warnings
    s.bullets(
        [
            (
                "In object-oriented programming systems, persistent data objects correspond to "
                "records stored in a relational database through a clean mapping layer."
            )
        ]
    )
    assert deck.check() == []

    # Missing asset triggers an error; long title & bloated bullet trigger warnings
    s2 = deck.add_slide("A" * 90)
    s2.bullets([" ".join(["word"] * 50)])
    s2.image("does_not_exist.png")
    issues = deck.check()
    codes = {i.code for i in issues}
    assert {"LONG_TITLE", "LONG_BULLET", "MISSING_ASSET"} <= codes


def test_default_readability_thresholds_are_calibrated_to_lecture_slides() -> None:
    within = Deck()
    s_items = within.add_slide("Five Items")
    s_items.bullets(["item"] * 5)
    s_bullet = within.add_slide("Short Bullet")
    s_bullet.bullets([" ".join(["word"] * 35)])
    s_para = within.add_slide("Short Paragraph")
    s_para.paragraph(" ".join(["word"] * 60))
    s_code = within.add_slide("Short Code")
    s_code.code("\n".join(f"x_{i} = {i}" for i in range(15)), lang="python")
    s_words = within.add_slide("Within Word Budget")
    s_words.paragraph(" ".join(["word"] * 55))
    s_words.paragraph(" ".join(["word"] * 55))  # 110 words total
    assert within.check() == []

    over = Deck()
    o_items = over.add_slide("Too Many Items")
    o_items.bullets(["item"] * 6)
    o_bullet = over.add_slide("Long Bullet")
    o_bullet.bullets([" ".join(["word"] * 36)])
    o_para = over.add_slide("Long Paragraph")
    o_para.paragraph(" ".join(["word"] * 61))
    o_code = over.add_slide("Long Code")
    o_code.code("\n".join(f"x_{i} = {i}" for i in range(16)), lang="python")
    o_words = over.add_slide("Over Word Budget")
    o_words.paragraph(" ".join(["word"] * 56))
    o_words.paragraph(" ".join(["word"] * 55))  # 111 words total

    issues = over.check()
    assert all(i.severity == "warning" for i in issues)
    by_slide: dict[int, set[str]] = {}
    for issue in issues:
        by_slide.setdefault(issue.slide_index, set()).add(issue.code)
    assert by_slide == {
        1: {"TOO_MANY_ITEMS"},
        2: {"LONG_BULLET"},
        3: {"LONG_PARAGRAPH"},
        4: {"LONG_CODE"},
        5: {"TOO_MANY_WORDS"},
    }


def test_extended_readability_warnings_are_non_blocking() -> None:
    deck = Deck()

    # Slide with >110 total words across normal-length bullets
    s1 = deck.add_slide("Dense Slide")
    s1.bullets([" ".join(["word"] * 28) for _ in range(6)])  # 168 words

    # Slide with >15 lines of code and >5 columns / >7 rows table
    s2 = deck.add_slide("Big Code & Table")
    s2.code("\n".join(f"x_{i} = {i}" for i in range(24)), lang="python")
    s2.table(
        headers=["C1", "C2", "C3", "C4", "C5", "C6"],
        rows=[["a", "b", "c", "d", "e", "f"] for _ in range(8)],
    )

    issues = deck.check()
    codes = {i.code for i in issues}
    assert {"TOO_MANY_WORDS", "LONG_CODE", "LARGE_TABLE"} <= codes
    assert all(i.severity == "warning" for i in issues)
