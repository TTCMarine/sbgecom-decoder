"""Diagnostics, PTP status, vibration report and raw data logs."""

from dataclasses import dataclass
from struct import Struct

from sbgecom_decoder.logs._util import tail
from sbgecom_decoder.logs.enums import (
    DebugLogType,
    PtpState,
    PtpTimeScale,
    PtpTransport,
    VibMonAxis,
    VibMonWindow,
)

_DIAG = Struct("<IBB")
_PTP = Struct("<IHdQBBBBHBQBBBBHBIffdfff")
_PTP_MAC = Struct("<6B")
_VIB_REPORT = Struct("<IH2f")
_VIB_BAND = Struct("<5f")


def _enum(cls, value):
    try:
        return cls(value)
    except ValueError:
        return value


@dataclass(frozen=True, slots=True)
class Diag:
    """``DIAG``: a diagnostic text message from the device."""

    time_stamp: int
    type: DebugLogType | int
    error_code: int
    """sbgECom error code (``SbgErrorCode``), 0 for none."""
    text: str

    @classmethod
    def from_payload(cls, payload: bytes) -> "Diag":
        ts, log_type, code = _DIAG.unpack_from(payload)
        raw = bytes(payload[_DIAG.size :]).split(b"\0", 1)[0]
        return cls(ts, _enum(DebugLogType, log_type), code, raw.decode("utf-8", "replace"))


@dataclass(frozen=True, slots=True)
class PtpStatus:
    """``PTP_STATUS``: Precise Time Protocol status and metrics."""

    time_stamp: int
    status: int
    """Raw status; see ``state``, ``transport`` and ``time_scale``."""
    time_scale_offset: float
    """Offset between the PTP time scale and UTC, in seconds."""
    local_clock_identity: int
    """UINT64_MAX if invalid."""
    local_clock_priority1: int
    local_clock_priority2: int
    local_clock_class: int
    local_clock_accuracy: int
    local_clock_log2_variance: int
    local_clock_time_source: int
    master_clock_identity: int
    """UINT64_MAX if invalid."""
    master_clock_priority1: int
    master_clock_priority2: int
    master_clock_class: int
    master_clock_accuracy: int
    master_clock_log2_variance: int
    master_clock_time_source: int
    master_ip_address: int
    """IPv4 address as an integer, UINT32_MAX if invalid."""
    mean_path_delay: float
    """Seconds."""
    mean_path_delay_std_dev: float
    clock_offset: float
    """Offset between the local and master clocks, in seconds."""
    clock_offset_std_dev: float
    clock_freq_offset: float
    """Frequency offset between the local and master clocks, in Hz."""
    clock_freq_offset_std_dev: float
    master_mac_address: tuple[int, ...]
    """Six bytes, all 255 if invalid or not reported."""
    domain_number: int | None
    """PTP domain, ``None`` if the payload stops before it."""

    @property
    def state(self) -> PtpState:
        return _enum(PtpState, self.status & 0x7)

    @property
    def transport(self) -> PtpTransport:
        return _enum(PtpTransport, (self.status >> 3) & 0x7)

    @property
    def time_scale(self) -> PtpTimeScale:
        return _enum(PtpTimeScale, (self.status >> 8) & 0x7)

    @classmethod
    def from_payload(cls, payload: bytes) -> "PtpStatus":
        v = _PTP.unpack_from(payload)
        offset = _PTP.size
        mac = tail(payload, offset, _PTP_MAC)
        if mac is not None:
            offset += _PTP_MAC.size
        else:
            mac = (255,) * 6
        domain = payload[offset] if len(payload) > offset else None
        return cls(*v, tuple(mac), domain)


@dataclass(frozen=True, slots=True)
class VibMonBand:
    """One frequency band of a vibration report."""

    freq1: float
    """First frequency of the band, Hz."""
    freq2: float
    """Last frequency of the band, Hz."""
    rms: float
    """RMS on the band, m/s^2."""
    peak_harmonic: float
    """Frequency of the peak harmonic on the band, Hz."""
    peak_magnitude: float
    """Magnitude of the peak harmonic, m/s^2."""


@dataclass(frozen=True, slots=True)
class VibMonReport:
    """``VIB_MON_REPORT``: vibration monitoring summary."""

    time_stamp: int
    status: int
    """Raw status; see ``axis`` and ``window``."""
    mean: float
    """Mean of the raw signal, m/s^2."""
    rms: float
    """RMS over the full band, 0 Hz to Nyquist, m/s^2."""
    bands: tuple[VibMonBand, VibMonBand, VibMonBand, VibMonBand]

    @property
    def axis(self) -> VibMonAxis:
        return _enum(VibMonAxis, self.status & 0x3)

    @property
    def window(self) -> VibMonWindow:
        return _enum(VibMonWindow, (self.status >> 3) & 0x3)

    @classmethod
    def from_payload(cls, payload: bytes) -> "VibMonReport":
        ts, status, mean, rms = _VIB_REPORT.unpack_from(payload)
        bands = tuple(
            VibMonBand(*_VIB_BAND.unpack_from(payload, _VIB_REPORT.size + i * _VIB_BAND.size))
            for i in range(4)
        )
        return cls(ts, status, mean, rms, bands)  # type: ignore[arg-type]


@dataclass(frozen=True, slots=True)
class RawData:
    """``GPS1_RAW``, ``GPS2_RAW``, ``RTCM_RAW`` and ``EKF_DEBUG``: an opaque data chunk.

    GNSS raw data is a stream split in frames; join the chunks in order to
    rebuild it.
    """

    data: bytes
    source: str = ""
    """Origin from the message identifier: ``"gps1"``, ``"gps2"``, ``"rtcm"`` or ``"ekf_debug"``."""

    @classmethod
    def from_payload(cls, payload: bytes, source: str = "") -> "RawData":
        return cls(bytes(payload), source)
