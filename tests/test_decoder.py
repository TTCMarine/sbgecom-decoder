import pytest

from sbgecom_decoder import (
    FrameError,
    PayloadError,
    RawMessage,
    SbgEComDecoder,
    iter_frames,
    iter_messages,
)
from tests.helpers import build_frame, build_large_frame, build_large_transfer

STATUS_PAYLOAD = bytes(range(22))
FRAME = build_frame(0x00, 1, STATUS_PAYLOAD)


def parse_all(decoder):
    frames = []
    while decoder.parse_next_frame():
        frames.append(decoder.last_frame)
    return frames


def test_single_frame():
    decoder = SbgEComDecoder()
    decoder.add_new_data(FRAME)
    assert decoder.parse_next_frame()
    frame = decoder.last_frame
    assert (frame.msg_class, frame.msg_id, frame.payload) == (0, 1, STATUS_PAYLOAD)
    assert frame.transfer_id is None and frame.pages == 1
    assert decoder.buffered_size == 0
    assert not decoder.parse_next_frame()


def test_split_in_every_position():
    for cut in range(1, len(FRAME)):
        decoder = SbgEComDecoder()
        decoder.add_new_data(FRAME[:cut])
        assert not decoder.parse_next_frame(), cut
        decoder.add_new_data(FRAME[cut:])
        assert decoder.parse_next_frame(), cut
        assert decoder.last_frame.payload == STATUS_PAYLOAD


def test_byte_by_byte():
    decoder = SbgEComDecoder()
    got = []
    for byte in FRAME * 3:
        decoder.add_new_data(bytes([byte]))
        while decoder.parse_next_frame():
            got.append(decoder.last_frame)
    assert len(got) == 3


def test_back_to_back_and_junk():
    other = build_frame(0x00, 2, b"\x01" * 21)
    decoder = SbgEComDecoder()
    decoder.add_new_data(b"junk\xff\x00" + FRAME + b"\x00\x00" + other)
    frames = parse_all(decoder)
    assert [f.msg_id for f in frames] == [1, 2]


def test_trailing_sync1_is_kept():
    decoder = SbgEComDecoder()
    decoder.add_new_data(b"noise\xff")
    assert not decoder.parse_next_frame()
    assert decoder.buffered_size == 1
    decoder.add_new_data(FRAME[1:])
    assert decoder.parse_next_frame()


def test_bad_crc_resyncs_on_next_frame():
    bad = bytearray(FRAME)
    bad[-2] ^= 0xFF
    decoder = SbgEComDecoder()
    decoder.add_new_data(bytes(bad) + FRAME)
    with pytest.raises(FrameError, match="CRC"):
        decoder.parse_next_frame()
    assert decoder.parse_next_frame()
    assert decoder.last_frame.payload == STATUS_PAYLOAD


def test_bad_etx():
    bad = FRAME[:-1] + b"\x34"
    decoder = SbgEComDecoder()
    decoder.add_new_data(bad + FRAME)
    with pytest.raises(FrameError, match="end-of-frame"):
        decoder.parse_next_frame()
    assert decoder.parse_next_frame()


def test_oversize_length_is_rejected_without_waiting():
    decoder = SbgEComDecoder()
    decoder.add_new_data(b"\xff\x5a\x01\x00\xff\xff" + FRAME)
    with pytest.raises(FrameError, match="payload size"):
        decoder.parse_next_frame()
    assert decoder.parse_next_frame()


def test_false_sync_inside_payload_does_not_lose_real_frame():
    # A bad frame whose payload contains a real, complete frame.
    inner = FRAME
    outer = bytearray(build_frame(0x00, 9, inner))
    outer[-2] ^= 0x55
    decoder = SbgEComDecoder()
    decoder.add_new_data(bytes(outer))
    with pytest.raises(FrameError):
        decoder.parse_next_frame()
    assert decoder.parse_next_frame()
    assert decoder.last_frame.msg_id == 1


def test_empty_payload():
    decoder = SbgEComDecoder()
    decoder.add_new_data(build_frame(0x10, 0, b""))
    assert decoder.parse_next_frame()
    assert decoder.last_frame.payload == b""


def test_str_is_rejected():
    with pytest.raises(TypeError):
        SbgEComDecoder().add_new_data("abc")  # type: ignore[arg-type]


def test_unknown_message_is_raw():
    decoder = SbgEComDecoder()
    decoder.add_new_data(build_frame(0x04, 3, b"abc") + build_frame(0x00, 99, b"x"))
    assert decoder.parse_next_frame()
    assert decoder.last_message == RawMessage(4, 3, b"abc")
    assert decoder.parse_next_frame()
    assert decoder.last_message == RawMessage(0, 99, b"x")


def test_short_payload_raises_on_access_and_keeps_stream_going():
    decoder = SbgEComDecoder()
    decoder.add_new_data(build_frame(0x00, 1, b"\x00\x01") + FRAME)
    assert decoder.parse_next_frame()
    with pytest.raises(PayloadError):
        decoder.last_message
    assert decoder.parse_next_frame()
    assert decoder.last_message.time_stamp == int.from_bytes(STATUS_PAYLOAD[:4], "little")


