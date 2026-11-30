"""``INFO``: device identification, and the version word it carries."""

from dataclasses import dataclass
from enum import IntEnum
from struct import Struct

_INFO = Struct("<32sIIHBBII")


class VersionQualifier(IntEnum):
    """Release maturity of a firmware using the "software" version scheme."""

    DEV = 0
    ALPHA = 1
    BETA = 2
    RC = 3
    STABLE = 4
    HOT_FIX = 5


@dataclass(frozen=True, slots=True)
class Version:
    """A 32-bit SBG version word.

    Two schemes share the word. The "basic" one is ``major.minor.revision.build``
    in one byte each. The "software" one (top bit set) is ``major.minor.build``
    plus a release qualifier.
    """

    raw: int

    @property
    def is_software_scheme(self) -> bool:
        return bool(self.raw >> 31)

    @property
    def major(self) -> int:
        return (self.raw >> 22) & 0x3F if self.is_software_scheme else self.raw >> 24

    @property
    def minor(self) -> int:
        return (self.raw >> 16) & 0x3F if self.is_software_scheme else (self.raw >> 16) & 0xFF

    @property
    def revision(self) -> int | None:
        """Revision number; the software scheme has none."""
        return None if self.is_software_scheme else (self.raw >> 8) & 0xFF

    @property
    def build(self) -> int:
        return self.raw & 0xFFFF if self.is_software_scheme else self.raw & 0xFF

    @property
    def qualifier(self) -> VersionQualifier | int | None:
        """Release qualifier; the basic scheme has none."""
        if not self.is_software_scheme:
            return None
        value = (self.raw >> 28) & 0x7
        try:
            return VersionQualifier(value)
        except ValueError:
            return value

    def __str__(self) -> str:
        if self.is_software_scheme:
            qualifier = self.qualifier
            name = qualifier.name.lower() if isinstance(qualifier, VersionQualifier) else str(qualifier)
            return f"{self.major}.{self.minor}.{self.build}-{name}"
        return f"{self.major}.{self.minor}.{self.revision}.{self.build}"


@dataclass(frozen=True, slots=True)
class DeviceInfo:
    """Identification of the device (reply to the ``INFO`` command)."""

    product_code: str
    serial_number: int
    calibration_revision: Version
    calibration_year: int
    calibration_month: int
    calibration_day: int
    hardware_revision: Version
    firmware_revision: Version

    @classmethod
    def from_payload(cls, payload: bytes) -> "DeviceInfo":
        code, serial, cal_rev, year, month, day, hardware, firmware = _INFO.unpack_from(payload)
        return cls(
            code.split(b"\0", 1)[0].decode("ascii", errors="replace"),
            serial,
            Version(cal_rev),
            year,
            month,
            day,
            Version(hardware),
            Version(firmware),
        )
