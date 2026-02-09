from datetime import datetime
from io import StringIO

from rich.console import Console
from rich.table import Table

from wsdot_ferry.models import Sailing, SpaceAvailability, Terminal, Vessel
from wsdot_ferry.parsers import format_time_12hr

_COLOR_MAP = {
    "#00FF00": "🟢",
    "#009900": "🟢",
    "#FFFF00": "🟡",
    "#FF0000": "🔴",
    "#808080": "⚪",
}


def _render(renderable) -> str:
    buf = StringIO()
    console = Console(file=buf, force_terminal=True, width=100)
    console.print(renderable)
    return buf.getvalue()


def color_indicator(hex_color: str) -> str:
    upper = hex_color.upper()
    if upper in _COLOR_MAP:
        return _COLOR_MAP[upper]
    r = int(upper[1:3], 16)
    g = int(upper[3:5], 16)
    b = int(upper[5:7], 16)
    if g > r and g > b:
        return "🟢"
    if r > g and r > b:
        return "🔴"
    if r > 200 and g > 200:
        return "🟡"
    return "⚪"


def format_schedule_table(sailings: list[Sailing]) -> str:
    table = Table(title="Ferry Schedule")
    table.add_column("Depart", style="cyan")
    table.add_column("Arrive", style="cyan")
    table.add_column("Duration", style="dim")
    table.add_column("Vessel", style="green")
    table.add_column("Notes", style="yellow")
    for s in sailings:
        dur = s.duration
        dur_str = f"{int(dur.total_seconds() // 60)} min" if dur else "-"
        notes = "; ".join(s.annotations) if s.annotations else ""
        table.add_row(
            format_time_12hr(s.depart_time),
            format_time_12hr(s.arrive_time) if s.arrive_time else "-",
            dur_str,
            s.vessel,
            notes,
        )
    return _render(table)


def _vessel_eta_text(v: Vessel) -> str:
    if not v.at_dock and v.in_service and v.eta:
        return format_time_12hr(v.eta)
    if v.at_dock and v.scheduled_departure:
        return format_time_12hr(v.scheduled_departure)
    return "-"


def _vessel_delay_text(v: Vessel) -> tuple[str, str]:
    """Return (text, style) for the delay column."""
    if not v.at_dock and v.in_service:
        if v.left_dock and v.scheduled_departure:
            delay_min = (v.left_dock - v.scheduled_departure).total_seconds() / 60
            if delay_min > 0:
                return f"{int(delay_min)} min late", "red"
            return "On Time", "green"
        return "-", ""
    if v.at_dock and v.scheduled_departure:
        now = datetime.now(tz=v.scheduled_departure.tzinfo)
        if now > v.scheduled_departure:
            return "Delayed", "red"
        return "On Time", "green"
    return "-", ""


def format_vessel_status(vessels: list[Vessel]) -> str:
    table = Table(title="Vessel Status")
    table.add_column("Vessel", style="green")
    table.add_column("Status")
    table.add_column("From")
    table.add_column("To")
    table.add_column("Speed", style="cyan")
    table.add_column("Heading", style="dim")
    table.add_column("ETA", style="cyan")
    table.add_column("Delay")
    for v in vessels:
        if v.at_dock:
            status = "At Dock"
        elif v.in_service:
            status = "In Transit"
        else:
            status = "Out of Service"
        delay_text, delay_style = _vessel_delay_text(v)
        table.add_row(
            v.name,
            status,
            v.departing_terminal or "-",
            v.arriving_terminal or "-",
            f"{v.speed} kn",
            f"{v.heading}°",
            _vessel_eta_text(v),
            f"[{delay_style}]{delay_text}[/{delay_style}]" if delay_style else delay_text,
        )
    return _render(table)


def format_space_table(spaces: list[SpaceAvailability]) -> str:
    table = Table(title="Space Availability")
    table.add_column("Depart", style="cyan")
    table.add_column("Destination")
    table.add_column("Vessel", style="green")
    table.add_column("Reservable", justify="right")
    table.add_column("Drive-Up", justify="right")
    table.add_column("Capacity", justify="right", style="dim")
    table.add_column("Status")
    for s in spaces:
        res_ind = color_indicator(s.reservable_color)
        drv_ind = color_indicator(s.driveup_color)
        status = "CANCELLED" if s.is_cancelled else s.status_text
        table.add_row(
            format_time_12hr(s.departure),
            s.destination,
            s.vessel,
            f"{res_ind} {s.reservable_space}",
            f"{drv_ind} {s.driveup_space}",
            str(s.max_space) if s.max_space else "-",
            status,
        )
    return _render(table)


def format_terminal_list(terminals: list[Terminal]) -> str:
    table = Table(title="Terminals")
    table.add_column("ID", style="dim")
    table.add_column("Terminal", style="green")
    for t in terminals:
        table.add_row(str(t.terminal_id), t.description)
    return _render(table)


def format_empty_message(resource: str) -> str:
    return f"No {resource} data found. This may be normal outside operating hours."
