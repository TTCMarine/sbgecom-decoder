"""``IMU_DATA``, ``IMU_SHORT`` and ``FAST_IMU_DATA`` logs."""

from dataclasses import dataclass
from struct import Struct

from sbgecom_decoder.logs._util import Vec3
from sbgecom_decoder.logs.enums import ImuStatus

GYRO_SCALE_STD = 67108864.0
GYRO_SCALE_HIGH = 12304174.0
ACCEL_SCALE_STD = 1048576.0
TEMP_SCALE_STD = 256.0

_IMU_LEGACY = Struct("<IH3f3ff3f3f")
_IMU_SHORT = Struct("<IH3i3ih")
_IMU_FAST = Struct("<IH6h")


@dataclass(frozen=True, slots=True)
class ImuData:
    """``IMU_DATA``: synchronous IMU measurements (deprecated, not for post processing)."""

    time_stamp: int
    status: ImuStatus
    accelerometers: Vec3
    """X, Y, Z accelerometers, m/s^2."""
    gyroscopes: Vec3
    """X, Y, Z gyroscopes, rad/s."""
    temperature: float
    """Internal temperature, degrees Celsius."""
    delta_velocity: Vec3
    """X, Y, Z delta velocity, m/s^2 (same as ``accelerometers``)."""
    delta_angle: Vec3
    """X, Y, Z delta angle, rad/s (same as ``gyroscopes``)."""

    @classmethod
    def from_payload(cls, payload: bytes) -> "ImuData":
        v = _IMU_LEGACY.unpack_from(payload)
        return cls(v[0], ImuStatus(v[1]), v[2:5], v[5:8], v[8], v[9:12], v[12:15])


@dataclass(frozen=True, slots=True)
class ImuShort:
    """``IMU_SHORT``: asynchronous IMU increments, to use for post processing.

    The raw fields are fixed-point integers; the ``*_ms2``, ``*_rads`` and
    ``temperature_c`` properties apply the scale factors.
    """

    time_stamp: int
    status: ImuStatus
    delta_velocity: tuple[int, int, int]
    """X, Y, Z delta velocity, 1048576 LSB per m/s^2."""
    delta_angle: tuple[int, int, int]
    """X, Y, Z delta angle, 67108864 LSB per rad/s (12304174 when ``GYROS_USE_HIGH_SCALE``)."""
    temperature: int
    """IMU average temperature, 256 LSB per degree Celsius."""

    @property
    def delta_velocity_ms2(self) -> Vec3:
        s = ACCEL_SCALE_STD
        return tuple(v / s for v in self.delta_velocity)  # type: ignore[return-value]

    @property
    def delta_angle_rads(self) -> Vec3:
        s = GYRO_SCALE_HIGH if self.status & ImuStatus.GYROS_USE_HIGH_SCALE else GYRO_SCALE_STD
        return tuple(v / s for v in self.delta_angle)  # type: ignore[return-value]

    @property
    def temperature_c(self) -> float:
        return self.temperature / TEMP_SCALE_STD

    @classmethod
    def from_payload(cls, payload: bytes) -> "ImuShort":
        v = _IMU_SHORT.unpack_from(payload)
        return cls(v[0], ImuStatus(v[1]), v[2:5], v[5:8], v[8])


@dataclass(frozen=True, slots=True)
class FastImuData:
    """``FAST_IMU_DATA`` (class ``LOG_ECOM_1``): legacy 1 kHz IMU output."""

    time_stamp: int
    status: ImuStatus
    accelerometers: Vec3
    """X, Y, Z accelerometers, m/s^2 (resolution 0.01)."""
    gyroscopes: Vec3
    """X, Y, Z gyroscopes, rad/s (resolution 0.001)."""

    @classmethod
    def from_payload(cls, payload: bytes) -> "FastImuData":
        v = _IMU_FAST.unpack_from(payload)
        return cls(
            v[0],
            ImuStatus(v[1]),
            tuple(x * 0.01 for x in v[2:5]),  # type: ignore[arg-type]
            tuple(x * 0.001 for x in v[5:8]),  # type: ignore[arg-type]
        )
