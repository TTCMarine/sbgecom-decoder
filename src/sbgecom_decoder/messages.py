"""Decode a ``Frame`` payload into a typed message."""

import struct
from typing import Any

from sbgecom_decoder.errors import PayloadError
from sbgecom_decoder.frames import Frame, RawMessage
from sbgecom_decoder.ids import MsgClass


def decode_frame(frame: Frame) -> Any:
    """Return the typed message carried by ``frame``.

    Frames with no typed decoder (NMEA, third party, unknown identifiers) give
    a ``RawMessage``. A payload shorter than its layout requires raises
    ``PayloadError``.
    """
    from sbgecom_decoder.commands import COMMAND_DECODERS
    from sbgecom_decoder.logs import LOG0_DECODERS, LOG1_DECODERS

    if frame.msg_class == MsgClass.LOG_ECOM_0:
        decoder = LOG0_DECODERS.get(frame.msg_id)
    elif frame.msg_class == MsgClass.LOG_ECOM_1:
        decoder = LOG1_DECODERS.get(frame.msg_id)
    elif frame.msg_class == MsgClass.CMD_0:
        decoder = COMMAND_DECODERS.get(frame.msg_id)
    else:
        decoder = None
    if decoder is None:
        return RawMessage(frame.msg_class, frame.msg_id, frame.payload)
    try:
        return decoder(frame.payload)
    except (struct.error, IndexError, ValueError) as exc:
        raise PayloadError(
            f"Invalid payload for class {frame.msg_class:#04x} message {frame.msg_id} "
            f"({len(frame.payload)} bytes): {exc}"
        ) from exc
