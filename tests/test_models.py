from datetime import datetime, timedelta, timezone

from wsdot_ferry.models import Sailing, SpaceAvailability, Terminal, Vessel


class TestSailing:
    def test_creation(self):
        s = Sailing(
            depart_time=datetime(2026, 2, 12, 6, 15, tzinfo=timezone(timedelta(hours=-8))),
            arrive_time=datetime(2026, 2, 12, 7, 10, tzinfo=timezone(timedelta(hours=-8))),
            vessel="Samish",
            vessel_id=69,
            annotations=["Holiday schedule"],
        )
        assert s.vessel == "Samish"
        assert s.vessel_id == 69
        assert s.annotations == ["Holiday schedule"]

    def test_duration(self):
        s = Sailing(
            depart_time=datetime(2026, 2, 12, 6, 15),
            arrive_time=datetime(2026, 2, 12, 7, 10),
            vessel="Samish",
            vessel_id=69,
        )
        assert s.duration == timedelta(minutes=55)

    def test_annotations_default_none(self):
        s = Sailing(
            depart_time=datetime(2026, 2, 12, 6, 15),
            arrive_time=datetime(2026, 2, 12, 7, 10),
            vessel="Samish",
            vessel_id=69,
        )
        assert s.annotations is None


class TestVessel:
    def test_creation(self):
        v = Vessel(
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
        assert v.name == "Samish"
        assert v.lat == 48.5074
        assert v.in_service is True
        assert v.route == "ana-sj"

    def test_vessel_at_dock(self):
        v = Vessel(
            name="Yakima",
            vessel_id=38,
            lat=48.50751,
            lon=-122.677282,
            speed=0,
            heading=204,
            in_service=True,
            at_dock=True,
            departing_terminal="Anacortes",
            arriving_terminal=None,
            route="ana-sj",
        )
        assert v.at_dock is True
        assert v.arriving_terminal is None


class TestSpaceAvailability:
    def test_creation(self):
        sp = SpaceAvailability(
            terminal="Anacortes",
            destination="Lopez Island",
            departure=datetime(2026, 2, 12, 6, 15),
            vessel="Samish",
            reservable_space=85,
            reservable_color="#00FF00",
            driveup_space=40,
            driveup_color="#00FF00",
            max_space=139,
            status_text="Space Available",
        )
        assert sp.reservable_space == 85
        assert sp.driveup_color == "#00FF00"
        assert sp.is_cancelled is False

    def test_cancelled(self):
        sp = SpaceAvailability(
            terminal="Anacortes",
            destination="Lopez Island",
            departure=datetime(2026, 2, 12, 6, 15),
            vessel="Samish",
            reservable_space=0,
            reservable_color="#FF0000",
            driveup_space=0,
            driveup_color="#FF0000",
            max_space=139,
            status_text="Cancelled",
            is_cancelled=True,
        )
        assert sp.is_cancelled is True


class TestTerminal:
    def test_creation(self):
        t = Terminal(terminal_id=1, description="Anacortes")
        assert t.terminal_id == 1
        assert t.description == "Anacortes"
