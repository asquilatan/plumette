"""Plumette: PDF-first minimalist Python presentation library."""

from .media import Image, Svg
from .model import Container, Deck, ListItem, Slide
from .style import (
    DEFAULT_CHROME,
    DEFAULT_STYLE,
    DEFAULT_THEME,
    Background,
    Chrome,
    Style,
    Theme,
)
from .validate import PlumetteValidationError, ValidationIssue

__version__ = "0.1.0"

__all__ = [
    "DEFAULT_CHROME",
    "DEFAULT_STYLE",
    "DEFAULT_THEME",
    "Background",
    "Chrome",
    "Container",
    "Deck",
    "Image",
    "ListItem",
    "PlumetteValidationError",
    "Slide",
    "Style",
    "Svg",
    "Theme",
    "ValidationIssue",
    "__version__",
]
