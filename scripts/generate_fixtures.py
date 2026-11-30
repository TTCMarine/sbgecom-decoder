"""Generate ``tests/fixtures/golden.json`` with SBG Systems' own Python library as oracle.

Development tool, not part of the package. It needs a checkout of
https://github.com/SBG-Systems/sbgECom and its Python dependencies::

    uv venv /tmp/oracle && uv pip install --python /tmp/oracle/bin/python numpy crcmod pyserial
    /tmp/oracle/bin/python scripts/generate_fixtures.py --upstream /path/to/sbgECom

For each log, the upstream class is filled with deterministic pseudo-random
values and serialized with its ``write()``. The payload is wrapped in a frame
and parsed back with the upstream ``read()``; the result is stored as the value
this package must reproduce. Payload layouts are therefore checked against code
written independently of this package.

The upstream project is MIT licensed, Copyright (C) 2007-2026 SBG Systems SAS.
"""

import argparse
import json
import random
import struct
import sys
from pathlib import Path

import numpy as np

# (case name, upstream class, message class, message id, extra payload lengths to also test)
CASES = [
    ("status", "SbgEComLogStatus", 0, 1, [22, 26]),
    ("utc_time", "SbgEComLogUtc", 0, 2, [21]),
    ("imu_data", "SbgEComLogImuLegacy", 0, 3, []),
    ("mag", "SbgEComLogMag", 0, 4, []),
    ("ekf_euler", "SbgEComLogEkfEuler", 0, 6, [32]),
    ("ekf_quat", "SbgEComLogEkfQuat", 0, 7, [36]),
    ("ekf_nav", "SbgEComLogEkfNav", 0, 8, []),
    ("ship_motion", "SbgEComLogShipMotion", 0, 9, [32]),
    ("gps1_vel", "SbgEComLogGnssVel", 0, 13, []),
    ("gps1_pos", "SbgEComLogGnssPos", 0, 14, [52, 57]),
    ("gps1_hdt", "SbgEComLogGnssHdt", 0, 15, [26, 30, 31]),
    ("gps2_vel", "SbgEComLogGnssVel", 0, 16, []),
    ("gps2_pos", "SbgEComLogGnssPos", 0, 17, []),
    ("gps2_hdt", "SbgEComLogGnssHdt", 0, 18, []),
    ("odo_vel", "SbgEComLogOdometer", 0, 19, []),
    ("event_a", "SbgEComLogEvent", 0, 24, []),
    ("event_e", "SbgEComLogEvent", 0, 28, []),
    ("dvl_bottom_track", "SbgEComLogDvl", 0, 29, []),
    ("dvl_water_track", "SbgEComLogDvl", 0, 30, []),
    ("ship_motion_hp", "SbgEComLogShipMotion", 0, 32, []),
    ("air_data", "SbgEComLogAirData", 0, 36, []),
    ("usbl", "SbgEComLogUsbl", 0, 37, []),
    ("imu_short", "SbgEComLogImuShort", 0, 44, []),
    ("event_out_a", "SbgEComLogEvent", 0, 45, []),
    ("depth", "SbgEComLogDepth", 0, 47, []),
    ("ekf_rot_accel_body", "SbgEComLogEkfRotAccel", 0, 52, []),
    ("ekf_rot_accel_ned", "SbgEComLogEkfRotAccel", 0, 53, []),
    ("ekf_vel_body", "SbgEComLogEkfVelBody", 0, 54, []),
    ("velocity_1", "SbgEComLogVelocity", 0, 58, []),
    ("ekf_air_data", "SbgEComLogEkfAirData", 0, 61, []),
    ("position_1", "SbgEComLogPosition", 0, 62, []),
    ("ekf_status", "SbgEComLogEkfStatus", 0, 63, []),
    ("gps1_dop", "SbgEComLogGnssDop", 0, 64, []),
    ("gps2_dop", "SbgEComLogGnssDop", 0, 65, []),
    ("mag_calib", "SbgEComLogMagCalib", 0, 5, []),
    ("ptp_status", "SbgEComLogPtpStatus", 0, 57, []),
    ("vib_mon_report", "SbgEComLogVibMon", 0, 60, []),
]


