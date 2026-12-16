"""Recursive-descent inline rich-text parser for Pluma.

Supports arbitrarily nested inline formatting:
- **bold**
- *italic*
- ***bold italic***
- __underline__
- ==highlight== (does not force bold)
- `inline code`
- $inline LaTeX math$
- [styled text](color:#C00000) or [styled text](color:blue)
- backslash escapes: \\*, \\_, \\=, \\`, \\$, \\\\, \\[
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

from .style import normalize_color

StyleKind = Literal["bold", "italic", "underline", "highlight", "color"]


@dataclass(frozen=True)
class TextNode:
    text: str


@dataclass(frozen=True)
class StyledNode:
    kind: StyleKind
    children: tuple["InlineNode", ...]
    value: str | None = None  # hex color for kind == "color"


@dataclass(frozen=True)
class CodeNode:
    code: str


@dataclass(frozen=True)
class MathNode:
    latex: str


InlineNode = TextNode | StyledNode | CodeNode | MathNode

_ESCAPABLE = frozenset(r"*_=`$\[]")


def _find_unescaped_char(text: str, start: int, ch: str) -> int:
    i = start
    n = len(text)
    while i < n:
        if text[i] == "\\" and i + 1 < n and text[i + 1] in _ESCAPABLE:
            i += 2
            continue
        if text[i] == ch:
            return i
        i += 1
    return -1


def _find_closing_math(text: str, start: int) -> int:
    """Find closing '$' for inline math starting right after opening '$'."""
    n = len(text)
    if start >= n or text[start].isspace() or text[start] == "$":
        return -1
    i = start
    while i < n:
        if text[i] == "\\" and i + 1 < n:
            i += 2
            continue
        if text[i] == "$":
            if i > start and not text[i - 1].isspace():
                return i
            return -1
        i += 1
    return -1


def _find_closing_double(text: str, start: int, delim: str) -> int:
    """Find matching two-char delimiter ('**', '__', '=='), skipping code/math/escapes."""
    i = start
    n = len(text)
    if start >= n or text[start].isspace():
        return -1
    while i < n:
        ch = text[i]
        if ch == "\\" and i + 1 < n and text[i + 1] in _ESCAPABLE:
            i += 2
            continue
        if ch == "`":
            end = _find_unescaped_char(text, i + 1, "`")
            if end != -1:
                i = end + 1
                continue
        if ch == "$":
            end = _find_closing_math(text, i + 1)
            if end != -1:
                i = end + 1
                continue
        if text.startswith(delim, i) and i > start and not text[i - 1].isspace():
            # Handle trailing run like `**bold and *italic***`:
            # if delim is `**` and we see `***`, the inner `*` owns the first `*`,
            # so `**` closes at i + 1!
            if delim == "**" and text.startswith("***", i) and not text.startswith("****", i):
                return i + 1
            return i
        i += 1
    return -1


def _find_closing_single_star(text: str, start: int) -> int:
    """Find closing '*' for *italic*, skipping '**' pairs, code, math, escapes."""
    i = start
    n = len(text)
    if start >= n or text[start].isspace() or text[start] == "*":
        return -1
    while i < n:
        ch = text[i]
        if ch == "\\" and i + 1 < n and text[i + 1] in _ESCAPABLE:
            i += 2
            continue
        if ch == "`":
            end = _find_unescaped_char(text, i + 1, "`")
            if end != -1:
                i = end + 1
                continue
        if ch == "$":
            end = _find_closing_math(text, i + 1)
            if end != -1:
                i = end + 1
                continue
        if ch == "*":
            # Count consecutive stars
            run_end = i
            while run_end < n and text[run_end] == "*":
                run_end += 1
            run_len = run_end - i
            if run_len == 1:
                if i > start and not text[i - 1].isspace():
                    return i
            elif run_len == 3:
                # e.g. `**bold *italic***` -> first `*` closes italic
                if i > start and not text[i - 1].isspace():
                    return i
            # run_len == 2 is an inner `**` delimiter; keep scanning past it
            i = run_end
            continue
        i += 1
    return -1


def _find_color_span(text: str, start: int) -> tuple[str, str, int] | None:
    """Match `[inner](color:VALUE)` starting at index `start` (pointing at '[')."""
    i = start + 1
    n = len(text)
    depth = 1
    while i < n and depth > 0:
        ch = text[i]
        if ch == "\\" and i + 1 < n and text[i + 1] in _ESCAPABLE:
            i += 2
            continue
        if ch == "`":
            end = _find_unescaped_char(text, i + 1, "`")
            if end != -1:
                i = end + 1
                continue
        if ch == "[":
            depth += 1
        elif ch == "]":
            depth -= 1
            if depth == 0:
                break
        i += 1
    if depth != 0:
        return None
    bracket_end = i
    if not text.startswith("(color:", bracket_end + 1):
        return None
    paren_end = text.find(")", bracket_end + 8)
    if paren_end == -1:
        return None
    raw_color = text[bracket_end + 8 : paren_end].strip()
    try:
        hex_color = normalize_color(raw_color)
    except ValueError:
        return None
    inner = text[start + 1 : bracket_end]
    return inner, hex_color, paren_end + 1


def _merge_text_nodes(nodes: list[InlineNode]) -> tuple[InlineNode, ...]:
    merged: list[InlineNode] = []
    for node in nodes:
        if isinstance(node, TextNode) and merged and isinstance(merged[-1], TextNode):
            merged[-1] = TextNode(merged[-1].text + node.text)
        elif isinstance(node, TextNode) and node.text == "":
            continue
        else:
            merged.append(node)
    return tuple(merged)


def parse_inline(text: str) -> tuple[InlineNode, ...]:
    """Parse inline rich-text markup into an immutable AST tuple."""
    if not text:
        return ()

    nodes: list[InlineNode] = []
    buf: list[str] = []
    i = 0
    n = len(text)

    def flush() -> None:
        if buf:
            nodes.append(TextNode("".join(buf)))
            buf.clear()

    while i < n:
        ch = text[i]

        # Backslash escape
        if ch == "\\" and i + 1 < n and text[i + 1] in _ESCAPABLE:
            buf.append(text[i + 1])
            i += 2
            continue

        # Inline code: `...`
        if ch == "`":
            end = _find_unescaped_char(text, i + 1, "`")
            if end != -1 and end > i + 1:
                flush()
                nodes.append(CodeNode(text[i + 1 : end]))
                i = end + 1
                continue

        # Inline LaTeX math: $...$
        if ch == "$":
            end = _find_closing_math(text, i + 1)
            if end != -1:
                flush()
                nodes.append(MathNode(text[i + 1 : end]))
                i = end + 1
                continue

        # Colored span: [text](color:#HEX)
        if ch == "[":
            match = _find_color_span(text, i)
            if match is not None:
                inner, hex_color, next_i = match
                flush()
                nodes.append(
                    StyledNode("color", parse_inline(inner), value=hex_color)
                )
                i = next_i
                continue

        # Bold + italic shorthand: ***...***
        if text.startswith("***", i) and not text.startswith("****", i):
            end = text.find("***", i + 3)
            if end != -1 and end > i + 3 and not text[i + 3].isspace() and not text[end - 1].isspace():
                flush()
                inner_nodes = parse_inline(text[i + 3 : end])
                nodes.append(StyledNode("bold", (StyledNode("italic", inner_nodes),)))
                i = end + 3
                continue

        # Double delimiters: **bold**, __underline__, ==highlight==
        if text.startswith("**", i):
            end = _find_closing_double(text, i + 2, "**")
            if end != -1:
                flush()
                nodes.append(StyledNode("bold", parse_inline(text[i + 2 : end])))
                i = end + 2
                continue

        if text.startswith("__", i):
            end = _find_closing_double(text, i + 2, "__")
            if end != -1:
                flush()
                nodes.append(StyledNode("underline", parse_inline(text[i + 2 : end])))
                i = end + 2
                continue

        if text.startswith("==", i):
            end = _find_closing_double(text, i + 2, "==")
            if end != -1:
                flush()
                nodes.append(StyledNode("highlight", parse_inline(text[i + 2 : end])))
                i = end + 2
                continue

        # Single star: *italic*
        if ch == "*" and not text.startswith("**", i):
            end = _find_closing_single_star(text, i + 1)
            if end != -1:
                flush()
                nodes.append(StyledNode("italic", parse_inline(text[i + 1 : end])))
                i = end + 1
                continue

        buf.append(ch)
        i += 1

    flush()
    return _merge_text_nodes(nodes)


def _strip_nodes(nodes: tuple[InlineNode, ...]) -> str:
    parts: list[str] = []
    for node in nodes:
        if isinstance(node, TextNode):
            parts.append(node.text)
        elif isinstance(node, CodeNode):
            parts.append(node.code)
        elif isinstance(node, MathNode):
            parts.append(node.latex)
        elif isinstance(node, StyledNode):
            parts.append(_strip_nodes(node.children))
    return "".join(parts)


def strip_inline(text: str) -> str:
    """Return plain text with inline formatting delimiters removed."""
    return _strip_nodes(parse_inline(text))