# --- large frames -------------------------------------------------------------------------


def test_large_transfer_is_reassembled():
    payload = bytes(i % 251 for i in range(10000))
    pages = build_large_transfer(0x10, 48, payload, transfer_id=3)
    assert len(pages) == 3
    decoder = SbgEComDecoder()
    for page in pages[:-1]:
        decoder.add_new_data(page)
        assert not decoder.parse_next_frame()
    decoder.add_new_data(pages[-1])
    assert decoder.parse_next_frame()
    frame = decoder.last_frame
    assert frame.payload == payload
    assert (frame.msg_class, frame.msg_id, frame.transfer_id, frame.pages) == (0x10, 48, 3, 3)


def test_single_page_large_frame():
    decoder = SbgEComDecoder()
    decoder.add_new_data(build_large_transfer(0x10, 47, b"hello")[0])
    assert decoder.parse_next_frame()
    assert decoder.last_frame.payload == b"hello"
    assert decoder.last_frame.pages == 1 and decoder.last_frame.transfer_id == 1


def test_large_frame_fed_in_one_buffer():
    pages = build_large_transfer(0x10, 48, b"x" * 9000)
    decoder = SbgEComDecoder()
    decoder.add_new_data(b"".join(pages))
    frames = parse_all(decoder)
    assert len(frames) == 1 and len(frames[0].payload) == 9000


def test_missing_page_aborts_transfer():
    pages = build_large_transfer(0x10, 48, b"x" * 9000, page_size=3000)
    decoder = SbgEComDecoder()
    decoder.add_new_data(pages[0])
    assert not decoder.parse_next_frame()
    decoder.add_new_data(pages[2])
    with pytest.raises(FrameError, match="out of sequence"):
        decoder.parse_next_frame()
    assert decoder.aborted_transfers == 1
    # a fresh transfer works afterwards
    decoder.add_new_data(b"".join(build_large_transfer(0x10, 48, b"ok")))
    assert decoder.parse_next_frame() and decoder.last_frame.payload == b"ok"


def test_page_without_start_is_rejected():
    page = build_large_frame(0x10, 48, b"zz", transfer_id=1, page_index=1, nr_pages=2)
    decoder = SbgEComDecoder()
    decoder.add_new_data(page)
    with pytest.raises(FrameError, match="no transfer"):
        decoder.parse_next_frame()


def test_page_index_beyond_page_count():
    page = build_large_frame(0x10, 48, b"zz", transfer_id=1, page_index=2, nr_pages=2)
    decoder = SbgEComDecoder()
    decoder.add_new_data(page)
    with pytest.raises(FrameError, match="page information"):
        decoder.parse_next_frame()


def test_transfer_id_mismatch_aborts():
    first = build_large_frame(0x10, 48, b"a", transfer_id=1, page_index=0, nr_pages=2)
    second = build_large_frame(0x10, 48, b"b", transfer_id=2, page_index=1, nr_pages=2)
    decoder = SbgEComDecoder()
    decoder.add_new_data(first)
    assert not decoder.parse_next_frame()
    decoder.add_new_data(second)
    with pytest.raises(FrameError, match="does not belong"):
        decoder.parse_next_frame()


def test_new_transfer_restarts_unfinished_one():
    stale = build_large_frame(0x10, 48, b"stale", transfer_id=1, page_index=0, nr_pages=3)
    fresh = build_large_transfer(0x10, 48, b"fresh", transfer_id=2)
    decoder = SbgEComDecoder()
    decoder.add_new_data(stale + fresh[0])
    assert decoder.parse_next_frame()
    assert decoder.last_frame.payload == b"fresh"
    assert decoder.aborted_transfers == 1


def test_standard_frame_interrupts_transfer():
    first = build_large_frame(0x10, 48, b"a", transfer_id=1, page_index=0, nr_pages=2)
    decoder = SbgEComDecoder()
    decoder.add_new_data(first + FRAME)
    assert decoder.parse_next_frame()
    assert decoder.last_frame.msg_class == 0
    assert decoder.aborted_transfers == 1


# --- helpers ----------------------------------------------------------------------------


def test_iter_frames_skips_damage():
    bad = bytearray(FRAME)
    bad[-2] ^= 1
    data = FRAME + bytes(bad) + FRAME
    assert len(list(iter_frames(data))) == 2
    with pytest.raises(FrameError):
        list(iter_frames(data, skip_errors=False))


def test_iter_frames_chunks():
    chunks = [(FRAME * 2)[i : i + 5] for i in range(0, len(FRAME) * 2, 5)]
    assert len(list(iter_frames(chunks))) == 2


def test_iter_messages():
    data = FRAME + build_frame(0x00, 1, b"\x00") + build_frame(0x04, 1, b"raw")
    messages = list(iter_messages(data))
    assert len(messages) == 2  # the truncated STATUS is skipped
    assert messages[1] == RawMessage(4, 1, b"raw")
