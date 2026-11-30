"""Ship motion logs."""

from dataclasses import dataclass
from struct import Struct

from sbgecom_decoder.logs._util import Vec3, tail

_SHIP_MOTION = Struct("<If3f3f")
_SHIP_VEL = Struct("<3fH")


@dataclass(frozen=True, slots=True)
class ShipMotion:
    """``SHIP_MOTION`` / ``SHIP_MOTION_HP``: surge, sway and heave."""

    time_stamp: int
    main_heave_period: float
    """Main heave period in seconds."""
    ship_motion: Vec3
    """Surge, sway, heave in meters."""
    ship_accel: Vec3
    """Surge, sway, heave acceleration in m/s^2."""
    ship_vel: Vec3
    """Surge, sway, heave velocity in m/s (zeros when not reported)."""
    status: int
    """Ship motion status word (0 when not reported)."""
    delayed: bool = False
    """True for ``SHIP_MOTION_HP``, the delayed high precision output."""

    @classmethod
    def from_payload(cls, payload: bytes, delayed: bool = False) -> "ShipMotion":
        v = _SHIP_MOTION.unpack_from(payload)
        extra = tail(payload, _SHIP_MOTION.size, _SHIP_VEL)
        vel, status = (extra[:3], extra[3]) if extra else ((0.0, 0.0, 0.0), 0)
        return cls(v[0], v[1], v[2:5], v[5:8], vel, status, delayed)
