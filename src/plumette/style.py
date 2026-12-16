"""Theme, Chrome, Background, and Aspect Ratio configuration for Plumette."""

from __future__ import annotations

import re
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Any

from .media import SUPPORTED_MEDIA_EXTS, Image, MediaAsset, Svg, coerce_media

ASPECT_RATIOS: dict[str, tuple[float, float]] = {
    "16:9": (13.333, 7.5),
    "4:3": (10.0, 7.5),
    "16:10": (12.0, 7.5),
    "square": (7.5, 7.5),
}

_NAMED_COLORS: dict[str, str] = {
    "white": "#FFFFFF",
    "black": "#000000",
    "gray": "#808080",
    "grey": "#808080",
    "lightgray": "#E5E5E5",
    "lightgrey": "#E5E5E5",
    "darkgray": "#404040",
    "darkgrey": "#404040",
    "red": "#C00000",
    "blue": "#2B579A",
    "green": "#1E7145",
    "yellow": "#FFFF00",
    "orange": "#D97706",
    "navy": "#1B365D",
}

_HEX_RE = re.compile(r"^#?(?:[0-9a-fA-F]{3}|[0-9a-fA-F]{6})$")


def resolve_aspect(aspect: str | tuple[float, float]) -> tuple[float, float]:
    """Resolve an aspect preset ('16:9', '4:3', '16:10') or (width_in, height_in) tuple."""
    if isinstance(aspect, str):
        key = aspect.strip().lower()
        if key not in ASPECT_RATIOS:
            raise ValueError(
                f"Unknown aspect ratio {aspect!r}. Choose from {sorted(ASPECT_RATIOS)} "
                "or pass a (width_in, height_in) tuple."
            )
        return ASPECT_RATIOS[key]
    if isinstance(aspect, tuple) and len(aspect) == 2:
        w, h = float(aspect[0]), float(aspect[1])
        if w <= 0 or h <= 0:
            raise ValueError(f"Slide dimensions must be positive, got ({w}, {h})")
        return (w, h)
    raise TypeError(f"Expected aspect str or (w, h) tuple, got {type(aspect).__name__}")


def normalize_color(color: str | tuple[int, int, int]) -> str:
    """Normalize a named color, hex string, or (r, g, b) tuple to '#RRGGBB'."""
    if isinstance(color, tuple):
        if len(color) != 3 or not all(isinstance(c, int) and 0 <= c <= 255 for c in color):
            raise ValueError(f"RGB color must be 3 ints in 0..255, got {color!r}")
        return f"#{color[0]:02X}{color[1]:02X}{color[2]:02X}"
    if isinstance(color, str):
        raw = color.strip()
        lower = raw.lower()
        if lower in _NAMED_COLORS:
            return _NAMED_COLORS[lower]
        if _HEX_RE.match(raw):
            digits = raw.lstrip("#")
            if len(digits) == 3:
                digits = "".join(ch * 2 for ch in digits)
            return f"#{digits.upper()}"
        raise ValueError(f"Invalid color specification: {color!r}")
    raise TypeError(f"Unsupported color type: {type(color).__name__}")


def _looks_like_color(value: str) -> bool:
    raw = value.strip()
    return raw.lower() in _NAMED_COLORS or bool(_HEX_RE.match(raw))


@dataclass(frozen=True)
class Background:
    """Pure flat color and/or image background for a slide or deck."""

    color: str = "#FFFFFF"
    image: MediaAsset | None = None
    fit: str = "cover"  # "cover" | "contain" | "stretch"

    def __post_init__(self) -> None:
        object.__setattr__(self, "color", normalize_color(self.color))
        if self.fit not in {"cover", "contain", "stretch"}:
            raise ValueError(f"Background fit must be 'cover', 'contain', or 'stretch', got {self.fit!r}")

    def to_dict(self) -> dict[str, Any]:
        return {
            "color": self.color,
            "image": self.image.to_dict() if self.image else None,
            "fit": self.fit,
        }


BackgroundInput = None | str | Path | tuple[int, int, int] | Image | Svg | Background


