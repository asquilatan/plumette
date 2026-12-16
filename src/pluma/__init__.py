"""Pluma: PDF-first minimalist Python presentation library."""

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
from .validate import PlumaValidationError, ValidationIssue

__version__ = "0.1.0"

__all__ = [
    "Deck",
    "Slide",
    "Container",
    "ListItem",
    "Theme",
    "Style",
    "Chrome",
    "Background",
    "Image",
    "Svg",
    "DEFAULT_THEME",
    "DEFAULT_STYLE",
    "DEFAULT_CHROME",
    "ValidationIssue",
    "PlumaValidationError",
    "__version__",
]
