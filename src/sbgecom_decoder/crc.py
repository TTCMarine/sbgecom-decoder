"""CRC-16 used by sbgECom frames.

The polynomial is 0x8408 (bit-reflected 0x1021) with an initial value of 0. The
CRC covers the MSG byte through the last byte of the payload.
"""


def _build_table() -> tuple[int, ...]:
    table = []
    for byte in range(256):
        crc = byte
        for _ in range(8):
            crc = (crc >> 1) ^ 0x8408 if crc & 1 else crc >> 1
        table.append(crc)
    return tuple(table)


_TABLE = _build_table()


def crc16(data: bytes | bytearray | memoryview, crc: int = 0) -> int:
    """Return the sbgECom 16-bit CRC of ``data``.

    Args:
        data: Bytes to checksum.
        crc: Running CRC, to checksum data in several pieces.
    """
    table = _TABLE
    for byte in data:
        crc = (crc >> 8) ^ table[(crc ^ byte) & 0xFF]
    return crc
