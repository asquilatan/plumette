"""Typst-powered PDF and PNG rendering backend for Plumette.

Compiles Plumette's backend-agnostic Document Model (IR) into Typst markup,
stages file and in-memory media assets into an isolated temporary root,
applies deterministic PowerPoint-style AutoFit with hard single-page clipping,
and compiles directly to vector PDF or PNG previews via `typst`.
"""

from __future__ import annotations

import hashlib
import json
import tempfile
from pathlib import Path
from typing import TYPE_CHECKING, Any

import typst

from ..latex_math import latex_to_typst
from ..media import MediaAsset
from ..model import (
    Block,
    BulletListBlock,
    CalloutBlock,
    CodeBlock,
    ColumnSplit,
    CompareSplit,
    Container,
    HeadingBlock,
    ImageBlock,
    MathBlock,
    NumberedListBlock,
    ParagraphBlock,
    RowSplit,
    Slide,
    SpacerBlock,
    TableBlock,
)
from ..richtext import CodeNode, InlineNode, MathNode, StyledNode, TextNode, parse_inline
from ..style import Background, Chrome, Theme
from ..validate import PlumetteValidationError, ValidationIssue, validate_deck

if TYPE_CHECKING:
    from ..model import Deck


# ---------------------------------------------------------------------------
# Typst escaping & formatting helpers
# ---------------------------------------------------------------------------


def _escape_typst_text(text: str) -> str:
    """Escape plain text for Typst content mode `[...]`."""
    out: list[str] = []
    for ch in text:
        if ch in r"\#*_$@<>`~[]":
            out.append("\\" + ch)
        elif ch == "\n":
            out.append(" \\\n")
        else:
            out.append(ch)
    return "".join(out)


def _escape_typst_string(text: str) -> str:
    """Escape text for Typst double-quoted string literal `"..."`."""
    return (
        text.replace("\\", "\\\\")
        .replace('"', '\\"')
        .replace("\n", "\\n")
        .replace("\r", "")
    )


def _font_tuple(fonts: tuple[str, ...]) -> str:
    quoted = ", ".join(f'"{_escape_typst_string(f)}"' for f in fonts)
    return f"({quoted})"


def _typst_align(align: str) -> str:
    return {"left": "left", "center": "center", "right": "right"}.get(align, "left")


def _typst_valign(valign: str) -> str:
    return {"top": "top", "center": "horizon", "bottom": "bottom"}.get(valign, "top")


def _render_inline_nodes(nodes: tuple[InlineNode, ...], theme: Theme) -> str:
    parts: list[str] = []
    for node in nodes:
        if isinstance(node, TextNode):
            parts.append(_escape_typst_text(node.text))
        elif isinstance(node, CodeNode):
            parts.append(
                f'#box(fill: rgb("{theme.code_bg}"), inset: (x: 2.5pt, y: 1pt), '
                f'outset: (y: 1pt), radius: 2pt, '
                f'text(font: {_font_tuple(theme.code_font_stack())}, size: 0.78em, '
                f'"{_escape_typst_string(node.code)}"))'
            )
        elif isinstance(node, MathNode):
            typ_math = latex_to_typst(node.latex)
            if typ_math:
                parts.append(f"${typ_math}$")
        elif isinstance(node, StyledNode):
            inner = _render_inline_nodes(node.children, theme)
            if node.kind == "bold":
                parts.append(f"#strong[{inner}]")
            elif node.kind == "italic":
                parts.append(f"#emph[{inner}]")
            elif node.kind == "underline":
                parts.append(f"#underline[{inner}]")
            elif node.kind == "highlight":
                parts.append(
                    f'#highlight(fill: rgb("{theme.highlight_color}"), '
                    f'extent: 1.5pt)[{inner}]'
                )
            elif node.kind == "color" and node.value:
                parts.append(f'#text(fill: rgb("{node.value}"))[{inner}]')
            else:
                parts.append(inner)
    return "".join(parts)


def _render_inline(text: str, theme: Theme) -> str:
    return _render_inline_nodes(parse_inline(text), theme)


# ---------------------------------------------------------------------------
# Asset staging registry
# ---------------------------------------------------------------------------


class _AssetRegistry:
    """Stages file-backed and in-memory Image/Svg assets into a Typst root dir."""

    def __init__(self, root_dir: Path | None) -> None:
        self.root_dir = root_dir
        self._map: dict[str, str] = {}

    def register(self, asset: MediaAsset) -> str:
        raw = asset.read_bytes()
        ext = asset.extension()
        digest = hashlib.sha256(raw).hexdigest()[:16]
        rel_path = f"assets/{digest}{ext}"
        if rel_path not in self._map:
            self._map[rel_path] = rel_path
            if self.root_dir is not None:
                target = self.root_dir / rel_path
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(raw)
        return rel_path


