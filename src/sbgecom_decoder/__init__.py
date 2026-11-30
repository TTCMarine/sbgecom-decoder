"""Decode SBG Systems sbgECom binary frames."""

from sbgecom_decoder.decoder import SbgEComDecoder, iter_frames, iter_messages
from sbgecom_decoder.errors import FrameError, PayloadError, SbgEComError
from sbgecom_decoder.frames import Frame, RawMessage
from sbgecom_decoder.ids import CmdId, Log1Id, LogId, MsgClass
from sbgecom_decoder.messages import decode_frame

__all__ = [
    "CmdId",
    "Frame",
    "FrameError",
    "Log1Id",
    "LogId",
    "MsgClass",
    "PayloadError",
    "RawMessage",
    "SbgEComDecoder",
    "SbgEComError",
    "decode_frame",
    "iter_frames",
    "iter_messages",
]

__version__ = "0.1.0"
