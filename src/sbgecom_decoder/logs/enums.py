"""Enumerations and status bit flags used by the logs.

Status words are ``IntFlag`` values that keep bits without a name, so a decoded
word still compares equal to the raw integer. Multi-bit fields are exposed as
properties on the log classes.
"""

from enum import IntEnum, IntFlag, FlagBoundary


class GeneralStatus(IntFlag, boundary=FlagBoundary.KEEP):
    """``STATUS.general_status`` bits."""

    MAIN_POWER_OK = 1 << 0
    IMU_POWER_OK = 1 << 1
    GPS_POWER_OK = 1 << 2
    SETTINGS_OK = 1 << 3
    TEMPERATURE_OK = 1 << 4
    DATALOGGER_OK = 1 << 5
    CPU_OK = 1 << 6


class ComStatus(IntFlag, boundary=FlagBoundary.KEEP):
    """``STATUS.com_status`` bits. The CAN bus state (bits 28-30) is a property of the log."""

    PORTA_VALID = 1 << 0
    PORTB_VALID = 1 << 1
    PORTC_VALID = 1 << 2
    PORTD_VALID = 1 << 3
    PORTE_VALID = 1 << 4
    PORTA_RX_OK = 1 << 5
    PORTA_TX_OK = 1 << 6
    PORTB_RX_OK = 1 << 7
    PORTB_TX_OK = 1 << 8
    PORTC_RX_OK = 1 << 9
    PORTC_TX_OK = 1 << 10
    PORTD_RX_OK = 1 << 11
    PORTD_TX_OK = 1 << 12
    PORTE_RX_OK = 1 << 13
    PORTE_TX_OK = 1 << 14
    ETH0_VALID = 1 << 15
    ETH1_VALID = 1 << 16
    ETH2_VALID = 1 << 17
    ETH3_VALID = 1 << 18
    ETH4_VALID = 1 << 19
    CAN_VALID = 1 << 25
    CAN_RX_OK = 1 << 26
    CAN_TX_OK = 1 << 27


class ComStatus2(IntFlag, boundary=FlagBoundary.KEEP):
    """``STATUS.com_status2`` bits (Ethernet ports)."""

    ETH0_RX_OK = 1 << 0
    ETH0_TX_OK = 1 << 1
    ETH1_RX_OK = 1 << 2
    ETH1_TX_OK = 1 << 3
    ETH2_RX_OK = 1 << 4
    ETH2_TX_OK = 1 << 5
    ETH3_RX_OK = 1 << 6
    ETH3_TX_OK = 1 << 7
    ETH4_RX_OK = 1 << 8
    ETH4_TX_OK = 1 << 9


class CanBusStatus(IntEnum):
    """CAN bus state reported in ``STATUS.com_status``."""

    OFF = 0
    TX_RX_ERR = 1
    OK = 2
    ERROR = 3


class AidingStatus(IntFlag, boundary=FlagBoundary.KEEP):
    """``STATUS.aiding_status`` bits: which aiding data was received."""

    GPS1_POS_RECV = 1 << 0
    GPS1_VEL_RECV = 1 << 1
    GPS1_HDT_RECV = 1 << 2
    GPS1_UTC_RECV = 1 << 3
    GPS2_POS_RECV = 1 << 4
    GPS2_VEL_RECV = 1 << 5
    GPS2_HDT_RECV = 1 << 6
    GPS2_UTC_RECV = 1 << 7
    MAG_RECV = 1 << 8
    ODO_RECV = 1 << 9
    DVL_RECV = 1 << 10
    USBL_RECV = 1 << 11
    DEPTH_RECV = 1 << 12
    AIR_DATA_RECV = 1 << 13
    VEL1_RECV = 1 << 14
    POS1_RECV = 1 << 15


class ClockState(IntEnum):
    """Internal clock state, from ``UTC_TIME.status``."""

    ERROR = 0
    FREE_RUNNING = 1
    STEERING = 2
    VALID = 3


class UtcStatus(IntEnum):
    """UTC time validity, from ``UTC_TIME.status``."""

    INVALID = 0
    NO_LEAP_SEC = 1
    INITIALIZED = 2


