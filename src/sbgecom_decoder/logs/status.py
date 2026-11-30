"""``STATUS`` and ``UTC_TIME`` logs."""

from dataclasses import dataclass
from struct import Struct

from sbgecom_decoder.logs._util import NAN, sentinel, tail
from sbgecom_decoder.logs.enums import (
    AidingStatus,
    CanBusStatus,
    ClockFlags,
    ClockState,
    ComStatus,
    ComStatus2,
    GeneralStatus,
    UtcStatus,
)

_STATUS = Struct("<IHHIIIH")
_STATUS_UPTIME = Struct("<I")
_UTC = Struct("<IHHbbbbbiI")
_UTC_CLOCK = Struct("<fff")


@dataclass(frozen=True, slots=True)
class Status:
    """``STATUS``: general, communication and aiding health."""

    time_stamp: int
    """Time since the sensor power up, in microseconds."""
    general_status: GeneralStatus
    com_status: ComStatus
    com_status2: ComStatus2
    aiding_status: AidingStatus
    reserved2: int
    reserved3: int
    uptime: int | None
    """System uptime in seconds, ``None`` if not reported (or 0)."""
    cpu_usage: int | None
    """Main CPU usage in percent, ``None`` if not reported."""

    @property
    def can_bus_status(self) -> CanBusStatus:
        """CAN bus state, from bits 28-30 of ``com_status``."""
        return CanBusStatus((int(self.com_status) >> 28) & 0x7)

    @classmethod
    def from_payload(cls, payload: bytes) -> "Status":
        ts, general, com2, com, aiding, res2, res3 = _STATUS.unpack_from(payload)
        offset = _STATUS.size
        uptime = cpu = None
        if len(payload) - offset >= 4:
            uptime = _STATUS_UPTIME.unpack_from(payload, offset)[0] or None
            offset += 4
        if len(payload) > offset:
            cpu = sentinel(payload[offset], 0xFF)
        return cls(
            time_stamp=ts,
            general_status=GeneralStatus(general),
            com_status=ComStatus(com),
            com_status2=ComStatus2(com2),
            aiding_status=AidingStatus(aiding),
            reserved2=res2,
            reserved3=res3,
            uptime=uptime,
            cpu_usage=cpu,
        )


@dataclass(frozen=True, slots=True)
class UtcTime:
    """``UTC_TIME``: UTC date and time reference."""

    time_stamp: int
    """Time since the sensor power up, in microseconds."""
    status: int
    """Raw status word; see ``clock_state``, ``utc_status`` and ``flags``."""
    year: int
    month: int
    day: int
    hour: int
    minute: int
    second: int
    """Second in minute, 0 to 60 (60 only during a leap second)."""
    nano_second: int
    """Nanosecond of the current second."""
    gps_time_of_week: int
    """GPS time of week, in milliseconds."""
    clk_bias_std: float
    """Internal clock bias standard deviation, seconds (NaN if not reported)."""
    clk_sf_error_std: float
    """Internal clock scale factor error standard deviation (NaN if not reported)."""
    clk_residual_error: float
    """Latest residual clock error from the GNSS PPS, seconds (NaN if not reported)."""

    @property
    def clock_state(self) -> ClockState:
        return ClockState((self.status >> 1) & 0xF)

    @property
    def utc_status(self) -> UtcStatus:
        return UtcStatus((self.status >> 6) & 0xF)

    @property
    def flags(self) -> ClockFlags:
        """Single-bit flags (stable input, UTC sync)."""
        return ClockFlags(self.status & (ClockFlags.STABLE_INPUT | ClockFlags.UTC_SYNC))

    @classmethod
    def from_payload(cls, payload: bytes) -> "UtcTime":
        ts, status, year, month, day, hour, minute, second, nano, tow = _UTC.unpack_from(payload)
        clock = tail(payload, _UTC.size, _UTC_CLOCK) or (NAN, NAN, NAN)
        return cls(
            ts, status, year, month, day, hour, minute, second, nano, tow, *clock
        )
