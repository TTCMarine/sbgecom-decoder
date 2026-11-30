"""Frame container shared by the decoder and the message decoders."""

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class Frame:
    """One validated sbgECom frame.

    For a large frame (commands only) ``payload`` is the reassembled payload of
    every page, and ``pages`` is the number of pages that made it up.
    """

    msg_class: int
    """Message class (7 bits; the large-frame flag is not included)."""
    msg_id: int
    """Message identifier within the class."""
    payload: bytes
    """Frame data, without header, CRC or end-of-frame byte."""
    transfer_id: int | None = None
    """Transmission identifier of a large frame, ``None`` for a standard frame."""
    pages: int = 1
    """Number of frames the payload was carried in."""


@dataclass(frozen=True, slots=True)
class RawMessage:
    """A frame whose class or identifier has no typed decoder.

    NMEA and third-party frames are always returned this way: their payload is
    not an sbgECom structure.
    """

    msg_class: int
    msg_id: int
    payload: bytes
