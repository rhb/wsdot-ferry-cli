from datetime import datetime, timedelta, timezone

from wsdot_ferry.formatters import (
    color_indicator,
    format_empty_message,
    format_schedule_table,
    format_space_table,
    format_terminal_list,
    format_vessel_status,
)
from wsdot_ferry.models import Sailing, SpaceAvailability, Terminal, Vessel

PST = timezone(timedelta(hours=-8))


def _make_sailing(**kwargs):
    defaults = dict(
        depart_time=datetime(2026, 2, 12, 6, 15, tzinfo=PST),
        arrive_time=datetime(2026, 2, 12, 7, 10, tzinfo=PST),
        vessel="Samish",
        vessel_id=69,
    )
    defaults.update(kwargs)
    return Sailing(**defaults)


def _make_vessel(**kwargs):
    defaults = dict(
        name="Samish",
        vessel_id=69,
        lat=48.5074,
        lon=-122.67691,
        speed=12.5,
        heading=207,
        in_service=True,
        at_dock=False,
        departing_terminal="Anacortes",
        arriving_terminal="Lopez Island",
        route="ana-sj",
    )
    defaults.update(kwargs)
    return Vessel(**defaults)


def _make_space(**kwargs):
    defaults = dict(
        terminal="Anacortes",
        destination="Lopez Island",
        departure=datetime(2026, 2, 12, 6, 15, tzinfo=PST),
        vessel="Samish",
        reservable_space=85,
        reservable_color="#00FF00",
        driveup_space=40,
        driveup_color="#00FF00",
        max_space=139,
        status_text="Space Available",
    )
    defaults.update(kwargs)
    return SpaceAvailability(**defaults)


class TestFormatScheduleTable:
    def test_contains_vessel_name(self):
        sailings = [_make_sailing()]
        output = format_schedule_table(sailings)
        assert "Samish" in output

    def test_contains_time(self):
        sailings = [_make_sailing()]
        output = format_schedule_table(sailings)
        assert "6:15 AM" in output

    def test_multiple_sailings(self):
        sailings = [
            _make_sailing(),
            _make_sailing(
                depart_time=datetime(2026, 2, 12, 10, 5, tzinfo=PST),
                arrive_time=datetime(2026, 2, 12, 11, 0, tzinfo=PST),
                vessel="Yakima",
                vessel_id=38,
            ),
        ]
        output = format_schedule_table(sailings)
        assert "Samish" in output
        assert "Yakima" in output


class TestFormatVesselStatus:
    def test_contains_vessel_name(self):
        vessel = _make_vessel()
        output = format_vessel_status([vessel])
        assert "Samish" in output

    def test_shows_at_dock(self):
        vessel = _make_vessel(at_dock=True, speed=0)
        output = format_vessel_status([vessel])
        assert "dock" in output.lower() or "Dock" in output

    def test_shows_speed(self):
        vessel = _make_vessel(speed=12.5)
        output = format_vessel_status([vessel])
        assert "12.5" in output

    def test_in_transit_shows_eta(self):
        vessel = _make_vessel(
            at_dock=False,
            eta=datetime(2026, 2, 12, 7, 30, tzinfo=PST),
        )
        output = format_vessel_status([vessel])
        assert "7:30 AM" in output

    def test_in_transit_late_shows_delay(self):
        vessel = _make_vessel(
            at_dock=False,
            scheduled_departure=datetime(2026, 2, 12, 6, 0, tzinfo=PST),
            left_dock=datetime(2026, 2, 12, 6, 5, tzinfo=PST),
        )
        output = format_vessel_status([vessel])
        assert "5 min late" in output

    def test_in_transit_on_time(self):
        vessel = _make_vessel(
            at_dock=False,
            scheduled_departure=datetime(2026, 2, 12, 6, 0, tzinfo=PST),
            left_dock=datetime(2026, 2, 12, 6, 0, tzinfo=PST),
        )
        output = format_vessel_status([vessel])
        assert "On Time" in output

    def test_at_dock_future_departure_on_time(self):
        future = datetime(2099, 12, 31, 23, 59, tzinfo=PST)
        vessel = _make_vessel(
            at_dock=True,
            speed=0,
            scheduled_departure=future,
        )
        output = format_vessel_status([vessel])
        assert "On Time" in output


class TestFormatSpaceTable:
    def test_contains_destination(self):
        spaces = [_make_space()]
        output = format_space_table(spaces)
        assert "Lopez" in output

    def test_contains_space_count(self):
        spaces = [_make_space()]
        output = format_space_table(spaces)
        assert "85" in output

    def test_contains_color_indicator(self):
        spaces = [_make_space()]
        output = format_space_table(spaces)
        # Should have a green indicator
        assert "🟢" in output or "green" in output.lower()


class TestFormatTerminalList:
    def test_contains_terminal_names(self):
        terminals = [
            Terminal(terminal_id=1, description="Anacortes"),
            Terminal(terminal_id=13, description="Lopez Island"),
        ]
        output = format_terminal_list(terminals)
        assert "Anacortes" in output
        assert "Lopez Island" in output


class TestColorIndicator:
    def test_green(self):
        assert color_indicator("#00FF00") == "🟢"

    def test_red(self):
        assert color_indicator("#FF0000") == "🔴"

    def test_yellow(self):
        assert color_indicator("#FFFF00") == "🟡"

    def test_unknown(self):
        result = color_indicator("#ABCDEF")
        assert isinstance(result, str)


class TestEmptyMessage:
    def test_schedule(self):
        output = format_empty_message("schedule")
        assert "No" in output and "found" in output.lower()

    def test_space(self):
        output = format_empty_message("space")
        assert "No" in output
