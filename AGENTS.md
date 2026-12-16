# AGENTS.md — Working With & Contributing to Plumette

## What Plumette Is
**Plumette** (`import plumette`) is a PDF-first Python library for building minimalist, PowerPoint-style lecture presentations (defaulting to flat `#FFFFFF` white background, 16:9 canvas, Calibri Light titles, and Calibri body text) without requiring PowerPoint, LibreOffice, or a browser.

Internal PDF/PNG compilation uses `typst` (`pip install typst`), hidden behind a backend-agnostic Document Model (IR) so future exporters (such as `.export_pptx()`) can target the exact same `Deck` object.

---

## Authoring Slides With Plumette (For AI Agents Generating Decks)

### Minimal Pattern
```python
from plumette import Deck, Slide, Svg, Image

deck = Deck(
    aspect="16:9",            # "16:9" | "4:3" | "16:10" | (width_in, height_in)
    font="Calibri",           # defaults to Calibri + Calibri Light titles
    background="#FFFFFF",     # flat color hex/RGB, image path, Image, or Svg
    footer=None,              # optional footer text (off by default)
    slide_numbers=False,      # optional page numbers (off by default)
)

deck.add_cover("Topic Title", subtitle="Optional Subtitle")

# Standalone Slide + deck.add(...) OR fluent deck.add_slide(...)
slide = Slide("Steps to persist an entity object.")
left, right = slide.split(30)  # 30/70 horizontal split (or split(0.30))
left.numbered([
    "Create an `EntityManagerFactory` object.",
    "Create an `EntityManager` object.",
    "Start a **transaction**.",
    "Create an *entity* object.",
    "__Persist__ the entity.",
    "Commit the ==transaction==.",
])
right.code(source_code, lang="java", highlight_lines=[4, 7])
deck.add(slide)

deck.export_pdf("deck.pdf")
```

### Slide & Container Rules
- Every `Slide` IS a vertical-flow `Container`: stack `.heading()`, `.paragraph()` (alias `.text()`), `.bullets()`, `.numbered()`, `.image()`, `.svg()`, `.code()`, `.table()`, `.math()`, `.callout()`, and `.spacer()` in any order—blocks never overlap.
- Divide any `Slide` or `Container` at any depth with:
  - `left, right = container.split(30)` (shorthand 2-column split; accepts `0.30` or `30`)
  - `c1, c2, c3 = container.columns(1, 2, 1)` (auto-normalized weights)
  - `top, bottom = container.rows(35, 65)` (vertical split)
  - `before, after = container.compare(arrow=True)` (side-by-side comparison)
- **Typed media objects:** Pass file paths to `.image("fig.png")`, or wrap in-memory media explicitly with `Image.from_bytes(data)` or `Svg("<svg>...</svg>")` (never pass raw SVG XML as a plain string to `.image()`).
- **Rich inline markup** works in titles, headings, paragraphs, lists, table cells, callouts, and captions:
  - `**bold**`, `*italic*`, `***bold italic***`, `__underline__`, `==highlight==`, `` `code` ``, `$inline LaTeX math$`, `[text](color:#C00000)`, arbitrary nesting, and backslash escapes (`\*`, `\$`).
- **Slide readability & standards:**
  - Adapt density to presentation style: **Lecture / Study decks** support concise full-sentence bullets (~10–35 words, `<= 45` max, `<= 6–8` items, `<= 150` words/slide); **Keynote / Talk decks** should stay tighter (`<= 15–20` words/bullet, `<= 5–6` items, `<= 80–100` words/slide).
  - Keep one clear idea per slide with a single-line title (`<= 80` chars), code blocks `<= 20` lines, and tables `<= 5` cols × `7` rows.
  - Prefer flat indented strings (`"  Sub-item"`) in `.bullets()` / `.numbered()` over deeply nested tuples or dicts.
  - Prefer `.split()`, `.compare()`, code blocks, tables, and diagrams over walls of raw paragraphs; keep emphasis restrained (`highlight_lines`, `==...==` on only the key lines/terms).
  - AutoFit gently scales down slightly dense slides down to a readable floor (`0.65x`) and clips rather than spilling onto an accidental extra page; split slides before AutoFit shrinks to `<= 0.78x`.
  - Run `deck.check(layout=True)` (non-blocking warnings for readability, `AUTOFIT_SHRUNK`, and `OVERFLOW`; errors for missing assets) or `deck.export_pdf("out.pdf", strict=True)`.
  - Use `deck.export_images("preview_dir/")` when you need PNG renderings to visually inspect generated slides.

---

## Contributing to Plumette (Architecture & Repo Rules)

### Module Boundaries (`src/plumette/`)
- `style.py` — Immutable `Theme` (alias `Style`), `Chrome`, `Background`, aspect presets, color normalization. Pure Python; no backend imports.
- `media.py` — Typed `Image` and `Svg` media value objects. Pure Python.
- `richtext.py` — Recursive-descent inline markup AST parser (`parse_inline`, `strip_inline`). Pure Python.
- `latex_math.py` — Offline LaTeX math → Typst math transpiler. Pure Python.
- `model.py` — Backend-agnostic IR (`Deck`, `Slide`, `Container`, and block dataclasses). Keep free of Typst/PPTX coupling; lazy-import backends inside export methods only.
- `validate.py` — `ValidationIssue`, `PlumetteValidationError`, static readability/asset checks.
- `backends/typst_pdf.py` — Only module allowed to import `typst`. Stages media into a temporary root, runs AutoFit measurement, and compiles PDF/PNG bytes.

### Repository Hygiene
- **Keep planning documents out of this repository.** Design notes and plans belong outside the repo.
- **Commit atomically:** One focused logical change per commit.
- **Verify before committing:**
  ```powershell
  pytest -v --basetemp=.pytest_tmp
  ```
  (Clean up `.pytest_tmp` if created.)
