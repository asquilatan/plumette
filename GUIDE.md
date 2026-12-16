# Plumette User Guide

This guide covers building PDF slide decks with Plumette, from simple bullet slides
to nested split layouts, code highlighting, tables, LaTeX math, and custom themes.

## Table of Contents

- [Basics](#basics)
- [Slide Types](#slide-types)
- [Layouts and Containers](#layouts-and-containers)
- [Rich Inline Text](#rich-inline-text)
- [Lists](#lists)
- [Code Blocks](#code-blocks)
- [Tables and Math](#tables-and-math)
- [Images, SVGs, and Backgrounds](#images-svgs-and-backgrounds)
- [Themes, Fonts, and Chrome](#themes-fonts-and-chrome)
- [AutoFit, Validation, and Previews](#autofit-validation-and-previews)
- [Slide Standards](#slide-standards)

---

## Basics

A presentation is a `Deck` containing ordered `Slide` objects. You can build a
standalone `Slide` and pass it to `deck.add(slide)`, or use the shorthand
`deck.add_slide(...)`:

```python
from plumette import Deck, Slide

deck = Deck(aspect="16:9", font="Calibri", background="#FFFFFF")

# Standalone Slide object
slide = Slide("Overview")
slide.paragraph("Plumette compiles Python slide trees directly to vector PDFs.")
deck.add(slide)

# Shorthand builder
s2 = deck.add_slide("Key Points")
s2.bullets(["Zero PowerPoint or LibreOffice required.", "Deterministic layout."])

deck.export_pdf("deck.pdf")
```

To keep PDF bytes in memory (for tests or web services), call
`deck.to_pdf_bytes()`.

---

## Slide Types

Plumette provides four slide kinds built on the same `Slide` model:

- **Content slide (default):** `Slide("Title")` or `deck.add_slide("Title")`
  (omit `title` for titleless layouts).
- **Cover slide:** `deck.add_cover("Deck Title", subtitle="Optional Subtitle")`
  — centered title and subtitle; chrome hidden by default.
- **Section divider:** `deck.add_section("Part 2: JPA", subtitle="ORM Basics")`
  — centered transition slide; chrome hidden by default.
- **Bumper slide:** `deck.add_bumper("logo.png")` or `Slide.bumper(Svg(...))`
  — centered standalone graphic on a clean canvas; chrome hidden by default.

---

## Layouts and Containers

Every `Slide` is a vertical-flow `Container`. Blocks added to a `Slide` or
sub-container stack top-to-bottom and never overlap:

```python
s = Slide("Architecture")
s.paragraph("Introductory context spanning the full slide width.")

# Split the area below the paragraph into a 30/70 two-column layout
left, right = s.split(30)  # accepts 30 or 0.30
left.numbered(["Fetch", "Decode", "Execute"])
right.image("pipeline.svg")
```

### Splitting Methods

Available on `Slide` and any child `Container` (nestable to any depth):

- `left, right = c.split(30, gap=None, valign="top")`
  Two-column horizontal split; accepts a fraction (`0.30`) or percentage (`30`).
- `c1, c2, c3 = c.columns(1, 2, 1, gap=None, valign="top")`
  Arbitrary N-column split; positive weights are normalized automatically.
- `top, bottom = c.rows(40, 60, gap=None)`
  Vertical split; nest inside any column (`top_r, bot_r = right.rows(50, 50)`).
- `before, after = c.compare(arrow=True, gap=None, valign="top")`
  Side-by-side comparison with an optional center arrow.

---

## Rich Inline Text

Inline markup works in slide titles, headings, paragraphs, bullets, numbered
items, table cells, callouts, and captions, and supports arbitrary nesting:

| Syntax | Result |
| :--- | :--- |
| `**bold**` | **bold** |
| `*italic*` | *italic* |
| `***bold italic***` | ***bold italic*** |
| `__underline__` | underlined text |
| `==highlight==` | yellow highlighter (does not force bold) |
| `` `inline code` `` | monospace pill |
| `$O(n \log n)$` | inline LaTeX math |
| `[warning](color:#C00000)` | colored span (hex or named color) |
| `\*`, `\_`, `\$`, `\\` | literal escaped character |

Nested example:

```python
s.paragraph("**Bold with *italic*, __underline__, and ==highlight==.**")
```

---

## Lists

Both `.bullets(...)` and `.numbered(...)` take a flat list of strings. Indent a
line by two spaces per nesting level for sub-bullets:

```python
s.bullets([
    "**One-to-one**",
    "  Maps one entity to a single target via **@OneToOne**.",
    "**One-to-many**",
    "  Parent holds a collection via **@OneToMany**.",
])

s.numbered([
    "Create an `EntityManagerFactory`.",
    "Start a transaction.",
    "Persist and commit.",
], start=1)
```

Top-level bullets use `Theme.body_pt` and step down cleanly for nested levels
(`sub_bullet_pt`, `sub_sub_bullet_pt`). Numbered lists keep outer numbering
intact even when items contain nested bullet sub-items.

---

## Code Blocks

`.code(...)` renders a light-theme bordered monospace panel with optional syntax
highlighting, line numbers, full-line yellow highlights, and substring
highlights:

```python
s.code(
    source_code,
    lang="java",
    highlight_lines=[4, 7],        # 1-based line numbers
    line_numbers=False,
    border=True,
    caption="Listing 1: Persisting an entity",
)
```

To highlight specific substrings within lines (for example, arguments inside
commented SQL statements), pass `highlight_spans=[...]`:

```python
s.code(
    sql_snippet,
    highlight_lines=[1, 2],
    highlight_spans=['"insert into emp values(1)"'],
)
```

---

## Tables and Math

### Tables

```python
s.table(
    headers=["Operation", "Time", "Notes"],
    rows=[
        ["Lookup", r"$O(\log n)$", "**B-tree** *index*"],
        ["Insert", r"$O(1)$", "==Amortized== append"],
    ],
    col_widths=[30, 20, 50],
    align=["left", "center", "left"],
    caption="Table 1: Index operations",
)
```

### Display Math

Use raw Python strings (`r"..."`) so backslashes pass straight through to the
offline LaTeX math transpiler:

```python
s.math(
    r"\text{Throughput} = \frac{N}{T_{\text{commit}}} \le \sum_{i=1}^{k} \frac{B_i}{L_i}",
    caption="Effective transaction throughput bound",
)
```

Supported LaTeX constructs include fractions (`\frac`), roots (`\sqrt`,
`\sqrt[n]`), big operators (`\sum`, `\prod`, `\int`, `\lim`), Greek letters,
relations and arrows, `\text`/`\mathbf`/`\mathbb`/`\mathcal`, accents
(`\hat`, `\bar`, `\vec`), `\left`/`\right`, matrices (`bmatrix`, `pmatrix`,
`vmatrix`), and `cases`.

---

## Images, SVGs, and Backgrounds

Pass file paths directly to `.image(...)` (`.png`, `.jpg`, `.jpeg`, `.gif`,
`.webp`, `.svg`):

```python
s.image("diagram.png", caption="System diagram", border=False, max_height=4.0)
```

For in-memory graphics, wrap them explicitly with typed `Image` or `Svg`
objects:

```python
from plumette import Image, Svg

s.image(Image.from_bytes(png_bytes))
s.svg(Svg('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 50">...</svg>'))
```

### Backgrounds

The default background is pure flat `#FFFFFF`. Set a deck-wide or per-slide
background in one line:

```python
# Flat color
deck = Deck(background="#F8F9FA")

# Full-bleed background image (file path, Image, or Svg)
deck = Deck(background="template_bg.png", background_fit="cover")

# Override a single slide
s = deck.add_slide("Custom Slide", background="#F2F4F8")
```

---

## Themes, Fonts, and Chrome

`Theme` (also aliased as `Style`) is an immutable dataclass holding all layout,
color, and typography tokens. Derive customized themes with `.with_(...)`:

```python
from plumette import Chrome, Deck, Theme

theme = Theme().with_(
    aspect="16:9",            # "16:9", "4:3", "16:10", "square", or (w_in, h_in)
    font="Calibri",
    accent_color="#1E7145",
    body_pt=22.0,
)

chrome = Chrome(
    footer="CS101 · Persistence Programming",
    slide_numbers=True,                     # renders "2", "3", ... by default
    # number_format="{current} / {total}",  # optional override if you want totals
    logo="logo.svg",
    logo_position="top-right",
)

deck = Deck(theme=theme, chrome=chrome, font_paths=["./fonts"])
```

If `Calibri` is not installed on a Linux or macOS machine, Plumette automatically
falls back through `Carlito`, `Liberation Sans`, and `DejaVu Sans` (or any
`.ttf`/`.otf` fonts supplied via `font_paths`).

---

## AutoFit, Validation, and Previews

By default (`autofit=True`), Plumette measures each content slide and gently scales
body text down along `Theme.autofit_steps` (down to `0.65x`) when a slide is
slightly dense. If content still exceeds the slide height at the minimum floor,
it is clipped cleanly rather than spilling onto an unintended extra page.

Run static readability checks—or include live layout overflow detection—before
exporting:

```python
# Static checks (missing assets, overly dense lists/titles)
issues = deck.check()

# Static checks + Typst layout overflow measurement
issues = deck.check(layout=True)

# Fail loudly on any warning, missing asset, or overflow
deck.export_pdf("lecture.pdf", strict=True)
```

To visually inspect rendered slides as PNG images:

```python
png_paths = deck.export_images("preview_slides/", ppi=144)
```

---

## Slide Standards

Good slide density depends on the presentation style:

- **Lecture / Study slides** (university lectures, technical walkthroughs, self-contained reference decks): full-sentence bullets (~10–35 words, `<= 45` max), `<= 6–8` top-level items, `<= 150` words per slide, code blocks `<= 20` lines, and tables `<= 5` columns × `7` rows.
- **Keynote / Talk slides** (live talks where slides support your voice rather than replace it): short scannable phrases (`<= 15–20` words per bullet), `<= 5–6` items, `<= 80–100` words per slide, and heavier use of visuals, comparisons, and whitespace.

`deck.check(layout=True)` defaults to Lecture-style thresholds and reports readability and layout issues as **non-blocking warnings** (only missing media assets fail compilation unless you pass `strict=True`):

- `LONG_TITLE` (`> 80` chars), `TOO_MANY_ITEMS` (`> 8` top-level items), `LONG_BULLET` (`> 45` words), `LONG_PARAGRAPH` (`> 70` words), `TOO_MANY_WORDS` (`> 150` words/slide)
- `LONG_CODE` (`> 20` lines), `LARGE_TABLE` (`> 5` columns or `> 7` rows)
- `AUTOFIT_SHRUNK` (body scaled `<= 0.78x`) and `OVERFLOW` (still overflows at `0.65x` floor)

| Recommended | Not Recommended |
| :--- | :--- |
| **Match density to your style:** full sentences for lecture/study decks; short phrases (`<= 20` words) for live keynotes. | Writing walls of prose on a talk slide, or stripping helpful context from a study deck. |
| **One core idea per slide** with a single-line title (`<= 80` characters). | Packing multiple unrelated topics or multi-line paragraph titles onto one slide. |
| **Flat indented strings** (`"  Sub-item"`) for nested bullets (max 2–3 levels) so deck source stays clean and scannable. | Deeply nested tuples/dicts or 4+ bullet nesting levels. |
| **Visual hierarchy via containers:** use `.split()`, `.compare()`, code blocks, tables, or diagrams to break up dense explanations. | Stacking long raw paragraphs top-to-bottom across the whole slide. |
| **Restrained emphasis:** highlight or bold only the 1–3 key terms or code lines (`highlight_lines`, `==...==`). | Bolding half a sentence or highlighting most lines of a code snippet. |
| **Flat, uncluttered canvas:** white or subtle flat background, generous whitespace, and split slides before AutoFit shrinks below `0.78x`. | Busy photo backgrounds behind body text, or cramming a slide until AutoFit hits the `0.65x` floor. |
