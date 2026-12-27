"""Validate binary and vector assets committed to the repository.

PNG files must carry a valid signature, a well-formed IHDR chunk, correct CRC-32
checksums for every chunk, and an IEND chunk with no trailing bytes. SVG files
must be well-formed XML without a DOCTYPE, ``<script>`` elements, event-handler
attributes, or ``javascript:`` URLs.
"""

from __future__ import annotations

import struct
import sys
import zlib
from pathlib import Path

from defusedxml.common import DefusedXmlException
from defusedxml.ElementTree import fromstring

PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"
PNG_HEADER_SIZE = 8
PNG_CHUNK_OVERHEAD = 12
PNG_IHDR_LENGTH = 13
PNG_MAX_CHANNELS = {
    0: frozenset({1, 2, 4, 8, 16}),
    2: frozenset({8, 16}),
    3: frozenset({1, 2, 4, 8}),
    4: frozenset({8, 16}),
    6: frozenset({8, 16}),
}
SVG_ROOT_NAME = "svg"
PNG_INTERLACE_METHODS = frozenset({0, 1})


def png_header_errors(path: Path, body: bytes) -> list[str]:
    """Validate the IHDR chunk payload."""
    if len(body) != PNG_IHDR_LENGTH:
        return [f"{path}: IHDR chunk must be {PNG_IHDR_LENGTH} bytes"]
    width, height, bit_depth, color_type, compression, filter_method, interlace = struct.unpack(
        ">IIBBBBB", body
    )
    errors: list[str] = []
    if width == 0 or height == 0:
        errors.append(f"{path}: IHDR width and height must be non-zero")
    allowed_depths = PNG_MAX_CHANNELS.get(color_type)
    if allowed_depths is None:
        errors.append(f"{path}: unsupported PNG color type {color_type}")
    elif bit_depth not in allowed_depths:
        errors.append(f"{path}: bit depth {bit_depth} is invalid for color type {color_type}")
    if compression != 0:
        errors.append(f"{path}: IHDR compression method must be 0")
    if filter_method != 0:
        errors.append(f"{path}: IHDR filter method must be 0")
    if interlace not in PNG_INTERLACE_METHODS:
        errors.append(f"{path}: IHDR interlace method must be 0 or 1")
    return errors


def parse_png_chunk(path: Path, data: bytes, offset: int) -> tuple[str, int, list[str]] | None:
    """Parse one PNG chunk and return (name, end offset, errors), or None if truncated."""
    if offset + PNG_HEADER_SIZE > len(data):
        return None
    length, raw_type = struct.unpack(">I4s", data[offset : offset + PNG_HEADER_SIZE])
    end = offset + PNG_CHUNK_OVERHEAD + length
    body_end = offset + PNG_HEADER_SIZE + length
    if end > len(data):
        return None
    name = raw_type.decode("latin-1")
    errors: list[str] = []
    stored_crc = data[body_end:end]
    actual_crc = zlib.crc32(data[offset + 4 : body_end]).to_bytes(4, "big")
    if stored_crc != actual_crc:
        errors.append(f"{path}: chunk {name!r} CRC mismatch")
    if name == "IEND" and length != 0:
        errors.append(f"{path}: IEND chunk must be empty")
    return name, end, errors


def check_png(path: Path, data: bytes) -> list[str]:
    """Validate a PNG file's signature, chunks, CRCs, and terminator."""
    if not data.startswith(PNG_SIGNATURE):
        return [f"{path}: missing PNG signature"]
    header = parse_png_chunk(path, data, len(PNG_SIGNATURE))
    if header is None:
        return [f"{path}: missing IHDR chunk"]
    name, offset, errors = header
    if name != "IHDR":
        return [f"{path}: first chunk must be IHDR"]
    body_start = len(PNG_SIGNATURE) + PNG_HEADER_SIZE
    errors.extend(png_header_errors(path, data[body_start : body_start + PNG_IHDR_LENGTH]))
    seen_end = False
    while offset < len(data):
        chunk = parse_png_chunk(path, data, offset)
        if chunk is None:
            errors.append(f"{path}: truncated chunk")
            break
        name, offset, chunk_errors = chunk
        errors.extend(chunk_errors)
        if name == "IHDR":
            errors.append(f"{path}: duplicate IHDR chunk")
        if name == "IEND":
            seen_end = True
            if offset != len(data):
                errors.append(f"{path}: trailing data after IEND")
            break
    if not seen_end:
        errors.append(f"{path}: missing IEND chunk")
    return errors


def local_name(name: str) -> str:
    """Return the lowercase local name of an XML tag or attribute."""
    return name.rsplit("}", maxsplit=1)[-1].lower()


def svg_text_errors(path: Path, text: str) -> list[str]:
    """Reject DOCTYPE declarations, scripts, and javascript: URLs in raw SVG text."""
    lowered = text.lower()
    errors: list[str] = []
    if "<!doctype" in lowered or "<!entity" in lowered:
        errors.append(f"{path}: DOCTYPE and entity declarations are forbidden in SVG")
    if "<script" in lowered:
        errors.append(f"{path}: <script> is forbidden in SVG")
    if "javascript:" in lowered:
        errors.append(f"{path}: javascript: URLs are forbidden in SVG")
    return errors


def svg_attribute_errors(path: Path, attribute: str, value: str) -> list[str]:
    """Reject event-handler attributes and javascript: URLs on one SVG attribute."""
    errors: list[str] = []
    if local_name(attribute).startswith("on"):
        errors.append(f"{path}: event handler attribute {attribute!r} is forbidden")
    if "javascript:" in value.lower():
        errors.append(f"{path}: javascript: URL in {attribute!r} is forbidden")
    return errors


def check_svg(path: Path, data: bytes) -> list[str]:
    """Validate an SVG file's XML structure and script-free content."""
    try:
        text = data.decode("utf-8")
    except UnicodeDecodeError:
        return [f"{path}: SVG must be valid UTF-8"]
    errors = svg_text_errors(path, text)
    try:
        root = fromstring(text)
    except (SyntaxError, ValueError, DefusedXmlException) as exc:
        return [*errors, f"{path}: SVG is not well-formed XML: {exc}"]
    if local_name(root.tag) != SVG_ROOT_NAME:
        errors.append(f"{path}: root element must be <svg>")
    for element in root.iter():
        if local_name(element.tag) == "script":
            errors.append(f"{path}: <script> element is forbidden")
        for attribute, value in element.attrib.items():
            errors.extend(svg_attribute_errors(path, attribute, value))
    return errors


def check_file(path: Path) -> list[str]:
    """Dispatch one asset file to its format-specific validator."""
    suffix = path.suffix.lower()
    if suffix not in {".png", ".svg"}:
        return []
    data = path.read_bytes()
    if suffix == ".png":
        return check_png(path, data)
    return check_svg(path, data)


def main(argv: list[str]) -> int:
    """Validate every given asset file and fail on violations."""
    errors: list[str] = []
    for raw in argv:
        path = Path(raw)
        if path.is_file():
            errors.extend(check_file(path))
    if errors:
        for error in errors:
            print(error, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
