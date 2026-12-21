# Changelog

All notable changes to Plumette are documented here.

## [0.1.3] - 2026-12-22

### Changed
- Tightened default `deck.check()` readability thresholds to calibrated Lecture / Study targets: `TOO_MANY_ITEMS` (`> 5` top-level items), `LONG_BULLET` (`> 35` words), `LONG_PARAGRAPH` (`> 60` words), `TOO_MANY_WORDS` (`> 110` prose words/slide), and `LONG_CODE` (`> 15` lines).
- Lowered the `AUTOFIT_SHRUNK` warning threshold from `<= 0.78x` to `<= 0.85x`, so mild `0.92x` scaling stays warning-free.
- Expanded authoring guidance in `GUIDE.md` and `AGENTS.md` covering pre-authoring planning, source fidelity and voice, domain-native visuals, anti-repetition layout choreography, muted semantic colors, and SVG geometry hygiene.

## [0.1.2] - 2026-12-16

### Added
- Non-blocking slide quality warnings in `deck.check(layout=True)`: `TOO_MANY_WORDS` (`> 150` prose words/slide), `LONG_CODE` (`> 20` lines), `LARGE_TABLE` (`> 5` columns or `> 7` rows), and `AUTOFIT_SHRUNK` (when AutoFit scales a slide body down to `<= 0.78x`).
- Documented Lecture / Study vs. Keynote / Talk slide density standards in `GUIDE.md` and `AGENTS.md`.

## [0.1.1] - 2026-12-16

### Changed
- Raised footer vertical offset (`Theme.footer_margin_bottom = 0.48in`) and automatically reserved bottom body clearance when footer or slide numbers are shown.
- Replaced Typst's implicit cover paragraph spacing with an explicit `Theme.cover_subtitle_gap` (`0.40in`) for clean title-to-subtitle balance.
- Tightened intra-item line leading (`0.40em`), widened inter-item spacing (`bullet_gap_pt = 16.0`), and added hierarchy-aware group separation (`bullet_group_gap_pt = 22.0`) between nested sub-bullets and the next top-level bullet.
- Switched `CalloutBlock` from a left-only accent bar to a full container border (`1.2pt`, `3pt` radius).
- Slightly scaled inline code (`0.82em` → `0.78em`) so long identifiers stay cleanly inside narrow columns.
- Updated `examples/lecture_demo.py` and `GUIDE.md` to use bare default slide numbers and flat indented bullet lists, and documented Slide Standards in `GUIDE.md`.

## [0.1.0] - 2026-12-16

Initial release of Plumette.

### Added
- PDF-first Python API (`Deck`, `Slide`, `Container`) with pure backend-agnostic Document Model (IR) ready for future exporters.
- Embedded Typst compilation backend (`deck.export_pdf`, `deck.to_pdf_bytes`, `deck.export_images`) requiring no PowerPoint, LibreOffice, or browser installation.
- Minimalist PowerPoint-style defaults: 16:9 canvas, pure flat `#FFFFFF` background, Calibri Light titles, Calibri body, Consolas code, and cross-platform font fallbacks.
- Composable vertical-flow containers with arbitrary nestable `split()`, `columns()`, `rows()`, and `compare(arrow=True)` layouts.
- Immutable `Theme` (alias `Style`) and `Chrome` (optional footer, slide numbers, corner logo; auto-hidden on covers/sections/bumpers).
- Explicit typed media objects: `Image` (`from_file`, `from_bytes`) and `Svg` (inline XML or `from_file`).
- Recursive rich-text inline markup (`**bold**`, `*italic*`, `***bold italic***`, `__underline__`, `==highlight==`, `` `code` ``, `$LaTeX$`, `[text](color:#HEX)`, and backslash escapes).
- Offline LaTeX-to-Typst math transpiler for inline and display equations.
- Syntax-highlighted code blocks with `#FFEE58` line and substring highlighting, tables, and callouts.
- PowerPoint-style AutoFit down to a readable floor, single-page overflow clipping, and `deck.check(layout=True)` / `strict=True` diagnostics.
- PEP 561 `py.typed` typing marker.
