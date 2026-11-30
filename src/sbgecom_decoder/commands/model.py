"""Replies that carry a single model identifier."""

from dataclasses import dataclass
from struct import Struct

_MODEL = Struct("<I")


@dataclass(frozen=True, slots=True)
class ModelId:
    """Model identifier of a sensor or of the motion profile.

    The message identifier says which one (``MOTION_PROFILE_ID``,
    ``MAGNETOMETER_MODEL_ID``, ``GNSS_1_MODEL_ID``, ``DVL_MODEL_ID``,
    ``AIRDATA_MODEL_ID``).
    """

    command: int
    model_id: int

    @classmethod
    def from_payload(cls, payload: bytes, command: int) -> "ModelId":
        (model,) = _MODEL.unpack_from(payload)
        return cls(command, model)
