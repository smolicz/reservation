"""Fonts made in Python alone, for the tests of round 95 (Ruling 5039): fontTools is not installed
and must not be. ``make_ttf`` builds a TrueType file with the tables OS/2, cmap 4, glyf, head,
hhea, hmtx, loca, maxp, name and post and correct checksums: every character a filled box of the
font's advance, each a little taller than the one before, and the missing glyph (.notdef) a box
of its own height. ``woff`` wraps such a file as WOFF 1.0, storing a table raw when zlib does not
make it smaller, as the format allows. The files open in FreeType and in Chromium."""
import struct
import zlib

UPM = 1000
TRUETYPE = b"\x00\x01\x00\x00"


def _checksum(data: bytes) -> int:
    data += b"\0" * ((-len(data)) % 4)
    return sum(struct.unpack(f">{len(data) // 4}I", data)) & 0xFFFFFFFF


def _box(x0, y0, x1, y1):
    return [(x0, y0), (x0, y1), (x1, y1), (x1, y0)]


def _glyph(contours) -> bytes:
    points = [point for contour in contours for point in contour]
    xs, ys = [p[0] for p in points], [p[1] for p in points]
    out = struct.pack(">hhhhh", len(contours), min(xs), min(ys), max(xs), max(ys))
    end = -1
    for contour in contours:
        end += len(contour)
        out += struct.pack(">H", end)
    # No instructions; every point on the curve, each delta in two bytes.
    out += struct.pack(">H", 0) + bytes([0x01] * len(points))
    x = y = 0
    dx, dy = b"", b""
    for px, py in points:
        dx += struct.pack(">h", px - x)
        dy += struct.pack(">h", py - y)
        x, y = px, py
    out += dx + dy
    return out + b"\0" * ((-len(out)) % 4)


def _power_of_two(count: int) -> int:
    power = 1
    while power * 2 <= count:
        power *= 2
    return power


def make_ttf(chars: str, advance: int = 600, family: str = "Probe", signature: bytes = TRUETYPE,
             notdef_like: str = "") -> bytes:
    """A TrueType file that draws each of ``chars`` (one glyph per character, in the font's
    advance width in units of 1000 per em). ``signature`` is the file's first four bytes:
    ``\\x00\\x01\\x00\\x00`` or ``true``, both TrueType. The characters of ``notdef_like`` that are
    among ``chars`` have a glyph of their own drawn as a copy of the missing glyph (Ruling 5061c)."""
    chars = sorted(set(chars), key=ord)
    notdef = _glyph([_box(50, 0, advance - 50, 700), _box(100, 50, advance - 100, 650)])
    glyphs = [notdef]
    for index, char in enumerate(chars):
        if char in notdef_like:
            glyphs.append(notdef)
            continue
        glyphs.append(b"" if char == " " else _glyph([_box(50, 0, advance - 50, 300 + (index % 40) * 10)]))
    glyf = b"".join(glyphs)
    loca, offset = [], 0
    for glyph in glyphs:
        loca.append(offset)
        offset += len(glyph)
    loca.append(offset)
    count = len(glyphs)
    head = struct.pack(">IIIIHHqqhhhhHHhhh", 0x00010000, 0x00010000, 0, 0x5F0F3CF5, 0b1011, UPM, 0, 0,
                       0, 0, advance, 700, 0, 8, 2, 1, 0)
    hhea = struct.pack(">IhhhHhhhhhhhhhhhH", 0x00010000, 800, -200, 0, advance, 50, 50, advance - 50, 1, 0, 0,
                       0, 0, 0, 0, 0, count)
    maxp = struct.pack(">IHHHHHHHHHHHHHH", 0x00010000, count, 8, 2, 0, 0, 2, 0, 0, 0, 0, 0, 0, 0, 0)
    hmtx = b"".join(struct.pack(">Hh", advance, 50) for _ in range(count))
    # cmap format 4: one segment per character, then 0xFFFF.
    codes = [ord(char) for char in chars if ord(char) < 0xFFFF]
    segments = len(codes) + 1
    ends = starts = codes + [0xFFFF]
    deltas = [(index + 1 - code) & 0xFFFF for index, code in enumerate(codes)] + [1]
    power = _power_of_two(segments)
    sub = struct.pack(">HHHHHHH", 4, 0, 0, segments * 2, power * 2, power.bit_length() - 1,
                      segments * 2 - power * 2)
    sub += struct.pack(f">{segments}H", *ends) + b"\0\0" + struct.pack(f">{segments}H", *starts)
    sub += struct.pack(f">{segments}H", *deltas) + struct.pack(f">{segments}H", *([0] * segments))
    sub = sub[:2] + struct.pack(">H", len(sub)) + sub[4:]
    cmap = struct.pack(">HHHHI", 0, 1, 3, 1, 12) + sub
    names = {1: family, 2: "Regular", 3: family + " Regular", 4: family + " Regular",
             6: family.replace(" ", "") + "-Regular"}
    strings = b"".join(value.encode("utf-16-be") for value in names.values())
    name = struct.pack(">HHH", 0, len(names), 6 + 12 * len(names))
    position = 0
    for key, value in names.items():
        encoded = value.encode("utf-16-be")
        name += struct.pack(">HHHHHH", 3, 1, 0x409, key, len(encoded), position)
        position += len(encoded)
    name += strings
    os2 = struct.pack(">HhHHHhhhhhhhhhhhh10sIIII4sHHHhhhHHIIhhHHH", 4, advance, 400, 5, 0, 650, 600, 0, 75,
                      650, 600, 0, 350, 50, 250, 0, 0, bytes(10), 1, 0, 0, 0, b"NONE", 0x40,
                      min(codes), max(codes), 800, -200, 0, 800, 200, 1, 0, 500, 700, 0, 32, 0)
    post = struct.pack(">IIhhIIIII", 0x00030000, 0, -100, 50, 0, 0, 0, 0, 0)
    tables = {b"OS/2": os2, b"cmap": cmap, b"glyf": glyf, b"head": head, b"hhea": hhea, b"hmtx": hmtx,
              b"loca": struct.pack(f">{len(loca)}I", *loca), b"maxp": maxp, b"name": name, b"post": post}
    number = len(tables)
    power = _power_of_two(number)
    out = struct.pack(">IHHHH", 0x00010000, number, power * 16, power.bit_length() - 1, number * 16 - power * 16)
    offset = 12 + 16 * number
    directory, body = b"", b""
    for tag in sorted(tables):
        data = tables[tag]
        directory += struct.pack(">4sIII", tag, _checksum(data), offset, len(data))
        padded = data + b"\0" * ((-len(data)) % 4)
        body += padded
        offset += len(padded)
    font = bytearray(out + directory + body)
    head_entry = font.index(b"head")
    head_offset = struct.unpack(">I", font[head_entry + 8:head_entry + 12])[0]
    font[head_offset + 8:head_offset + 12] = struct.pack(">I", (0xB1B0AFBA - _checksum(bytes(font))) & 0xFFFFFFFF)
    return signature + bytes(font[4:])


