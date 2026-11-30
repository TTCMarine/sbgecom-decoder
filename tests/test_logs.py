"""Layouts and status decoding that the upstream oracle cannot cover."""

import json
import math
import struct

import pytest

from sbgecom_decoder import LogId, PayloadError, SbgEComDecoder, decode_frame
from sbgecom_decoder.frames import Frame
from sbgecom_decoder.logs import (
    LOG0_DECODERS,
    AirData,
    Chunk,
    ChunkAssembler,
    Diag,
    EkfEuler,
    EkfNav,
    EkfStatus,
    FastImuData,
    GnssPos,
    ImuShort,
    PtpStatus,
    RawData,
    SatList,
    Status,
    Usbl,
    UtcTime,
    VibMonFft,
    VibMonReport,
    parse_session_info,
)
from sbgecom_decoder.logs.enums import (
    CanBusStatus,
    ClockFlags,
    ClockState,
    ConstellationId,
    EkfNavSafety,
    EkfSolutionMode,
    EkfSolutionType,
    EkfSpoofing,
    EkfSpoofingSources,
    GnssIfmStatus,
    GnssOsnmaStatus,
    GnssPosStatus,
    GnssPosType,
    GnssSpoofingStatus,
    ImuStatus,
    PtpState,
    PtpTimeScale,
    PtpTransport,
    SatElevationStatus,
    SatHealthStatus,
    SatTrackingStatus,
    UtcStatus,
    VibMonAxis,
    VibMonWindow,
)
from tests.helpers import build_frame


def decode(msg_id: int, payload: bytes, msg_class: int = 0):
    return decode_frame(Frame(msg_class, msg_id, payload))


def test_every_documented_log_has_a_decoder():
    missing = {i.name for i in LogId} - {LogId(i).name for i in LOG0_DECODERS}
    assert not missing


def test_status_words_and_optional_tail():
    head = struct.pack("<IHHIIIH", 1000, 0x7F, 0x3, (2 << 28) | 0x21, 0x5, 0, 0)
    short = Status.from_payload(head)
    assert short.uptime is None and short.cpu_usage is None
    assert short.can_bus_status is CanBusStatus.OK
    assert short.com_status2 == 0x3 and short.general_status == 0x7F
    full = Status.from_payload(head + struct.pack("<IB", 3600, 42))
    assert (full.uptime, full.cpu_usage) == (3600, 42)
    unknown_cpu = Status.from_payload(head + struct.pack("<IB", 5, 255))
    assert unknown_cpu.cpu_usage is None


def test_utc_status_fields():
    status = (ClockState.VALID << 1) | (UtcStatus.INITIALIZED << 6) | (1 << 0) | (1 << 5)
    payload = struct.pack("<IHHbbbbbiI", 5, status, 2026, 11, 30, 17, 13, 59, 123456789, 42)
    utc = UtcTime.from_payload(payload)
    assert utc.clock_state is ClockState.VALID
    assert utc.utc_status is UtcStatus.INITIALIZED
    assert utc.flags == ClockFlags.STABLE_INPUT | ClockFlags.UTC_SYNC
    assert (utc.year, utc.month, utc.day, utc.second) == (2026, 11, 30, 59)
    assert math.isnan(utc.clk_bias_std)


def test_euler_solution_mode_and_missing_declination():
    payload = struct.pack("<I3f3fI", 1, 0.1, 0.2, 0.3, 0.01, 0.02, 0.03, (1 << 7) | 4)
    euler = EkfEuler.from_payload(payload)
    assert euler.solution_mode is EkfSolutionMode.NAV_POSITION
    assert euler.status & (1 << 7)
    assert math.isnan(euler.mag_declination)
    assert euler.euler[2] == pytest.approx(0.3)


def test_ekf_nav_layout():
    payload = struct.pack(
        "<I3f3f3df3fI", 7, 1, 2, 3, 0.1, 0.2, 0.3, 48.5, -4.5, 12.25, 52.5, 1, 2, 3, 0
    )
    nav = EkfNav.from_payload(payload)
    assert nav.position == (48.5, -4.5, 12.25)
    assert nav.undulation == 52.5
    assert nav.velocity == (1.0, 2.0, 3.0)
    assert nav.position_std_dev == (1.0, 2.0, 3.0)


