"""Test-only frame encoder, independent of the decoder under test."""

import struct


def crc16_bitwise(data: bytes) -> int:
    """Reference CRC from the sbgECom protocol documentation."""
    crc = 0
    for byte in data:
        crc ^= byte
        for _ in range(8):
            carry = crc & 1
            crc //= 2
            if carry:
                crc ^= 0x8408
    return crc


def build_frame(msg_class: int, msg_id: int, payload: bytes = b"") -> bytes:
    body = struct.pack("<BBH", msg_id, msg_class, len(payload)) + payload
    return b"\xff\x5a" + body + struct.pack("<H", crc16_bitwise(body)) + b"\x33"


def build_large_frame(
    msg_class: int,
    msg_id: int,
    data: bytes,
    *,
    transfer_id: int,
    page_index: int,
    nr_pages: int,
) -> bytes:
    inner = struct.pack("<BHH", transfer_id, page_index, nr_pages) + data
    body = struct.pack("<BBH", msg_id, 0x80 | msg_class, len(inner)) + inner
    return b"\xff\x5a" + body + struct.pack("<H", crc16_bitwise(body)) + b"\x33"


def build_large_transfer(
    msg_class: int, msg_id: int, payload: bytes, *, transfer_id: int = 1, page_size: int = 4081
) -> list[bytes]:
    pages = [payload[i : i + page_size] for i in range(0, len(payload), page_size)] or [b""]
    return [
        build_large_frame(
            msg_class, msg_id, page, transfer_id=transfer_id, page_index=i, nr_pages=len(pages)
        )
        for i, page in enumerate(pages)
    ]
