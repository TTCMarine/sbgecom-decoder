"""Check decoded logs against values produced by SBG Systems' own Python library.

``tests/fixtures/golden.json`` is built by ``scripts/generate_fixtures.py``: the
upstream library serializes pseudo-random values, parses them back, and the
parsed values are what this package must reproduce. See
``tests/fixtures/ATTRIBUTION.txt``.
"""

import json
import math
from pathlib import Path

import pytest

from sbgecom_decoder import SbgEComDecoder

CASES = json.loads((Path(__file__).parent / "fixtures" / "golden.json").read_text())

# Upstream attribute -> attribute of this package.
RENAMES = {
    "velocityQuality": "velocity_quality",
    "true_air_speed": "true_airspeed",
    "local_clock_log_2_variance": "local_clock_log2_variance",
    "master_clock_log_2_variance": "master_clock_log2_variance",
}
# Per message type renames, where the upstream names differ from the C library's.
CASE_RENAMES = {
    "depth": {"pressure_abs": "pressure", "altitude": "depth"},
}
# Fields stored as None here when the device sends its "not available" marker.
NONE_WHEN = {
    "cpu_usage": 255,
    "uptime": 0,
    "num_sv_used": 255,
    "num_sv_tracked": 255,
    "base_station_id": 65535,
    "differential_age": 65535,
}
# Upstream fields with no counterpart (or a different shape) here.
SKIP = {"time_offset0", "time_offset1", "time_offset2", "time_offset3"}


def same(expected, actual) -> bool:
    if isinstance(expected, list):
        return len(expected) == len(actual) and all(same(e, a) for e, a in zip(expected, actual))
    if isinstance(expected, float) and math.isnan(expected):
        return isinstance(actual, float) and math.isnan(actual)
    return expected == actual


@pytest.mark.parametrize("case", CASES, ids=[c["name"] for c in CASES])
def test_matches_upstream(case):
    decoder = SbgEComDecoder()
    decoder.add_new_data(bytes.fromhex(case["frame"]))
    assert decoder.parse_next_frame()
    assert decoder.last_frame.payload.hex() == case["payload"]
    message = decoder.last_message

    base = case["name"].rsplit("_", 1)[0] if case["name"].rsplit("_", 1)[-1].isdigit() else case["name"]
    renames = {**RENAMES, **CASE_RENAMES.get(base, {})}
    compared = 0
    for key, expected in case["expected"].items():
        if key in SKIP:
            continue
        name = renames.get(key, key)
        actual = getattr(message, name)
        if key in NONE_WHEN and expected == NONE_WHEN[key]:
            expected = None
        elif key == "mag_data" or key == "master_mac_address":
            actual = list(actual)
        elif isinstance(actual, tuple):
            actual = list(actual)
        assert same(expected, actual), f"{case['name']}.{name}: expected {expected!r}, got {actual!r}"
        compared += 1
    assert compared >= 2


def test_event_offsets():
    for case in CASES:
        if not case["name"].startswith("event"):
            continue
        decoder = SbgEComDecoder()
        decoder.add_new_data(bytes.fromhex(case["frame"]))
        decoder.parse_next_frame()
        expected = tuple(case["expected"][f"time_offset{i}"] for i in range(4))
        assert decoder.last_message.time_offsets == expected