def test_ekf_status_bitfields():
    ekf_status = 0b11111 | (EkfNavSafety.MITIGATED << 8)
    spoof1 = EkfSpoofing.CONFIRMED | EkfSpoofingSources.TIME
    payload = struct.pack("<IIBBHHI", 9, ekf_status, 12, 80, spoof1, 1, 0x21)
    status = EkfStatus.from_payload(payload)
    assert status.solution_type is EkfSolutionType.NAV_RTK_FIXED
    assert status.nav_safety is EkfNavSafety.MITIGATED
    assert status.gnss1_spoofing is EkfSpoofing.CONFIRMED
    assert status.gnss1_spoofing_sources == EkfSpoofingSources.TIME
    assert status.gnss2_spoofing is EkfSpoofing.RELIABLE
    assert status.alignment_progress == 80


def test_ekf_status_unknown_solution_type_is_kept():
    payload = struct.pack("<IIBBHHI", 9, 0, 99, 0, 0, 0, 0)
    assert EkfStatus.from_payload(payload).solution_type == 99


def test_imu_short_scaling():
    status = ImuStatus.COM_OK
    payload = struct.pack("<IH3i3ih", 1, status, 1048576, 0, -2097152, 67108864, 0, 0, 5120)
    imu = ImuShort.from_payload(payload)
    assert imu.delta_velocity_ms2 == (1.0, 0.0, -2.0)
    assert imu.delta_angle_rads == (1.0, 0.0, 0.0)
    assert imu.temperature_c == 20.0
    high = struct.pack(
        "<IH3i3ih", 1, status | ImuStatus.GYROS_USE_HIGH_SCALE, 0, 0, 0, 12304174, 0, 0, 0
    )
    assert ImuShort.from_payload(high).delta_angle_rads[0] == pytest.approx(1.0)


def test_fast_imu_scaling():
    payload = struct.pack("<IH6h", 1, 0, 100, -200, 981, 1000, 0, -500)
    fast = decode(0, payload, msg_class=1)
    assert isinstance(fast, FastImuData)
    assert fast.accelerometers == pytest.approx((1.0, -2.0, 9.81))
    assert fast.gyroscopes == pytest.approx((1.0, 0.0, -0.5))


def gnss_pos_payload(*, tail: bytes = b"", status: int = 0) -> bytes:
    head = struct.pack("<III3d4f", 1, status, 2, 48.5, -4.5, 12.0, 52.0, 1.0, 2.0, 3.0)
    return head + tail


def test_gnss_pos_status_and_extension_levels():
    status = int(GnssPosStatus.SOL_COMPUTED) | (GnssPosType.RTK_INT << 6) | 0xABC00000
    base = GnssPos.from_payload(gnss_pos_payload(status=status))
    assert base.position_status is GnssPosStatus.SOL_COMPUTED
    assert base.position_type is GnssPosType.RTK_INT
    assert base.signals_used == 0xABC00000
    assert (base.num_sv_used, base.base_station_id, base.differential_age) == (None, None, None)
    assert base.ifm_status is GnssIfmStatus.UNKNOWN
    assert base.osnma_status is GnssOsnmaStatus.DISABLED
    assert base.up_time is None

    ext = (GnssIfmStatus.MITIGATED) | (GnssSpoofingStatus.SINGLE << 4) | (GnssOsnmaStatus.VALID << 8)
    full = GnssPos.from_payload(
        gnss_pos_payload(
            status=status,
            tail=struct.pack("<BHH", 20, 7, 150)
            + struct.pack("<BI", 31, ext)
            + struct.pack("<BI", 2, 3600),
        )
    )
    assert (full.num_sv_used, full.base_station_id, full.differential_age) == (20, 7, 150)
    assert full.differential_age_s == pytest.approx(1.5)
    assert full.num_sv_tracked == 31
    assert full.ifm_status is GnssIfmStatus.MITIGATED
    assert full.spoofing_status is GnssSpoofingStatus.SINGLE
    assert full.osnma_status is GnssOsnmaStatus.VALID
    assert (full.nr_diag_reboots, full.up_time) == (2, 3600)

    unavailable = GnssPos.from_payload(
        gnss_pos_payload(tail=struct.pack("<BHH", 255, 0xFFFF, 0xFFFF))
    )
    assert unavailable.num_sv_used is None and unavailable.differential_age_s is None


