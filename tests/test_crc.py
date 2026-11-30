import random

from sbgecom_decoder.crc import crc16
from tests.helpers import crc16_bitwise


def test_empty_is_zero():
    assert crc16(b"") == 0


def test_matches_reference_implementation():
    rng = random.Random(1)
    for size in (1, 2, 7, 64, 4096):
        data = bytes(rng.randrange(256) for _ in range(size))
        assert crc16(data) == crc16_bitwise(data)


def test_known_value():
    # Standard CRC-16/KERMIT check value for "123456789" (poly 0x8408, init 0).
    assert crc16(b"123456789") == 0x2189


def test_incremental():
    data = b"sbgECom frame data"
    assert crc16(data[5:], crc16(data[:5])) == crc16(data)
