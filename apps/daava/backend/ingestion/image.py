"""Image / scanned invoice OCR ingestion using local Tesseract ($0, DAAVA-042).

Validates image magic bytes and byte ceiling, hashes raw bytes by SHA-256,
and runs offline `tesseract` without touching network or paid APIs. Fails
loudly with explicit exceptions rather than guessing text when OCR is unavailable.
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import re
import shutil
import subprocess
import tempfile

from ..matching.extract import find_quantities
from ..models.evidence import sha256_hex
from .pdf import find_invoice_numbers

MAX_IMAGE_BYTES = 10 * 1024 * 1024  # 10 MiB


class InvalidImageError(ValueError):
    """Raised when payload exceeds byte limits or fails image magic-byte checks."""


class OcrUnavailableError(RuntimeError):
    """Raised when local Tesseract OCR binary is missing or fails to execute."""


@dataclass(frozen=True)
class ImageOcrResult:
    text: str
    sha256: str
    image_format: str
    invoices: tuple[tuple[str, str], ...]
    quantities: tuple[int, ...]
    engine: str = "tesseract-local"


def detect_image_format(data: bytes) -> str:
    """Detect image container from magic bytes; raises `InvalidImageError` otherwise."""
    if not data:
        raise InvalidImageError("empty image payload")
    if len(data) > MAX_IMAGE_BYTES:
        raise InvalidImageError(f"image exceeds {MAX_IMAGE_BYTES} byte limit ({len(data)} bytes)")
    if data.startswith(b"\x89PNG\r\n\x1a\n"):
        return "png"
    if data.startswith(b"\xff\xd8\xff"):
        return "jpg"
    if data[:6] in (b"GIF87a", b"GIF89a"):
        return "gif"
    if data[:4] in (b"II*\x00", b"MM\x00*"):
        return "tiff"
    if data[:2] == b"BM":
        return "bmp"
    if len(data) >= 12 and data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return "webp"
    raise InvalidImageError("payload does not match supported image magic bytes (PNG/JPEG/WEBP/TIFF/BMP/GIF)")


def extract_image_text(
    data: bytes,
    *,
    lang: str = "eng",
    tesseract_bin: str | None = None,
    timeout_s: float = 20.0,
) -> ImageOcrResult:
    """Run local `tesseract` OCR on validated image bytes and extract structured hints."""
    fmt = detect_image_format(data)
    digest = sha256_hex(data)
    candidate = tesseract_bin or shutil.which("tesseract")
    binary = shutil.which(candidate) if candidate else None
    if not binary and candidate and Path(candidate).is_file():
        binary = candidate
    if not binary:
        raise OcrUnavailableError("local `tesseract` binary not found in PATH")

    tmp_path: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(suffix=f".{fmt}", delete=False) as tf:
            tf.write(data)
            tmp_path = Path(tf.name)
        proc = subprocess.run(
            [binary, str(tmp_path), "stdout", "--psm", "6", "-l", lang],
            capture_output=True,
            text=True,
            check=False,
            timeout=timeout_s,
        )
    except OSError as exc:
        raise OcrUnavailableError(f"failed invoking tesseract: {exc}") from exc
    except subprocess.TimeoutExpired as exc:
        raise OcrUnavailableError(f"tesseract timed out after {timeout_s}s") from exc
    finally:
        if tmp_path is not None:
            tmp_path.unlink(missing_ok=True)

    if proc.returncode != 0:
        err = (proc.stderr or "").strip() or f"exit code {proc.returncode}"
        raise OcrUnavailableError(f"tesseract failed: {err}")

    return ocr_result((proc.stdout or "").strip(), data, engine="tesseract-local")


_MARKDOWN = re.compile(r"(\*\*|__|\*|`|^#{1,6}\s+|^>\s+|^[-+]\s+)", re.MULTILINE)


def ocr_result(text: str, data: bytes, *, engine: str) -> ImageOcrResult:
    """Build an `ImageOcrResult` from OCR text (any engine); strips Markdown emphasis that VLM OCR adds."""
    fmt = detect_image_format(data)
    text = _MARKDOWN.sub("", text or "").strip()
    return ImageOcrResult(
        text=text,
        sha256=sha256_hex(data),
        image_format=fmt,
        invoices=tuple(find_invoice_numbers(text)),
        quantities=tuple(q.cases for q in find_quantities(text)),
        engine=engine,
    )