def test_gnss_receiver_number_from_message_id():
    payload = gnss_pos_payload()
    assert decode(LogId.GPS1_POS, payload).receiver == 1
    assert decode(LogId.GPS2_POS, payload).receiver == 2


def test_air_data_short_payload_uses_zeros():
    short = AirData.from_payload(struct.pack("<IHff", 1, 0, 101325.0, 12.5))
    assert (short.pressure_diff, short.true_airspeed, short.air_temperature) == (0.0, 0.0, 0.0)


def test_usbl_information_age_is_optional():
    head = struct.pack("<IHddf3f", 1, 7, 1.0, 2.0, 3.0, 4.0, 5.0, 6.0)
    assert Usbl.from_payload(head).information_age is None
    assert Usbl.from_payload(head + struct.pack("<I", 9)).information_age == 9


def sat_entry(sat_id, elevation, azimuth, flags, signals=()):
    out = struct.pack("<BbHHB", sat_id, elevation, azimuth, flags, len(signals))
    for signal in signals:
        out += struct.pack("<BBB", *signal)
    return out


def test_sat_list():
    flags = (
        SatTrackingStatus.TRACKING_USED
        | (SatHealthStatus.HEALTHY << 3)
        | (SatElevationStatus.RISING << 5)
        | (ConstellationId.GALILEO << 7)
    )
    payload = (
        struct.pack("<IIB", 55, 0, 2)
        + sat_entry(12, -5, 270, flags, [(61, 0x3, 44), (65, 0x1, 40)])
        + sat_entry(3, 80, 10, 0)
    )
    sats = SatList.from_payload(payload)
    first, second = sats.satellites
    assert first.id == 12 and first.elevation == -5 and first.azimuth == 270
    assert first.tracking_status is SatTrackingStatus.TRACKING_USED
    assert first.health_status is SatHealthStatus.HEALTHY
    assert first.elevation_status is SatElevationStatus.RISING
    assert first.constellation is ConstellationId.GALILEO
    assert [(s.id, s.snr) for s in first.signals] == [(61, 44), (65, 40)]
    assert second.signals == () and second.constellation is ConstellationId.UNKNOWN


def test_sat_list_rejects_bad_counts_and_truncation():
    with pytest.raises(PayloadError, match="satellites"):
        decode(LogId.GPS1_SAT, struct.pack("<IIB", 0, 0, 65))
    with pytest.raises(PayloadError, match="signals"):
        decode(LogId.GPS1_SAT, struct.pack("<IIB", 0, 0, 1) + sat_entry(1, 0, 0, 0, [(0, 0, 0)] * 9)[:6] + b"\x09")
    with pytest.raises(PayloadError):
        decode(LogId.GPS1_SAT, struct.pack("<IIB", 0, 0, 1))


def test_session_info_pages_reassemble_into_json():
    document = json.dumps({"productCode": "ELLIPSE-N", "serial": 12345}).encode()
    pages = [document[i : i + 8] for i in range(0, len(document), 8)]
    assembler = ChunkAssembler()
    result = None
    for index, data in enumerate(pages):
        payload = struct.pack("<HHH", index, len(pages), len(data)) + data
        chunk = decode(LogId.SESSION_INFO, payload)
        assert isinstance(chunk, Chunk) and chunk.kind == "session_info"
        result = assembler.add(chunk)
        if index < len(pages) - 1:
            assert result is None
    assert parse_session_info(result) == {"productCode": "ELLIPSE-N", "serial": 12345}


