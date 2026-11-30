"""Streaming parser for sbgECom frames."""

import struct
from collections.abc import Iterable, Iterator
from typing import Any

from sbgecom_decoder.crc import crc16
from sbgecom_decoder.errors import FrameError, SbgEComError
from sbgecom_decoder.frames import Frame

SYNC_1 = 0xFF
SYNC_2 = 0x5A
ETX = 0x33
MAX_PAYLOAD_SIZE = 4086
"""Largest payload of a standard frame, in bytes."""
MAX_EXTENDED_PAYLOAD_SIZE = 4081
"""Largest payload carried by one page of a large frame, in bytes."""

_HEADER_SIZE = 6  # SYNC1 SYNC2 MSG CLASS LEN(2)
_TRAILER_SIZE = 3  # CRC(2) ETX
_LARGE_HEADER_SIZE = 5  # TX_ID PAGE_IDX(2) NR_PAGES(2)
_SYNC = bytes((SYNC_1, SYNC_2))


class SbgEComDecoder:
    """Reassemble and decode sbgECom frames from an arbitrary byte stream.

    Feed whatever arrives from the socket, serial port or file.
    ``parse_next_frame`` returns true once a whole frame is available. A damaged
    frame drops its two sync bytes and raises, so the next call resynchronizes
    on whatever is still buffered.

    Large frames (used by commands) are reassembled: ``parse_next_frame``
    returns false while pages are still missing and true once the last page
    arrives. A broken page sequence aborts the transfer and raises. A standard
    frame that interrupts a transfer also aborts it, silently; the number of
    aborted transfers is kept in ``aborted_transfers``.
    """

    def __init__(self) -> None:
        self._buffer = bytearray()
        self._last_frame: Frame | None = None
        self._last_message: Any = None
        self._message_decoded = False
        self._transfer: _Transfer | None = None
        self.aborted_transfers = 0

    @property
    def buffered_size(self) -> int:
        """Bytes still waiting to be parsed."""
        return len(self._buffer)

    @property
    def last_frame(self) -> Frame | None:
        """The frame found by the last successful ``parse_next_frame``."""
        return self._last_frame

    @property
    def last_message(self) -> Any:
        """The last frame decoded to a typed message.

        Unknown classes and identifiers give a ``RawMessage``. The payload is
        decoded on first access; a payload that does not match its layout
        raises ``PayloadError`` here, not in ``parse_next_frame``.
        """
        if self._last_frame is None:
            return None
        if not self._message_decoded:
            from sbgecom_decoder.messages import decode_frame

            self._last_message = decode_frame(self._last_frame)
            self._message_decoded = True
        return self._last_message

    def add_new_data(self, data: bytes | bytearray | memoryview) -> None:
        """Append bytes. ``data`` may be only part of a frame."""
        if isinstance(data, str):
            raise TypeError("sbgECom data must be bytes, not str")
        self._buffer.extend(data)

    def parse_next_frame(self) -> bool:
        """Parse one frame from the internal buffer.

        Returns false when more bytes are needed. Raises ``FrameError`` (a
        ``SbgEComError``) when a frame is damaged or a large transfer is
        inconsistent.
        """
        while True:
            frame = self._extract_frame()
            if frame is _NEED_MORE:
                return False
            if frame is None:  # a page was absorbed into a transfer
                continue
            self._last_frame = frame  # type: ignore[assignment]
            self._last_message = None
            self._message_decoded = False
            return True

    def _extract_frame(self) -> "Frame | None | object":
        buf = self._buffer
        if not self._find_sync():
            return _NEED_MORE
        if len(buf) < _HEADER_SIZE:
            return _NEED_MORE

        msg_id, class_byte, length = struct.unpack_from("<BBH", buf, 2)
        if length > MAX_PAYLOAD_SIZE:
            del buf[:2]
            raise FrameError(f"Invalid payload size: {length}")
        total = length + _HEADER_SIZE + _TRAILER_SIZE
        if len(buf) < total:
            return _NEED_MORE

        crc_frame, etx = struct.unpack_from("<HB", buf, total - _TRAILER_SIZE)
        if etx != ETX:
            del buf[:2]
            raise FrameError(f"Invalid end-of-frame byte: {etx:#04x}")
        crc_computed = crc16(bytes(buf[2 : total - _TRAILER_SIZE]))
        if crc_frame != crc_computed:
            del buf[:2]
            raise FrameError(
                f"Invalid CRC: frame {crc_frame:#06x}, computed {crc_computed:#06x}"
            )

        msg_class = class_byte & 0x7F
        body = bytes(buf[_HEADER_SIZE : total - _TRAILER_SIZE])
        del buf[:total]

        if not class_byte & 0x80:
            if self._transfer is not None:
                self._transfer = None
                self.aborted_transfers += 1
            return Frame(msg_class, msg_id, body)
        return self._add_page(msg_class, msg_id, body)

    def _find_sync(self) -> bool:
        """Drop leading junk. True when the buffer starts with both sync bytes."""
        buf = self._buffer
        index = buf.find(_SYNC)
        if index >= 0:
            del buf[:index]
            return True
        # Keep a trailing SYNC_1: the second byte may not have arrived yet.
        if buf and buf[-1] == SYNC_1:
            del buf[:-1]
        else:
            buf.clear()
        return False

    def _add_page(self, msg_class: int, msg_id: int, body: bytes) -> "Frame | None":
        if len(body) < _LARGE_HEADER_SIZE:
            self._abort_transfer()
            raise FrameError("Large frame is too short for its page header")
        transfer_id, page_index, nr_pages = struct.unpack_from("<BHH", body)
        transfer_id &= 0x0F
        data = body[_LARGE_HEADER_SIZE:]

        if page_index >= nr_pages:
            self._abort_transfer()
            raise FrameError(f"Invalid page information: {page_index} >= {nr_pages}")

        transfer = self._transfer
        if page_index == 0:
            if transfer is not None:
                self.aborted_transfers += 1
            transfer = self._transfer = _Transfer(msg_class, msg_id, transfer_id, nr_pages)
        elif transfer is None:
            raise FrameError("Large frame page received with no transfer in progress")
        elif (msg_class, msg_id, transfer_id, nr_pages) != (
            transfer.msg_class,
            transfer.msg_id,
            transfer.transfer_id,
            transfer.nr_pages,
        ):
            self._abort_transfer()
            raise FrameError("Large frame page does not belong to the transfer in progress")
        elif page_index != transfer.next_page:
            self._abort_transfer()
            raise FrameError(
                f"Large frame page out of sequence: got {page_index}, expected {transfer.next_page}"
            )

        transfer.payload += data
        transfer.next_page += 1
        if transfer.next_page < transfer.nr_pages:
            return None
        self._transfer = None
        return Frame(
            msg_class, msg_id, bytes(transfer.payload), transfer_id=transfer_id, pages=nr_pages
        )

    def _abort_transfer(self) -> None:
        if self._transfer is not None:
            self._transfer = None
            self.aborted_transfers += 1


