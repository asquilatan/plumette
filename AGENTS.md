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
    "Commit the **transaction**.",
])
right.code(source_code, lang="java")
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
- **Pre-authoring planning, source fidelity & voice:**
  - For long or chapter decks, plan first with a **short topic-group outline** grouped by idea clusters—not per-slide scripts.
  - Follow the source's actual structure, edition, terminology, and examples; never invent unrelated cold-open hooks or anachronistic concepts the author did not discuss.
  - Write in an **impersonal third-person lecture voice** (never first-person `I`), as if presenting the author's material directly.
  - Pace slides proportionally to the source's depth; use **progressive reveals** (highlighting one layer or region at a time) instead of repeating an identical dense overview graphic on consecutive slides.
- **Slide readability & standards (Lecture / Study decks only):**
  - **Capabilities-first, zero slide-count cap:** Plumette imposes no slide-count limit—long lecture decks (`60–90+` slides) are completely fine. Spread ideas generously across slides instead of compressing a lecture into fewer slides.
  - **Target `1.00x–0.92x` AutoFit:** Slides at full size (`1.00x`) or mild `0.92x` scaling are healthy and do not warn. Split or trim before AutoFit shrinks to `<= 0.85x` (which emits `AUTOFIT_SHRUNK`; floor is `0.65x`).
  - **Calibrated lecture density:** single-line Title Case titles `<= 80` chars; `<= 5` top-level list items; full-sentence top-level bullets `~15–30` words (`<= 35` max), using short fragments only for sub-bullets and diagram labels; paragraphs `<= 60` words; `<= 110` prose words/slide; code blocks `<= 15` lines (at `1.00x`); tables `<= 5` cols × `7` rows.
  - **Headers & deck cadence:** Keep plain, uncluttered titles (avoid decorative accent rules or redundant section kickers); optional soft-gray Table of Contents / Agenda re-orientation slides (`background=#F1F3F5` with bold dark active chapter + muted gray remaining chapters) work well for long decks.
  - **Narrative flow & transitions:** Use smooth **transition statements** to introduce new concepts—never jump abruptly to a new topic or list disconnected fragments. Frame lists and diagrams with a lead-in sentence; prefer flat indented strings (`"  Sub-item"`) in `.bullets()` / `.numbered()` over deeply nested tuples or dicts (max 2–3 levels).
  - **Prose & diagram text:** Prose must **teach the concept directly** and connect to what is drawn—never write meta-sentences that merely narrate the picture (e.g., *"A diagram shows..."*). **Text inside diagrams is a last resort—use it ONLY if necessary:** keep only bare, self-evident spatial anchors (`Shoulder`, `Elbow`, `Wall`); never dump unexplained shorthand, math notation, or jargon pills (`v1: 0.70...`, `Inset: perturbed normals`); every diagram label must map 1-to-1 to what the slide prose already explains.
  - **Domain-native visuals & anti-repetition choreography:** Illustrate the **actual object, geometry, scene, or math—never default to generic rounded-box-and-arrow flowcharts.** Ask what the concept physically or mathematically looks like (e.g., triangulated wireframe arm with internal bones for skinning; intersecting half-space planes vs. triangulated dome; top-down floorplan for frustum culling/PVS; side-elevation camera-wall schematic; 2D trajectory plot for analytic vs. numerical simulation; or real images/code/tables). Rotate layouts across consecutive slides—never repeat the same template back-to-back (e.g., 40/60 bullets-left + diagram-right): mix `38/62` text-left/visual-right, `62/38` visual-left/text-right, `50/50` comparison split (`compare(arrow=False)` with short captions and no bullet wall), top lead-in + full-width schematic/plot, top 2-column math/code + bottom plot/diagram, paragraph + bullets, clean bullets, tables, and soft-gray Agenda/TOC (`#F1F3F5`). Reserve state graphs, hub-and-spoke maps, dot-free orthogonal hierarchy trees, and sequence diagrams (up to ~8 interactions) for genuine state machines, taxonomies, or protocols—never as a default crutch for spatial/physical topics; avoid generic flat horizontal box-pipelines and junction dots at orthogonal intersections.
  - **Clean minimalist style & visual restraint:** Use **clean, minimalist, flat geometric/schematic vector drawings** plus plots, code-memory layouts, tables, code, or math—**no cartoons, photos, or screenshots**. Do not draw diagrams unless necessary; never add decorative clip-art or literal filler drawings for a passing word (e.g., an apple for apples). Only draw when the visual genuinely clarifies the core idea; otherwise use clean bullets, paragraph + bullets, tables, code, or equations. Prefer `.split()`, `.compare()`, code blocks, tables, and diagrams over walls of raw paragraphs; vary block types for visual rhythm.
  - **Emphasis & code:** Prefer **`**bold**`** or **muted dark colored bold** (`[**term**](color:#...)`) for key terms. `==highlight==` and code `highlight_lines` are supported **when explicitly requested**, not recommended by default—keep prose and code unhighlighted unless asked.
  - **Muted, semantic color theory:** Apply color ONLY when it carries clear domain meaning, using calm muted tones: active/rendered/primary = muted steel-blue (`#2B5B84`), highlight/event/collision/warning = muted ochre (`#B47A2A`), blocked/occluded/error = muted brick-red (`#A04A4A`), inactive/culled/neutral = slate grays (`#475569`–`#F1F5F9`). Keep neutral taxonomies and org charts strictly neutral slate; avoid sharp, bright, or neon primaries.
  - **SVG geometry hygiene:** **Z-order:** emit background fills/gridlines/axes first, connectors/rays/arrows second, opaque shapes/nodes third, and minimal text labels last—lines must never cut across node text. **Bounds & clearance:** keep every shape and label pill comfortably inside `viewBox` with margin; never let lines or arrows pass through text (use generous offsets or opaque `#FFFFFF` pill halos).
  - **Verify before export:** Always run `deck.check(layout=True)` (non-blocking warnings for readability, `AUTOFIT_SHRUNK`, and `OVERFLOW`; errors for missing assets) and aim for zero warnings; use `deck.export_pdf(out.pdf, strict=True)` to fail on any warning, missing asset, or overflow. Export PNGs via `deck.export_images(preview_dir/)` and **visually inspect** rendered slides for clipped labels, z-order bugs, physical/math inaccuracies, or repetitive layouts before finalizing.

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