def test_chunk_assembler_restarts_on_gap():
    assembler = ChunkAssembler()
    assert assembler.add(Chunk(0, 3, b"a")) is None
    assert assembler.add(Chunk(2, 3, b"c")) is None  # gap: dropped
    assert assembler.add(Chunk(1, 3, b"b")) is None  # nothing in progress
    assert assembler.add(Chunk(0, 2, b"x")) is None
    assert assembler.add(Chunk(1, 2, b"y")) == b"xy"


def test_chunk_validation():
    with pytest.raises(PayloadError, match="page index"):
        decode(LogId.SESSION_INFO, struct.pack("<HHH", 2, 2, 0))
    with pytest.raises(PayloadError, match="exceeds"):
        decode(LogId.SESSION_INFO, struct.pack("<HHH", 0, 1, 10) + b"abc")


def test_vib_mon_fft_reassembled():
    status = int(VibMonAxis.Z) | (VibMonWindow.HANNING << 3)
    bins = [0, 100, 200, 300]
    buffer = struct.pack("<IHHHffff", 5, status, 1000, 4, 0.01, 0.5, 1.1, 1.2)
    buffer += struct.pack("<4H", *bins)
    fft = VibMonFft.from_buffer(buffer)
    assert fft.axis is VibMonAxis.Z and fft.window is VibMonWindow.HANNING
    assert fft.magnitudes == pytest.approx((0.5, 1.5, 2.5, 3.5))
    assert fft.frequency(2) == pytest.approx(250.0)
    with pytest.raises(PayloadError):
        VibMonFft.from_buffer(buffer[:-2])


def test_vib_mon_report():
    bands = b"".join(struct.pack("<5f", i, i + 1, 0.5, i + 0.5, 2.0) for i in range(4))
    payload = struct.pack("<IH2f", 3, 1 | (2 << 3), 0.25, 0.75) + bands
    report = VibMonReport.from_payload(payload)
    assert report.axis is VibMonAxis.Y and report.window is VibMonWindow.FLAT_TOP
    assert report.bands[3].freq1 == 3.0 and report.bands[3].peak_harmonic == 3.5


def test_ptp_state_fields_and_optional_tail():
    status = int(PtpState.SLAVE) | (PtpTransport.ETHERNET << 3) | (PtpTimeScale.GPS << 8)
    body = struct.pack(
        "<IHdQBBBBHBQBBBBHBIffdfff",
        1, status, 18.0, 1, 128, 128, 6, 33, 100, 32, 2, 1, 2, 3, 4, 5, 6, 0x0A000001,
        1e-6, 1e-7, 1e-4, 1e-8, 0.1, 0.01,
    )  # fmt: skip
    base = PtpStatus.from_payload(body)
    assert base.state is PtpState.SLAVE
    assert base.transport is PtpTransport.ETHERNET
    assert base.time_scale is PtpTimeScale.GPS
    assert base.master_mac_address == (255,) * 6 and base.domain_number is None
    full = PtpStatus.from_payload(body + bytes(range(1, 7)) + b"\x04")
    assert full.master_mac_address == (1, 2, 3, 4, 5, 6) and full.domain_number == 4


def test_diag_text():
    payload = struct.pack("<IBB", 10, 1, 7) + b"low voltage\0garbage"
    diag = Diag.from_payload(payload)
    assert (diag.text, int(diag.type), diag.error_code) == ("low voltage", 1, 7)


def test_raw_data_sources():
    assert decode(LogId.GPS1_RAW, b"\x01\x02") == RawData(b"\x01\x02", "gps1")
    assert decode(LogId.GPS2_RAW, b"\x01").source == "gps2"
    assert decode(LogId.RTCM_RAW, b"").source == "rtcm"


def test_decoder_end_to_end_status_stream():
    payload = struct.pack("<IHHIIIH", 1, 0, 0, 0, 0, 0, 0)
    decoder = SbgEComDecoder()
    decoder.add_new_data(build_frame(0, LogId.STATUS, payload))
    assert decoder.parse_next_frame()
    assert isinstance(decoder.last_message, Status)