# ---------------------------------------------------------------------------
# Typst preamble macros (AutoFit, bullets, numbered items, compare arrow)
# ---------------------------------------------------------------------------

_TYPST_PREAMBLE = r"""
#let plumette-autofit(slide-idx, enabled, steps, render-body) = layout(avail => {
  let candidates = if enabled { steps } else { (1.0,) }
  let chosen = candidates.last()
  let overflow = 0pt
  let fitted = false
  for s in candidates {
    let probe = render-body(s, avail.height)
    let sz = measure(width: avail.width, probe)
    if sz.height <= avail.height + 1pt {
      chosen = s
      fitted = true
      break
    }
    overflow = sz.height - avail.height
  }
  if not fitted {
    metadata((
      kind: "overflow",
      slide: slide-idx,
      scale: chosen,
      overflow_pt: calc.round(overflow.pt(), digits: 1),
    ))
  } else if chosen <= 0.85 {
    metadata((
      kind: "autofit_shrunk",
      slide: slide-idx,
      scale: chosen,
    ))
  }
  block(
    width: avail.width,
    height: avail.height,
    clip: true,
    render-body(chosen, avail.height),
  )
})

#let plumette-bullet(level, sz-l0, sz-l1, sz-l2, gap-after, body) = {
  let indent = if level == 0 { 0in } else if level == 1 { 0.44in } else if level == 2 { 0.84in } else { 1.20in }
  let font-sz = if level == 0 { sz-l0 } else if level == 1 { sz-l1 } else { sz-l2 }
  let marker-w = if level == 0 { 0.28in } else { 0.24in }
  block(
    width: 100%,
    above: 0pt,
    below: gap-after,
    inset: (left: indent),
    grid(
      columns: (marker-w, 1fr),
      align: top,
      text(size: font-sz)[•],
      text(size: font-sz)[#body],
    ),
  )
}

#let plumette-numbered(num, level, sz-l0, sz-l1, sz-l2, gap-after, body) = {
  let indent = if level == 0 { 0in } else if level == 1 { 0.44in } else { 0.84in }
  let font-sz = if level == 0 { sz-l0 } else if level == 1 { sz-l1 } else { sz-l2 }
  let marker-w = if level == 0 { 0.36in } else { 0.24in }
  let marker = if level == 0 { [#num.] } else { [•] }
  block(
    width: 100%,
    above: 0pt,
    below: gap-after,
    inset: (left: indent),
    grid(
      columns: (marker-w, 1fr),
      align: top,
      text(size: font-sz)[#marker],
      text(size: font-sz)[#body],
    ),
  )
}

#let plumette-arrow(accent) = box(
  width: 0.62in,
  height: 0.44in,
  polygon(
    fill: accent,
    stroke: none,
    (0%, 28%),
    (60%, 28%),
    (60%, 0%),
    (100%, 50%),
    (60%, 100%),
    (60%, 72%),
    (0%, 72%),
  ),
)
""".lstrip()


# ---------------------------------------------------------------------------
# Block emission
# ---------------------------------------------------------------------------


def _render_code_line_with_spans(
    line: str, spans: tuple[str, ...], highlight_hex: str
) -> str:
    """Render a single code line with bright yellow substring highlights."""
    if not line:
        return " "
    if not spans:
        return f'"{_escape_typst_string(line)}"'

    # Find all non-overlapping span ranges (left-to-right, longest match first)
    ordered_spans = sorted(set(spans), key=len, reverse=True)
    ranges: list[tuple[int, int]] = []
    i = 0
    n = len(line)
    while i < n:
        matched = False
        for sp in ordered_spans:
            if line.startswith(sp, i):
                ranges.append((i, i + len(sp)))
                i += len(sp)
                matched = True
                break
        if not matched:
            i += 1

    if not ranges:
        return f'"{_escape_typst_string(line)}"'

    parts: list[str] = []
    pos = 0
    for start, end in ranges:
        if start > pos:
            parts.append(f'"{_escape_typst_string(line[pos:start])}"')
        chunk = _escape_typst_string(line[start:end])
        parts.append(
            f'box(fill: rgb("{highlight_hex}"), outset: (y: 1.5pt), "{chunk}")'
        )
        pos = end
    if pos < n:
        parts.append(f'"{_escape_typst_string(line[pos:])}"')
    return " + ".join(parts)


