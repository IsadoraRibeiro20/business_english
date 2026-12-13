from datetime import datetime
from typing import Protocol

from bizeng.models import Meeting


class MeetingSource(Protocol):
    def latest(self) -> Meeting | None: ...
    def since(self, ts: datetime) -> list[Meeting]: ...