class ClockFlags(IntFlag, boundary=FlagBoundary.KEEP):
    """Single-bit flags of ``UTC_TIME.status``."""

    STABLE_INPUT = 1 << 0
    UTC_SYNC = 1 << 5


class ImuStatus(IntFlag, boundary=FlagBoundary.KEEP):
    """``IMU_DATA`` / ``IMU_SHORT`` / ``FAST_IMU_DATA`` status bits."""

    COM_OK = 1 << 0
    STATUS_BIT = 1 << 1
    ACCEL_X_BIT = 1 << 2
    ACCEL_Y_BIT = 1 << 3
    ACCEL_Z_BIT = 1 << 4
    GYRO_X_BIT = 1 << 5
    GYRO_Y_BIT = 1 << 6
    GYRO_Z_BIT = 1 << 7
    ACCELS_IN_RANGE = 1 << 8
    GYROS_IN_RANGE = 1 << 9
    GYROS_USE_HIGH_SCALE = 1 << 10


class EkfSolutionMode(IntEnum):
    """EKF solution mode, the low 4 bits of the status of the legacy EKF logs."""

    UNINITIALIZED = 0
    VERTICAL_GYRO = 1
    AHRS = 2
    NAV_VELOCITY = 3
    NAV_POSITION = 4


class EkfSolutionFlags(IntFlag, boundary=FlagBoundary.KEEP):
    """Flag bits of the legacy EKF logs status word (bits 4 and above).

    The low 4 bits hold the deprecated solution mode; see ``solution_mode``
    on each log.
    """

    ATTITUDE_VALID = 1 << 4
    HEADING_VALID = 1 << 5
    VELOCITY_VALID = 1 << 6
    POSITION_VALID = 1 << 7
    VERT_REF_USED = 1 << 8
    MAG_REF_USED = 1 << 9
    GPS1_VEL_USED = 1 << 10
    GPS1_POS_USED = 1 << 11
    GPS1_HDT_USED = 1 << 13
    GPS2_VEL_USED = 1 << 14
    GPS2_POS_USED = 1 << 15
    GPS2_HDT_USED = 1 << 17
    ODO_USED = 1 << 18
    DVL_BT_USED = 1 << 19
    DVL_WT_USED = 1 << 20
    VEL1_USED = 1 << 21
    USBL_USED = 1 << 24
    AIR_DATA_USED = 1 << 25
    ZUPT_USED = 1 << 26
    ALIGN_VALID = 1 << 27
    DEPTH_USED = 1 << 28
    ZARU_USED = 1 << 29


class EkfStatusFlags(IntFlag, boundary=FlagBoundary.KEEP):
    """``EKF_STATUS.ekf_status`` flag bits. Bits 8-10 are the navigation safety enum."""

    ROLL_PITCH_VALID = 1 << 0
    HEADING_VALID = 1 << 1
    VELOCITY_VALID = 1 << 2
    POSITION_VALID = 1 << 3
    ALIGN_VALID = 1 << 4


class EkfSolutionType(IntEnum):
    """``EKF_STATUS.solution_type``."""

    INVALID = 0
    VG = 1
    AHRS = 2
    NAV_INERTIAL = 3
    NAV_MOTION_CONSTRAINT = 4
    NAV_ZUPT = 5
    NAV_GNSS_VEL = 6
    NAV_GNSS_UNKNOWN = 7
    NAV_SINGLE_POINT = 8
    NAV_DGPS = 9
    NAV_SBAS = 10
    NAV_RTK_FLOAT = 11
    NAV_RTK_FIXED = 12
    NAV_PPP_FLOAT = 13
    NAV_PPP_FIXED = 14
    NAV_ODO = 15
    NAV_DVL = 16
    NAV_USBL = 17
    NAV_AIRSPEED = 18
    NAV_VEL1 = 19
    NAV_POS1 = 20


class EkfNavSafety(IntEnum):
    """Navigation safety indicator of ``EKF_STATUS``."""

    UNKNOWN = 0
    NOMINAL = 1
    MITIGATED = 2
    UNPROTECTED = 3