def _render_code_block(block: CodeBlock, theme: Theme) -> str:
    base_pt = block.font_size if block.font_size is not None else theme.code_pt
    stroke = f'0.8pt + rgb("{theme.code_border}")' if block.border else "none"
    code_fonts = _font_tuple(theme.code_font_stack())
    hl_set = set(block.highlight_lines)

    if block.highlight_spans:
        # Line-by-line monospace box supporting both full-line and substring highlights
        lines = block.source.splitlines() or [""]
        line_exprs: list[str] = []
        for idx, line in enumerate(lines, start=1):
            content_expr = _render_code_line_with_spans(
                line, block.highlight_spans, theme.highlight_color
            )
            num_prefix = (
                f'box(width: 2.2em, text(fill: rgb("{theme.muted_color}"), "{idx}")) + '
                if block.line_numbers
                else ""
            )
            if idx in hl_set:
                line_exprs.append(
                    f'block(width: 100%, above: 0pt, below: 2pt, inset: (x: 4pt, y: 2.8pt), '
                    f'radius: 1.5pt, fill: rgb("{theme.highlight_color}"), {num_prefix}{content_expr})'
                )
            else:
                line_exprs.append(
                    f'block(width: 100%, above: 0pt, below: 2pt, inset: (x: 4pt, y: 2.8pt), '
                    f'{num_prefix}{content_expr})'
                )
        body_code = (
            f'block(width: 100%, fill: rgb("{theme.code_bg}"), stroke: {stroke}, '
            f'radius: 2pt, inset: 12pt, breakable: false, {{\n'
            f'  set text(font: {code_fonts}, size: {base_pt:.2f}pt * s, fill: rgb("{theme.text_color}"))\n'
            f'  set par(leading: 0.65em)\n'
            + "\n".join(f"  {le}" for le in line_exprs)
            + "\n})"
        )
    else:
        # Native Typst syntax-highlighted raw block + optional yellow line highlights
        hl_tuple = (
            "(" + ", ".join(str(n) for n in sorted(hl_set)) + (",)" if len(hl_set) == 1 else ")")
            if hl_set
            else "()"
        )
        lang_arg = f'lang: "{_escape_typst_string(block.lang)}", ' if block.lang else ""
        src_lit = _escape_typst_string(block.source)
        num_part = (
            f'box(width: 2.2em, text(fill: rgb("{theme.muted_color}"), str(it.number))) + '
            if block.line_numbers
            else ""
        )
        body_code = (
            f'block(width: 100%, fill: rgb("{theme.code_bg}"), stroke: {stroke}, '
            f'radius: 2pt, inset: 12pt, breakable: false, {{\n'
            f'  set text(font: {code_fonts}, size: {base_pt:.2f}pt * s)\n'
            f'  let hl = {hl_tuple}\n'
            f'  show raw.line: it => {{\n'
            f'    let line-body = {num_part}it.body\n'
            f'    if it.number in hl {{\n'
            f'      block(width: 100%, above: 0pt, below: 1.5pt, inset: (x: 4pt, y: 2.2pt), '
            f'radius: 1.5pt, fill: rgb("{theme.highlight_color}"), line-body)\n'
            f'    }} else {{\n'
            f'      block(width: 100%, above: 0pt, below: 1.5pt, inset: (x: 4pt, y: 2.2pt), line-body)\n'
            f'    }}\n'
            f'  }}\n'
            f'  raw({lang_arg}block: true, "{src_lit}")\n'
            f'}})'
        )

    if block.caption:
        cap = _render_inline(block.caption, theme)
        return (
            f'stack(dir: ttb, spacing: 5pt, {body_code}, '
            f'align(center, text(size: {theme.caption_pt:.2f}pt, fill: rgb("{theme.muted_color}"))[{cap}]))'
        )
    return body_code


def _render_table_block(block: TableBlock, theme: Theme) -> str:
    ncols = len(block.headers)
    if block.col_widths:
        cols_expr = "(" + ", ".join(f"{w * 100:.2f}fr" for w in block.col_widths) + ")"
    else:
        cols_expr = "(" + ", ".join(["1fr"] * ncols) + ")"

    if block.align:
        align_expr = "(" + ", ".join(_typst_align(a) for a in block.align) + ")"
    else:
        align_expr = "left"

    base_pt = block.font_size if block.font_size is not None else theme.table_pt

    cells: list[str] = []
    for h in block.headers:
        cells.append(f"[#strong[{_render_inline(h, theme)}]]")
    for row in block.rows:
        for cell in row:
            cells.append(f"[{_render_inline(cell, theme)}]")

    tbl = (
        f'{{\n'
        f'  set text(size: {base_pt:.2f}pt * s)\n'
        f'  table(\n'
        f'    columns: {cols_expr},\n'
        f'    align: {align_expr},\n'
        f'    inset: (x: 9pt, y: 6.5pt),\n'
        f'    stroke: 0.6pt + rgb("{theme.table_border}"),\n'
        f'    fill: (_, y) => if y == 0 {{ rgb("{theme.table_header_bg}") }} else {{ none }},\n'
        f'    table.header({", ".join(cells[:ncols])}),\n'
        + (
            "    " + ", ".join(cells[ncols:]) + ",\n"
            if len(cells) > ncols
            else ""
        )
        + "  )\n}"
    )

    if block.caption:
        cap = _render_inline(block.caption, theme)
        return (
            f'stack(dir: ttb, spacing: 5pt, {tbl}, '
            f'align(center, text(size: {theme.caption_pt:.2f}pt, fill: rgb("{theme.muted_color}"))[{cap}]))'
        )
    return tbl


