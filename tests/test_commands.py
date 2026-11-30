import json
import struct

import pytest

from sbgecom_decoder import CmdId, MsgClass, PayloadError, RawMessage, SbgEComDecoder
from sbgecom_decoder.commands import (
    Ack,
    ApiReply,
    DeviceInfo,
    ErrorCode,
    ModelId,
    Version,
    VersionQualifier,
)
from tests.helpers import build_frame, build_large_transfer


def decode_one(frames: list[bytes]):
    decoder = SbgEComDecoder()
    for frame in frames:
        decoder.add_new_data(frame)
    assert decoder.parse_next_frame()
    return decoder.last_message


def test_ack_success_and_error():
    ok = decode_one([build_frame(MsgClass.CMD_0, CmdId.ACK, struct.pack("<BBH", 3, 0x10, 0))])
    assert ok == Ack(3, MsgClass.CMD_0, ErrorCode.NO_ERROR)
    assert ok.ok and ok.command is CmdId.EXPORT_SETTINGS

    refused = decode_one([build_frame(MsgClass.CMD_0, CmdId.ACK, struct.pack("<BBH", 30, 0x10, 9))])
    assert not refused.ok
    assert refused.error_code is ErrorCode.INVALID_PARAMETER
    assert refused.command is CmdId.OUTPUT_CONF


def test_ack_unknown_values_stay_ints():
    ack = Ack.from_payload(struct.pack("<BBH", 200, 0x03, 77))
    assert ack.error_code == 77 and not isinstance(ack.error_code, ErrorCode)
    assert ack.command == 200


def test_ack_wrong_size_is_payload_error():
    with pytest.raises(PayloadError):
        decode_one([build_frame(MsgClass.CMD_0, CmdId.ACK, b"\x01\x10\x00")])


def test_device_info():
    payload = struct.pack(
        "<32sIIHBBII",
        b"ELLIPSE-N-G4A3-B1",
        12345678,
        (1 << 24) | (2 << 16) | (3 << 8) | 4,
        2025,
        6,
        17,
        (2 << 24) | (1 << 16),
        (1 << 31) | (4 << 28) | (3 << 22) | (4 << 16) | 1234,
    )
    info = decode_one([build_frame(MsgClass.CMD_0, CmdId.INFO, payload)])
    assert isinstance(info, DeviceInfo)
    assert info.product_code == "ELLIPSE-N-G4A3-B1"
    assert info.serial_number == 12345678
    assert (info.calibration_year, info.calibration_month, info.calibration_day) == (2025, 6, 17)
    assert str(info.calibration_revision) == "1.2.3.4"
    assert str(info.hardware_revision) == "2.1.0.0"
    assert str(info.firmware_revision) == "3.4.1234-stable"
    assert info.firmware_revision.qualifier is VersionQualifier.STABLE


def test_version_schemes():
    basic = Version((6 << 24) | (0 << 16) | (5 << 8) | 7)
    assert (basic.major, basic.minor, basic.revision, basic.build, basic.qualifier) == (6, 0, 5, 7, None)
    software = Version((1 << 31) | (3 << 28) | (5 << 22) | (6 << 16) | 99)
    assert str(software) == "5.6.99-rc"
    assert software.revision is None


def test_api_reply_small_and_large():
    body = json.dumps({"hello": "world"})
    payload = struct.pack("<H", 200) + body.encode() + b"\0"
    reply = decode_one([build_frame(MsgClass.CMD_0, CmdId.API_GET, payload)])
    assert isinstance(reply, ApiReply) and reply.ok
    assert reply.json() == {"hello": "world"}

    big = json.dumps({"items": list(range(3000))})
    payload = struct.pack("<H", 404) + big.encode() + b"\0"
    pages = build_large_transfer(MsgClass.CMD_0, CmdId.API_POST, payload)
    assert len(pages) > 1
    reply = decode_one(pages)
    assert reply.status_code == 404 and not reply.ok
    assert reply.json()["items"][-1] == 2999


def test_api_reply_requires_terminator_and_status():
    with pytest.raises(PayloadError):
        decode_one([build_frame(MsgClass.CMD_0, CmdId.API_GET, struct.pack("<H", 200) + b"{}")])
    with pytest.raises(PayloadError):
        decode_one([build_frame(MsgClass.CMD_0, CmdId.API_GET, b"\x00")])
    empty = decode_one([build_frame(MsgClass.CMD_0, CmdId.API_POST, struct.pack("<H", 204) + b"\0")])
    assert empty.content == ""


def test_model_id_replies():
    for cmd in (CmdId.MOTION_PROFILE_ID, CmdId.DVL_MODEL_ID):
        reply = decode_one([build_frame(MsgClass.CMD_0, cmd, struct.pack("<I", 103))])
        assert reply == ModelId(cmd, 103)


def test_other_commands_come_out_raw():
    message = decode_one([build_frame(MsgClass.CMD_0, CmdId.UART_CONF, b"\x01\x02")])
    assert message == RawMessage(MsgClass.CMD_0, CmdId.UART_CONF, b"\x01\x02")
