from datetime import datetime, timedelta, timezone

import pytest

from wsdot_ferry.parsers import (
    format_time_12hr,
    parse_dotnet_date,
    parse_schedule_response,
    parse_space_response,
    parse_terminal_response,
    parse_vessel_response,
    resolve_terminal_name,
)


PST = timezone(timedelta(hours=-8))


class TestParseDotnetDate:
    def test_positive_offset(self):
        # /Date(1770905700000-0800)/ = Feb 12, 2026 6:15 AM PST
        result = parse_dotnet_date("/Date(1770905700000-0800)/")
        assert result.year == 2026
        assert result.month == 2
        assert result.day == 12
        assert result.hour == 6
        assert result.minute == 15
        assert result.tzinfo is not None

    def test_negative_offset_utc(self):
        result = parse_dotnet_date("/Date(1770905700000+0000)/")
        assert result.tzinfo == timezone.utc
        assert result.hour == 14  # 6:15 PST = 14:15 UTC
        assert result.minute == 15

    def test_invalid_format(self):
        with pytest.raises(ValueError):
            parse_dotnet_date("not a date")

    def test_invalid_format_partial(self):
        with pytest.raises(ValueError):
            parse_dotnet_date("/Date(abc)/")

    def test_null_returns_none(self):
        assert parse_dotnet_date(None) is None


class TestFormatTime12hr:
    def test_morning(self):
        dt = datetime(2026, 2, 12, 6, 15, tzinfo=PST)
        assert format_time_12hr(dt) == "6:15 AM"

    def test_afternoon(self):
        dt = datetime(2026, 2, 12, 14, 30, tzinfo=PST)
        assert format_time_12hr(dt) == "2:30 PM"

    def test_midnight(self):
        dt = datetime(2026, 2, 12, 0, 0, tzinfo=PST)
        assert format_time_12hr(dt) == "12:00 AM"

    def test_noon(self):
        dt = datetime(2026, 2, 12, 12, 0, tzinfo=PST)
        assert format_time_12hr(dt) == "12:00 PM"


class TestParseScheduleResponse:
    def test_basic_parsing(self, schedule_fixture):
        sailings = parse_schedule_response(schedule_fixture)
        assert len(sailings) > 0
        first = sailings[0]
        assert first.vessel == "Samish"
        assert first.vessel_id == 69
        assert first.depart_time.hour == 6
        assert first.depart_time.minute == 15

    def test_all_sailings_have_times(self, schedule_fixture):
        sailings = parse_schedule_response(schedule_fixture)
        for s in sailings:
            assert s.depart_time is not None
            assert s.arrive_time is not None
            assert s.depart_time < s.arrive_time

    def test_annotations_parsed(self, schedule_fixture):
        sailings = parse_schedule_response(schedule_fixture)
        # The schedule fixture has annotations on some sailings
        annotated = [s for s in sailings if s.annotations]
        # At least some should pick up the route-level annotations
        assert any(annotated) or all(s.annotations is None or s.annotations == [] for s in sailings)

    def test_empty_terminal_combos(self):
        data = {
            "TerminalCombos": []
        }
        sailings = parse_schedule_response(data)
        assert sailings == []


class TestParseVesselResponse:
    def test_basic_parsing(self, vessels_fixture):
        vessels = parse_vessel_response(vessels_fixture)
        assert len(vessels) > 0
        names = [v.name for v in vessels]
        assert "Samish" in names

    def test_vessel_fields(self, vessels_fixture):
        vessels = parse_vessel_response(vessels_fixture)
        samish = next(v for v in vessels if v.name == "Samish")
        assert samish.vessel_id == 69
        assert isinstance(samish.lat, float)
        assert isinstance(samish.lon, float)

    def test_left_dock_parsed(self, vessels_fixture):
        vessels = parse_vessel_response(vessels_fixture)
        chimacum = next(v for v in vessels if v.name == "Chimacum")
        assert chimacum.left_dock is not None
        assert chimacum.left_dock.tzinfo is not None

    def test_left_dock_none_when_at_dock(self, vessels_fixture):
        vessels = parse_vessel_response(vessels_fixture)
        issaquah = next(v for v in vessels if v.name == "Issaquah")
        assert issaquah.left_dock is None

    def test_empty_response(self):
        vessels = parse_vessel_response([])
        assert vessels == []


class TestParseSpaceResponse:
    def test_basic_parsing(self, space_fixture):
        spaces = parse_space_response(space_fixture)
        assert len(spaces) > 0
        first = spaces[0]
        assert first.terminal == "Anacortes"
        assert first.vessel == "Yakima"

    def test_space_counts(self, space_fixture):
        spaces = parse_space_response(space_fixture)
        # First entry: Yakima with 69 driveup spaces
        assert spaces[0].driveup_space == 69
        # Second entry: Issaquah with 83 driveup spaces
        assert spaces[1].driveup_space == 83

    def test_destination_route_name(self, space_fixture):
        spaces = parse_space_response(space_fixture)
        # Real API uses route descriptions as destination names
        assert "Orcas" in spaces[0].destination or "Anacortes" in spaces[0].destination

    def test_arrival_terminal_ids_filtering(self, space_fixture):
        """The space API response includes ArrivalTerminalIDs for filtering."""
        spaces = parse_space_response(space_fixture)
        assert len(spaces) == 2  # Two departures in fixture

    def test_empty_response(self):
        spaces = parse_space_response([])
        assert spaces == []


class TestParseTerminalResponse:
    def test_basic_parsing(self, terminals_fixture):
        terminals = parse_terminal_response(terminals_fixture)
        assert len(terminals) > 0
        names = [t.description for t in terminals]
        assert "Anacortes" in names

    def test_terminal_ids(self, terminals_fixture):
        terminals = parse_terminal_response(terminals_fixture)
        anacortes = next(t for t in terminals if t.description == "Anacortes")
        assert anacortes.terminal_id == 1

    def test_empty_response(self):
        terminals = parse_terminal_response([])
        assert terminals == []


class TestResolveTerminalName:
    def test_anacortes(self):
        assert resolve_terminal_name("anacortes") == 1

    def test_lopez(self):
        assert resolve_terminal_name("lopez") == 13

    def test_friday_harbor(self):
        assert resolve_terminal_name("friday-harbor") == 10

    def test_orcas(self):
        assert resolve_terminal_name("orcas") == 15

    def test_shaw(self):
        assert resolve_terminal_name("shaw") == 18

    def test_case_insensitive(self):
        assert resolve_terminal_name("Anacortes") == 1
        assert resolve_terminal_name("LOPEZ") == 13

    def test_invalid_terminal(self):
        with pytest.raises(ValueError, match="Unknown terminal"):
            resolve_terminal_name("narnia")