def _render_image_block(
    block: ImageBlock,
    theme: Theme,
    assets: _AssetRegistry,
    *,
    sole_in_container: bool = False,
) -> str:
    rel = assets.register(block.media)
    caption_reserve = "0.34in" if block.caption else "0in"
    if block.max_height is not None:
        h_expr = f"{block.max_height:.3f}in"
    elif sole_in_container:
        h_expr = f"calc.max(0.5in, avail-h - {caption_reserve})"
    else:
        h_expr = f"calc.max(0.5in, (avail-h - {caption_reserve}) * 0.58)"

    img_expr = f'image("{rel}", width: 100%, height: {h_expr}, fit: "{block.fit}")'
    if block.border:
        img_expr = (
            f'box(stroke: 0.8pt + rgb("{theme.code_border}"), inset: 3pt, {img_expr})'
        )
    aligned = f"align({_typst_align(block.align)}, {img_expr})"
    if block.caption:
        cap = _render_inline(block.caption, theme)
        return (
            f'stack(dir: ttb, spacing: 5pt, {aligned}, '
            f'align(center, text(size: {theme.caption_pt:.2f}pt, fill: rgb("{theme.muted_color}"))[{cap}]))'
        )
    return aligned


def _item_gap_after(cur_level: int, next_level: int | None, theme: Theme) -> float:
    """Compute vertical spacing after a list item based on hierarchy transitions."""
    if next_level is None:
        return 0.0
    if cur_level > 0 and next_level == 0:
        return theme.bullet_group_gap_pt
    if cur_level == 0 and next_level == 0:
        return theme.bullet_gap_pt
    if cur_level > next_level:
        return theme.bullet_gap_pt * 0.8
    return theme.sub_bullet_gap_pt