class EkfSpoofing(IntEnum):
    """GNSS spoofing indicator of ``EKF_STATUS`` (low 3 bits of each GNSS status)."""

    UNKNOWN = 0
    RELIABLE = 1
    INDICATED = 2
    CONFIRMED = 3


class EkfSpoofingSources(IntFlag, boundary=FlagBoundary.KEEP):
    """Spoofing source bits of the ``EKF_STATUS`` GNSS statuses."""

    TIME = 1 << 3
    BEHAVIOR = 1 << 4
    SOLUTION = 1 << 5


class EkfAidingsUsed(IntFlag, boundary=FlagBoundary.KEEP):
    """``EKF_STATUS.aidings_used`` bits."""

    VERTICAL_REF = 1 << 0
    ZUPT = 1 << 1
    ZARU = 1 << 2
    MOTION_CONSTRAINT = 1 << 3
    MAGNETOMETER = 1 << 4
    GNSS1_VEL = 1 << 5
    GNSS1_POS = 1 << 6
    GNSS1_HDT = 1 << 7
    GNSS2_VEL = 1 << 8
    GNSS2_POS = 1 << 9
    GNSS2_HDT = 1 << 10
    ODO = 1 << 11
    DVL_BT = 1 << 12
    DVL_WT = 1 << 13
    USBL = 1 << 14
    DEPTH = 1 << 15
    AIRSPEED = 1 << 16
    BARO = 1 << 17
    GENERIC_VEL1 = 1 << 18
    GENERIC_POS1 = 1 << 19


class GnssPosStatus(IntEnum):
    """GNSS position solution status."""

    SOL_COMPUTED = 0
    INSUFFICIENT_OBS = 1
    INTERNAL_ERROR = 2
    HEIGHT_LIMIT = 3


class GnssPosType(IntEnum):
    """GNSS position solution type."""

    NO_SOLUTION = 0
    UNKNOWN = 1
    SINGLE = 2
    PSRDIFF = 3
    SBAS = 4
    OMNISTAR = 5
    RTK_FLOAT = 6
    RTK_INT = 7
    PPP_FLOAT = 8
    PPP_INT = 9
    FIXED = 10


class GnssVelStatus(IntEnum):
    """GNSS velocity solution status."""

    SOL_COMPUTED = 0
    INSUFFICIENT_OBS = 1
    INTERNAL_ERROR = 2
    LIMIT = 3


class GnssVelType(IntEnum):
    """GNSS velocity solution type."""

    NO_SOLUTION = 0
    UNKNOWN = 1
    DOPPLER = 2
    DIFFERENTIAL = 3


class GnssHdtStatus(IntEnum):
    """GNSS true heading solution status."""

    SOL_COMPUTED = 0
    INSUFFICIENT_OBS = 1
    INTERNAL_ERROR = 2
    HEIGHT_LIMIT = 3


class GnssIfmStatus(IntEnum):
    """GNSS interference monitoring and mitigation status."""

    ERROR = 0
    UNKNOWN = 1
    CLEAN = 2
    MITIGATED = 3
    CRITICAL = 4


class GnssSpoofingStatus(IntEnum):
    """GNSS spoofing status."""

    ERROR = 0
    UNKNOWN = 1
    CLEAN = 2
    SINGLE = 3
    MULTIPLE = 4


class GnssOsnmaStatus(IntEnum):
    """Galileo OSNMA authentication status."""

    ERROR = 0
    DISABLED = 1
    INITIALIZING = 2
    WAITING_NTP = 3
    VALID = 4
    SPOOFED = 5


class MagStatus(IntFlag, boundary=FlagBoundary.KEEP):
    """``MAG`` status bits."""

    MAG_X_BIT = 1 << 0
    MAG_Y_BIT = 1 << 1
    MAG_Z_BIT = 1 << 2
    ACCEL_X_BIT = 1 << 3
    ACCEL_Y_BIT = 1 << 4
    ACCEL_Z_BIT = 1 << 5
    MAGS_IN_RANGE = 1 << 6
    ACCELS_IN_RANGE = 1 << 7
    CALIBRATION_OK = 1 << 8


