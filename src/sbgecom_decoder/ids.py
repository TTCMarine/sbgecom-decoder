"""Message class and message identifiers, from ``sbgEComIds.h``."""

from enum import IntEnum


class MsgClass(IntEnum):
    """Message class, the 7 low bits of the CLASS byte."""

    LOG_ECOM_0 = 0x00
    LOG_ECOM_1 = 0x01
    LOG_NMEA_0 = 0x02
    LOG_NMEA_1 = 0x03
    LOG_THIRD_PARTY_0 = 0x04
    LOG_NMEA_GNSS = 0x05
    CMD_0 = 0x10


class LogId(IntEnum):
    """Message identifiers of class ``LOG_ECOM_0``."""

    STATUS = 1
    UTC_TIME = 2
    IMU_DATA = 3
    MAG = 4
    MAG_CALIB = 5
    EKF_EULER = 6
    EKF_QUAT = 7
    EKF_NAV = 8
    SHIP_MOTION = 9
    GPS1_VEL = 13
    GPS1_POS = 14
    GPS1_HDT = 15
    GPS2_VEL = 16
    GPS2_POS = 17
    GPS2_HDT = 18
    ODO_VEL = 19
    EVENT_A = 24
    EVENT_B = 25
    EVENT_C = 26
    EVENT_D = 27
    EVENT_E = 28
    DVL_BOTTOM_TRACK = 29
    DVL_WATER_TRACK = 30
    GPS1_RAW = 31
    SHIP_MOTION_HP = 32
    AIR_DATA = 36
    USBL = 37
    GPS2_RAW = 38
    IMU_SHORT = 44
    EVENT_OUT_A = 45
    EVENT_OUT_B = 46
    DEPTH = 47
    DIAG = 48
    RTCM_RAW = 49
    GPS1_SAT = 50
    GPS2_SAT = 51
    EKF_ROT_ACCEL_BODY = 52
    EKF_ROT_ACCEL_NED = 53
    EKF_VEL_BODY = 54
    SESSION_INFO = 55
    EKF_DEBUG = 56
    PTP_STATUS = 57
    VELOCITY_1 = 58
    VIB_MON_FFT = 59
    VIB_MON_REPORT = 60
    EKF_AIR_DATA = 61
    POSITION_1 = 62
    EKF_STATUS = 63
    GPS1_DOP = 64
    GPS2_DOP = 65


class Log1Id(IntEnum):
    """Message identifiers of class ``LOG_ECOM_1``."""

    FAST_IMU_DATA = 0


class CmdId(IntEnum):
    """Message identifiers of class ``CMD_0``."""

    ACK = 0
    SETTINGS_ACTION = 1
    IMPORT_SETTINGS = 2
    EXPORT_SETTINGS = 3
    INFO = 4
    INIT_PARAMETERS = 5
    MOTION_PROFILE_ID = 7
    IMU_ALIGNMENT_LEVER_ARM = 8
    AIDING_ASSIGNMENT = 9
    MAGNETOMETER_MODEL_ID = 11
    MAGNETOMETER_REJECT_MODE = 12
    SET_MAG_CALIB = 13
    START_MAG_CALIB = 14
    COMPUTE_MAG_CALIB = 15
    GNSS_1_MODEL_ID = 17
    GNSS_1_LEVER_ARM_ALIGNMENT = 18
    GNSS_1_REJECT_MODES = 19
    ODO_CONF = 20
    ODO_LEVER_ARM = 21
    ODO_REJECT_MODE = 22
    UART_CONF = 23
    CAN_BUS_CONF = 24
    CAN_OUTPUT_CONF = 25
    SYNC_IN_CONF = 26
    SYNC_OUT_CONF = 27
    NMEA_TALKER_ID = 29
    OUTPUT_CONF = 30
    ADVANCED_CONF = 32
    FEATURES = 33
    LICENSE_APPLY = 34
    OUTPUT_CLASS_ENABLE = 35
    ETHERNET_CONF = 36
    ETHERNET_INFO = 37
    VALIDITY_THRESHOLDS = 38
    DVL_MODEL_ID = 39
    DVL_INSTALLATION = 40
    DVL_REJECT_MODES = 41
    AIRDATA_MODEL_ID = 42
    AIRDATA_LEVER_ARM = 43
    AIRDATA_REJECT_MODES = 44
    ODO_CAN_CONF = 45
    GNSS_1_INSTALLATION = 46
    API_POST = 47
    API_GET = 48
