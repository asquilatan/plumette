"""Readability standards and asset validation for Plumette decks."""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, Literal

from .richtext import strip_inline

if TYPE_CHECKING:
    from .model import Container, Deck

Severity = Literal["warning", "error"]


@dataclass(frozen=True)
class ValidationIssue:
    """A structural, asset, or readability diagnostic produced for a slide."""

    slide_index: int  # 1-based slide index (0 for deck-level)
    severity: Severity
    code: str
    message: str


class PlumetteValidationError(RuntimeError):
    """Raised in strict mode when validation errors or layout overflows occur."""

    def __init__(self, issues: list[ValidationIssue]) -> None:
        self.issues = list(issues)
        summary = "; ".join(
            f"[slide {i.slide_index}] {i.code}: {i.message}" for i in self.issues
        )
        super().__init__(summary)


def _check_container(
    container: Container,
    slide_idx: int,
    issues: list[ValidationIssue],
    *,
    max_top_items: int,
    max_bullet_words: int,
    max_paragraph_words: int,
    max_code_lines: int,
    max_table_cols: int,
    max_table_rows: int,
) -> int:
    from .model import (
        BulletListBlock,
        CalloutBlock,
        CodeBlock,
        ColumnSplit,
        CompareSplit,
        HeadingBlock,
        ImageBlock,
        NumberedListBlock,
        ParagraphBlock,
        RowSplit,
        TableBlock,
    )

    total_words = 0

    for block in container.blocks:
        if isinstance(block, HeadingBlock):
            total_words += len(strip_inline(block.text).split())
        elif isinstance(block, (BulletListBlock, NumberedListBlock)):
            top_items = [it for it in block.items if it.level == 0]
            if len(top_items) > max_top_items:
                issues.append(
                    ValidationIssue(
                        slide_index=slide_idx,
                        severity="warning",
                        code="TOO_MANY_ITEMS",
                        message=(
                            f"List has {len(top_items)} top-level items (>{max_top_items}); "
                            "consider splitting across two slides."
                        ),
                    )
                )
            for it in block.items:
                words = len(strip_inline(it.text).split())
                total_words += words
                if words > max_bullet_words:
                    issues.append(
                        ValidationIssue(
                            slide_index=slide_idx,
                            severity="warning",
                            code="LONG_BULLET",
                            message=(
                                f"List item has {words} words (>{max_bullet_words}); "
                                "keep slide bullets concise and scannable."
                            ),
                        )
                    )
        elif isinstance(block, ParagraphBlock):
            words = len(strip_inline(block.text).split())
            total_words += words
            if words > max_paragraph_words:
                issues.append(
                    ValidationIssue(
                        slide_index=slide_idx,
                        severity="warning",
                        code="LONG_PARAGRAPH",
                        message=(
                            f"Paragraph has {words} words (>{max_paragraph_words}); "
                            "consider breaking into bullets or splitting the slide."
                        ),
                    )
                )
        elif isinstance(block, CalloutBlock):
            if block.title:
                total_words += len(strip_inline(block.title).split())
            total_words += len(strip_inline(block.text).split())
        elif isinstance(block, CodeBlock):
            n_lines = len(block.source.splitlines())
            if n_lines > max_code_lines:
                issues.append(
                    ValidationIssue(
                        slide_index=slide_idx,
                        severity="warning",
                        code="LONG_CODE",
                        message=(
                            f"Code block has {n_lines} lines (>{max_code_lines}); "
                            "consider trimming or splitting across slides for readability."
                        ),
                    )
                )
        elif isinstance(block, TableBlock):
            ncols = len(block.headers)
            nrows = len(block.rows)
            if ncols > max_table_cols or nrows > max_table_rows:
                issues.append(
                    ValidationIssue(
                        slide_index=slide_idx,
                        severity="warning",
                        code="LARGE_TABLE",
                        message=(
                            f"Table has {ncols} columns and {nrows} data rows "
                            f"(recommended <= {max_table_cols} cols, <= {max_table_rows} rows); "
                            "consider summarizing or splitting."
                        ),
                    )
                )
            for cell in block.headers:
                total_words += len(strip_inline(cell).split())
            for row in block.rows:
                for cell in row:
                    total_words += len(strip_inline(cell).split())
        elif isinstance(block, ImageBlock):
            err = block.media.validate_exists()
            if err:
                issues.append(
                    ValidationIssue(
                        slide_index=slide_idx,
                        severity="error",
                        code="MISSING_ASSET",
                        message=err,
                    )
                )
        elif isinstance(block, ColumnSplit):
            for col in block.columns:
                total_words += _check_container(
                    col,
                    slide_idx,
                    issues,
                    max_top_items=max_top_items,
                    max_bullet_words=max_bullet_words,
                    max_paragraph_words=max_paragraph_words,
                    max_code_lines=max_code_lines,
                    max_table_cols=max_table_cols,
                    max_table_rows=max_table_rows,
                )
        elif isinstance(block, RowSplit):
            for row in block.rows:
                total_words += _check_container(
                    row,
                    slide_idx,
                    issues,
                    max_top_items=max_top_items,
                    max_bullet_words=max_bullet_words,
                    max_paragraph_words=max_paragraph_words,
                    max_code_lines=max_code_lines,
                    max_table_cols=max_table_cols,
                    max_table_rows=max_table_rows,
                )
        elif isinstance(block, CompareSplit):
            total_words += _check_container(
                block.left,
                slide_idx,
                issues,
                max_top_items=max_top_items,
                max_bullet_words=max_bullet_words,
                max_paragraph_words=max_paragraph_words,
                max_code_lines=max_code_lines,
                max_table_cols=max_table_cols,
                max_table_rows=max_table_rows,
            )
            total_words += _check_container(
                block.right,
                slide_idx,
                issues,
                max_top_items=max_top_items,
                max_bullet_words=max_bullet_words,
                max_paragraph_words=max_paragraph_words,
                max_code_lines=max_code_lines,
                max_table_cols=max_table_cols,
                max_table_rows=max_table_rows,
            )

    return total_words


