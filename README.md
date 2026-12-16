# Pluma

Pluma is a PDF-first Python library for building minimalist, PowerPoint-style lecture presentations without Microsoft PowerPoint, LibreOffice, or a browser. Write plain Python to compose slides and export deterministic vector PDFs (or PNG previews).

[![CI](https://github.com/asquilatan/pluma/actions/workflows/ci.yml/badge.svg)](https://github.com/asquilatan/pluma/actions/workflows/ci.yml)
[![Release](https://img.shields.io/github/v/release/asquilatan/pluma)](https://github.com/asquilatan/pluma/releases)
[![Python](https://img.shields.io/badge/python-3.10%20%7C%203.11%20%7C%203.12%20%7C%203.13%20%7C%203.14-blue)](pyproject.toml)
[![License: MIT](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)

Licensed under the [MIT License](LICENSE). See [CHANGELOG.md](CHANGELOG.md) for release history.

## Quick Links

- [Installation](#installation)
- [Quickstart](#quickstart)
- [User Guide](GUIDE.md)
- [Features](#features)
- [Changelog](CHANGELOG.md)
- [Contributing](CONTRIBUTING.md)
- [AI Policy](AI_POLICY.md)

## Installation

Install directly from GitHub:

```bash
pip install git+https://github.com/asquilatan/pluma.git
```

For local development:

```bash
git clone https://github.com/asquilatan/pluma.git
cd pluma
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

# Standalone Slide + 30/70 horizontal split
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

## Features

- **PDF-first, zero external apps:** Compiles vector PDFs (`export_pdf`, `to_pdf_bytes`) and PNG slide previews (`export_images`) via embedded Typst.
- **Minimalist Calibri default:** Flat `#FFFFFF` canvas, Calibri Light titles, Calibri body, Consolas code, with automatic cross-platform font fallbacks.
- **Composable, zero-overlap layouts:** Every `Slide` is a vertical-flow `Container`. Mix paragraphs, nested bullets/numbered lists, tables, code blocks, math, callouts, images, and nestable `split()` / `columns()` / `rows()` / `compare()` regions freely.
- **Nested rich inline markup:** `**bold**`, `*italic*`, `***bold italic***`, `__underline__`, `==highlight==`, `` `code` ``, `$LaTeX math$`, `[text](color:#HEX)`, and backslash escapes.
- **Typed media objects:** Pass file paths directly or wrap in-memory graphics explicitly with `Image.from_bytes(...)` and `Svg("<svg>...")`.
- **AutoFit & overflow diagnostics:** Dense slides scale down cleanly within a readable floor, clip to a single page instead of spilling onto an unintended extra page, and surface exact overflows via `deck.check(layout=True)` or `strict=True`.
- **Theme & Chrome tokens:** Configure aspect ratio, fonts, colors, background images, footers, slide numbers, and corner logos cleanly via `Theme` and `Chrome`.

## Running the Example & Tests

```bash
python examples/lecture_demo.py
pytest -v
```
