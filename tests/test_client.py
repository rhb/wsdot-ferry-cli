import json
import os
from pathlib import Path
from unittest.mock import patch

import pytest
import responses

from wsdot_ferry.client import WSDOTAPIError, WSDOTClient

FIXTURES_DIR = Path(__file__).parent / "fixtures"


def load_fixture(name: str):
    with open(FIXTURES_DIR / name) as f:
        return json.load(f)


@pytest.fixture
def client():
    return WSDOTClient(api_key="test-key-123")


class TestClientInit:
    def test_api_key_from_arg(self):
        c = WSDOTClient(api_key="my-key")
        assert c.api_key == "my-key"

    def test_api_key_from_env(self):
        with patch.dict(os.environ, {"WSDOT_API_KEY": "env-key-456"}):
            c = WSDOTClient()
            assert c.api_key == "env-key-456"

    def test_api_key_missing(self):
        with patch.dict(os.environ, {}, clear=True):
            with pytest.raises(WSDOTAPIError, match="WSDOT_API_KEY"):
                WSDOTClient()


class TestGetSchedule:
    @responses.activate
    def test_success(self, client):
        fixture = load_fixture("schedule.json")
        responses.add(
            responses.GET,
            "https://www.wsdot.wa.gov/Ferries/API/Schedule/rest/schedule/2026-02-12/1/13",
            json=fixture,
            status=200,
        )
        sailings = client.get_schedule("2026-02-12", departing_id=1, arriving_id=13)
        assert len(sailings) > 0
        assert sailings[0].vessel == "Samish"

    @responses.activate
    def test_no_sailings(self, client):
        responses.add(
            responses.GET,
            "https://www.wsdot.wa.gov/Ferries/API/Schedule/rest/schedule/2026-02-12/1/13",
            json={"TerminalCombos": []},
            status=200,
        )
        sailings = client.get_schedule("2026-02-12", departing_id=1, arriving_id=13)
        assert sailings == []

    @responses.activate
    def test_http_error(self, client):
        responses.add(
            responses.GET,
            "https://www.wsdot.wa.gov/Ferries/API/Schedule/rest/schedule/2026-02-12/1/13",
            json={"error": "Internal Server Error"},
            status=500,
        )
        with pytest.raises(WSDOTAPIError, match="500"):
            client.get_schedule("2026-02-12", departing_id=1, arriving_id=13)

    @responses.activate
    def test_timeout(self, client):
        responses.add(
            responses.GET,
            "https://www.wsdot.wa.gov/Ferries/API/Schedule/rest/schedule/2026-02-12/1/13",
            body=ConnectionError("Connection timed out"),
        )
        with pytest.raises(WSDOTAPIError):
            client.get_schedule("2026-02-12", departing_id=1, arriving_id=13)


class TestGetVessels:
    @responses.activate
    def test_success(self, client):
        fixture = load_fixture("vessels.json")
        responses.add(
            responses.GET,
            "https://www.wsdot.wa.gov/Ferries/API/Vessels/rest/vessellocations",
            json=fixture,
            status=200,
        )
        vessels = client.get_vessels()
        assert len(vessels) > 0

    @responses.activate
    def test_filter_sji(self, client):
        fixture = load_fixture("vessels.json")
        responses.add(
            responses.GET,
            "https://www.wsdot.wa.gov/Ferries/API/Vessels/rest/vessellocations",
            json=fixture,
            status=200,
        )
        vessels = client.get_vessels(sji_only=True)
        for v in vessels:
            assert v.route is not None
            assert v.route.startswith("ana-sj")


class TestGetSpace:
    @responses.activate
    def test_success(self, client):
        fixture = load_fixture("space.json")
        responses.add(
            responses.GET,
            "https://www.wsdot.wa.gov/Ferries/API/Terminals/rest/terminalsailingspace",
            json=fixture,
            status=200,
        )
        spaces = client.get_space()
        assert len(spaces) > 0
        assert spaces[0].terminal == "Anacortes"

    @responses.activate
    def test_filter_by_terminal(self, client):
        fixture = load_fixture("space.json")
        responses.add(
            responses.GET,
            "https://www.wsdot.wa.gov/Ferries/API/Terminals/rest/terminalsailingspace",
            json=fixture,
            status=200,
        )
        spaces = client.get_space(terminal_id=1)
        assert all(s.terminal_id == 1 for s in spaces)

    @responses.activate
    def test_filter_by_arriving(self, client):
        fixture = load_fixture("space.json")
        responses.add(
            responses.GET,
            "https://www.wsdot.wa.gov/Ferries/API/Terminals/rest/terminalsailingspace",
            json=fixture,
            status=200,
        )
        # ArrivalTerminalIDs [10] = Friday Harbor, only 1 departure has it
        spaces = client.get_space(arriving_id=10)
        assert len(spaces) == 1
        assert 10 in spaces[0].arrival_terminal_ids

    @responses.activate
    def test_empty(self, client):
        responses.add(
            responses.GET,
            "https://www.wsdot.wa.gov/Ferries/API/Terminals/rest/terminalsailingspace",
            json=[],
            status=200,
        )
        spaces = client.get_space()
        assert spaces == []


class TestGetTerminals:
    @responses.activate
    def test_success(self, client):
        fixture = load_fixture("terminals.json")
        responses.add(
            responses.GET,
            "https://www.wsdot.wa.gov/Ferries/API/Schedule/rest/terminals/2026-02-12",
            json=fixture,
            status=200,
        )
        terminals = client.get_terminals("2026-02-12")
        assert len(terminals) > 0
        names = [t.description for t in terminals]
        assert "Anacortes" in names
