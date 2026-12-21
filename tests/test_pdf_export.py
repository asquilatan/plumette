"""End-to-end PDF and PNG compilation tests verified with PyMuPDF."""

import struct
import zlib
from pathlib import Path

import pymupdf
import pytest

from plumette import Deck, Image, PlumetteValidationError, Slide, Svg


def _make_png() -> bytes:
    """Create a valid 1x1 RGB white PNG using only stdlib."""
    def _chunk(tag: bytes, data: bytes) -> bytes:
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    ihdr = struct.pack(">IIBBBBB", 1, 1, 8, 2, 0, 0, 0)
    raw = b"\x00\xff\xff\xff"
    return b"\x89PNG\r\n\x1a\n" + _chunk(b"IHDR", ihdr) + _chunk(b"IDAT", zlib.compress(raw)) + _chunk(b"IEND", b"")


_TINY_PNG = _make_png()

_MINI_SVG = (
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 120 60">'
    '<rect x="5" y="5" width="110" height="50" rx="6" fill="#D8E8F8" stroke="#2B579A"/>'
    '<text x="60" y="35" text-anchor="middle" font-size="14">Box</text>'
    "</svg>"
)


def test_full_deck_pdf_and_png_export(tmp_path: Path) -> None:
    logo = Svg(_MINI_SVG)
    deck = Deck(
        aspect="16:9",
        font="Calibri",
        background="#FFFFFF",
        footer="Lecture 07",
        slide_numbers=True,
        number_format="{current} / {total}",
        logo=logo,
    )

    # 1. Cover (chrome auto-hidden)
    deck.add_cover("Persistence Programming", subtitle="JDBC & JPA")

    # 2. Section divider (chrome auto-hidden)
    deck.add_section("Part 1: ORM")

    # 3. Bumper (chrome auto-hidden)
    deck.add_bumper(Image.from_bytes(_TINY_PNG), caption="Brand")

    # 4. 30/70 split with 6-item numbered list + syntax-highlighted code
    s4 = Slide("Steps to persist an entity object.")
    left, right = s4.split(0.30)
    left.numbered([f"Step **{i}** with *detail* and `code_{i}`" for i in range(1, 7)])
    right.code(
        "EntityManager em = emf.createEntityManager();\nem.persist(entity);\nem.close();",
        lang="java",
        highlight_lines=[2],
        line_numbers=True,
    )
    deck.add(s4)

    # 5. Table + LaTeX math + callout + inline SVG
    s5 = deck.add_slide("Summary & Complexity")
    s5.table(
        headers=["Op", "Cost"],
        rows=[["Lookup", r"$O(\log n)$"], ["Insert", r"$O(1)$"]],
        col_widths=[60, 40],
        align=["left", "center"],
    )
    s5.math(r"\text{Rate} = \frac{N}{T_{\text{commit}}}", caption="Commit rate")
    s5.callout("Keep transactions **short** and __atomic__.", title="Rule")
    s5.svg(Svg(_MINI_SVG), max_height=1.2)

    # 6. Before/After compare + span-highlighted code
    s6 = deck.add_slide()
    before, after = s6.compare(arrow=True)
    before.code("x = 1\ny = 2", highlight_spans=["x = 1"])
    after.code("x = 10\ny = 20", highlight_lines=[1])

    out_pdf = deck.export_pdf(tmp_path / "deck.pdf")
    assert out_pdf.exists()

    doc = pymupdf.open(out_pdf)
    try:
        assert len(doc) == 6
        for page in doc:
            assert page.rect.width / 72.0 == pytest.approx(13.333, abs=0.02)
            assert page.rect.height / 72.0 == pytest.approx(7.5, abs=0.02)

        # Cover hides footer & page number
        p1_text = doc[0].get_text()
        assert "Persistence Programming" in p1_text
        assert "Lecture 07" not in p1_text

        # Content slide 4 includes footer, slide number, numbered steps, and code
        p4_text = doc[3].get_text()
        assert "Steps to persist an entity object." in p4_text
        assert "Lecture 07" in p4_text
        assert "4 / 6" in p4_text
        assert "em.persist" in p4_text

        # Content slide 5 includes table and callout
        p5_text = doc[4].get_text()
        assert "Lookup" in p5_text
        assert "Rule" in p5_text
    finally:
        doc.close()

    # PNG export
    png_paths = deck.export_images(tmp_path / "pngs", ppi=96)
    assert len(png_paths) == 6
    assert all(p.exists() and p.read_bytes().startswith(b"\x89PNG") for p in png_paths)


def test_aspect_ratio_4_3_and_background_image(tmp_path: Path) -> None:
    bg_file = tmp_path / "bg.png"
    bg_file.write_bytes(_TINY_PNG)

    deck = Deck(aspect="4:3", background=bg_file)
    deck.add_slide("Classic 4:3").paragraph("Works with custom background image.")
    pdf_bytes = deck.to_pdf_bytes()

    doc = pymupdf.open(stream=pdf_bytes, filetype="pdf")
    try:
        assert len(doc) == 1
        assert doc[0].rect.width / 72.0 == pytest.approx(10.0, abs=0.02)
        assert doc[0].rect.height / 72.0 == pytest.approx(7.5, abs=0.02)
    finally:
        doc.close()


def test_overflow_clips_to_single_page_and_strict_raises() -> None:
    deck = Deck()
    s = deck.add_slide("Way Too Much Content")
    s.bullets([f"Item {i}: " + "word " * 25 for i in range(1, 22)])

    # Non-strict still compiles cleanly to 1 clipped page (never spills onto page 2)
    pdf_bytes = deck.to_pdf_bytes(strict=False)
    doc = pymupdf.open(stream=pdf_bytes, filetype="pdf")
    try:
        assert len(doc) == 1
    finally:
        doc.close()

    # Layout check reports exact OVERFLOW issue
    issues = deck.check(layout=True)
    assert any(i.code == "OVERFLOW" and i.slide_index == 1 for i in issues)

    # Strict mode raises PlumetteValidationError
    with pytest.raises(PlumetteValidationError):
        deck.to_pdf_bytes(strict=True)


def test_missing_asset_raises_before_compile() -> None:
    deck = Deck()
    deck.add_slide("Broken Image").image("missing_figure_xyz.png")
    with pytest.raises(PlumetteValidationError):
        deck.to_pdf_bytes()


def test_autofit_shrunk_warns_without_blocking_export() -> None:
    deck = Deck()
    s = deck.add_slide("Moderately Dense Slide")
    # Fits on 1 page only after AutoFit shrinks to 0.85x (without overflowing)
    s.bullets([f"Point {i}: " + "concise explanatory detail text " * 8 for i in range(1, 6)])

    # Non-strict export succeeds cleanly despite warning
    pdf_bytes = deck.to_pdf_bytes(strict=False)
    doc = pymupdf.open(stream=pdf_bytes, filetype="pdf")
    try:
        assert len(doc) == 1
    finally:
        doc.close()

    issues = deck.check(layout=True)
    assert any(i.code == "AUTOFIT_SHRUNK" and i.severity == "warning" for i in issues)


def test_autofit_092x_does_not_trigger_shrunk_warning() -> None:
    deck = Deck()
    s = deck.add_slide("Moderately Dense Slide")
    # Fits on 1 page at the mild 0.92x AutoFit step (5 items x 22 words = 110 words)
    s.bullets([f"Point {i}: " + "concise explanatory detail text " * 5 for i in range(1, 6)])

    issues = deck.check(layout=True)
    assert not any(i.code == "AUTOFIT_SHRUNK" for i in issues)
    assert not any(i.code == "OVERFLOW" for i in issues)