def tables(sfnt: bytes) -> tuple[int, list[tuple[bytes, int, bytes]]]:
    """(flavor, [(tag, checksum, data), ...]) of a TrueType or OpenType file."""
    flavor, number = struct.unpack(">IH", sfnt[:6])
    found = []
    for index in range(number):
        tag, checksum, offset, length = struct.unpack(">4sIII", sfnt[12 + 16 * index:28 + 16 * index])
        found.append((tag, checksum, sfnt[offset:offset + length]))
    return flavor, found


def woff(sfnt: bytes, extra: dict[bytes, bytes] | None = None) -> bytes:
    """``sfnt`` as a WOFF 1.0 file, with ``extra`` tables (tag: bytes) added, compressed like the
    rest: a table of zeros a thousand times smaller than it unpacks to."""
    flavor, entries = tables(sfnt)
    entries += [(tag, _checksum(data), data) for tag, data in (extra or {}).items()]
    entries.sort(key=lambda entry: entry[0])
    number = len(entries)
    header_size = 44 + 20 * number
    directory, blobs, offset = [], [], header_size
    total_sfnt = 12 + 16 * number
    for tag, checksum, data in entries:
        packed = zlib.compress(data, 9)
        if len(packed) >= len(data):
            packed = data
        directory.append(struct.pack(">4sIIII", tag, offset, len(packed), len(data), checksum))
        padding = (-len(packed)) % 4
        blobs.append(packed + b"\0" * padding)
        offset += len(packed) + padding
        total_sfnt += len(data) + ((-len(data)) % 4)
    body = b"".join(blobs)
    header = struct.pack(">4sIIHHIHHIIIII", b"wOFF", flavor, header_size + len(body), number, 0,
                         total_sfnt, 1, 0, 0, 0, 0, 0, 0)
    return header + b"".join(directory) + body


def with_header(data: bytes, *, length: int | None = None, total_sfnt: int | None = None) -> bytes:
    """A WOFF or WOFF2 file with its header's ``length`` (bytes 8-11) or ``totalSfntSize``
    (bytes 16-19) replaced, the rest as it was."""
    data = bytearray(data)
    if length is not None:
        data[8:12] = struct.pack(">I", length)
    if total_sfnt is not None:
        data[16:20] = struct.pack(">I", total_sfnt)
    return bytes(data)