class _Transfer:
    __slots__ = ("msg_class", "msg_id", "transfer_id", "nr_pages", "next_page", "payload")

    def __init__(self, msg_class: int, msg_id: int, transfer_id: int, nr_pages: int) -> None:
        self.msg_class = msg_class
        self.msg_id = msg_id
        self.transfer_id = transfer_id
        self.nr_pages = nr_pages
        self.next_page = 0
        self.payload = bytearray()


_NEED_MORE = object()


def iter_frames(data: bytes | Iterable[bytes], *, skip_errors: bool = True) -> Iterator[Frame]:
    """Yield every frame found in ``data``, e.g. the content of a log file.

    Args:
        data: One bytes object, or an iterable of chunks.
        skip_errors: Skip damaged frames (resynchronizing) instead of raising.
    """
    decoder = SbgEComDecoder()
    chunks = (data,) if isinstance(data, (bytes, bytearray, memoryview)) else data
    for chunk in chunks:
        decoder.add_new_data(chunk)
        while True:
            try:
                if not decoder.parse_next_frame():
                    break
            except SbgEComError:
                if skip_errors:
                    continue
                raise
            yield decoder.last_frame  # type: ignore[misc]


def iter_messages(data: bytes | Iterable[bytes], *, skip_errors: bool = True) -> Iterator[Any]:
    """Yield every decoded message found in ``data``.

    Same as ``iter_frames`` but each frame is decoded to a typed message.
    With ``skip_errors`` a frame whose payload cannot be decoded is skipped too.
    """
    decoder = SbgEComDecoder()
    chunks = (data,) if isinstance(data, (bytes, bytearray, memoryview)) else data
    for chunk in chunks:
        decoder.add_new_data(chunk)
        while True:
            try:
                if not decoder.parse_next_frame():
                    break
                message = decoder.last_message
            except SbgEComError:
                if skip_errors:
                    continue
                raise
            yield message
