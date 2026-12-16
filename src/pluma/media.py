"""Typed media value objects (Image and Svg) for Pluma."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

SUPPORTED_RASTER_EXTS: frozenset[str] = frozenset(
    {".png", ".jpg", ".jpeg", ".gif", ".webp"}
)
SUPPORTED_VECTOR_EXTS: frozenset[str] = frozenset({".svg"})
SUPPORTED_MEDIA_EXTS: frozenset[str] = SUPPORTED_RASTER_EXTS | SUPPORTED_VECTOR_EXTS

_FORMAT_TO_EXT: dict[str, str] = {
    "png": ".png",
    "jpg": ".jpg",
    "jpeg": ".jpg",
    "gif": ".gif",
    "webp": ".webp",
}


def _detect_raster_format(data: bytes) -> str:
    if data.startswith(b"\x89PNG\r\n\x1a\n"):
        return "png"
    if data.startswith(b"\xff\xd8\xff"):
        return "jpeg"
    if data.startswith((b"GIF87a", b"GIF89a")):
        return "gif"
    if len(data) >= 12 and data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return "webp"
    raise ValueError(
        "Could not detect image format from bytes; pass explicit fmt='png'|'jpeg'|'gif'|'webp'."
    )


@dataclass(frozen=True)
class Image:
    """A raster image sourced from a file path or in-memory bytes."""

    path: Path | None = None
    data: bytes | None = None
    fmt: str | None = None
    alt: str | None = None

    def __post_init__(self) -> None:
        if (self.path is None) == (self.data is None):
            raise ValueError("Image requires exactly one of 'path' or 'data'.")
        if self.path is not None:
            p = Path(self.path)
            object.__setattr__(self, "path", p)
            ext = p.suffix.lower()
            if ext in SUPPORTED_VECTOR_EXTS:
                raise ValueError(
                    f"Use Svg.from_file({str(p)!r}) for .svg files instead of Image."
                )
            if ext and ext not in SUPPORTED_RASTER_EXTS:
                raise ValueError(
                    f"Unsupported image format {ext!r}. Supported: {sorted(SUPPORTED_RASTER_EXTS)}"
                )
        else:
            assert self.data is not None
            if not self.data:
                raise ValueError("Image bytes cannot be empty.")
            resolved_fmt = (
                _detect_raster_format(self.data)
                if not self.fmt or self.fmt == "auto"
                else self.fmt.lower().lstrip(".")
            )
            if resolved_fmt not in _FORMAT_TO_EXT:
                raise ValueError(
                    f"Unsupported image format {resolved_fmt!r}. Supported: {sorted(_FORMAT_TO_EXT)}"
                )
            object.__setattr__(self, "fmt", resolved_fmt)

    @classmethod
    def from_file(cls, path: str | Path, *, alt: str | None = None) -> "Image":
        """Create an Image referencing a raster image file on disk."""
        return cls(path=Path(path), alt=alt)

    @classmethod
    def from_bytes(
        cls, data: bytes, fmt: str = "auto", *, alt: str | None = None
    ) -> "Image":
        """Create an Image from raw PNG/JPEG/GIF/WebP bytes."""
        return cls(data=data, fmt=fmt, alt=alt)

    def extension(self) -> str:
        if self.path is not None:
            return self.path.suffix.lower() or ".png"
        assert self.fmt is not None
        return _FORMAT_TO_EXT[self.fmt]

    def read_bytes(self) -> bytes:
        if self.data is not None:
            return self.data
        assert self.path is not None
        if not self.path.exists():
            raise FileNotFoundError(f"Image file not found: {self.path}")
        return self.path.read_bytes()

    def validate_exists(self) -> str | None:
        if self.path is not None and not self.path.exists():
            return f"Image file not found: {self.path}"
        return None

    def to_dict(self) -> dict[str, Any]:
        if self.path is not None:
            return {"kind": "image", "path": str(self.path), "alt": self.alt}
        return {
            "kind": "image",
            "fmt": self.fmt,
            "byte_len": len(self.data or b""),
            "alt": self.alt,
        }


@dataclass(frozen=True)
class Svg:
    """A vector SVG graphic from inline XML source or a .svg file."""

    source: str | None = None
    path: Path | None = None
    alt: str | None = None

    def __post_init__(self) -> None:
        if (self.source is None) == (self.path is None):
            raise ValueError("Svg requires exactly one of inline 'source' or 'path'.")
        if self.source is not None:
            if "<svg" not in self.source.lower():
                raise ValueError(
                    "Inline Svg source must contain an '<svg' root element. "
                    "For files on disk, use Svg.from_file(path)."
                )
        else:
            assert self.path is not None
            p = Path(self.path)
            object.__setattr__(self, "path", p)
            if p.suffix.lower() != ".svg":
                raise ValueError(f"Svg.from_file expects a .svg path, got {str(p)!r}")

    @classmethod
    def from_file(cls, path: str | Path, *, alt: str | None = None) -> "Svg":
        """Create an Svg referencing a .svg file on disk."""
        return cls(source=None, path=Path(path), alt=alt)

    def extension(self) -> str:
        return ".svg"

    def read_bytes(self) -> bytes:
        if self.source is not None:
            return self.source.encode("utf-8")
        assert self.path is not None
        if not self.path.exists():
            raise FileNotFoundError(f"SVG file not found: {self.path}")
        return self.path.read_bytes()

    def validate_exists(self) -> str | None:
        if self.path is not None and not self.path.exists():
            return f"SVG file not found: {self.path}"
        return None

    def to_dict(self) -> dict[str, Any]:
        if self.path is not None:
            return {"kind": "svg", "path": str(self.path), "alt": self.alt}
        return {"kind": "svg", "inline_len": len(self.source or ""), "alt": self.alt}


MediaAsset = Image | Svg


def coerce_media(value: str | Path | Image | Svg) -> MediaAsset:
    """Convert a file path or typed media object into an Image or Svg.

    Raw inline SVG XML strings are intentionally NOT accepted here; wrap inline
    SVG markup explicitly with ``Svg("<svg>...</svg>")``.
    """
    if isinstance(value, (Image, Svg)):
        return value
    p = Path(value)
    if p.suffix.lower() == ".svg":
        return Svg.from_file(p)
    return Image.from_file(p)
