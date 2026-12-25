"""Pure-Python HDR tone-mapped PNG encoder using only zlib and struct."""

from __future__ import annotations

import struct
import zlib
from array import array
from pathlib import Path
from typing import Sequence


def _chunk(tag: bytes, data: bytes) -> bytes:
    crc = zlib.crc32(tag)
    crc = zlib.crc32(data, crc) & 0xFFFFFFFF
    return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", crc)


def aces_tonemap_u8(val: float, exposure: float = 1.0) -> int:
    """Apply ACES filmic tone mapping and sRGB gamma, returning 0..255."""
    x = val * exposure
    if x <= 0.0:
        return 0
    # Narkowicz 2015 ACES fitted curve
    mapped = (x * (2.51 * x + 0.03)) / (x * (2.43 * x + 0.59) + 0.14)
    if mapped >= 1.0:
        return 255
    # Approximate sRGB gamma (1 / 2.2)
    srgb = mapped ** 0.45454545454545453
    out = int(srgb * 255.0 + 0.5)
    return 255 if out > 255 else (0 if out < 0 else out)


def hdr_to_rgb_bytes(
    hdr_r: Sequence[float],
    hdr_g: Sequence[float],
    hdr_b: Sequence[float],
    width: int,
    height: int,
    exposure: float = 1.0,
) -> bytearray:
    """Convert flat float HDR RGB buffers into packed 8-bit RGB scanlines with filter byte 0."""
    row_stride = width * 3 + 1
    raw = bytearray(row_stride * height)
    exp = exposure
    gamma = 0.45454545454545453

    for y in range(height):
        row_off = y * row_stride
        raw[row_off] = 0  # PNG filter type 0 (None)
        pix_base = y * width
        dst = row_off + 1
        for x in range(width):
            idx = pix_base + x
            # R
            v = hdr_r[idx] * exp
            if v <= 0.0:
                raw[dst] = 0
            else:
                m = (v * (2.51 * v + 0.03)) / (v * (2.43 * v + 0.59) + 0.14)
                raw[dst] = 255 if m >= 1.0 else int((m ** gamma) * 255.0 + 0.5)
            # G
            v = hdr_g[idx] * exp
            if v <= 0.0:
                raw[dst + 1] = 0
            else:
                m = (v * (2.51 * v + 0.03)) / (v * (2.43 * v + 0.59) + 0.14)
                raw[dst + 1] = 255 if m >= 1.0 else int((m ** gamma) * 255.0 + 0.5)
            # B
            v = hdr_b[idx] * exp
            if v <= 0.0:
                raw[dst + 2] = 0
            else:
                m = (v * (2.51 * v + 0.03)) / (v * (2.43 * v + 0.59) + 0.14)
                raw[dst + 2] = 255 if m >= 1.0 else int((m ** gamma) * 255.0 + 0.5)
            dst += 3

    return raw


def encode_png_rgb(raw_scanlines: bytes | bytearray, width: int, height: int) -> bytes:
    """Encode pre-filtered RGB8 scanlines into a valid PNG byte stream."""
    signature = b"\x89PNG\r\n\x1a\n"
    ihdr = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    compressed = zlib.compress(raw_scanlines, level=6)
    return (
        signature
        + _chunk(b"IHDR", ihdr)
        + _chunk(b"IDAT", compressed)
        + _chunk(b"IEND", b"")
    )


def write_hdr_png(
    path: str | Path,
    hdr_r: array | Sequence[float],
    hdr_g: array | Sequence[float],
    hdr_b: array | Sequence[float],
    width: int,
    height: int,
    exposure: float = 1.0,
) -> Path:
    """Tone-map HDR RGB buffers and save as an 8-bit RGB PNG file."""
    out = Path(path)
    out.parent.mkdir(parents=True, exist_ok=True)
    raw = hdr_to_rgb_bytes(hdr_r, hdr_g, hdr_b, width, height, exposure=exposure)
    out.write_bytes(encode_png_rgb(raw, width, height))
    return out
