import json
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest
from click.testing import CliRunner

from wsdot_ferry.cli import cli, resolve_date
from wsdot_ferry.models import Sailing, SpaceAvailability, Terminal, Vessel

PST = timezone(timedelta(hours=-8))
FIXTURES_DIR = Path(__file__).parent / "fixtures"


@pytest.fixture
def runner():
    return CliRunner()


@pytest.fixture
def mock_client():
    with patch("wsdot_ferry.cli.WSDOTClient") as MockClient:
        instance = MagicMock()
        MockClient.return_value = instance
        yield instance


def _sample_sailings():
    return [
        Sailing(
            depart_time=datetime(2026, 2, 12, 6, 15, tzinfo=PST),
            arrive_time=datetime(2026, 2, 12, 7, 10, tzinfo=PST),
            vessel="Samish",
            vessel_id=69,
        ),
    ]


def _sample_vessels():
    return [
        Vessel(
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
        ),
    ]


def _sample_spaces():
    return [
        SpaceAvailability(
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
        ),
    ]


def _sample_terminals():
    return [
        Terminal(terminal_id=1, description="Anacortes"),
        Terminal(terminal_id=13, description="Lopez Island"),
    ]


class TestScheduleCommand:
    def test_default_today(self, runner, mock_client):
        mock_client.get_schedule.return_value = _sample_sailings()
        result = runner.invoke(cli, ["schedule", "anacortes", "lopez"], env={"WSDOT_API_KEY": "test"})
        assert result.exit_code == 0
        assert "Samish" in result.output
        # Should use today's date
        call_args = mock_client.get_schedule.call_args
        assert call_args[1]["departing_id"] == 1
        assert call_args[1]["arriving_id"] == 13

    def test_with_date(self, runner, mock_client):
        mock_client.get_schedule.return_value = _sample_sailings()
        result = runner.invoke(
            cli, ["schedule", "anacortes", "lopez", "--date", "2026-02-12"],
            env={"WSDOT_API_KEY": "test"},
        )
        assert result.exit_code == 0
        call_args = mock_client.get_schedule.call_args
        assert call_args[0][0] == "2026-02-12"

    def test_relative_date_tomorrow(self, runner, mock_client):
        mock_client.get_schedule.return_value = _sample_sailings()
        result = runner.invoke(
            cli, ["schedule", "anacortes", "lopez", "--date", "tomorrow"],
            env={"WSDOT_API_KEY": "test"},
        )
        assert result.exit_code == 0
        tomorrow = (date.today() + timedelta(days=1)).isoformat()
        call_args = mock_client.get_schedule.call_args
        assert call_args[0][0] == tomorrow

    def test_empty_schedule(self, runner, mock_client):
        mock_client.get_schedule.return_value = []
        result = runner.invoke(cli, ["schedule", "anacortes", "lopez"], env={"WSDOT_API_KEY": "test"})
        assert result.exit_code == 0
        assert "No" in result.output

    def test_unknown_terminal(self, runner, mock_client):
        result = runner.invoke(cli, ["schedule", "narnia", "lopez"], env={"WSDOT_API_KEY": "test"})
        assert result.exit_code != 0 or "Unknown terminal" in result.output


class TestVesselsCommand:
    def test_all_vessels(self, runner, mock_client):
        mock_client.get_vessels.return_value = _sample_vessels()
        result = runner.invoke(cli, ["vessels"], env={"WSDOT_API_KEY": "test"})
        assert result.exit_code == 0
        assert "Samish" in result.output

    def test_filtered_vessel(self, runner, mock_client):
        mock_client.get_vessels.return_value = _sample_vessels()
        result = runner.invoke(cli, ["vessels", "--vessel", "samish"], env={"WSDOT_API_KEY": "test"})
        assert result.exit_code == 0
        assert "Samish" in result.output


class TestSpaceCommand:
    def test_basic(self, runner, mock_client):
        mock_client.get_space.return_value = _sample_spaces()
        result = runner.invoke(cli, ["space", "anacortes", "lopez"], env={"WSDOT_API_KEY": "test"})
        assert result.exit_code == 0
        assert "Lopez" in result.output

    def test_empty(self, runner, mock_client):
        mock_client.get_space.return_value = []
        result = runner.invoke(cli, ["space", "anacortes", "lopez"], env={"WSDOT_API_KEY": "test"})
        assert result.exit_code == 0
        assert "No" in result.output


class TestTerminalsCommand:
    def test_list(self, runner, mock_client):
        mock_client.get_terminals.return_value = _sample_terminals()
        result = runner.invoke(cli, ["terminals"], env={"WSDOT_API_KEY": "test"})
        assert result.exit_code == 0
        assert "Anacortes" in result.output


class TestResolveDate:
    def test_iso_date(self):
        assert resolve_date("2026-02-12") == "2026-02-12"

    def test_today(self):
        assert resolve_date("today") == date.today().isoformat()

    def test_tomorrow(self):
        expected = (date.today() + timedelta(days=1)).isoformat()
        assert resolve_date("tomorrow") == expected

    def test_weekday_name(self):
        result = resolve_date("thursday")
        result_date = date.fromisoformat(result)
        assert result_date.weekday() == 3  # Thursday
        assert result_date > date.today()

    def test_default_none_is_today(self):
        assert resolve_date(None) == date.today().isoformat()

    def test_invalid_date(self):
        import click
        with pytest.raises(click.BadParameter):
            resolve_date("not-a-date")


class TestMissingAPIKey:
    def test_helpful_error(self, runner):
        with patch("wsdot_ferry.cli.WSDOTClient") as MockClient:
            from wsdot_ferry.client import WSDOTAPIError
            MockClient.side_effect = WSDOTAPIError("No API key provided. Set WSDOT_API_KEY")
            result = runner.invoke(cli, ["schedule", "anacortes", "lopez"], env={})
            assert result.exit_code != 0 or "WSDOT_API_KEY" in result.output
