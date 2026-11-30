"""``GPS1_SAT`` / ``GPS2_SAT``: satellites in view."""

from dataclasses import dataclass
from struct import Struct

from sbgecom_decoder.errors import PayloadError
from sbgecom_decoder.logs.enums import (
    ConstellationId,
    SatElevationStatus,
    SatHealthStatus,
    SatTrackingStatus,
)

MAX_SATELLITES = 64
MAX_SIGNALS = 8

_HEADER = Struct("<IIB")
_SAT = Struct("<BbHHB")
_SIGNAL = Struct("<BBB")


def _enum(cls, value):
    try:
        return cls(value)
    except ValueError:
        return value


@dataclass(frozen=True, slots=True)
class SatSignal:
    """One signal of a satellite."""

    id: int
    """Signal identifier (``SBG_ECOM_SIGNAL_ID_*``; 0 is unknown)."""
    flags: int
    """Raw flags."""
    snr: int
    """Signal to noise ratio in dB."""


@dataclass(frozen=True, slots=True)
class Satellite:
    """Information on one satellite."""

    id: int
    elevation: int
    """Elevation in degrees, -90 to +90, valid only if the elevation is known."""
    azimuth: int
    """Azimuth in degrees, 0 to 359, valid only if the elevation is known."""
    flags: int
    """Raw flags: tracking (bits 0-2), health (3-4), elevation status (5-6), constellation (7-10)."""
    signals: tuple[SatSignal, ...]

    @property
    def tracking_status(self) -> SatTrackingStatus:
        return _enum(SatTrackingStatus, self.flags & 0x7)

    @property
    def health_status(self) -> SatHealthStatus:
        return _enum(SatHealthStatus, (self.flags >> 3) & 0x3)

    @property
    def elevation_status(self) -> SatElevationStatus:
        return _enum(SatElevationStatus, (self.flags >> 5) & 0x3)

    @property
    def constellation(self) -> ConstellationId:
        return _enum(ConstellationId, (self.flags >> 7) & 0xF)


@dataclass(frozen=True, slots=True)
class SatList:
    """``GPS1_SAT`` / ``GPS2_SAT``: the list of visible satellites."""

    time_stamp: int
    reserved: int
    satellites: tuple[Satellite, ...]
    receiver: int = 1

    @classmethod
    def from_payload(cls, payload: bytes, receiver: int = 1) -> "SatList":
        timestamp, reserved, count = _HEADER.unpack_from(payload)
        if count > MAX_SATELLITES:
            raise PayloadError(f"Invalid number of satellites: {count}")
        offset = _HEADER.size
        satellites = []
        for _ in range(count):
            sat_id, elevation, azimuth, flags, nr_signals = _SAT.unpack_from(payload, offset)
            offset += _SAT.size
            if nr_signals > MAX_SIGNALS:
                raise PayloadError(f"Invalid number of signals: {nr_signals}")
            signals = []
            for _ in range(nr_signals):
                signals.append(SatSignal(*_SIGNAL.unpack_from(payload, offset)))
                offset += _SIGNAL.size
            satellites.append(Satellite(sat_id, elevation, azimuth, flags, tuple(signals)))
        return cls(timestamp, reserved, tuple(satellites), receiver)
