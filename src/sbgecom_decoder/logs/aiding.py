"""Sensor and aiding logs: magnetometer, events, odometer, DVL, air data, depth, USBL, generic velocity and position."""

from dataclasses import dataclass
from struct import Struct

from sbgecom_decoder.logs._util import Vec3, tail
from sbgecom_decoder.logs.enums import (
    AidingTimeType,
    AirDataStatus,
    DepthStatus,
    DvlStatus,
    EventStatus,
    MagStatus,
    OdometerStatus,
    UsblStatus,
    VelocityStatus,
)

_MAG = Struct("<IH3f3f")
_MAG_CALIB = Struct("<IH")
_EVENT = Struct("<I5H")
_ODO = Struct("<IHf")
_DVL = Struct("<IH3f3f")
_AIR = Struct("<IHff")
_AIR_TAIL = Struct("<3f")
_DEPTH = Struct("<IHff")
_USBL = Struct("<IHddf3f")
_USBL_AGE = Struct("<I")
_VELOCITY = Struct("<IH3f3f")
_POSITION = Struct("<IH3d6f")


def _time_type(status: int) -> AidingTimeType | int:
    try:
        return AidingTimeType(status & 0x7)
    except ValueError:
        return status & 0x7


@dataclass(frozen=True, slots=True)
class Mag:
    """``MAG``: magnetometer and accelerometer measurements."""

    time_stamp: int
    status: MagStatus
    magnetometers: Vec3
    """X, Y, Z magnetic field, arbitrary unit (a.u.)."""
    accelerometers: Vec3
    """X, Y, Z accelerations in m/s^2."""

    @classmethod
    def from_payload(cls, payload: bytes) -> "Mag":
        v = _MAG.unpack_from(payload)
        return cls(v[0], MagStatus(v[1]), v[2:5], v[5:8])


@dataclass(frozen=True, slots=True)
class MagCalib:
    """``MAG_CALIB``: raw magnetometer data for offline calibration (e.g. with sbgCenter)."""

    time_stamp: int
    reserved: int
    mag_data: bytes
    """Raw calibration buffer, to be stored and processed as is."""

    @classmethod
    def from_payload(cls, payload: bytes) -> "MagCalib":
        ts, reserved = _MAG_CALIB.unpack_from(payload)
        return cls(ts, reserved, bytes(payload[_MAG_CALIB.size :]))


@dataclass(frozen=True, slots=True)
class Event:
    """``EVENT_A`` to ``EVENT_E`` (sync in) and ``EVENT_OUT_A``/``B`` (sync out) markers."""

    time_stamp: int
    status: EventStatus
    time_offsets: tuple[int, int, int, int]
    """Time offsets of up to four events in the same period, in microseconds."""
    channel: str = "A"
    """Sync pin, ``"A"`` to ``"E"``, from the message identifier."""
    is_output: bool = False
    """True for sync out markers."""

    @classmethod
    def from_payload(cls, payload: bytes, channel: str = "A", is_output: bool = False) -> "Event":
        v = _EVENT.unpack_from(payload)
        return cls(v[0], EventStatus(v[1]), v[2:6], channel, is_output)


@dataclass(frozen=True, slots=True)
class Odometer:
    """``ODO_VEL``: odometer velocity."""

    time_stamp: int
    status: OdometerStatus
    velocity: float
    """Velocity in m/s along the odometer axis."""

    @classmethod
    def from_payload(cls, payload: bytes) -> "Odometer":
        v = _ODO.unpack_from(payload)
        return cls(v[0], OdometerStatus(v[1]), v[2])


@dataclass(frozen=True, slots=True)
class Dvl:
    """``DVL_BOTTOM_TRACK`` / ``DVL_WATER_TRACK``: Doppler velocity log."""

    time_stamp: int
    status: DvlStatus
    velocity: Vec3
    """X, Y, Z velocity in m/s in the DVL frame."""
    velocity_quality: Vec3
    """Quality indicators of the X, Y, Z velocities, in m/s."""
    track: str = "bottom"
    """``"bottom"`` or ``"water"``, from the message identifier."""

    @property
    def time_type(self) -> AidingTimeType | int:
        return _time_type(self.status)

    @classmethod
    def from_payload(cls, payload: bytes, track: str = "bottom") -> "Dvl":
        v = _DVL.unpack_from(payload)
        return cls(v[0], DvlStatus(v[1]), v[2:5], v[5:8], track)


