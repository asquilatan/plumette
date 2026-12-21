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
slightly dense. Mild scaling to `0.92x` is considered healthy and does not emit a
layout warning; slides that require `<= 0.85x` emit `AUTOFIT_SHRUNK` so you can
split or trim them before exporting. If content still exceeds the slide height at
the minimum floor, it is clipped cleanly rather than spilling onto an unintended
extra page.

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

Plumette is designed for **Lecture / Study decks** (university lectures, technical walkthroughs, self-contained reference decks):

- **Capabilities-first, zero slide-count cap:** Plumette imposes no slide-count limit—long lecture decks (`60–90+` slides) are completely fine. Spread ideas generously across slides instead of compressing a lecture into fewer slides.
- **Target `1.00x–0.92x` AutoFit:** Slides at full size (`1.00x`) or mild `0.92x` scaling are healthy and do not warn. Split or trim before AutoFit shrinks to `<= 0.85x` (which emits `AUTOFIT_SHRUNK`; floor is `0.65x`).
- **Calibrated lecture density:** single-line Title Case titles `<= 80` chars; `<= 5` top-level list items; full-sentence top-level bullets `~15–30` words (`<= 35` max), using short fragments only for sub-bullets and diagram labels; paragraphs `<= 60` words; `<= 110` prose words/slide; code blocks `<= 15` lines (at `1.00x`); tables `<= 5` cols × `7` rows.
- **Headers & deck cadence:** Keep plain, uncluttered titles (avoid decorative accent rules or redundant section kickers); optional soft-gray Table of Contents / Agenda re-orientation slides (`background=#F1F3F5` with bold dark active chapter + muted gray remaining chapters) work well for long decks.
- **Narrative flow & transitions:** Use smooth **transition statements** to introduce new concepts—never jump abruptly to a new topic or list disconnected fragments. Frame lists and diagrams with a lead-in sentence; prefer flat indented strings (`"  Sub-item"`) in `.bullets()` / `.numbered()` over deeply nested tuples or dicts (max 2–3 levels).
- **Emphasis & code:** Prefer **`**bold**`** or **muted dark colored bold** (`[**term**](color:#...)`) for key terms. `==highlight==` and code `highlight_lines` are supported **when explicitly requested**, not recommended by default—keep prose and code unhighlighted unless asked.

### Pre-Authoring Planning, Source Fidelity, and Voice

- For long or chapter decks, plan first with a **short topic-group outline** grouped by idea clusters—not per-slide scripts.
- When adapting a textbook, paper, or reference, follow the source's actual structure, edition, terminology, and examples—do not invent unrelated cold-open hooks or anachronistic concepts the author did not discuss.
- Write in an **impersonal third-person lecture voice** (never first-person `I`), as if presenting the author's material directly.
- Pace slides proportionally to the source's depth; use **progressive reveals** (highlighting one layer or region at a time) instead of repeating an identical dense overview graphic on consecutive slides.

### Domain-Native Visual Thinking and Anti-Repetition Choreography

- **Illustrate the actual object, geometry, scene, or math—never default to generic rounded-box-and-arrow flowcharts.** Ask what the concept physically or mathematically looks like: a triangulated wireframe arm with internal bones for skinning, intersecting half-space planes vs. a triangulated dome for geometry, a top-down architectural floorplan for frustum culling/PVS, a side-elevation camera-wall schematic, a 2D trajectory plot for analytic vs. numerical simulation, or real images/code/tables.
- **Choreograph layout variety across consecutive slides:** Never stamp the same template back-to-back (e.g., `40/60` bullets-left + diagram-right). Rotate deliberately across `38/62` text-left/visual-right, `62/38` visual-left/text-right, `50/50` visual comparison cards (`compare(arrow=False)` with short captions and no bullet wall), top lead-in + full-width schematic/plot, top 2-column math/code + bottom plot/diagram, paragraph + bullets, clean bullet slides, tables, and soft-gray Agenda/TOC dividers (`#F1F3F5`).
- Reserve state graphs, hub-and-spoke maps, dot-free orthogonal hierarchy trees, and sequence diagrams (up to ~8 interactions) for concepts that are genuinely state machines, taxonomies, or protocols—never as a default crutch for spatial/physical topics. For genuinely dynamic systems, dynamic non-linear diagrams are preferred; use stacked/sequential layouts only when the topic is inherently layered, and avoid generic flat horizontal box-pipelines and junction dots at orthogonal line intersections.
- Prefer visual-first layouts (40/60 framing + SVG diagram, 50/50 visual comparison cards, top framing + full-width diagram) over text-only bullet walls; prefer `.split()`, `.compare()`, code blocks, tables, and diagrams over walls of raw paragraphs; vary block types across slides for visual rhythm.

