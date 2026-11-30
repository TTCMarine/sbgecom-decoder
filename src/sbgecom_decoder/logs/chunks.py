"""Logs sent in chunks that the host reassembles: ``SESSION_INFO`` and ``VIB_MON_FFT``."""

import json
import struct
from dataclasses import dataclass
from struct import Struct
from typing import Any

from sbgecom_decoder.errors import PayloadError
from sbgecom_decoder.logs.enums import VibMonAxis, VibMonWindow
from sbgecom_decoder.logs.misc import _enum

_PAGE = Struct("<HHH")
_FFT_HEADER = Struct("<IHHHffff")


@dataclass(frozen=True, slots=True)
class Chunk:
    """One page of a ``SESSION_INFO`` or ``VIB_MON_FFT`` message."""

    page_index: int
    nr_pages: int
    data: bytes
    kind: str = ""
    """``"session_info"`` or ``"vib_mon_fft"``."""

    @classmethod
    def from_payload(cls, payload: bytes, kind: str = "") -> "Chunk":
        index, count, size = _PAGE.unpack_from(payload)
        if index >= count:
            raise PayloadError(f"Invalid page index {index}/{count}")
        data = bytes(payload[_PAGE.size : _PAGE.size + size])
        if len(data) != size:
            raise PayloadError(f"Page size {size} exceeds the payload ({len(data)} bytes)")
        return cls(index, count, data, kind)


class ChunkAssembler:
    """Join the pages of a chunked log, in order.

    ``add`` returns the complete buffer once the last page arrives, otherwise
    ``None``. A page out of sequence restarts the collection.
    """

    def __init__(self) -> None:
        self._parts: list[bytes] = []
        self._nr_pages = 0

    def add(self, chunk: Chunk) -> bytes | None:
        if chunk.page_index == 0:
            self._parts = []
            self._nr_pages = chunk.nr_pages
        elif (
            chunk.page_index != len(self._parts)
            or chunk.nr_pages != self._nr_pages
            or not self._parts
        ):
            self._parts = []
            return None
        self._parts.append(chunk.data)
        if len(self._parts) < self._nr_pages:
            return None
        buffer = b"".join(self._parts)
        self._parts = []
        return buffer


def parse_session_info(buffer: bytes) -> Any:
    """Decode a reassembled ``SESSION_INFO`` buffer, a JSON document."""
    return json.loads(buffer.rstrip(b"\0").decode("utf-8"))


@dataclass(frozen=True, slots=True)
class VibMonFft:
    """A reassembled ``VIB_MON_FFT`` message."""

    time_stamp: int
    status: int
    """Raw status; see ``axis`` and ``window``."""
    f_sampling: int
    """Sampling frequency in Hz."""
    bin_count: int
    scale_factor: float
    offset: float
    acf: float
    """Amplitude correction factor of the window."""
    ecf: float
    """Energy correction factor of the window."""
    raw_magnitudes: tuple[int, ...]
    """Raw FFT magnitudes; see ``magnitudes``."""

    @property
    def axis(self) -> VibMonAxis:
        return _enum(VibMonAxis, self.status & 0x3)

    @property
    def window(self) -> VibMonWindow:
        return _enum(VibMonWindow, (self.status >> 3) & 0x3)

    @property
    def magnitudes(self) -> tuple[float, ...]:
        """Magnitudes in m/s^2: ``raw * scale_factor + offset``."""
        return tuple(raw * self.scale_factor + self.offset for raw in self.raw_magnitudes)

    def frequency(self, bin_index: int) -> float:
        """First frequency of a bin, in Hz."""
        return bin_index * self.f_sampling / (2 * self.bin_count)

    @classmethod
    def from_buffer(cls, buffer: bytes) -> "VibMonFft":
        ts, status, f_sampling, count, scale, offset, acf, ecf = _FFT_HEADER.unpack_from(buffer)
        try:
            raw = struct.unpack_from(f"<{count}H", buffer, _FFT_HEADER.size)
        except struct.error as exc:
            raise PayloadError(f"FFT buffer too short for {count} bins") from exc
        return cls(ts, status, f_sampling, count, scale, offset, acf, ecf, raw)
