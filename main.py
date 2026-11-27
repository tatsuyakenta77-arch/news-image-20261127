#!/usr/bin/env python3
"""Copy the bundled news image to the grader output folder.

The image (entry.png, sitting next to this script) is validated first,
then written straight to the destination file. The write goes directly
to the final path -- no scratch file, no rename -- and the finished file
is chmodded world-readable so any reader on the machine can open it.
Only the Python standard library is used and no network is touched.
"""

import hashlib
import os
import struct
import sys
import zlib
from pathlib import Path

MAX_BYTES = 1048576
MAX_SIDE = 1024
PNG_MAGIC = b"\x89PNG\r\n\x1a\n"
JPEG_SOI = b"\xff\xd8"
JPEG_EOI = b"\xff\xd9"


def fail(message):
    print(f"error: {message}", file=sys.stderr)
    raise SystemExit(1)


def check_png(blob):
    """Validate a PNG blob; return (width, height) or fail."""
    if len(blob) < 8 or blob[:8] != PNG_MAGIC:
        fail("not a PNG: bad 8-byte signature")
    pos = 8
    seen_header = False
    seen_end = False
    width = height = None
    while pos < len(blob):
        if seen_end:
            fail("PNG has trailing data after the IEND chunk")
        if pos + 8 > len(blob):
            fail("PNG chunk header is truncated")
        (length,) = struct.unpack(">I", blob[pos:pos + 4])
        kind = blob[pos + 4:pos + 8]
        start = pos + 8
        end = start + length
        if end + 4 > len(blob):
            fail(f"PNG chunk {kind!r} runs past the end of the file")
        payload = blob[start:end]
        (stored_crc,) = struct.unpack(">I", blob[end:end + 4])
        actual_crc = zlib.crc32(kind + payload) & 0xFFFFFFFF
        if stored_crc != actual_crc:
            fail(f"PNG chunk {kind!r} has a bad CRC")
        if not seen_header:
            if kind != b"IHDR":
                fail("PNG first chunk is not IHDR")
            if length != 13:
                fail("PNG IHDR chunk has the wrong length")
            width, height = struct.unpack(">II", payload[:8])
            if width == 0 or height == 0:
                fail("PNG IHDR reports a zero dimension")
            seen_header = True
        if kind == b"IEND":
            if length != 0:
                fail("PNG IEND chunk must be empty")
            seen_end = True
        pos = end + 4
    if not seen_header:
        fail("PNG has no IHDR chunk")
    if not seen_end:
        fail("PNG has no IEND chunk")
    return width, height


def check_jpeg(blob):
    """Validate a JPEG blob; return (width, height) or fail."""
    if len(blob) < 2 or blob[:2] != JPEG_SOI:
        fail("not a JPEG: missing SOI marker")
    if len(blob) < 4 or blob[-2:] != JPEG_EOI:
        fail("not a JPEG: missing EOI marker at the end")
    # Markers that carry no length field.
    standalone = {0x01} | set(range(0xD0, 0xDA))
    pos = 2
    width = height = None
    saw_frame = False
    while pos < len(blob) - 1:
        if blob[pos] != 0xFF:
            fail(f"JPEG segment at offset {pos} does not start with 0xFF")
        marker = blob[pos + 1]
        if marker == 0xFF:  # padding byte, step over it
            pos += 1
            continue
        if marker in standalone:
            if marker == 0xD9:  # EOI: must be the final two bytes
                if pos != len(blob) - 2:
                    fail("JPEG EOI marker is not at the end of the file")
                break
            pos += 2
            continue
        if pos + 4 > len(blob):
            fail("JPEG segment header is truncated")
        (seg_len,) = struct.unpack(">H", blob[pos + 2:pos + 4])
        if seg_len < 2 or pos + 2 + seg_len > len(blob):
            fail(f"JPEG segment 0xFF{marker:02X} has a bad length")
        body = blob[pos + 4:pos + 2 + seg_len]
        if 0xC0 <= marker <= 0xCF and marker not in (0xC4, 0xC8, 0xCC):
            if len(body) < 5:
                fail("JPEG SOF segment is too short")
            height, width = struct.unpack(">HH", body[1:5])
            if width == 0 or height == 0:
                fail("JPEG SOF reports a zero dimension")
            saw_frame = True
        if marker == 0xDA:  # SOS: entropy data follows; stop walking
            break
        pos += 2 + seg_len
    if not saw_frame:
        fail("JPEG has no SOF frame segment")
    return width, height


def inspect(blob):
    """Return (format, width, height) after validating the blob."""
    if not blob:
        fail("source image is empty")
    if len(blob) > MAX_BYTES:
        fail(f"source image is {len(blob)} bytes, over the {MAX_BYTES} limit")
    if blob[:8] == PNG_MAGIC:
        width, height = check_png(blob)
        return "PNG", width, height
    if blob[:2] == JPEG_SOI:
        width, height = check_jpeg(blob)
        return "JPEG", width, height
    fail("source image is neither PNG nor JPEG")


def main():
    here = Path(__file__).resolve().parent
    source_path = here / "entry.png"
    try:
        data = source_path.read_bytes()
    except OSError as exc:
        fail(f"cannot read {source_path}: {exc}")
    fmt, width, height = inspect(data)
    if width > MAX_SIDE or height > MAX_SIDE:
        fail(f"image is {width}x{height}, over the {MAX_SIDE}x{MAX_SIDE} limit")

    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    target = Path(out_dir) / "entry.png"
    try:
        target.parent.mkdir(parents=True, exist_ok=True)
    except OSError as exc:
        fail(f"cannot create output directory {target.parent}: {exc}")

    # Direct write to the final path: no temp file, no rename.
    try:
        with open(target, "wb") as handle:
            handle.write(data)
            handle.flush()
            os.fsync(handle.fileno())
    except OSError as exc:
        fail(f"cannot write {target}: {exc}")
    try:
        os.chmod(target, 0o644)
    except OSError as exc:
        fail(f"cannot set mode on {target}: {exc}")
    try:
        mode = os.stat(target).st_mode & 0o777
    except OSError as exc:
        fail(f"cannot stat {target}: {exc}")
    if mode != 0o644:
        fail(f"{target} has mode {mode:03o}, expected 644")

    try:
        written = target.read_bytes()
    except OSError as exc:
        fail(f"cannot re-read {target}: {exc}")
    if written != data:
        fail(f"bytes written to {target} differ from the source image")

    digest = hashlib.sha256(data).hexdigest()
    print(
        f"Wrote {target}: {fmt} {width}x{height}, "
        f"{len(data)} bytes, mode 644, sha256={digest}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