### Prose and Diagram Text Relationship

- Prose must **teach the concept directly** and connect to what is drawn—never write meta-sentences that merely narrate the picture (e.g., *"A diagram shows..."*).
- **Text inside diagrams is a last resort—use it ONLY if necessary.** Keep diagram labels to bare, self-evident spatial anchors (`Shoulder`, `Elbow`, `Wall`). Never dump unexplained shorthand, math notation, or jargon pills inside a drawing (`v1: 0.70...`, `Inset: perturbed normals`); every label in a diagram must map 1-to-1 to what the slide prose already explains.

### Clean Minimalist Visual Style and No Decorative Filler

- Use **clean, minimalist, flat geometric/schematic vector drawings** (plus plots, code-memory layouts, tables, code, and math). **No cartoons, no photos, no screenshots.**
- **Do not draw diagrams unless necessary:** Never add decorative clip-art or literal filler drawings for a passing word (e.g., do not draw an apple just because a slide mentions apples). Only draw when the visual genuinely clarifies the slide's core idea; otherwise use clean bullets, paragraph + bullets, tables, code, or equations.
- When a visual is warranted, domain-native vector geometry is preferred over ordinary boxes; keep strokes and fills flat, calm, and schematic.

### Muted Semantic Color Theory

- Apply color ONLY when it carries clear domain meaning, using calm muted tones:
  - active/rendered/primary = muted steel-blue (`#2B5B84`)
  - highlight/event/collision/warning = muted ochre (`#B47A2A`)
  - blocked/occluded/error = muted brick-red (`#A04A4A`)
  - inactive/culled/neutral = slate grays (`#475569`–`#F1F5F9`)
- Keep neutral taxonomies and org charts strictly neutral slate; avoid sharp, bright, or neon primaries.

### SVG Geometry Hygiene and Mandatory Visual Verification

- **Z-order:** Emit background fills/gridlines/axes first, connectors/rays/arrows second, opaque shapes/nodes third, and minimal text labels last—lines must never cut across node text.
- **Bounds & clearance:** Keep every shape and label pill comfortably inside `viewBox` with margin; never let lines or arrows pass through text (use generous offsets or opaque `#FFFFFF` pill halos).
- **Visual inspection loop:** Always run `deck.check(layout=True)` (aim for zero warnings; use `deck.export_pdf(..., strict=True)`), and export PNGs via `deck.export_images(...)` to visually inspect rendered slides for clipped labels, z-order bugs, physical/math inaccuracies, or repetitive layouts before finalizing.

`deck.check(layout=True)` uses these Lecture / Study thresholds and reports readability and layout issues as **non-blocking warnings** (only missing media assets fail compilation unless you pass `strict=True`):

- `LONG_TITLE` (`> 80` chars), `TOO_MANY_ITEMS` (`> 5` top-level items), `LONG_BULLET` (`> 35` words), `LONG_PARAGRAPH` (`> 60` words), `TOO_MANY_WORDS` (`> 110` words/slide)
- `LONG_CODE` (`> 15` lines), `LARGE_TABLE` (`> 5` columns or `> 7` rows)
- `AUTOFIT_SHRUNK` (body scaled `<= 0.85x`) and `OVERFLOW` (still overflows at `0.65x` floor)