class EventStatus(IntFlag, boundary=FlagBoundary.KEEP):
    """``EVENT_*`` status bits."""

    OVERFLOW = 1 << 0
    OFFSET_0_VALID = 1 << 1
    OFFSET_1_VALID = 1 << 2
    OFFSET_2_VALID = 1 << 3
    OFFSET_3_VALID = 1 << 4


class OdometerStatus(IntFlag, boundary=FlagBoundary.KEEP):
    """``ODO_VEL`` status bits."""

    REAL_MEAS = 1 << 0
    TIME_SYNC = 1 << 1


class DvlStatus(IntFlag, boundary=FlagBoundary.KEEP):
    """``DVL_*_TRACK`` status bits."""

    VELOCITY_VALID = 1 << 0
    TIME_SYNC = 1 << 1


class AirDataStatus(IntFlag, boundary=FlagBoundary.KEEP):
    """``AIR_DATA`` status bits."""

    TIME_IS_DELAY = 1 << 0
    PRESSURE_ABS_VALID = 1 << 1
    ALTITUDE_VALID = 1 << 2
    PRESSURE_DIFF_VALID = 1 << 3
    AIRSPEED_VALID = 1 << 4
    TEMPERATURE_VALID = 1 << 5


class DepthStatus(IntFlag, boundary=FlagBoundary.KEEP):
    """``DEPTH`` status bits."""

    TIME_IS_DELAY = 1 << 0
    PRESSURE_VALID = 1 << 1
    ALTITUDE_VALID = 1 << 2


class UsblStatus(IntFlag, boundary=FlagBoundary.KEEP):
    """``USBL`` status bits."""

    TIME_SYNC = 1 << 0
    POSITION_VALID = 1 << 1
    DEPTH_VALID = 1 << 2


class VelocityStatus(IntFlag, boundary=FlagBoundary.KEEP):
    """``VELOCITY_1`` flag bits (the low 3 bits are the time type)."""

    VELOCITY_0_VALID = 1 << 3
    VELOCITY_1_VALID = 1 << 4
    VELOCITY_2_VALID = 1 << 5
    STD_VALID = 1 << 6


class AidingTimeType(IntEnum):
    """Meaning of the ``time_stamp`` of aiding logs (low 3 bits of their status)."""

    TIMESTAMP = 0
    DELAY = 1
    TIME_OF_WEEK = 2


class ConstellationId(IntEnum):
    """GNSS constellation."""

    UNKNOWN = 0
    GPS = 1
    GLONASS = 2
    GALILEO = 3
    BEIDOU = 4
    QZSS = 5
    SBAS = 6
    IRNSS = 7
    LBAND = 8


class SatTrackingStatus(IntEnum):
    """Satellite or signal tracking status."""

    UNKNOWN = 0
    SEARCHING = 1
    TRACKING_UNKNOWN = 2
    TRACKING_NOT_USED = 3
    TRACKING_REJECTED = 4
    TRACKING_USED = 5


class SatHealthStatus(IntEnum):
    """Satellite or signal health status."""

    UNKNOWN = 0
    HEALTHY = 1
    UNHEALTHY = 2


class SatElevationStatus(IntEnum):
    """Satellite elevation trend."""

    UNKNOWN = 0
    SETTING = 1
    RISING = 2


class PtpState(IntEnum):
    """PTP port state."""

    DISABLED = 0
    FAULTY = 1
    MASTER = 2
    PASSIVE = 3
    UNCALIBRATED = 4
    SLAVE = 5


class PtpTransport(IntEnum):
    """PTP transport."""

    UDP = 0
    ETHERNET = 1


class PtpTimeScale(IntEnum):
    """PTP time scale."""

    TAI = 0
    UTC = 1
    GPS = 2


class VibMonAxis(IntEnum):
    """Vibration monitoring axis."""

    X = 0
    Y = 1
    Z = 2


class VibMonWindow(IntEnum):
    """Vibration monitoring FFT window."""

    RECTANGULAR = 0
    HANNING = 1
    FLAT_TOP = 2


class DebugLogType(IntEnum):
    """Severity of a ``DIAG`` message."""

    ERROR = 0
    WARNING = 1
    INFO = 2
    DEBUG = 3
