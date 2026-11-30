"""Small helpers shared by the log decoders."""

import math
from struct import Struct

Vec3 = tuple[float, float, float]
"""Three values, in the axis order of the log (X, Y, Z or N, E, D)."""

NAN = math.nan


def sentinel(value: int, missing: int) -> int | None:
    """Return ``None`` when ``value`` is the "not available" marker."""
    return None if value == missing else value


def tail(payload: bytes, offset: int, fmt: Struct) -> tuple | None:
    """Unpack an optional trailing block, or ``None`` if the payload ends before it.

    Older firmware sends shorter payloads; the C library fills the missing
    fields with defaults. A partial block counts as absent.
    """
    if len(payload) - offset < fmt.size:
        return None
    return fmt.unpack_from(payload, offset)