def _render_block(
    block: Block,
    theme: Theme,
    assets: _AssetRegistry,
    *,
    sole_in_container: bool = False,
) -> str:
    if isinstance(block, HeadingBlock):
        pt = block.size if block.size is not None else theme.heading_pt
        inner = _render_inline(block.text, theme)
        return (
            f'align({_typst_align(block.align)}, '
            f'text(size: {pt:.2f}pt * s, weight: "bold")[{inner}])'
        )

    if isinstance(block, ParagraphBlock):
        pt = block.size if block.size is not None else theme.body_pt
        color = block.color or theme.text_color
        inner = _render_inline(block.text, theme)
        return (
            f'align({_typst_align(block.align)}, '
            f'text(size: {pt:.2f}pt * s, fill: rgb("{color}"))[{inner}])'
        )

    if isinstance(block, BulletListBlock):
        l0 = block.size if block.size is not None else theme.body_pt
        l1 = min(l0 - 2.5, theme.sub_bullet_pt) if block.size is not None else theme.sub_bullet_pt
        l2 = min(l1 - 2.0, theme.sub_sub_bullet_pt) if block.size is not None else theme.sub_sub_bullet_pt
        lines = []
        n_items = len(block.items)
        for idx, it in enumerate(block.items):
            nxt_lvl = block.items[idx + 1].level if idx + 1 < n_items else None
            gap_pt = _item_gap_after(it.level, nxt_lvl, theme)
            lines.append(
                f"plumette-bullet({it.level}, {l0:.2f}pt * s, {l1:.2f}pt * s, {l2:.2f}pt * s, "
                f"{gap_pt:.2f}pt * s)[{_render_inline(it.text, theme)}]"
            )
        return "block(width: 100%, above: 0pt, below: 0pt, {\n  " + "\n  ".join(lines) + "\n})"

    if isinstance(block, NumberedListBlock):
        l0 = block.size if block.size is not None else theme.body_pt
        l1 = min(l0 - 2.5, theme.sub_bullet_pt) if block.size is not None else theme.sub_bullet_pt
        l2 = min(l1 - 2.0, theme.sub_sub_bullet_pt) if block.size is not None else theme.sub_sub_bullet_pt
        lines: list[str] = []
        counter = block.start
        n_items = len(block.items)
        for idx, it in enumerate(block.items):
            num = counter if it.level == 0 else 0
            if it.level == 0:
                counter += 1
            nxt_lvl = block.items[idx + 1].level if idx + 1 < n_items else None
            gap_pt = _item_gap_after(it.level, nxt_lvl, theme)
            lines.append(
                f"plumette-numbered({num}, {it.level}, {l0:.2f}pt * s, {l1:.2f}pt * s, {l2:.2f}pt * s, "
                f"{gap_pt:.2f}pt * s)[{_render_inline(it.text, theme)}]"
            )
        return "block(width: 100%, above: 0pt, below: 0pt, {\n  " + "\n  ".join(lines) + "\n})"

    if isinstance(block, ImageBlock):
        return _render_image_block(
            block, theme, assets, sole_in_container=sole_in_container
        )

    if isinstance(block, CodeBlock):
        return _render_code_block(block, theme)

    if isinstance(block, TableBlock):
        return _render_table_block(block, theme)

    if isinstance(block, MathBlock):
        pt = block.size if block.size is not None else theme.body_pt
        typ_math = latex_to_typst(block.latex)
        eq = f'align(center, text(size: {pt:.2f}pt * s)[$ {typ_math} $])'
        if block.caption:
            cap = _render_inline(block.caption, theme)
            return (
                f'stack(dir: ttb, spacing: 10pt, {eq}, '
                f'align(center, text(size: {theme.caption_pt:.2f}pt, fill: rgb("{theme.muted_color}"))[{cap}]))'
            )
        return eq

    if isinstance(block, CalloutBlock):
        pt = block.size if block.size is not None else theme.sub_bullet_pt
        accent = block.accent or theme.callout_border
        parts: list[str] = []
        if block.title:
            parts.append(
                f'text(size: {pt:.2f}pt * s, weight: "bold", fill: rgb("{accent}"))[{_render_inline(block.title, theme)}]'
            )
        parts.append(f'text(size: {pt:.2f}pt * s)[{_render_inline(block.text, theme)}]')
        inner = "stack(dir: ttb, spacing: 8pt, " + ", ".join(parts) + ")"
        return (
            f'block(width: 100%, fill: rgb("{theme.callout_bg}"), '
            f'stroke: 1.2pt + rgb("{accent}"), inset: (x: 14pt, y: 11pt), radius: 3pt, {inner})'
        )

    if isinstance(block, SpacerBlock):
        return f"v({block.height_in:.3f}in)"

    if isinstance(block, ColumnSplit):
        gap = block.gap if block.gap is not None else theme.column_gap
        cols_spec = "(" + ", ".join(f"{r * 100:.2f}fr" for r in block.ratios) + ")"
        col_bodies = [
            _render_container(col, theme, assets, avail_h_expr="avail-h")
            for col in block.columns
        ]
        valign = _typst_valign(block.valign)
        return (
            f"grid(columns: {cols_spec}, column-gutter: {gap:.3f}in, align: {valign}, "
            + ", ".join(col_bodies)
            + ")"
        )

    if isinstance(block, RowSplit):
        gap = block.gap if block.gap is not None else theme.row_gap
        n_rows = len(block.rows)
        total_gap = gap * (n_rows - 1)
        row_exprs: list[str] = []
        for r_container, ratio in zip(block.rows, block.ratios):
            sub_h = f"calc.max(0.4in, (avail-h - {total_gap:.3f}in) * {ratio:.4f})"
            row_exprs.append(
                _render_container(r_container, theme, assets, avail_h_expr=sub_h)
            )
        return (
            f"stack(dir: ttb, spacing: {gap:.3f}in, "
            + ", ".join(row_exprs)
            + ")"
        )

    if isinstance(block, CompareSplit):
        gap = block.gap if block.gap is not None else 0.28
        left_body = _render_container(block.left, theme, assets, avail_h_expr="avail-h")
        right_body = _render_container(block.right, theme, assets, avail_h_expr="avail-h")
        valign = _typst_valign(block.valign)
        if block.arrow:
            arrow_expr = f'align(center + horizon, plumette-arrow(rgb("{theme.accent_color}")))'
            inner_grid = (
                f"grid(columns: (1fr, auto, 1fr), column-gutter: {gap:.3f}in, "
                f"align: ({valign}, center + horizon, {valign}), {left_body}, {arrow_expr}, {right_body})"
            )
        else:
            inner_grid = (
                f"grid(columns: (1fr, 1fr), column-gutter: {gap:.3f}in, "
                f"align: {valign}, {left_body}, {right_body})"
            )
        if sole_in_container:
            return f"block(width: 100%, height: avail-h, align(horizon, {inner_grid}))"
        return inner_grid

    raise TypeError(f"Unsupported block type: {type(block).__name__}")


