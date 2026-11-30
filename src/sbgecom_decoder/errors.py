"""Exceptions raised while decoding sbgECom data."""


class SbgEComError(Exception):
    """A frame is invalid, or a payload does not match its message layout."""


class FrameError(SbgEComError):
    """A frame is damaged: bad length, end-of-frame byte, CRC or page sequence."""


class PayloadError(SbgEComError):
    """A well-formed frame carries a payload that is too short or inconsistent."""
