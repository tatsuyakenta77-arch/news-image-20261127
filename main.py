#!/usr/bin/env python3
"""news-image-20261127 entry point.

Validates the bundled front-page image (entry.png) and copies it to
$MAKEFUN_OUTPUT_DIR/entry.png (or /output/entry.png) atomically, then
re-verifies the written bytes. Python 3.13 standard library only, no
network, deterministic: every run writes the same bytes.
"""
import hashlib
import os
import struct
import sys
import tempfile
import zlib

MAX_BYTES = 1048576
MAX_DIM = 1024
PNG_SIG = b"\x89PNG\r\n\x1a\n"
JPEG_SOI = b"\xff\xd8"
JPEG_EOI = b"\xff\xd9"


def fail(msg):
    raise SystemExit("main.py: error: " + msg)


def check_png(data):
    """Validate a whole PNG: signature, chunk CRCs, IHDR size, IEND."""
    if not data.startswith(PNG_SIG):
        fail("not a PNG (bad signature)")
    pos = len(PNG_SIG)
    saw_ihdr = saw_iend = False
    width = height = None
    while pos < len(data):
        if pos + 8 > len(data):
            fail("PNG truncated inside chunk header")
        length, ctype = struct.unpack(">I4s", data[pos:pos + 8])
        end = pos + 8 + length + 4
        if end > len(data):
            fail("PNG truncated inside chunk " + ctype.decode("latin-1"))
        chunk = data[pos + 8:end - 4]
        crc_stored, = struct.unpack(">I", data[end - 4:end])
        crc_real = zlib.crc32(ctype + chunk) & 0xFFFFFFFF
        if crc_real != crc_stored:
            fail("PNG chunk %s has a bad CRC" % ctype.decode("latin-1"))
        if ctype == b"IHDR":
            if length != 13:
                fail("PNG IHDR has wrong length")
            width, height = struct.unpack(">II", chunk[:8])
            saw_ihdr = True
        if ctype == b"IEND":
            saw_iend = True
            if end != len(data):
                fail("PNG has trailing bytes after IEND")
            break
        pos = end
    if not saw_ihdr:
        fail("PNG has no IHDR")
    if not saw_iend:
        fail("PNG has no IEND")
    return width, height


def check_jpeg(data):
    """Validate a whole JPEG: SOI marker, segments, EOI at the end."""
    if not data.startswith(JPEG_SOI):
        fail("not a JPEG (bad SOI marker)")
    if not data.endswith(JPEG_EOI):
        fail("JPEG has no EOI marker at the end")
    pos = 2
    width = height = None
    while pos < len(data):
        if data[pos] != 0xFF:
            fail("JPEG segment does not start with 0xFF")
        marker = data[pos + 1]
        if marker == 0xD9:  # EOI
            if pos + 2 != len(data):
                fail("JPEG has trailing bytes after EOI")
            break
        if marker == 0xD8 or 0xD0 <= marker <= 0xD7 or marker == 0x01:
            pos += 2
            continue
        if pos + 4 > len(data):
            fail("JPEG truncated inside segment header")
        seg_len, = struct.unpack(">H", data[pos + 2:pos + 4])
        if seg_len < 2 or pos + 2 + seg_len > len(data):
            fail("JPEG segment length out of range")
        if marker in (0xC0, 0xC1, 0xC2):  # SOF: height, width
            height, width = struct.unpack(">HH", data[pos + 5:pos + 9])
        pos += 2 + seg_len
    if width is None:
        fail("JPEG has no SOF frame")
    return width, height


def validate(data):
    """Return (format, width, height) or exit with an error."""
    if not data:
        fail("entry.png is empty")
    if len(data) > MAX_BYTES:
        fail("image is %d bytes, over the 1 MiB limit" % len(data))
    if data.startswith(PNG_SIG):
        fmt, w, h = "PNG", *check_png(data)
    elif data.startswith(JPEG_SOI):
        fmt, w, h = "JPEG", *check_jpeg(data)
    else:
        fail("image is neither PNG nor JPEG (unknown first bytes)")
    if w > MAX_DIM or h > MAX_DIM:
        fail("image is %dx%d, over the 1024x1024 limit" % (w, h))
    return fmt, w, h


def main():
    here = os.path.dirname(os.path.abspath(__file__))
    src = os.path.join(here, "entry.png")
    try:
        with open(src, "rb") as fh:
            data = fh.read()
    except OSError as exc:
        fail("cannot read entry.png: %s" % exc)
    fmt, width, height = validate(data)

    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    os.makedirs(out_dir, exist_ok=True)
    dest = os.path.join(out_dir, "entry.png")

    # Atomic write: temp file in the same directory, then rename.
    fd, tmp = tempfile.mkstemp(prefix=".entry-", dir=out_dir)
    try:
        with os.fdopen(fd, "wb") as fh:
            fh.write(data)
            fh.flush()
            os.fsync(fh.fileno())
        os.replace(tmp, dest)
    except BaseException:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise

    # Re-verify the written bytes before reporting success.
    with open(dest, "rb") as fh:
        written = fh.read()
    if written != data:
        fail("written bytes differ from entry.png")
    digest = hashlib.sha256(written).hexdigest()
    print("wrote %s (%s %dx%d, %d bytes, sha256 %s)"
          % (dest, fmt, width, height, len(written), digest))
    return 0


if __name__ == "__main__":
    sys.exit(main())
