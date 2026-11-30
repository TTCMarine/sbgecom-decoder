"""Decoders for the sbgECom output logs (message class ``LOG_ECOM_0`` and ``LOG_ECOM_1``).

Each log is a frozen dataclass with a ``from_payload`` constructor. Angles
are in radians and distances in meters unless a field says otherwise; GNSS
latitude, longitude, course and heading are in degrees. Optional fields that
older firmware does not send are ``None`` (integers) or NaN (floats).
"""

from collections.abc import Callable
from functools import partial
from typing import Any

from sbgecom_decoder.ids import Log1Id, LogId
from sbgecom_decoder.logs.aiding import (
    AirData,
    Depth,
    Dvl,
    Event,
    Mag,
    MagCalib,
    Odometer,
    Position,
    Usbl,
    Velocity,
)
from sbgecom_decoder.logs.chunks import (
    Chunk,
    ChunkAssembler,
    VibMonFft,
    parse_session_info,
)
from sbgecom_decoder.logs.ekf import (
    EkfAirData,
    EkfEuler,
    EkfNav,
    EkfQuat,
    EkfRotAccel,
    EkfStatus,
    EkfVelBody,
)
from sbgecom_decoder.logs.gnss import GnssDop, GnssHdt, GnssPos, GnssVel
from sbgecom_decoder.logs.imu import FastImuData, ImuData, ImuShort
from sbgecom_decoder.logs.misc import Diag, PtpStatus, RawData, VibMonBand, VibMonReport
from sbgecom_decoder.logs.motion import ShipMotion
from sbgecom_decoder.logs.sat import SatList, Satellite, SatSignal
from sbgecom_decoder.logs.status import Status, UtcTime

LOG0_DECODERS: dict[int, Callable[[bytes], Any]] = {
    LogId.STATUS: Status.from_payload,
    LogId.UTC_TIME: UtcTime.from_payload,
    LogId.IMU_DATA: ImuData.from_payload,
    LogId.IMU_SHORT: ImuShort.from_payload,
    LogId.EKF_EULER: EkfEuler.from_payload,
    LogId.EKF_QUAT: EkfQuat.from_payload,
    LogId.EKF_NAV: EkfNav.from_payload,
    LogId.EKF_STATUS: EkfStatus.from_payload,
    LogId.EKF_VEL_BODY: EkfVelBody.from_payload,
    LogId.EKF_ROT_ACCEL_BODY: partial(EkfRotAccel.from_payload, frame="body"),
    LogId.EKF_ROT_ACCEL_NED: partial(EkfRotAccel.from_payload, frame="ned"),
    LogId.EKF_AIR_DATA: EkfAirData.from_payload,
    LogId.SHIP_MOTION: ShipMotion.from_payload,
    LogId.SHIP_MOTION_HP: partial(ShipMotion.from_payload, delayed=True),
    LogId.GPS1_POS: GnssPos.from_payload,
    LogId.GPS2_POS: partial(GnssPos.from_payload, receiver=2),
    LogId.GPS1_VEL: GnssVel.from_payload,
    LogId.GPS2_VEL: partial(GnssVel.from_payload, receiver=2),
    LogId.GPS1_HDT: GnssHdt.from_payload,
    LogId.GPS2_HDT: partial(GnssHdt.from_payload, receiver=2),
    LogId.MAG: Mag.from_payload,
    LogId.MAG_CALIB: MagCalib.from_payload,
    LogId.ODO_VEL: Odometer.from_payload,
    LogId.EVENT_A: partial(Event.from_payload, channel="A"),
    LogId.EVENT_B: partial(Event.from_payload, channel="B"),
    LogId.EVENT_C: partial(Event.from_payload, channel="C"),
    LogId.EVENT_D: partial(Event.from_payload, channel="D"),
    LogId.EVENT_E: partial(Event.from_payload, channel="E"),
    LogId.EVENT_OUT_A: partial(Event.from_payload, channel="A", is_output=True),
    LogId.EVENT_OUT_B: partial(Event.from_payload, channel="B", is_output=True),
    LogId.DVL_BOTTOM_TRACK: partial(Dvl.from_payload, track="bottom"),
    LogId.DVL_WATER_TRACK: partial(Dvl.from_payload, track="water"),
    LogId.AIR_DATA: AirData.from_payload,
    LogId.USBL: Usbl.from_payload,
    LogId.DEPTH: Depth.from_payload,
    LogId.VELOCITY_1: Velocity.from_payload,
    LogId.POSITION_1: Position.from_payload,
    LogId.DIAG: Diag.from_payload,
    LogId.PTP_STATUS: PtpStatus.from_payload,
    LogId.VIB_MON_REPORT: VibMonReport.from_payload,
    LogId.VIB_MON_FFT: partial(Chunk.from_payload, kind="vib_mon_fft"),
    LogId.SESSION_INFO: partial(Chunk.from_payload, kind="session_info"),
    LogId.GPS1_SAT: SatList.from_payload,
    LogId.GPS2_SAT: partial(SatList.from_payload, receiver=2),
    LogId.GPS1_RAW: partial(RawData.from_payload, source="gps1"),
    LogId.GPS2_RAW: partial(RawData.from_payload, source="gps2"),
    LogId.RTCM_RAW: partial(RawData.from_payload, source="rtcm"),
    LogId.EKF_DEBUG: partial(RawData.from_payload, source="ekf_debug"),
    LogId.GPS1_DOP: GnssDop.from_payload,
    LogId.GPS2_DOP: partial(GnssDop.from_payload, receiver=2),
}
"""Payload decoder for each message identifier of class ``LOG_ECOM_0``."""

LOG1_DECODERS: dict[int, Callable[[bytes], Any]] = {
    Log1Id.FAST_IMU_DATA: FastImuData.from_payload,
}
"""Payload decoder for each message identifier of class ``LOG_ECOM_1``."""

__all__ = [
    "LOG0_DECODERS",
    "LOG1_DECODERS",
    "AirData",
    "Chunk",
    "ChunkAssembler",
    "Depth",
    "Diag",
    "Dvl",
    "EkfAirData",
    "EkfEuler",
    "EkfNav",
    "EkfQuat",
    "EkfRotAccel",
    "EkfStatus",
    "EkfVelBody",
    "Event",
    "FastImuData",
    "GnssDop",
    "GnssHdt",
    "GnssPos",
    "GnssVel",
    "ImuData",
    "ImuShort",
    "Mag",
    "MagCalib",
    "Odometer",
    "Position",
    "PtpStatus",
    "RawData",
    "Satellite",
    "SatList",
    "SatSignal",
    "ShipMotion",
    "Status",
    "Usbl",
    "UtcTime",
    "Velocity",
    "VibMonBand",
    "VibMonFft",
    "VibMonReport",
    "parse_session_info",
]