def validate_deck(
    deck: Deck,
    *,
    max_title_chars: int = 80,
    max_top_items: int = 5,
    max_bullet_words: int = 35,
    max_paragraph_words: int = 60,
    max_slide_words: int = 110,
    max_code_lines: int = 15,
    max_table_cols: int = 5,
    max_table_rows: int = 7,
) -> list[ValidationIssue]:
    """Validate deck assets and readability calibrated to clean lecture slides."""
    issues: list[ValidationIssue] = []

    if deck.theme.background.image is not None:
        err = deck.theme.background.image.validate_exists()
        if err:
            issues.append(ValidationIssue(0, "error", "MISSING_ASSET", err))

    if deck.chrome.logo is not None:
        err = deck.chrome.logo.validate_exists()
        if err:
            issues.append(ValidationIssue(0, "error", "MISSING_ASSET", err))

    if not deck.slides:
        issues.append(
            ValidationIssue(0, "warning", "EMPTY_DECK", "Deck contains no slides.")
        )

    for idx, slide in enumerate(deck.slides, start=1):
        if slide.background is not None and slide.background.image is not None:
            err = slide.background.image.validate_exists()
            if err:
                issues.append(ValidationIssue(idx, "error", "MISSING_ASSET", err))
        if slide.chrome is not None and slide.chrome.logo is not None:
            err = slide.chrome.logo.validate_exists()
            if err:
                issues.append(ValidationIssue(idx, "error", "MISSING_ASSET", err))

        if slide.title:
            plain_title = strip_inline(slide.title)
            if len(plain_title) > max_title_chars:
                issues.append(
                    ValidationIssue(
                        slide_index=idx,
                        severity="warning",
                        code="LONG_TITLE",
                        message=(
                            f"Title has {len(plain_title)} characters (>{max_title_chars}); "
                            "consider shortening for single-line clarity."
                        ),
                    )
                )

        slide_words = _check_container(
            slide,
            idx,
            issues,
            max_top_items=max_top_items,
            max_bullet_words=max_bullet_words,
            max_paragraph_words=max_paragraph_words,
            max_code_lines=max_code_lines,
            max_table_cols=max_table_cols,
            max_table_rows=max_table_rows,
        )
        if slide_words > max_slide_words:
            issues.append(
                ValidationIssue(
                    slide_index=idx,
                    severity="warning",
                    code="TOO_MANY_WORDS",
                    message=(
                        f"Slide has {slide_words} words (>{max_slide_words}); "
                        "consider splitting across two slides."
                    ),
                )
            )

    return issues
