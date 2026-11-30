"""``ACK``: the device's answer to a command that carries no data back."""

from dataclasses import dataclass
from enum import IntEnum
from struct import Struct

from sbgecom_decoder.ids import CmdId, MsgClass


class ErrorCode(IntEnum):
    """Result codes returned by the device in an ``ACK`` (``SbgErrorCode`` in the C library)."""

    NO_ERROR = 0
    ERROR = 1
    NULL_POINTER = 2
    INVALID_CRC = 3
    INVALID_FRAME = 4
    TIME_OUT = 5
    WRITE_ERROR = 6
    READ_ERROR = 7
    BUFFER_OVERFLOW = 8
    INVALID_PARAMETER = 9
    NOT_READY = 10
    MALLOC_FAILED = 11
    CALIB_MAG_NOT_ENOUGH_POINTS = 12
    CALIB_MAG_INVALID_TAKE = 13
    CALIB_MAG_SATURATION = 14
    CALIB_MAG_POINTS_NOT_IN_A_PLANE = 15
    DEVICE_NOT_FOUND = 16
    OPERATION_CANCELLED = 17
    NOT_CONTINUOUS_FRAME = 18
    INCOMPATIBLE_HARDWARE = 19
    INVALID_VERSION = 20


_ACK = Struct("<BBH")


@dataclass(frozen=True, slots=True)
class Ack:
    """Acknowledge (``NO_ERROR``) or refusal of a command."""

    acked_msg_id: int
    """Identifier of the command being answered."""
    acked_msg_class: int
    """Class of the command being answered."""
    error_code: ErrorCode | int
    """``ErrorCode.NO_ERROR`` on success. Codes this package does not know stay plain ints."""

    @property
    def ok(self) -> bool:
        """True if the command was accepted."""
        return self.error_code == ErrorCode.NO_ERROR

    @property
    def command(self) -> CmdId | int:
        """The command being answered, as a :class:`~sbgecom_decoder.ids.CmdId` when known."""
        if self.acked_msg_class != MsgClass.CMD_0:
            return self.acked_msg_id
        try:
            return CmdId(self.acked_msg_id)
        except ValueError:
            return self.acked_msg_id

    @classmethod
    def from_payload(cls, payload: bytes) -> "Ack":
        if len(payload) != _ACK.size:
            raise ValueError(f"an ACK is {_ACK.size} bytes, got {len(payload)}")
        msg_id, msg_class, code = _ACK.unpack(payload)
        try:
            error_code: ErrorCode | int = ErrorCode(code)
        except ValueError:
            error_code = code
        return cls(msg_id, msg_class, error_code)
