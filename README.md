# Pluma

A clean, PDF-first Python library for building minimalist, PowerPoint-style lecture presentations without requiring Microsoft PowerPoint, LibreOffice, or a browser.

## Installation

```bash
pip install -e .
```

For development and tests:

```bash
pip install -e ".[dev]"
```

## Quickstart

```python
from pluma import Deck, Slide, Svg

deck = Deck(
    aspect="16:9",            # "16:9", "4:3", "16:10", or (width_in, height_in)
    font="Calibri",           # defaults to Calibri + Calibri Light titles
    background="#FFFFFF",     # flat hex/RGB color, image path, Image, or Svg
    footer="CS101 · Lecture 07",
    slide_numbers=True,
)

deck.add_cover("Persistence Programming", subtitle="JDBC & Java Persistence API")

# Standalone Slide object + 30/70 horizontal split
slide = Slide("Steps to persist an entity object.")
left, right = slide.split(30)
left.numbered([
    "Create an `EntityManagerFactory` object.",
    "Create an `EntityManager` object.",
    "Start a **transaction**.",
    "Create an *entity* object.",
    "__Persist__ the entity.",
    "Commit the ==transaction==.",
])
right.code(
    """EntityManager em = emf.createEntityManager();
em.getTransaction().begin();
em.persist(entity);
em.getTransaction().commit();""",
    lang="java",
    highlight_lines=[3],
)
deck.add(slide)

# Tables & LaTeX math (inline $...$ and display equations)
s2 = deck.add_slide("Complexity Summary")
s2.table(
    headers=["Operation", "Time", "Notes"],
    rows=[
        ["Lookup", r"$O(\log n)$", "**B-tree** *index*"],
        ["Insert", r"$O(1)$", "==Amortized== append"],
    ],
)
s2.math(r"\text{Throughput} = \frac{N}{T_{\text{commit}}}")

# Check readability & layout overflows, then export
issues = deck.check(layout=True)
deck.export_pdf("lecture.pdf")
```

## Key Features

- **PDF-first, zero external apps:** Compiles vector PDFs (and optional PNG slide previews via `deck.export_images(...)`) using embedded Typst.
- **Minimalist Calibri default:** Flat `#FFFFFF` canvas, Calibri Light titles, Calibri body text, Consolas code blocks, with automatic cross-platform font fallbacks.
- **Composable, zero-overlap layouts:** Every `Slide` is a vertical-flow `Container`. Mix paragraphs, lists, tables, code, math, callouts, images, and nested `split()` / `columns()` / `rows()` / `compare()` regions freely.
- **Full nested rich text:** `**bold**`, `*italic*`, `***bold italic***`, `__underline__`, `==highlight==`, `` `code` ``, `$LaTeX math$`, `[text](color:#HEX)`, and backslash escapes.
- **Typed media objects:** Pass image file paths directly or wrap in-memory graphics explicitly with `Image.from_bytes(...)` and `Svg("<svg>...")`.
- **PowerPoint-style AutoFit & overflow diagnostics:** Dense slides scale down cleanly within a readable floor, clip to a single page instead of spilling onto an extra page, and report exact overflows via `deck.check(layout=True)` or `strict=True`.
- **Theme & Chrome tokens:** Customize typography, colors, margins, aspect ratio, background images, footers, slide numbers, and corner logos cleanly via `Theme` and `Chrome`.

## Running the Example & Tests

```bash
python examples/lecture_demo.py
pytest -v
```
