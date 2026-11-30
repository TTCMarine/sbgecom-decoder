"""GNSS receiver logs (``GPS1_*`` and ``GPS2_*``)."""

from dataclasses import dataclass
from enum import IntEnum
from struct import Struct

from sbgecom_decoder.logs._util import Vec3, sentinel
from sbgecom_decoder.logs.enums import (
    GnssHdtStatus,
    GnssIfmStatus,
    GnssOsnmaStatus,
    GnssPosStatus,
    GnssPosType,
    GnssSpoofingStatus,
    GnssVelStatus,
    GnssVelType,
)

_POS = Struct("<III3d4f")
_POS_SV = Struct("<BHH")
_POS_TRACKED = Struct("<BI")
_POS_DIAG = Struct("<BI")
_VEL = Struct("<III3f3fff")
_HDT = Struct("<IHIffff")
_FLOAT = Struct("<f")
_DOP = Struct("<I4f")

_BASELINE_VALID = 1 << 6
# Interference unknown, spoofing unknown, OSNMA disabled: what the C library assumes
# when the payload predates ``status_ext``.
_STATUS_EXT_UNKNOWN = (1 << 0) | (1 << 4) | (1 << 8)


def _enum(cls: type[IntEnum], value: int) -> IntEnum | int:
    """Return the enum member, or the raw value for codes added by newer firmware."""
    try:
        return cls(value)
    except ValueError:
        return value


@dataclass(frozen=True, slots=True)
class GnssPos:
    """``GPS1_POS`` / ``GPS2_POS``: GNSS position."""

    time_stamp: int
    status: int
    """Raw status word; see ``position_status``, ``position_type`` and ``signals_used``."""
    time_of_week: int
    """GPS time of week, in milliseconds."""
    latitude: float
    """Latitude in degrees, positive north."""
    longitude: float
    """Longitude in degrees, positive east."""
    altitude: float
    """Altitude above mean sea level, in meters."""
    undulation: float
    """Geoid undulation in meters (height above ellipsoid = altitude + undulation)."""
    latitude_accuracy: float
    """1-sigma latitude accuracy in meters."""
    longitude_accuracy: float
    altitude_accuracy: float
    num_sv_used: int | None
    """Space vehicles used in the solution, ``None`` if not available."""
    base_station_id: int | None
    """Differential base station id, ``None`` if not available."""
    differential_age: int | None
    """Differential correction age in 0.01 s, ``None`` if not available."""
    num_sv_tracked: int | None
    """Space vehicles tracked by the receiver, ``None`` if not available."""
    status_ext: int
    """Raw extended status (interference, spoofing, OSNMA).

    Reads as "unknown / disabled" when the payload predates this field.
    """
    nr_diag_reboots: int
    """Receiver reboots triggered by abnormal conditions."""
    up_time: int | None
    """Receiver up time in seconds, ``None`` if not available."""
    receiver: int = 1
    """GNSS receiver number, 1 or 2, from the message identifier."""

    @property
    def position_status(self) -> GnssPosStatus:
        return _enum(GnssPosStatus, self.status & 0x3F)  # type: ignore[return-value]

    @property
    def position_type(self) -> GnssPosType:
        return _enum(GnssPosType, (self.status >> 6) & 0x3F)  # type: ignore[return-value]

    @property
    def signals_used(self) -> int:
        """Bit mask of the signals used in the solution (bits 12-31 of ``status``)."""
        return self.status & 0xFFFFF000

    @property
    def differential_age_s(self) -> float | None:
        """Differential correction age in seconds, ``None`` if not available."""
        return None if self.differential_age is None else self.differential_age * 0.01

    @property
    def ifm_status(self) -> GnssIfmStatus:
        """Interference monitoring and mitigation status."""
        return _enum(GnssIfmStatus, self.status_ext & 0xF)  # type: ignore[return-value]

    @property
    def spoofing_status(self) -> GnssSpoofingStatus:
        """Spoofing status."""
        return _enum(GnssSpoofingStatus, (self.status_ext >> 4) & 0xF)  # type: ignore[return-value]

    @property
    def osnma_status(self) -> GnssOsnmaStatus:
        """Galileo OSNMA authentication status."""
        return _enum(GnssOsnmaStatus, (self.status_ext >> 8) & 0xF)  # type: ignore[return-value]

    @classmethod
    def from_payload(cls, payload: bytes, receiver: int = 1) -> "GnssPos":
        v = _POS.unpack_from(payload)
        offset = _POS.size
        sv_used = base = diff_age = tracked = up_time = None
        status_ext = _STATUS_EXT_UNKNOWN
        reboots = 0
        if len(payload) - offset >= _POS_SV.size:
            used, base_id, age = _POS_SV.unpack_from(payload, offset)
            sv_used = sentinel(used, 0xFF)
            base = sentinel(base_id, 0xFFFF)
            diff_age = sentinel(age, 0xFFFF)
            offset += _POS_SV.size
            if len(payload) - offset >= _POS_TRACKED.size:
                num_tracked, status_ext = _POS_TRACKED.unpack_from(payload, offset)
                tracked = sentinel(num_tracked, 0xFF)
                offset += _POS_TRACKED.size
                if len(payload) - offset >= _POS_DIAG.size:
                    reboots, uptime = _POS_DIAG.unpack_from(payload, offset)
                    up_time = sentinel(uptime, 0xFFFFFFFF)
        return cls(
            time_stamp=v[0],
            status=v[1],
            time_of_week=v[2],
            latitude=v[3],
            longitude=v[4],
            altitude=v[5],
            undulation=v[6],
            latitude_accuracy=v[7],
            longitude_accuracy=v[8],
            altitude_accuracy=v[9],
            num_sv_used=sv_used,
            base_station_id=base,
            differential_age=diff_age,
            num_sv_tracked=tracked,
            status_ext=status_ext,
            nr_diag_reboots=reboots,
            up_time=up_time,
            receiver=receiver,
        )


