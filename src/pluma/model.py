"""Pure, backend-agnostic Document Model (IR) for Pluma presentations."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Literal, Sequence

from .media import Image, MediaAsset, Svg, coerce_media
from .style import (
    DEFAULT_CHROME,
    DEFAULT_THEME,
    Background,
    BackgroundInput,
    Chrome,
    Theme,
    coerce_background,
    normalize_color,
)

SlideKind = Literal["content", "cover", "section", "bumper"]


@dataclass(frozen=True)
class ListItem:
    """A single bullet or numbered list item with nesting level (0 = top-level)."""

    text: str
    level: int = 0

    def to_dict(self) -> dict[str, Any]:
        return {"text": self.text, "level": self.level}


def _normalize_list_items(
    items: Sequence[str | dict[str, Any] | tuple[str, Sequence[Any]] | ListItem],
    base_level: int = 0,
) -> tuple[ListItem, ...]:
    result: list[ListItem] = []
    for item in items:
        if isinstance(item, ListItem):
            result.append(ListItem(text=item.text, level=min(base_level + item.level, 3)))
        elif isinstance(item, str):
            stripped = item.lstrip()
            indent_spaces = len(item) - len(stripped)
            level = base_level + (indent_spaces // 2)
            if stripped.startswith(("- ", "* ")):
                stripped = stripped[2:].strip()
            result.append(ListItem(text=stripped, level=min(level, 3)))
        elif isinstance(item, tuple) and len(item) == 2:
            text, children = item
            result.append(ListItem(text=str(text), level=min(base_level, 3)))
            result.extend(_normalize_list_items(children, base_level=base_level + 1))
        elif isinstance(item, dict):
            text = str(item.get("text", ""))
            level = int(item.get("level", base_level))
            result.append(ListItem(text=text, level=min(level, 3)))
            children = item.get("children") or []
            if children:
                result.extend(_normalize_list_items(children, base_level=level + 1))
        else:
            result.append(ListItem(text=str(item), level=min(base_level, 3)))
    return tuple(result)


def _normalize_ratios(ratios: Sequence[float]) -> tuple[float, ...]:
    if len(ratios) < 2:
        raise ValueError("A container split requires at least 2 ratios.")
    vals = [float(r) for r in ratios]
    if any(v <= 0 for v in vals):
        raise ValueError(f"All split ratios must be positive, got {ratios!r}")
    total = sum(vals)
    return tuple(v / total for v in vals)


# ---------------------------------------------------------------------------
# Leaf content blocks
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class HeadingBlock:
    text: str
    size: float | None = None
    align: str = "left"

    def to_dict(self) -> dict[str, Any]:
        return {"type": "heading", "text": self.text, "size": self.size, "align": self.align}


@dataclass(frozen=True)
class ParagraphBlock:
    text: str
    size: float | None = None
    align: str = "left"
    color: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "type": "paragraph",
            "text": self.text,
            "size": self.size,
            "align": self.align,
            "color": self.color,
        }


@dataclass(frozen=True)
class BulletListBlock:
    items: tuple[ListItem, ...]
    size: float | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "type": "bullets",
            "items": [it.to_dict() for it in self.items],
            "size": self.size,
        }


@dataclass(frozen=True)
class NumberedListBlock:
    items: tuple[ListItem, ...]
    start: int = 1
    size: float | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "type": "numbered",
            "start": self.start,
            "items": [it.to_dict() for it in self.items],
            "size": self.size,
        }


@dataclass(frozen=True)
class ImageBlock:
    media: MediaAsset
    caption: str | None = None
    border: bool = False
    fit: str = "contain"  # "contain" | "cover" | "stretch"
    max_height: float | None = None
    align: str = "center"

    def to_dict(self) -> dict[str, Any]:
        return {
            "type": "image",
            "media": self.media.to_dict(),
            "caption": self.caption,
            "border": self.border,
            "fit": self.fit,
            "max_height": self.max_height,
            "align": self.align,
        }


@dataclass(frozen=True)
class CodeBlock:
    source: str
    lang: str | None = None
    highlight_lines: tuple[int, ...] = ()
    highlight_spans: tuple[str, ...] = ()
    caption: str | None = None
    border: bool = True
    line_numbers: bool = False
    font_size: float | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "type": "code",
            "lang": self.lang,
            "lines": len(self.source.splitlines()),
            "highlight_lines": list(self.highlight_lines),
            "highlight_spans": list(self.highlight_spans),
            "caption": self.caption,
            "border": self.border,
            "line_numbers": self.line_numbers,
            "font_size": self.font_size,
        }


@dataclass(frozen=True)
class TableBlock:
    headers: tuple[str, ...]
    rows: tuple[tuple[str, ...], ...]
    col_widths: tuple[float, ...] | None = None
    align: tuple[str, ...] | None = None
    caption: str | None = None
    font_size: float | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "type": "table",
            "headers": list(self.headers),
            "rows": [list(r) for r in self.rows],
            "col_widths": list(self.col_widths) if self.col_widths else None,
            "align": list(self.align) if self.align else None,
            "caption": self.caption,
            "font_size": self.font_size,
        }


@dataclass(frozen=True)
class MathBlock:
    latex: str
    caption: str | None = None
    size: float | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "type": "math",
            "latex": self.latex,
            "caption": self.caption,
            "size": self.size,
        }


@dataclass(frozen=True)
class CalloutBlock:
    text: str
    title: str | None = None
    accent: str | None = None
    size: float | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "type": "callout",
            "title": self.title,
            "text": self.text,
            "accent": self.accent,
            "size": self.size,
        }


@dataclass(frozen=True)
class SpacerBlock:
    height_in: float = 0.25

    def to_dict(self) -> dict[str, Any]:
        return {"type": "spacer", "height_in": self.height_in}


# ---------------------------------------------------------------------------
# Composite layout containers
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class ColumnSplit:
    columns: tuple["Container", ...]
    ratios: tuple[float, ...]
    gap: float | None = None
    valign: str = "top"

    def to_dict(self) -> dict[str, Any]:
        return {
            "type": "columns",
            "ratios": list(self.ratios),
            "gap": self.gap,
            "valign": self.valign,
            "columns": [c.to_dict() for c in self.columns],
        }


@dataclass(frozen=True)
class RowSplit:
    rows: tuple["Container", ...]
    ratios: tuple[float, ...]
    gap: float | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "type": "rows",
            "ratios": list(self.ratios),
            "gap": self.gap,
            "rows": [r.to_dict() for r in self.rows],
        }


@dataclass(frozen=True)
class CompareSplit:
    left: "Container"
    right: "Container"
    arrow: bool = True
    gap: float | None = None
    valign: str = "top"

    def to_dict(self) -> dict[str, Any]:
        return {
            "type": "compare",
            "arrow": self.arrow,
            "gap": self.gap,
            "valign": self.valign,
            "left": self.left.to_dict(),
            "right": self.right.to_dict(),
        }


Block = (
    HeadingBlock
    | ParagraphBlock
    | BulletListBlock
    | NumberedListBlock
    | ImageBlock
    | CodeBlock
    | TableBlock
    | MathBlock
    | CalloutBlock
    | SpacerBlock
    | ColumnSplit
    | RowSplit
    | CompareSplit
)


class Container:
    """A vertical-flow container that stacks blocks cleanly and can be divided."""

    def __init__(self) -> None:
        self.blocks: list[Block] = []

    def heading(self, text: str, *, size: float | None = None, align: str = "left") -> "Container":
        if align not in {"left", "center", "right"}:
            raise ValueError(f"align must be 'left', 'center', or 'right', got {align!r}")
        self.blocks.append(HeadingBlock(text=str(text), size=size, align=align))
        return self

    def paragraph(
        self,
        text: str,
        *,
        size: float | None = None,
        align: str = "left",
        color: str | tuple[int, int, int] | None = None,
    ) -> "Container":
        if align not in {"left", "center", "right"}:
            raise ValueError(f"align must be 'left', 'center', or 'right', got {align!r}")
        norm_color = normalize_color(color) if color is not None else None
        self.blocks.append(
            ParagraphBlock(text=str(text), size=size, align=align, color=norm_color)
        )
        return self

    # Concise alias for paragraph
    text = paragraph

    def bullets(
        self,
        items: Sequence[str | dict[str, Any] | tuple[str, Sequence[Any]] | ListItem],
        *,
        size: float | None = None,
    ) -> "Container":
        normalized = _normalize_list_items(items)
        if normalized:
            self.blocks.append(BulletListBlock(items=normalized, size=size))
        return self

    def numbered(
        self,
        items: Sequence[str | dict[str, Any] | tuple[str, Sequence[Any]] | ListItem],
        *,
        start: int = 1,
        size: float | None = None,
    ) -> "Container":
        normalized = _normalize_list_items(items)
        if normalized:
            self.blocks.append(NumberedListBlock(items=normalized, start=start, size=size))
        return self

    def image(
        self,
        media: str | Path | Image | Svg,
        *,
        caption: str | None = None,
        border: bool = False,
        fit: str = "contain",
        max_height: float | None = None,
        align: str = "center",
    ) -> "Container":
        if fit not in {"contain", "cover", "stretch"}:
            raise ValueError(f"fit must be 'contain', 'cover', or 'stretch', got {fit!r}")
        if align not in {"left", "center", "right"}:
            raise ValueError(f"align must be 'left', 'center', or 'right', got {align!r}")
        asset = coerce_media(media)
        self.blocks.append(
            ImageBlock(
                media=asset,
                caption=caption,
                border=border,
                fit=fit,
                max_height=max_height,
                align=align,
            )
        )
        return self

    def svg(
        self,
        svg: Svg | str,
        *,
        caption: str | None = None,
        border: bool = False,
        fit: str = "contain",
        max_height: float | None = None,
        align: str = "center",
    ) -> "Container":
        """Place an Svg object (or inline SVG markup wrapped into an Svg)."""
        asset = svg if isinstance(svg, Svg) else Svg(svg)
        return self.image(
            asset,
            caption=caption,
            border=border,
            fit=fit,
            max_height=max_height,
            align=align,
        )

    def code(
        self,
        source: str,
        *,
        lang: str | None = None,
        highlight_lines: Sequence[int] | None = None,
        highlight_spans: Sequence[str] | None = None,
        caption: str | None = None,
        border: bool = True,
        line_numbers: bool = False,
        font_size: float | None = None,
    ) -> "Container":
        hl_lines = tuple(int(n) for n in (highlight_lines or ()))
        hl_spans = tuple(str(s) for s in (highlight_spans or ()) if s)
        self.blocks.append(
            CodeBlock(
                source=source.strip("\n"),
                lang=lang,
                highlight_lines=hl_lines,
                highlight_spans=hl_spans,
                caption=caption,
                border=border,
                line_numbers=line_numbers,
                font_size=font_size,
            )
        )
        return self

    def table(
        self,
        headers: Sequence[str],
        rows: Sequence[Sequence[str]],
        *,
        col_widths: Sequence[float] | None = None,
        align: Sequence[str] | None = None,
        caption: str | None = None,
        font_size: float | None = None,
    ) -> "Container":
        hdrs = tuple(str(h) for h in headers)
        if not hdrs:
            raise ValueError("Table headers cannot be empty.")
        norm_rows = tuple(tuple(str(c) for c in r) for r in rows)
        for idx, r in enumerate(norm_rows):
            if len(r) != len(hdrs):
                raise ValueError(
                    f"Table row {idx} has {len(r)} cells, expected {len(hdrs)} to match headers."
                )
        widths = _normalize_ratios(col_widths) if col_widths is not None else None
        if widths is not None and len(widths) != len(hdrs):
            raise ValueError("col_widths length must match headers length.")
        norm_align: tuple[str, ...] | None = None
        if align is not None:
            if len(align) != len(hdrs):
                raise ValueError("align length must match headers length.")
            for a in align:
                if a not in {"left", "center", "right"}:
                    raise ValueError(f"Invalid table column alignment: {a!r}")
            norm_align = tuple(align)
        self.blocks.append(
            TableBlock(
                headers=hdrs,
                rows=norm_rows,
                col_widths=widths,
                align=norm_align,
                caption=caption,
                font_size=font_size,
            )
        )
        return self

    def math(
        self,
        latex: str,
        *,
        caption: str | None = None,
        size: float | None = None,
    ) -> "Container":
        self.blocks.append(MathBlock(latex=str(latex), caption=caption, size=size))
        return self

    def callout(
        self,
        text: str,
        *,
        title: str | None = None,
        accent: str | tuple[int, int, int] | None = None,
        size: float | None = None,
    ) -> "Container":
        norm_accent = normalize_color(accent) if accent is not None else None
        self.blocks.append(
            CalloutBlock(text=str(text), title=title, accent=norm_accent, size=size)
        )
        return self

    def spacer(self, height_in: float = 0.25) -> "Container":
        if height_in <= 0:
            raise ValueError(f"spacer height_in must be positive, got {height_in}")
        self.blocks.append(SpacerBlock(height_in=float(height_in)))
        return self

    def columns(
        self,
        *ratios: float,
        gap: float | None = None,
        valign: str = "top",
    ) -> tuple["Container", ...]:
        """Divide horizontally into N sub-containers with proportional widths."""
        if valign not in {"top", "center", "bottom"}:
            raise ValueError(f"valign must be 'top', 'center', or 'bottom', got {valign!r}")
        norm = _normalize_ratios(ratios)
        cols = tuple(Container() for _ in norm)
        self.blocks.append(ColumnSplit(columns=cols, ratios=norm, gap=gap, valign=valign))
        return cols

    def split(
        self,
        left_ratio: float = 0.5,
        *,
        gap: float | None = None,
        valign: str = "top",
    ) -> tuple["Container", "Container"]:
        """Shorthand 2-column horizontal split: accepts 0.30 or 30 for a 30/70 split."""
        r = float(left_ratio)
        if 1.0 < r < 100.0:
            r = r / 100.0
        if not 0.05 <= r <= 0.95:
            raise ValueError(
                f"left_ratio must be in [0.05, 0.95] (or percentage 5..95), got {left_ratio}"
            )
        left, right = self.columns(r, 1.0 - r, gap=gap, valign=valign)
        return left, right

    def rows(
        self,
        *ratios: float,
        gap: float | None = None,
    ) -> tuple["Container", ...]:
        """Divide vertically into N stacked sub-containers."""
        norm = _normalize_ratios(ratios)
        sub_rows = tuple(Container() for _ in norm)
        self.blocks.append(RowSplit(rows=sub_rows, ratios=norm, gap=gap))
        return sub_rows

    def compare(
        self,
        *,
        gap: float | None = None,
        arrow: bool = True,
        valign: str = "top",
    ) -> tuple["Container", "Container"]:
        """Side-by-side before/after comparison layout with an optional center arrow."""
        if valign not in {"top", "center", "bottom"}:
            raise ValueError(f"valign must be 'top', 'center', or 'bottom', got {valign!r}")
        left, right = Container(), Container()
        self.blocks.append(
            CompareSplit(left=left, right=right, arrow=arrow, gap=gap, valign=valign)
        )
        return left, right

    def to_dict(self) -> dict[str, Any]:
        return {"blocks": [b.to_dict() for b in self.blocks]}


class Slide(Container):
    """A single presentation slide; behaves directly as a vertical-flow Container."""

    def __init__(
        self,
        title: str | None = None,
        *,
        subtitle: str | None = None,
        kind: SlideKind = "content",
        background: BackgroundInput = None,
        background_fit: str = "cover",
        theme: Theme | None = None,
        chrome: Chrome | None = None,
        hide_chrome: bool | None = None,
        autofit: bool | None = None,
        notes: str | None = None,
    ) -> None:
        super().__init__()
        self.title = title
        self.subtitle = subtitle
        self.kind: SlideKind = kind
        self.background: Background | None = (
            coerce_background(background, fit=background_fit)
            if background is not None
            else None
        )
        self.theme = theme
        self.chrome = chrome
        self.hide_chrome = hide_chrome
        self.autofit = autofit
        self.notes = notes

    @classmethod
    def cover(
        cls,
        title: str,
        subtitle: str | None = None,
        *,
        background: BackgroundInput = None,
        background_fit: str = "cover",
        theme: Theme | None = None,
    ) -> "Slide":
        return cls(
            title=title,
            subtitle=subtitle,
            kind="cover",
            background=background,
            background_fit=background_fit,
            theme=theme,
        )

    @classmethod
    def section(
        cls,
        title: str,
        subtitle: str | None = None,
        *,
        background: BackgroundInput = None,
        background_fit: str = "cover",
        theme: Theme | None = None,
    ) -> "Slide":
        return cls(
            title=title,
            subtitle=subtitle,
            kind="section",
            background=background,
            background_fit=background_fit,
            theme=theme,
        )

    @classmethod
    def bumper(
        cls,
        media: str | Path | Image | Svg,
        *,
        caption: str | None = None,
        background: BackgroundInput = None,
        background_fit: str = "cover",
        max_height: float | None = None,
        theme: Theme | None = None,
    ) -> "Slide":
        s = cls(
            title=None,
            kind="bumper",
            background=background,
            background_fit=background_fit,
            theme=theme,
        )
        s.image(media, caption=caption, max_height=max_height, align="center")
        return s

    def to_dict(self) -> dict[str, Any]:
        return {
            "kind": self.kind,
            "title": self.title,
            "subtitle": self.subtitle,
            "background": self.background.to_dict() if self.background else None,
            "hide_chrome": self.hide_chrome,
            "autofit": self.autofit,
            "notes": self.notes,
            "blocks": [b.to_dict() for b in self.blocks],
        }


class Deck:
    """Top-level presentation deck holding Theme, Chrome, and ordered Slides."""

    def __init__(
        self,
        *,
        aspect: str | tuple[float, float] = "16:9",
        font: str | None = None,
        title_font: str | None = None,
        code_font: str | None = None,
        background: BackgroundInput = None,
        background_fit: str = "cover",
        footer: str | None = None,
        slide_numbers: bool = False,
        number_format: str = "{current}",
        logo: str | Path | Image | Svg | None = None,
        logo_position: str = "top-right",
        autofit: bool | None = None,
        theme: Theme | None = None,
        chrome: Chrome | None = None,
        font_paths: Sequence[str | Path] | None = None,
    ) -> None:
        base_theme = theme or DEFAULT_THEME
        theme_overrides: dict[str, Any] = {}
        if title_font is not None:
            theme_overrides["title_font"] = title_font
        if code_font is not None:
            theme_overrides["code_font"] = code_font
        if autofit is not None:
            theme_overrides["autofit"] = autofit

        self.theme: Theme = base_theme.with_(
            aspect=aspect,
            font=font,
            background=background,
            background_fit=background_fit,
            **theme_overrides,
        )

        base_chrome = chrome or DEFAULT_CHROME
        chrome_overrides: dict[str, Any] = {}
        if footer is not None:
            chrome_overrides["footer"] = footer
        if slide_numbers:
            chrome_overrides["slide_numbers"] = True
        if number_format != "{current}":
            chrome_overrides["number_format"] = number_format
        if logo is not None:
            chrome_overrides["logo"] = coerce_media(logo)
        if logo_position != "top-right":
            chrome_overrides["logo_position"] = logo_position
        self.chrome: Chrome = base_chrome.with_(**chrome_overrides) if chrome_overrides else base_chrome

        self.slides: list[Slide] = []
        self.font_paths: list[Path] = [Path(p) for p in (font_paths or ())]

    def add(self, slide: Slide) -> Slide:
        """Append an existing Slide object to this deck."""
        if not isinstance(slide, Slide):
            raise TypeError(f"Deck.add expects a Slide instance, got {type(slide).__name__}")
        self.slides.append(slide)
        return slide

    def add_slide(
        self,
        title: str | None = None,
        *,
        background: BackgroundInput = None,
        background_fit: str = "cover",
        theme: Theme | None = None,
        chrome: Chrome | None = None,
        hide_chrome: bool | None = None,
        autofit: bool | None = None,
        notes: str | None = None,
    ) -> Slide:
        """Create and append a standard content slide."""
        return self.add(
            Slide(
                title=title,
                kind="content",
                background=background,
                background_fit=background_fit,
                theme=theme,
                chrome=chrome,
                hide_chrome=hide_chrome,
                autofit=autofit,
                notes=notes,
            )
        )

    def add_cover(
        self,
        title: str,
        subtitle: str | None = None,
        *,
        background: BackgroundInput = None,
        background_fit: str = "cover",
        theme: Theme | None = None,
    ) -> Slide:
        """Create and append a centered cover title slide."""
        return self.add(
            Slide.cover(
                title,
                subtitle=subtitle,
                background=background,
                background_fit=background_fit,
                theme=theme,
            )
        )

    def add_section(
        self,
        title: str,
        subtitle: str | None = None,
        *,
        background: BackgroundInput = None,
        background_fit: str = "cover",
        theme: Theme | None = None,
    ) -> Slide:
        """Create and append a centered section divider slide."""
        return self.add(
            Slide.section(
                title,
                subtitle=subtitle,
                background=background,
                background_fit=background_fit,
                theme=theme,
            )
        )

    def add_bumper(
        self,
        media: str | Path | Image | Svg,
        *,
        caption: str | None = None,
        background: BackgroundInput = None,
        background_fit: str = "cover",
        max_height: float | None = None,
        theme: Theme | None = None,
    ) -> Slide:
        """Create and append a centered brand/image bumper slide."""
        return self.add(
            Slide.bumper(
                media,
                caption=caption,
                background=background,
                background_fit=background_fit,
                max_height=max_height,
                theme=theme,
            )
        )

    def check(self, *, layout: bool = False) -> list["ValidationIssue"]:
        """Run readability and asset checks; pass layout=True to also detect overflows."""
        from .validate import validate_deck

        issues = validate_deck(self)
        if layout and not any(i.severity == "error" for i in issues):
            from .backends.typst_pdf import check_layout_overflows

            issues.extend(check_layout_overflows(self))
        return issues

    def to_typst(self) -> str:
        """Compile the deck IR to Typst markup (primarily for debugging)."""
        from .backends.typst_pdf import render_deck_to_typst

        return render_deck_to_typst(self)

    def to_pdf_bytes(self, *, strict: bool = False) -> bytes:
        """Compile the deck directly to PDF bytes in memory."""
        from .backends.typst_pdf import compile_deck_pdf

        return compile_deck_pdf(self, strict=strict)

    def export_pdf(self, path: str | Path, *, strict: bool = False) -> Path:
        """Export the deck to a .pdf file on disk."""
        pdf_bytes = self.to_pdf_bytes(strict=strict)
        out = Path(path)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_bytes(pdf_bytes)
        return out

    def export_images(
        self,
        out_dir: str | Path,
        *,
        ppi: float = 144.0,
        prefix: str = "slide",
        strict: bool = False,
    ) -> list[Path]:
        """Render every slide directly to PNG images for visual inspection."""
        from .backends.typst_pdf import compile_deck_pngs

        pages = compile_deck_pngs(self, ppi=ppi, strict=strict)
        target_dir = Path(out_dir)
        target_dir.mkdir(parents=True, exist_ok=True)
        paths: list[Path] = []
        for idx, png_bytes in enumerate(pages, start=1):
            p = target_dir / f"{prefix}_{idx:02d}.png"
            p.write_bytes(png_bytes)
            paths.append(p)
        return paths

    def to_dict(self) -> dict[str, Any]:
        return {
            "theme": self.theme.to_dict(),
            "chrome": self.chrome.to_dict(),
            "slides": [s.to_dict() for s in self.slides],
        }


# Avoid circular runtime import for type checkers
from .validate import ValidationIssue  # noqa: E402, F401