def crc16(crc_fn, data: bytes) -> int:
    return crc_fn(data)


def build_frame(crc_fn, msg_class: int, msg_id: int, payload: bytes) -> bytes:
    body = struct.pack("<BBH", msg_id, msg_class, len(payload)) + payload
    return b"\xff\x5a" + body + struct.pack("<H", crc_fn(body)) + b"\x33"


def fill(obj, rng: random.Random, small: bool) -> None:
    """Give every instance attribute of ``obj`` a deterministic pseudo-random value."""
    hi = 100 if small else 60000
    hints = {}
    for klass in reversed(type(obj).__mro__):
        hints.update(getattr(klass, "__annotations__", {}))
    for name, value in list(vars(obj).items()):
        if name.startswith("_") or isinstance(value, bool):
            continue
        hint = hints.get(name)
        if isinstance(value, np.ndarray):
            if np.issubdtype(value.dtype, np.floating):
                new = np.array([rng.uniform(-10, 10) for _ in value], dtype=value.dtype)
            else:
                new = np.array([rng.randint(0, 100) for _ in value], dtype=value.dtype)
            setattr(obj, name, new)
        elif isinstance(value, float) or hint is float:
            setattr(obj, name, rng.uniform(-10, 10))
        elif isinstance(value, int) or hint is int:
            setattr(obj, name, rng.randint(0, hi))


def to_json(value):
    if isinstance(value, np.ndarray):
        return [to_json(v) for v in value.tolist()]
    if isinstance(value, (np.generic,)):
        return to_json(value.item())
    if isinstance(value, bytes | bytearray):
        return {"__bytes__": bytes(value).hex()}
    if isinstance(value, list | tuple):
        return [to_json(v) for v in value]
    if hasattr(value, "value") and hasattr(value, "name"):  # enum
        return int(value.value)
    return value


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--upstream", required=True, type=Path, help="sbgECom checkout")
    parser.add_argument(
        "--out", type=Path, default=Path(__file__).parent.parent / "tests/fixtures/golden.json"
    )
    args = parser.parse_args()

    sys.path.insert(0, str(args.upstream / "pysbgecom"))
    import sbgecom.logs as logs
    from sbgecom.common.crc import SbgCrc

    def crc_fn(data: bytes) -> int:
        return SbgCrc.compute(bytearray(data))

    cases = []
    for name, class_name, msg_class, msg_id, extra_lengths in CASES:
        cls = getattr(logs, class_name, None)
        if cls is None:
            print(f"skip {name}: upstream has no {class_name}")
            continue
        rng = random.Random(f"{name}")
        payload = None
        for small in (False, True):
            obj = cls()
            fill(obj, rng, small)
            buffer = bytearray()
            try:
                obj.write(buffer)
            except Exception as exc:  # struct.error on overflow, unsupported fields...
                error = exc
                continue
            payload = bytes(buffer)
            break
        if payload is None:
            print(f"skip {name}: cannot serialize ({error})")
            continue

        for length in [len(payload), *extra_lengths]:
            part = payload[:length]
            parsed = cls()
            try:
                parsed.read(bytearray(part))
            except Exception as exc:
                print(f"skip {name}[{length}]: upstream cannot read it ({exc})")
                continue
            expected = {k: to_json(v) for k, v in vars(parsed).items() if not k.startswith("_")}
            cases.append(
                {
                    "name": name if length == len(payload) else f"{name}_{length}",
                    "msg_class": msg_class,
                    "msg_id": msg_id,
                    "payload": part.hex(),
                    "frame": build_frame(crc_fn, msg_class, msg_id, part).hex(),
                    "expected": expected,
                }
            )

    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(cases, indent=1, allow_nan=True) + "\n")
    print(f"wrote {len(cases)} cases to {args.out}")


if __name__ == "__main__":
    main()
