"""Decoders for the replies to sbgECom commands (message class ``CMD_0``).

Only replies are decoded; this package never builds or sends a command. Commands
without a decoder come out of the decoder as a
:class:`~sbgecom_decoder.frames.RawMessage`.
"""

from collections.abc import Callable
from functools import partial
from typing import Any

from sbgecom_decoder.commands.ack import Ack, ErrorCode
from sbgecom_decoder.commands.api import ApiReply
from sbgecom_decoder.commands.info import DeviceInfo, Version, VersionQualifier
from sbgecom_decoder.commands.model import ModelId
from sbgecom_decoder.ids import CmdId

COMMAND_DECODERS: dict[int, Callable[[bytes], Any]] = {
    CmdId.ACK: Ack.from_payload,
    CmdId.INFO: DeviceInfo.from_payload,
    CmdId.API_GET: ApiReply.from_payload,
    CmdId.API_POST: ApiReply.from_payload,
    **{
        cmd: partial(ModelId.from_payload, command=cmd)
        for cmd in (
            CmdId.MOTION_PROFILE_ID,
            CmdId.MAGNETOMETER_MODEL_ID,
            CmdId.GNSS_1_MODEL_ID,
            CmdId.DVL_MODEL_ID,
            CmdId.AIRDATA_MODEL_ID,
        )
    },
}
"""Payload decoder for each command identifier."""

__all__ = [
    "COMMAND_DECODERS",
    "Ack",
    "ApiReply",
    "DeviceInfo",
    "ErrorCode",
    "ModelId",
    "Version",
    "VersionQualifier",
]
