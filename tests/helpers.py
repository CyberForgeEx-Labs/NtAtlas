"""Shared test helpers (synthetic PE builder)."""

from __future__ import annotations

import struct


def make_synthetic_pe(names: list[str], *, magic: int = 0x20B) -> bytes:
    """Build a minimal PE image with one section and a named export table.

    The image is only as large as needed for the parsed structures.  It is a
    test fixture for ``ntatlas.exports.read_pe_exports`` and is never executed.
    """
    dos = bytearray(0x80)
    dos[0:2] = b"MZ"
    struct.pack_into("<I", dos, 0x3C, 0x80)

    pe = bytearray()
    pe += b"PE\0\0"
    pe += struct.pack("<HHIIIHH", 0x8664, 1, 0, 0, 0, 240, 0x0022)

    opt = bytearray(240)
    struct.pack_into("<H", opt, 0, magic)
    dd = 112 if magic == 0x20B else 96
    struct.pack_into("<II", opt, dd, 0x1000, 0x200)
    pe += opt

    section = bytearray(40)
    section[0:6] = b".rdata"
    raw_offset = 0x200
    raw_size = 0x1000
    struct.pack_into("<IIII", section, 8, raw_size, 0x1000, raw_size, raw_offset)
    pe += section

    raw = bytearray(raw_size)
    names_rva = 0x1040
    strings_rva = 0x1240
    if len(names) * 4 > (strings_rva - names_rva):
        raise ValueError("too many test names")
    struct.pack_into(
        "<IIIIIIIIII",
        raw,
        0,
        0,
        0,
        0,
        0,
        0,
        len(names),
        len(names),
        names_rva,
        names_rva,
        0,
    )
    names_offset = names_rva - 0x1000
    cursor = strings_rva - 0x1000
    for index, name in enumerate(names):
        struct.pack_into("<I", raw, names_offset + index * 4, 0x1000 + cursor)
        encoded = name.encode("ascii") + b"\0"
        raw[cursor : cursor + len(encoded)] = encoded
        cursor += len(encoded)

    image = bytearray(dos) + bytearray(pe)
    image += bytearray(raw_offset - len(image))
    image += raw
    return bytes(image)