| Recommended | Not Recommended |
| :--- | :--- |
| **Capabilities-first, zero slide-count cap:** spread ideas generously across long lecture decks (`60–90+` slides) at `1.00x–0.92x` AutoFit. | Compressing a lecture into fewer slides, or letting AutoFit shrink to `<= 0.85x` toward the `0.65x` floor. |
| **Calibrated lecture density:** single-line Title Case titles `<= 80` chars; `<= 5` top-level items; full-sentence top-level bullets `~15–30` words (`<= 35` max); paragraphs `<= 60` words; `<= 110` prose words/slide; code blocks `<= 15` lines (at `1.00x`); tables `<= 5` cols × `7` rows. | Short fragments as top-level bullets, walls of prose, or slides exceeding the readability thresholds. |
| **Headers & deck cadence:** keep plain, uncluttered titles and use optional soft-gray Table of Contents / Agenda re-orientation slides (`background=#F1F3F5` with bold dark active chapter + muted gray remaining chapters) for long decks. | Decorative accent rules, redundant section kickers, or packing multiple unrelated topics onto one slide. |
| **Narrative flow & transitions:** use smooth **transition statements** and lead-in sentences to introduce concepts and frame lists/diagrams; use flat indented strings (`"  Sub-item"`) for nesting (max 2–3 levels). | Jumping abruptly to a new topic, listing disconnected fragments, deeply nested tuples/dicts, or 4+ nesting levels. |
| **Source fidelity & voice:** plan long decks with a short topic-group outline; follow the source's structure, edition, terminology, and examples; write in impersonal third-person voice; pace to source depth with progressive reveals. | Inventing unrelated cold-open hooks or anachronisms, first-person `I` narration, or repeating an identical dense overview graphic on consecutive slides. |
| **Prose & diagram text:** prose teaches the concept directly and connects to the drawing; diagram text is a last resort limited to bare spatial anchors (`Shoulder`, `Elbow`, `Wall`) that map 1-to-1 to prose. | Meta-sentences that merely narrate the picture ("A diagram shows..."), unexplained shorthand/math/jargon pills inside drawings, or decorative filler clip-art. |
| **Domain-native visuals & layout rhythm:** illustrate the actual object, geometry, scene, or math—never generic rounded-box flowcharts; rotate layouts across `38/62`, `62/38`, `50/50` cards, full-width schematics/plots, math/code headers, paragraphs, bullets, and tables. | Repeating the same template back-to-back, using state/hub/tree/sequence diagrams as a crutch for spatial/physical topics, generic flat horizontal box-pipelines, junction dots, cartoons, photos, or screenshots. |
| **Muted, semantic color theory:** color diagram elements only for clear domain meaning—steel-blue `#2B5B84` active/rendered/primary, ochre `#B47A2A` event/collision/warning, brick-red `#A04A4A` blocked/occluded/error, slate grays `#475569`–`#F1F5F9` neutral/culled; keep neutral taxonomies/org charts neutral slate. | Arbitrary node colors, or sharp, bright, neon primaries. |
| **SVG geometry hygiene:** enforce z-order (background fills/gridlines → connectors/rays → opaque shapes → text labels), keep all shapes and label pills inside `viewBox` with margin, and use opaque `#FFFFFF` pill halos so lines never cross text. | Lines cutting through text, labels or shapes clipped by the viewBox, or connectors drawn above labels. |
| **Verify before finalizing:** run `deck.check(layout=True)`, aim for zero warnings, use `deck.export_pdf(out.pdf, strict=True)` to fail on warnings/missing assets/overflow, and inspect PNGs from `deck.export_images(preview_dir/)` for clipping, z-order bugs, physical/math inaccuracies, and layout repetition. | Exporting without layout checks, strict mode, or visual inspection of rendered slides. |
