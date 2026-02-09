from dataclasses import dataclass
from datetime import datetime, timedelta


@dataclass
class Sailing:
    depart_time: datetime
    arrive_time: datetime | None
    vessel: str
    vessel_id: int
    annotations: list[str] | None = None

    @property
    def duration(self) -> timedelta | None:
        if self.arrive_time is None or self.depart_time is None:
            return None
        return self.arrive_time - self.depart_time


@dataclass
class Vessel:
    name: str
    vessel_id: int
    lat: float
    lon: float
    speed: float
    heading: int
    in_service: bool
    at_dock: bool
    departing_terminal: str | None
    arriving_terminal: str | None
    route: str | None
    eta: datetime | None = None
    scheduled_departure: datetime | None = None
    left_dock: datetime | None = None


@dataclass
class SpaceAvailability:
    terminal: str
    destination: str
    departure: datetime
    vessel: str
    reservable_space: int
    reservable_color: str
    driveup_space: int
    driveup_color: str
    max_space: int
    status_text: str
    is_cancelled: bool = False
    terminal_id: int = 0
    arrival_terminal_ids: list[int] | None = None


@dataclass
class Terminal:
    terminal_id: int
    description: str