def _render_container(
    container: Container,
    theme: Theme,
    assets: _AssetRegistry,
    *,
    avail_h_expr: str = "avail-h",
) -> str:
    if not container.blocks:
        return "block(width: 100%)"
    sole = len(container.blocks) == 1
    rendered = [
        _render_block(b, theme, assets, sole_in_container=sole)
        for b in container.blocks
    ]
    if avail_h_expr != "avail-h":
        inner = (
            rendered[0]
            if sole
            else f"stack(dir: ttb, spacing: {theme.block_gap:.3f}in, " + ", ".join(rendered) + ")"
        )
        return f"{{ let avail-h = {avail_h_expr}; block(width: 100%, {inner}) }}"
    if sole:
        return f"block(width: 100%, {rendered[0]})"
    return (
        f"block(width: 100%, stack(dir: ttb, spacing: {theme.block_gap:.3f}in, "
        + ", ".join(rendered)
        + "))"
    )


# ---------------------------------------------------------------------------
# Slide & Chrome emission
# ---------------------------------------------------------------------------


def _should_show_chrome(slide: Slide, chrome: Chrome) -> bool:
    if slide.hide_chrome is True:
        return False
    if slide.hide_chrome is False:
        return True
    if slide.kind == "cover":
        return chrome.show_on_cover
    if slide.kind == "section":
        return chrome.show_on_section
    if slide.kind == "bumper":
        return chrome.show_on_bumper
    return True


def _render_chrome_overlay(
    chrome: Chrome,
    theme: Theme,
    assets: _AssetRegistry,
    slide_idx: int,
    total_slides: int,
) -> str:
    overlays: list[str] = []

    if chrome.logo is not None:
        rel = assets.register(chrome.logo)
        pos_map = {
            "top-right": f"top + right, dx: -{theme.margin_right * 0.55:.3f}in, dy: {theme.margin_top * 0.42:.3f}in",
            "top-left": f"top + left, dx: {theme.margin_left * 0.55:.3f}in, dy: {theme.margin_top * 0.42:.3f}in",
            "bottom-left": f"bottom + left, dx: {theme.margin_left * 0.55:.3f}in, dy: -{theme.footer_margin_bottom:.3f}in",
            "bottom-right": f"bottom + right, dx: -{theme.margin_right * 0.55:.3f}in, dy: -{theme.footer_margin_bottom:.3f}in",
        }
        place_args = pos_map[chrome.logo_position]
        overlays.append(
            f'place({place_args}, image("{rel}", height: {chrome.logo_height_in:.3f}in))'
        )

    footer_items: dict[str, list[str]] = {"left": [], "center": [], "right": []}
    if chrome.footer:
        footer_items[chrome.footer_align].append(_render_inline(chrome.footer, theme))
    if chrome.slide_numbers:
        num_str = chrome.number_format.format(current=slide_idx, total=total_slides)
        footer_items[chrome.number_align].append(_escape_typst_text(num_str))

    if any(footer_items.values()):
        left_txt = " · ".join(footer_items["left"])
        center_txt = " · ".join(footer_items["center"])
        right_txt = " · ".join(footer_items["right"])
        body_fonts = _font_tuple(theme.body_font_stack())
        overlays.append(
            f'place(bottom + left, dx: {theme.margin_left:.3f}in, dy: -{theme.footer_margin_bottom:.3f}in, '
            f'box(width: {theme.width_in - theme.margin_left - theme.margin_right:.3f}in, '
            f'text(font: {body_fonts}, size: {theme.footer_pt:.2f}pt, fill: rgb("{theme.muted_color}"), '
            f'grid(columns: (1fr, auto, 1fr), '
            f'align(left)[{left_txt}], align(center)[{center_txt}], align(right)[{right_txt}]))))'
        )

    return "\n".join(overlays)


def _render_background_expr(bg: Background, assets: _AssetRegistry) -> tuple[str, str | None]:
    fill = f'rgb("{bg.color}")'
    if bg.image is None:
        return fill, None
    rel = assets.register(bg.image)
    bg_expr = f'image("{rel}", width: 100%, height: 100%, fit: "{bg.fit}")'
    return fill, bg_expr


