"""``API_GET`` / ``API_POST``: replies of the device's REST-like configuration API."""

import json
from dataclasses import dataclass
from struct import Struct
from typing import Any

_STATUS = Struct("<H")


@dataclass(frozen=True, slots=True)
class ApiReply:
    """Reply to a REST API request: an HTTP-like status code and a text body."""

    status_code: int
    content: str
    """Reply body, normally JSON (empty if the device sent none)."""

    @property
    def ok(self) -> bool:
        return self.status_code == 200

    def json(self) -> Any:
        """The body parsed as JSON."""
        return json.loads(self.content)

    @classmethod
    def from_payload(cls, payload: bytes) -> "ApiReply":
        (status,) = _STATUS.unpack_from(payload)
        body = payload[_STATUS.size :]
        if not body or body[-1] != 0:
            raise ValueError("API reply content is missing its null terminator")
        return cls(status, body[:-1].decode("utf-8", errors="replace"))