def coerce_background(value: BackgroundInput, *, fit: str = "cover") -> Background:
    """Normalize a one-line background argument into a Background object."""
    if value is None:
        return Background(color="#FFFFFF")
    if isinstance(value, Background):
        return value
    if isinstance(value, (Image, Svg)):
        return Background(color="#FFFFFF", image=value, fit=fit)
    if isinstance(value, tuple):
        return Background(color=normalize_color(value))
    if isinstance(value, Path):
        return Background(color="#FFFFFF", image=coerce_media(value), fit=fit)
    if isinstance(value, str):
        if _looks_like_color(value):
            return Background(color=normalize_color(value))
        p = Path(value)
        if p.suffix.lower() in SUPPORTED_MEDIA_EXTS or p.exists():
            return Background(color="#FFFFFF", image=coerce_media(p), fit=fit)
        raise ValueError(
            f"Unrecognized background {value!r}: pass a hex/named color, "
            "an image path (.png/.jpg/.webp/.svg), or an Image/Svg object."
        )
    raise TypeError(f"Unsupported background type: {type(value).__name__}")


@dataclass(frozen=True)
class Chrome:
    """Master edge elements (footer text, slide numbers, optional corner logo)."""

    footer: str | None = None
    slide_numbers: bool = False
    number_format: str = "{current}"  # e.g. "{current}" or "{current} / {total}"
    footer_align: str = "left"
    number_align: str = "right"
    logo: MediaAsset | None = None
    logo_position: str = "top-right"  # top-right | top-left | bottom-left | bottom-right
    logo_height_in: float = 0.35
    show_on_cover: bool = False
    show_on_section: bool = False
    show_on_bumper: bool = False

    def __post_init__(self) -> None:
        for field_name in ("footer_align", "number_align"):
            val = getattr(self, field_name)
            if val not in {"left", "center", "right"}:
                raise ValueError(f"{field_name} must be 'left', 'center', or 'right', got {val!r}")
        if self.logo_position not in {"top-right", "top-left", "bottom-left", "bottom-right"}:
            raise ValueError(f"Invalid logo_position: {self.logo_position!r}")
        if self.logo_height_in <= 0:
            raise ValueError(f"logo_height_in must be positive, got {self.logo_height_in}")

    def with_(self, **overrides: Any) -> Chrome:
        if "logo" in overrides and overrides["logo"] is not None:
            overrides["logo"] = coerce_media(overrides["logo"])
        return replace(self, **overrides)

    def to_dict(self) -> dict[str, Any]:
        return {
            "footer": self.footer,
            "slide_numbers": self.slide_numbers,
            "number_format": self.number_format,
            "footer_align": self.footer_align,
            "number_align": self.number_align,
            "logo": self.logo.to_dict() if self.logo else None,
            "logo_position": self.logo_position,
            "logo_height_in": self.logo_height_in,
            "show_on_cover": self.show_on_cover,
            "show_on_section": self.show_on_section,
            "show_on_bumper": self.show_on_bumper,
        }