@dataclass(frozen=True, slots=True)
class AirData:
    """``AIR_DATA``: barometric altitude and true airspeed."""

    time_stamp: int
    status: AirDataStatus
    pressure_abs: float
    """Absolute pressure in Pa."""
    altitude: float
    """Barometric altitude in meters, positive upward."""
    pressure_diff: float
    """Differential (pitot) pressure in Pa (0 when not reported)."""
    true_airspeed: float
    """True airspeed in m/s (0 when not reported)."""
    air_temperature: float
    """Outside air temperature in degrees Celsius (0 when not reported)."""

    @property
    def time_type(self) -> AidingTimeType | int:
        return _time_type(self.status)

    @classmethod
    def from_payload(cls, payload: bytes) -> "AirData":
        v = _AIR.unpack_from(payload)
        extra = tail(payload, _AIR.size, _AIR_TAIL) or (0.0, 0.0, 0.0)
        return cls(v[0], AirDataStatus(v[1]), v[2], v[3], *extra)


@dataclass(frozen=True, slots=True)
class Depth:
    """``DEPTH``: depth sensor measurement."""

    time_stamp: int
    status: DepthStatus
    pressure: float
    """Hydrostatic pressure in Pa."""
    depth: float
    """Depth in meters, positive downward."""

    @property
    def time_type(self) -> AidingTimeType | int:
        return _time_type(self.status)

    @classmethod
    def from_payload(cls, payload: bytes) -> "Depth":
        v = _DEPTH.unpack_from(payload)
        return cls(v[0], DepthStatus(v[1]), v[2], v[3])


@dataclass(frozen=True, slots=True)
class Usbl:
    """``USBL``: acoustic positioning measurement."""

    time_stamp: int
    status: UsblStatus
    latitude: float
    """Latitude in degrees, positive north."""
    longitude: float
    """Longitude in degrees, positive east."""
    depth: float
    """Depth in meters below mean sea level, positive down."""
    latitude_accuracy: float
    longitude_accuracy: float
    depth_accuracy: float
    information_age: int | None
    """Delay between the USBL measurement and its processing, in microseconds.

    ``None`` if the payload stops before this field.
    """

    @property
    def time_type(self) -> AidingTimeType | int:
        return _time_type(self.status)

    @classmethod
    def from_payload(cls, payload: bytes) -> "Usbl":
        v = _USBL.unpack_from(payload)
        age = tail(payload, _USBL.size, _USBL_AGE)
        return cls(
            v[0], UsblStatus(v[1]), v[2], v[3], v[4], v[5], v[6], v[7], age[0] if age else None
        )


@dataclass(frozen=True, slots=True)
class Velocity:
    """``VELOCITY_1``: generic velocity aiding."""

    time_stamp: int
    status: VelocityStatus
    velocity: Vec3
    """X/North, Y/East, Z/Down velocity in m/s."""
    velocity_std: Vec3
    """1-sigma velocity accuracy in m/s."""

    @property
    def time_type(self) -> AidingTimeType | int:
        return _time_type(self.status)

    @classmethod
    def from_payload(cls, payload: bytes) -> "Velocity":
        v = _VELOCITY.unpack_from(payload)
        return cls(v[0], VelocityStatus(v[1]), v[2:5], v[5:8])


@dataclass(frozen=True, slots=True)
class Position:
    """``POSITION_1``: generic position aiding."""

    time_stamp: int
    status: int
    position: Vec3
    """Latitude and longitude in degrees, altitude in meters."""
    cov_lat_lat: float
    cov_lon_lon: float
    cov_hgt_hgt: float
    cov_lat_lon: float
    cov_lat_hgt: float
    cov_lon_hgt: float

    @property
    def time_type(self) -> AidingTimeType | int:
        return _time_type(self.status)

    @classmethod
    def from_payload(cls, payload: bytes) -> "Position":
        v = _POSITION.unpack_from(payload)
        return cls(v[0], v[1], v[2:5], *v[5:11])
