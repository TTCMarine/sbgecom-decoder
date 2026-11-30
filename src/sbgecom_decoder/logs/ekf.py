"""EKF (INS solution) logs."""

from dataclasses import dataclass
from struct import Struct

from sbgecom_decoder.logs._util import NAN, Vec3, tail
from sbgecom_decoder.logs.enums import (
    EkfAidingsUsed,
    EkfNavSafety,
    EkfSolutionFlags,
    EkfSolutionMode,
    EkfSolutionType,
    EkfSpoofing,
    EkfSpoofingSources,
    EkfStatusFlags,
)

_EULER = Struct("<I3f3fI")
_QUAT = Struct("<I4f3fI")
_MAG_MODEL = Struct("<ff")
_NAV = Struct("<I3f3f3df3fI")
_VEL_BODY = Struct("<II3f3f")
_ROT_ACCEL = Struct("<II3f3f")
_AIR_DATA = Struct("<IH3f3f")
_EKF_STATUS = Struct("<IIBBHHI")


class _SolutionStatusMixin:
    """Decode the status word shared by the EKF euler, quaternion and nav logs."""

    __slots__ = ()
    status: EkfSolutionFlags

    @property
    def solution_mode(self) -> EkfSolutionMode:
        """Deprecated solution mode (low 4 bits). Prefer ``EKF_STATUS``."""
        return EkfSolutionMode(int(self.status) & 0xF)


@dataclass(frozen=True, slots=True)
class EkfEuler(_SolutionStatusMixin):
    """``EKF_EULER``: orientation as roll, pitch and yaw."""

    time_stamp: int
    euler: Vec3
    """Roll, pitch, yaw in radians (yaw is true heading)."""
    euler_std_dev: Vec3
    """1-sigma accuracy of roll, pitch, yaw in radians."""
    status: EkfSolutionFlags
    mag_declination: float
    """Local magnetic declination in radians, positive east (NaN if not available)."""
    mag_inclination: float
    """Local magnetic inclination in radians, positive down (NaN if not available)."""

    @classmethod
    def from_payload(cls, payload: bytes) -> "EkfEuler":
        v = _EULER.unpack_from(payload)
        mag = tail(payload, _EULER.size, _MAG_MODEL) or (NAN, NAN)
        return cls(v[0], v[1:4], v[4:7], EkfSolutionFlags(v[7]), *mag)


@dataclass(frozen=True, slots=True)
class EkfQuat(_SolutionStatusMixin):
    """``EKF_QUAT``: orientation as a quaternion."""

    time_stamp: int
    quaternion: tuple[float, float, float, float]
    """Quaternion in ``(w, x, y, z)`` order (body to NED)."""
    euler_std_dev: Vec3
    """1-sigma accuracy of roll, pitch, yaw in radians."""
    status: EkfSolutionFlags
    mag_declination: float
    mag_inclination: float

    @classmethod
    def from_payload(cls, payload: bytes) -> "EkfQuat":
        v = _QUAT.unpack_from(payload)
        mag = tail(payload, _QUAT.size, _MAG_MODEL) or (NAN, NAN)
        return cls(v[0], v[1:5], v[5:8], EkfSolutionFlags(v[8]), *mag)


@dataclass(frozen=True, slots=True)
class EkfNav(_SolutionStatusMixin):
    """``EKF_NAV``: velocity and position."""

    time_stamp: int
    velocity: Vec3
    """North, East, Down velocity in m/s."""
    velocity_std_dev: Vec3
    """1-sigma velocity accuracy in m/s."""
    position: Vec3
    """Latitude and longitude in degrees, altitude above mean sea level in meters."""
    undulation: float
    """Geoid undulation in meters."""
    position_std_dev: Vec3
    """1-sigma latitude, longitude and altitude accuracy in meters."""
    status: EkfSolutionFlags

    @classmethod
    def from_payload(cls, payload: bytes) -> "EkfNav":
        v = _NAV.unpack_from(payload)
        return cls(v[0], v[1:4], v[4:7], v[7:10], v[10], v[11:14], EkfSolutionFlags(v[14]))


@dataclass(frozen=True, slots=True)
class EkfVelBody:
    """``EKF_VEL_BODY``: velocity in the body frame."""

    time_stamp: int
    status: int
    velocity: Vec3
    """X, Y, Z velocity in m/s."""
    velocity_std_dev: Vec3

    @classmethod
    def from_payload(cls, payload: bytes) -> "EkfVelBody":
        v = _VEL_BODY.unpack_from(payload)
        return cls(v[0], v[1], v[2:5], v[5:8])


@dataclass(frozen=True, slots=True)
class EkfRotAccel:
    """``EKF_ROT_ACCEL_BODY`` / ``EKF_ROT_ACCEL_NED``: compensated rate and acceleration."""

    time_stamp: int
    status: int
    rate: Vec3
    """Rotation rate in rad/s."""
    acceleration: Vec3
    """Lateral acceleration in m/s^2 (bias, earth rotation and gravity free)."""
    frame: str = "body"
    """``"body"`` or ``"ned"``, from the message identifier."""

    @classmethod
    def from_payload(cls, payload: bytes, frame: str = "body") -> "EkfRotAccel":
        v = _ROT_ACCEL.unpack_from(payload)
        return cls(v[0], v[1], v[2:5], v[5:8], frame)


@dataclass(frozen=True, slots=True)
class EkfAirData:
    """``EKF_AIR_DATA``: wind velocity in the NED frame."""

    time_stamp: int
    status: int
    wind: Vec3
    """North, East, Down air velocity in m/s."""
    wind_std_dev: Vec3

    @classmethod
    def from_payload(cls, payload: bytes) -> "EkfAirData":
        v = _AIR_DATA.unpack_from(payload)
        return cls(v[0], v[1], v[2:5], v[5:8])


@dataclass(frozen=True, slots=True)
class EkfStatus:
    """``EKF_STATUS``: EKF health, solution type and GNSS spoofing report."""

    time_stamp: int
    ekf_status: int
    """Raw EKF status; see ``flags`` and ``nav_safety``."""
    solution_type: EkfSolutionType | int
    alignment_progress: int
    """Alignment progress in percent."""
    gnss1_spoofing_status: int
    gnss2_spoofing_status: int
    aidings_used: EkfAidingsUsed

    @property
    def flags(self) -> EkfStatusFlags:
        return EkfStatusFlags(self.ekf_status & 0x1F)

    @property
    def nav_safety(self) -> EkfNavSafety:
        return EkfNavSafety((self.ekf_status >> 8) & 0x7)

    @property
    def gnss1_spoofing(self) -> EkfSpoofing:
        return EkfSpoofing(self.gnss1_spoofing_status & 0x7)

    @property
    def gnss1_spoofing_sources(self) -> EkfSpoofingSources:
        return EkfSpoofingSources(self.gnss1_spoofing_status & 0x38)

    @property
    def gnss2_spoofing(self) -> EkfSpoofing:
        return EkfSpoofing(self.gnss2_spoofing_status & 0x7)

    @property
    def gnss2_spoofing_sources(self) -> EkfSpoofingSources:
        return EkfSpoofingSources(self.gnss2_spoofing_status & 0x38)

    @classmethod
    def from_payload(cls, payload: bytes) -> "EkfStatus":
        ts, status, sol, align, sp1, sp2, aidings = _EKF_STATUS.unpack_from(payload)
        try:
            sol = EkfSolutionType(sol)
        except ValueError:
            pass
        return cls(ts, status, sol, align, sp1, sp2, EkfAidingsUsed(aidings))