def _render_slide(
    slide: Slide,
    deck_theme: Theme,
    deck_chrome: Chrome,
    assets: _AssetRegistry,
    slide_idx: int,
    total_slides: int,
) -> str:
    theme = slide.theme or deck_theme
    chrome = slide.chrome or deck_chrome
    bg = slide.background or theme.background
    fill_expr, bg_img_expr = _render_background_expr(bg, assets)

    show_chrome = _should_show_chrome(slide, chrome)
    chrome_overlay = (
        _render_chrome_overlay(chrome, theme, assets, slide_idx, total_slides)
        if show_chrome
        else ""
    )

    bg_parts: list[str] = []
    if bg_img_expr:
        bg_parts.append(bg_img_expr)
    if chrome_overlay:
        bg_parts.append(chrome_overlay)
    page_bg = "{" + "\n".join(bg_parts) + "}" if bg_parts else "none"

    title_fonts = _font_tuple(theme.title_font_stack())
    body_fonts = _font_tuple(theme.body_font_stack())

    if slide.kind in ("cover", "section"):
        title_pt = (
            theme.cover_title_pt if slide.kind == "cover" else theme.section_title_pt
        )
        stack_items = [
            (
                f'align(center, text(font: {title_fonts}, size: {title_pt:.2f}pt, weight: "light", '
                f'fill: rgb("{theme.text_color}"))[{_render_inline(slide.title or "", theme)}])'
            )
        ]
        if slide.subtitle:
            stack_items.append(
                f'align(center, text(font: {body_fonts}, size: {theme.cover_subtitle_pt:.2f}pt, '
                f'fill: rgb("{theme.muted_color}"))[{_render_inline(slide.subtitle, theme)}])'
            )
        if slide.blocks:
            stack_items.append("v(0.14in)")
            stack_items.append(
                "{ let s = 1.0; let avail-h = 3.0in; "
                + _render_container(slide, theme, assets)
                + " }"
            )
        body_code = (
            f"align(center + horizon, block(width: 82%, "
            f"stack(dir: ttb, spacing: {theme.cover_subtitle_gap:.3f}in, "
            + ", ".join(stack_items)
            + ")))"
        )
    elif slide.kind == "bumper":
        body_code = (
            "layout(avail => {\n"
            "  let s = 1.0\n"
            "  let avail-h = avail.height\n"
            "  align(center + horizon, block(width: 80%, "
            + _render_container(slide, theme, assets)
            + "))\n})"
        )
    else:
        # Standard content slide: optional top-left Calibri Light title + AutoFit vertical body
        autofit_enabled = theme.autofit if slide.autofit is None else slide.autofit
        steps_tuple = "(" + ", ".join(f"{st:.2f}" for st in theme.autofit_steps) + ",)"
        container_expr = _render_container(slide, theme, assets)

        body_inner = (
            f"plumette-autofit({slide_idx}, {'true' if autofit_enabled else 'false'}, "
            f"{steps_tuple}, (s, avail-h) => {container_expr})"
        )

        if slide.title:
            title_block = (
                f'block(width: 100%, inset: (bottom: 4pt), '
                f'text(font: {title_fonts}, size: {theme.title_pt:.2f}pt, weight: "light", '
                f'fill: rgb("{theme.text_color}"))[{_render_inline(slide.title, theme)}])'
            )
            body_code = (
                f"block(width: 100%, height: 100%, "
                f"grid(columns: (1fr,), rows: (auto, 1fr), row-gutter: {theme.title_gap:.3f}in, "
                f"{title_block}, {body_inner}))"
            )
        else:
            body_code = body_inner

    has_footer = show_chrome and bool(chrome.footer or chrome.slide_numbers)
    effective_bottom = (
        max(theme.margin_bottom, theme.footer_margin_bottom + 0.36)
        if has_footer
        else theme.margin_bottom
    )
    par_leading = max(0.28, (theme.line_spacing - 1.0) * 0.8 + 0.28)

    return (
        f"#page(\n"
        f"  width: {theme.width_in:.3f}in,\n"
        f"  height: {theme.height_in:.3f}in,\n"
        f"  margin: (left: {theme.margin_left:.3f}in, right: {theme.margin_right:.3f}in, "
        f"top: {theme.margin_top:.3f}in, bottom: {effective_bottom:.3f}in),\n"
        f"  fill: {fill_expr},\n"
        f"  background: {page_bg},\n"
        f")[\n"
        f"  #set text(font: {body_fonts}, size: {theme.body_pt:.2f}pt, fill: rgb(\"{theme.text_color}\"))\n"
        f"  #set par(leading: {par_leading:.2f}em, justify: false)\n"
        f"  #{body_code}\n"
        f"]\n"
    )


def _build_typst_document(deck: Deck, assets: _AssetRegistry) -> str:
    total = len(deck.slides)
    chunks = [_TYPST_PREAMBLE]
    if not deck.slides:
        # Emit a clean empty cover/blank page so Typst always produces a valid 1-page PDF
        t = deck.theme
        chunks.append(
            f'#page(width: {t.width_in:.3f}in, height: {t.height_in:.3f}in, '
            f'fill: rgb("{t.background.color}"))[]\n'
        )
        return "\n".join(chunks)

    for idx, slide in enumerate(deck.slides, start=1):
        chunks.append(
            _render_slide(slide, deck.theme, deck.chrome, assets, idx, total)
        )
    return "\n".join(chunks)