@dataclass(frozen=True, slots=True)
class GnssVel:
    """``GPS1_VEL`` / ``GPS2_VEL``: GNSS velocity."""

    time_stamp: int
    status: int
    """Raw status word; see ``velocity_status`` and ``velocity_type``."""
    time_of_week: int
    """GPS time of week, in milliseconds."""
    velocity: Vec3
    """North, East, Down velocity in m/s."""
    velocity_acc: Vec3
    """1-sigma velocity accuracy in m/s."""
    course: float
    """True course over ground in degrees."""
    course_acc: float
    """1-sigma course accuracy in degrees."""
    receiver: int = 1

    @property
    def velocity_status(self) -> GnssVelStatus:
        return _enum(GnssVelStatus, self.status & 0x3F)  # type: ignore[return-value]

    @property
    def velocity_type(self) -> GnssVelType:
        return _enum(GnssVelType, (self.status >> 6) & 0x3F)  # type: ignore[return-value]

    @classmethod
    def from_payload(cls, payload: bytes, receiver: int = 1) -> "GnssVel":
        v = _VEL.unpack_from(payload)
        return cls(v[0], v[1], v[2], v[3:6], v[6:9], v[9], v[10], receiver)


@dataclass(frozen=True, slots=True)
class GnssHdt:
    """``GPS1_HDT`` / ``GPS2_HDT``: true heading from a dual antenna system."""

    time_stamp: int
    status: int
    """Raw status word; see ``heading_status`` and ``baseline_valid``."""
    time_of_week: int
    heading: float
    """True heading in degrees."""
    heading_accuracy: float
    pitch: float
    """Pitch in degrees."""
    pitch_accuracy: float
    baseline: float
    """Distance between the two antennas in meters (0 when not reported)."""
    num_sv_tracked: int | None
    num_sv_used: int | None
    receiver: int = 1

    @property
    def heading_status(self) -> GnssHdtStatus:
        return _enum(GnssHdtStatus, self.status & 0x3F)  # type: ignore[return-value]

    @property
    def baseline_valid(self) -> bool:
        return bool(self.status & _BASELINE_VALID)

    @classmethod
    def from_payload(cls, payload: bytes, receiver: int = 1) -> "GnssHdt":
        v = _HDT.unpack_from(payload)
        offset = _HDT.size
        baseline = 0.0
        tracked = used = None
        if len(payload) - offset >= _FLOAT.size:
            baseline = _FLOAT.unpack_from(payload, offset)[0]
            offset += _FLOAT.size
            if len(payload) > offset:
                tracked = sentinel(payload[offset], 0xFF)
                offset += 1
                if len(payload) > offset:
                    used = sentinel(payload[offset], 0xFF)
        return cls(v[0], v[1], v[2], v[3], v[4], v[5], v[6], baseline, tracked, used, receiver)


@dataclass(frozen=True, slots=True)
class GnssDop:
    """``GPS1_DOP`` / ``GPS2_DOP``: dilution of precision."""

    time_stamp: int
    h_dop: float
    p_dop: float
    v_dop: float
    t_dop: float
    receiver: int = 1

    @classmethod
    def from_payload(cls, payload: bytes, receiver: int = 1) -> "GnssDop":
        v = _DOP.unpack_from(payload)
        return cls(v[0], v[1], v[2], v[3], v[4], receiver)
