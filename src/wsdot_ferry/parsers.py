import re
from datetime import datetime, timedelta, timezone

from wsdot_ferry.models import Sailing, SpaceAvailability, Terminal, Vessel

TERMINAL_ALIASES = {
    "anacortes": 1,
    "lopez": 13,
    "friday-harbor": 10,
    "friday harbor": 10,
    "fridayharbor": 10,
    "orcas": 15,
    "shaw": 18,
    "bainbridge": 3,
    "bremerton": 4,
    "clinton": 5,
    "coupeville": 11,
    "edmonds": 8,
    "fauntleroy": 9,
    "kingston": 12,
    "mukilteo": 14,
    "point defiance": 16,
    "port townsend": 17,
    "seattle": 7,
    "southworth": 20,
    "tahlequah": 21,
    "vashon": 22,
}

_DOTNET_DATE_RE = re.compile(r"/Date\((-?\d+)([+-]\d{4})\)/")


def parse_dotnet_date(value: str | None) -> datetime | None:
    """Parse .NET JSON date format: /Date(milliseconds+offset)/"""
    if value is None:
        return None
    m = _DOTNET_DATE_RE.match(value)
    if not m:
        raise ValueError(f"Invalid .NET date format: {value}")
    ms = int(m.group(1))
    offset_str = m.group(2)
    offset_hours = int(offset_str[:3])
    offset_minutes = int(offset_str[0] + offset_str[3:])
    tz = timezone(timedelta(hours=offset_hours, minutes=offset_minutes))
    utc_dt = datetime.fromtimestamp(ms / 1000, tz=timezone.utc)
    return utc_dt.astimezone(tz)


def format_time_12hr(dt: datetime) -> str:
    """Format datetime as '6:15 AM' style string."""
    return dt.strftime("%-I:%M %p")


def parse_schedule_response(data: dict) -> list[Sailing]:
    """Parse schedule API response into Sailing list."""
    sailings = []
    for combo in data.get("TerminalCombos", []):
        annotations = combo.get("Annotations", [])
        for time_entry in combo.get("Times", []):
            annotation_indexes = time_entry.get("AnnotationIndexes", [])
            sailing_annotations = [annotations[i] for i in annotation_indexes if i < len(annotations)] or None
            sailings.append(Sailing(
                depart_time=parse_dotnet_date(time_entry["DepartingTime"]),
                arrive_time=parse_dotnet_date(time_entry["ArrivingTime"]),
                vessel=time_entry["VesselName"],
                vessel_id=time_entry["VesselID"],
                annotations=sailing_annotations,
            ))
    return sailings


def parse_vessel_response(data: list[dict]) -> list[Vessel]:
    """Parse vessel locations API response into Vessel list."""
    vessels = []
    for v in data:
        routes = v.get("OpRouteAbbrev", [])
        vessels.append(Vessel(
            name=v["VesselName"],
            vessel_id=v["VesselID"],
            lat=v["Latitude"],
            lon=v["Longitude"],
            speed=v["Speed"],
            heading=v["Heading"],
            in_service=v["InService"],
            at_dock=v["AtDock"],
            departing_terminal=v.get("DepartingTerminalName"),
            arriving_terminal=v.get("ArrivingTerminalName"),
            route=routes[0] if routes else None,
            eta=parse_dotnet_date(v.get("Eta")),
            scheduled_departure=parse_dotnet_date(v.get("ScheduledDeparture")),
            left_dock=parse_dotnet_date(v.get("LeftDock")),
        ))
    return vessels


def parse_space_response(data: list[dict]) -> list[SpaceAvailability]:
    """Parse terminal sailing space API response into SpaceAvailability list."""
    spaces = []
    for terminal_data in data:
        terminal_name = terminal_data["TerminalName"]
        for departure in terminal_data.get("DepartingSpaces", []):
            depart_time = parse_dotnet_date(departure["Departure"])
            vessel_name = departure["VesselName"]
            is_cancelled = departure.get("IsCancelled", False)
            for dest in departure.get("SpaceForArrivalTerminals", []):
                dest_name = dest["TerminalName"]
                res_count = dest.get("ReservableSpaceCount") or 0
                res_color = dest.get("ReservableSpaceHexColor", "")
                drv_count = dest.get("DriveUpSpaceCount") or 0
                drv_color = dest.get("DriveUpSpaceHexColor", "")
                max_space = dest.get("MaxSpaceCount", 0)
                if max_space and drv_count:
                    pct = drv_count / max_space
                    if pct > 0.5:
                        status = "Space Available"
                    elif pct > 0.2:
                        status = "Limited Space"
                    else:
                        status = "Nearly Full"
                elif is_cancelled:
                    status = "Cancelled"
                else:
                    status = "Check Website"
                spaces.append(SpaceAvailability(
                    terminal=terminal_name,
                    destination=dest_name,
                    departure=depart_time,
                    vessel=vessel_name,
                    reservable_space=res_count,
                    reservable_color=res_color,
                    driveup_space=drv_count,
                    driveup_color=drv_color,
                    max_space=max_space,
                    status_text=status,
                    is_cancelled=is_cancelled,
                    terminal_id=terminal_data.get("TerminalID", 0),
                    arrival_terminal_ids=dest.get("ArrivalTerminalIDs"),
                ))
    return spaces


def parse_terminal_response(data: list[dict]) -> list[Terminal]:
    """Parse terminals API response into Terminal list."""
    return [
        Terminal(
            terminal_id=t["TerminalID"],
            description=t["Description"].strip(),
        )
        for t in data
    ]


def resolve_terminal_name(name: str) -> int:
    """Resolve a friendly terminal name to its ID."""
    key = name.lower().strip()
    if key in TERMINAL_ALIASES:
        return TERMINAL_ALIASES[key]
    raise ValueError(
        f"Unknown terminal: '{name}'. "
        f"Valid names: {', '.join(sorted(TERMINAL_ALIASES.keys()))}"
    )
