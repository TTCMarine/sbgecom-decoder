# sbgecom-decoder

[![PyPI version](https://img.shields.io/pypi/v/sbgecom-decoder.svg)](https://pypi.org/project/sbgecom-decoder/)
[![Python versions](https://img.shields.io/pypi/pyversions/sbgecom-decoder.svg)](https://pypi.org/project/sbgecom-decoder/)
[![Docs](https://img.shields.io/badge/docs-readthedocs-blue.svg)](https://sbgecom-decoder.readthedocs.io/)
[![License: MIT](https://img.shields.io/badge/license-MIT-green.svg)](https://github.com/TTCMarine/sbgecom-decoder/blob/main/LICENSE)

Python decoder for the SBG Systems sbgECom binary protocol, as output by
Ellipse, Quanta, Pulse, Apogee and Navsight units.

This package reassembles frames from a byte stream and decodes the output logs
and the replies to commands. It has no dependencies. It does not open a serial
port or a socket and it never sends anything; pass in the bytes you receive over
serial, UDP, TCP or from a file.

The frame format, CRC and message layouts follow the MIT-licensed
[sbgECom](https://github.com/SBG-Systems/sbgECom) library.

## Install

From [PyPI](https://pypi.org/project/sbgecom-decoder/):

```sh
pip install sbgecom-decoder
```

For development, from a checkout (editable install with the test dependencies):

```sh
uv sync
uv run pytest
```

## Usage

```python
from sbgecom_decoder import SbgEComDecoder
from sbgecom_decoder.logs import EkfEuler, GnssPos

decoder = SbgEComDecoder()
decoder.add_new_data(chunk)  # bytes-like; a chunk may be a partial frame
while decoder.parse_next_frame():  # False when more bytes are needed
    frame = decoder.last_frame  # msg_class, msg_id, payload
    message = decoder.last_message  # a typed object
    if isinstance(message, EkfEuler):
        print(message.euler)  # (roll, pitch, yaw) in radians
    elif isinstance(message, GnssPos):
        print(message.latitude, message.longitude, message.position_type)
```

`iter_messages(chunks)` is a shorthand for this loop over an iterable of byte
chunks.

`parse_next_frame` raises `FrameError` when a frame is damaged (bad CRC, end
byte or length). The decoder drops the two sync bytes, so the next call resyncs
on whatever is left in the buffer. The payload is decoded lazily: a payload
that is too short for its layout raises `PayloadError` when you read
`last_message`, and the frame itself stays available in `last_frame`.

Frames with no typed decoder (NMEA, third-party, unknown identifiers) come out
as a `RawMessage` with the class, identifier and payload.

Status words are `IntFlag` or `IntEnum` values, so they compare equal to the raw
integers. Fields that a device reports as "not available" are `None` (for
example `GnssPos.num_sv_used`) or `nan` (floating point values), as noted in
each field's documentation.

### Large frames

Replies that do not fit in one frame (the `API_GET` / `API_POST` configuration
API, for instance) are sent as several pages. The decoder reassembles them:
`parse_next_frame` returns true when the last page arrives, with the whole
payload in `last_frame`. A broken page sequence raises `FrameError`.

```python
from sbgecom_decoder.commands import ApiReply

message = decoder.last_message
if isinstance(message, ApiReply) and message.ok:
    settings = message.json()
```

Chunked logs (`SESSION_INFO`, `VIB_MON_FFT`) arrive as `Chunk` objects; feed
them to a `ChunkAssembler` to get the complete buffer, then call
`parse_session_info` or `VibMonFft.from_buffer`.

## Protocol

Frame: `0xFF 0x5A`, message id, class, length (`uint16`), payload, CRC-16
(`uint16`), `0x33`. Multi-byte fields are little-endian. The CRC is CRC-16 with
polynomial `0x8408` and initial value `0`, computed from the message id up to
the end of the payload. Large frames (class bit 7) put a transfer id, page
index and page count in front of the payload of each page.

Decoded logs (`LOG_ECOM_0` unless noted):

| Group | Logs |
| --- | --- |
| Status and time | `STATUS`, `UTC_TIME`, `DIAG`, `PTP_STATUS` |
| Inertial | `IMU_DATA`, `IMU_SHORT`, `FAST_IMU_DATA` (`LOG_ECOM_1`) |
| Navigation | `EKF_EULER`, `EKF_QUAT`, `EKF_NAV`, `EKF_VEL_BODY`, `EKF_ROT_ACCEL_BODY` / `_NED`, `EKF_AIR_DATA`, `POSITION_1`, `VELOCITY_1` |
| Motion | `SHIP_MOTION`, `SHIP_MOTION_HP` |
| GNSS | `GPS1_POS`, `GPS1_VEL`, `GPS1_HDT`, `GPS1_DOP`, `GPS1_SAT`, `GPS1_RAW`, and the `GPS2_*` equivalents, `RTCM_RAW` |
| Aiding | `MAG`, `MAG_CALIB`, `EVENT_A` to `EVENT_E`, `EVENT_OUT_A` / `_B`, `ODO_VEL`, `DVL_BOTTOM_TRACK`, `DVL_WATER_TRACK`, `AIR_DATA`, `DEPTH`, `USBL` |
| Other | `SESSION_INFO`, `VIB_MON_FFT`, `VIB_MON_REPORT`, `EKF_STATUS`, `EKF_DEBUG` (raw) |

Decoded replies (`CMD_0`): `ACK` (with the device's error code), `INFO` (product
code, serial number, firmware version), `API_GET`, `API_POST`, and the model
identifier replies (`MOTION_PROFILE_ID`, `MAGNETOMETER_MODEL_ID`,
`GNSS_1_MODEL_ID`, `DVL_MODEL_ID`, `AIRDATA_MODEL_ID`). Other commands come out
as `RawMessage`.

Where firmware versions append optional fields to a log (for example the
diagnostic fields at the end of `GPS1_POS`), shorter payloads from older
firmware still decode; the missing values are `None`.

## Tests

The layouts are checked against values produced by SBG Systems' own Python
library: `scripts/generate_fixtures.py` serializes pseudo-random messages with
it and records what it parses back into `tests/fixtures/golden.json`. The tests
decode the same frames and compare every field. That script needs a checkout of
sbgECom plus `numpy`, `crcmod` and `pyserial`; the tests do not.

## License

MIT. See `LICENSE`. The sbgECom protocol and library are Copyright (c) SBG
Systems SAS (MIT); the test fixtures were generated with that library's Python
package.