@dataclass(frozen=True)
class Theme:
    """Immutable design-token configuration modeled on clean Calibri lecture decks."""

    # Canvas geometry (inches)
    width_in: float = 13.333
    height_in: float = 7.5

    # Margins & spacing (inches)
    margin_left: float = 0.95
    margin_right: float = 0.95
    margin_top: float = 0.72
    margin_bottom: float = 0.65
    footer_margin_bottom: float = 0.48
    cover_subtitle_gap: float = 0.40
    title_gap: float = 0.36
    block_gap: float = 0.22
    column_gap: float = 0.42
    row_gap: float = 0.28

    # Colors
    background: Background = Background("#FFFFFF")
    text_color: str = "#000000"
    muted_color: str = "#555555"
    accent_color: str = "#2B579A"
    highlight_color: str = "#FFEE58"
    code_bg: str = "#F7F8FA"
    code_border: str = "#C8D1DC"
    table_header_bg: str = "#F2F4F8"
    table_border: str = "#D0D7DE"
    callout_bg: str = "#F5F7FA"
    callout_border: str = "#2B579A"

    # Fonts
    title_font: str = "Calibri Light"
    body_font: str = "Calibri"
    code_font: str = "Consolas"
    font_fallbacks: tuple[str, ...] = ("Carlito", "Liberation Sans", "DejaVu Sans")
    code_fallbacks: tuple[str, ...] = ("DejaVu Sans Mono", "Liberation Mono", "Courier New")

    # Typography scale (points)
    cover_title_pt: float = 56.0
    cover_subtitle_pt: float = 24.0
    section_title_pt: float = 48.0
    title_pt: float = 42.0
    heading_pt: float = 26.0
    body_pt: float = 24.0
    sub_bullet_pt: float = 20.5
    sub_sub_bullet_pt: float = 18.5
    code_pt: float = 14.5
    table_pt: float = 18.0
    caption_pt: float = 13.5
    footer_pt: float = 12.0
    line_spacing: float = 1.15
    bullet_gap_pt: float = 16.0
    sub_bullet_gap_pt: float = 8.0
    bullet_group_gap_pt: float = 22.0

    # AutoFit policy
    autofit: bool = True
    autofit_steps: tuple[float, ...] = (1.0, 0.92, 0.85, 0.78, 0.72, 0.65)

    def __post_init__(self) -> None:
        if self.width_in <= 0 or self.height_in <= 0:
            raise ValueError("Theme width_in and height_in must be positive.")
        if not isinstance(self.background, Background):
            object.__setattr__(self, "background", coerce_background(self.background))
        for color_field in (
            "text_color",
            "muted_color",
            "accent_color",
            "highlight_color",
            "code_bg",
            "code_border",
            "table_header_bg",
            "table_border",
            "callout_bg",
            "callout_border",
        ):
            object.__setattr__(self, color_field, normalize_color(getattr(self, color_field)))

    def with_(
        self,
        *,
        aspect: str | tuple[float, float] | None = None,
        font: str | None = None,
        background: BackgroundInput = None,
        background_fit: str = "cover",
        **overrides: Any,
    ) -> Theme:
        """Return a derived Theme with convenient high-level or token-level overrides."""
        updates = dict(overrides)
        if aspect is not None:
            w, h = resolve_aspect(aspect)
            updates["width_in"] = w
            updates["height_in"] = h
        if font is not None:
            updates["body_font"] = font
            if "title_font" not in updates:
                updates["title_font"] = "Calibri Light" if font.lower() == "calibri" else font
        if background is not None:
            updates["background"] = coerce_background(background, fit=background_fit)
        return replace(self, **updates)

    def title_font_stack(self) -> tuple[str, ...]:
        chain = [self.title_font]
        if self.body_font not in chain:
            chain.append(self.body_font)
        for fb in self.font_fallbacks:
            if fb not in chain:
                chain.append(fb)
        return tuple(chain)

    def body_font_stack(self) -> tuple[str, ...]:
        chain = [self.body_font]
        for fb in self.font_fallbacks:
            if fb not in chain:
                chain.append(fb)
        return tuple(chain)

    def code_font_stack(self) -> tuple[str, ...]:
        chain = [self.code_font]
        for fb in self.code_fallbacks:
            if fb not in chain:
                chain.append(fb)
        return tuple(chain)

    def to_dict(self) -> dict[str, Any]:
        return {
            "width_in": self.width_in,
            "height_in": self.height_in,
            "margin_left": self.margin_left,
            "margin_right": self.margin_right,
            "margin_top": self.margin_top,
            "margin_bottom": self.margin_bottom,
            "background": self.background.to_dict(),
            "title_font": self.title_font,
            "body_font": self.body_font,
            "code_font": self.code_font,
            "title_pt": self.title_pt,
            "body_pt": self.body_pt,
            "autofit": self.autofit,
        }


DEFAULT_THEME = Theme()
DEFAULT_CHROME = Chrome()
Style = Theme
DEFAULT_STYLE = DEFAULT_THEME