def render_deck_to_typst(deck: Deck) -> str:
    """Render a Deck into Typst markup without writing files (for inspection/debugging)."""
    assets = _AssetRegistry(root_dir=None)
    return _build_typst_document(deck, assets)


def _query_overflows(
    typ_file: Path, root_dir: Path, font_paths: list[Path]
) -> list[ValidationIssue]:
    raw = typst.query(
        str(typ_file),
        "metadata",
        field="value",
        format="json",
        root=str(root_dir),
        font_paths=[str(p) for p in font_paths],
    )
    if not raw:
        return []
    entries: list[Any] = json.loads(raw.decode("utf-8") if isinstance(raw, bytes) else raw)
    issues: list[ValidationIssue] = []
    for entry in entries:
        if not isinstance(entry, dict) or "slide" not in entry:
            continue
        kind = entry.get("kind")
        if kind == "overflow" or "overflow_pt" in entry:
            issues.append(
                ValidationIssue(
                    slide_index=int(entry["slide"]),
                    severity="warning",
                    code="OVERFLOW",
                    message=(
                        f"Slide content still overflows by {entry['overflow_pt']}pt even at "
                        f"minimum AutoFit scale ({entry['scale']}x); split or shorten content."
                    ),
                )
            )
        elif kind == "autofit_shrunk":
            issues.append(
                ValidationIssue(
                    slide_index=int(entry["slide"]),
                    severity="warning",
                    code="AUTOFIT_SHRUNK",
                    message=(
                        f"Slide body was scaled down to {entry['scale']}x by AutoFit; "
                        "consider trimming or splitting across two slides."
                    ),
                )
            )
    return issues


def check_layout_overflows(deck: Deck) -> list[ValidationIssue]:
    """Run Typst layout measurement to detect any slides that overflow at floor scale."""
    with tempfile.TemporaryDirectory(prefix="plumette_") as tmp:
        root_dir = Path(tmp)
        assets = _AssetRegistry(root_dir=root_dir)
        typ_src = _build_typst_document(deck, assets)
        typ_file = root_dir / "deck.typ"
        typ_file.write_text(typ_src, encoding="utf-8")
        return _query_overflows(typ_file, root_dir, deck.font_paths)


def compile_deck_pdf(deck: Deck, *, strict: bool = False) -> bytes:
    """Compile a Deck to vector PDF bytes."""
    static_issues = validate_deck(deck)
    errors = [i for i in static_issues if i.severity == "error"]
    if errors:
        raise PlumetteValidationError(errors)

    with tempfile.TemporaryDirectory(prefix="plumette_") as tmp:
        root_dir = Path(tmp)
        assets = _AssetRegistry(root_dir=root_dir)
        typ_src = _build_typst_document(deck, assets)
        typ_file = root_dir / "deck.typ"
        typ_file.write_text(typ_src, encoding="utf-8")

        if strict:
            overflow_issues = _query_overflows(typ_file, root_dir, deck.font_paths)
            all_strict = static_issues + overflow_issues
            if all_strict:
                raise PlumetteValidationError(all_strict)

        result = typst.compile(
            str(typ_file),
            root=str(root_dir),
            font_paths=[str(p) for p in deck.font_paths],
            format="pdf",
        )
        assert isinstance(result, bytes)
        return result


def compile_deck_pngs(
    deck: Deck, *, ppi: float = 144.0, strict: bool = False
) -> list[bytes]:
    """Compile every slide of a Deck directly to PNG image bytes."""
    static_issues = validate_deck(deck)
    errors = [i for i in static_issues if i.severity == "error"]
    if errors:
        raise PlumetteValidationError(errors)

    with tempfile.TemporaryDirectory(prefix="plumette_") as tmp:
        root_dir = Path(tmp)
        assets = _AssetRegistry(root_dir=root_dir)
        typ_src = _build_typst_document(deck, assets)
        typ_file = root_dir / "deck.typ"
        typ_file.write_text(typ_src, encoding="utf-8")

        if strict:
            overflow_issues = _query_overflows(typ_file, root_dir, deck.font_paths)
            all_strict = static_issues + overflow_issues
            if all_strict:
                raise PlumetteValidationError(all_strict)

        result = typst.compile(
            str(typ_file),
            root=str(root_dir),
            font_paths=[str(p) for p in deck.font_paths],
            format="png",
            ppi=ppi,
        )
        if isinstance(result, bytes):
            return [result]
        return list(result)
