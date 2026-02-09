import os

import requests

from wsdot_ferry.models import Sailing, SpaceAvailability, Terminal, Vessel
from wsdot_ferry.parsers import (
    parse_schedule_response,
    parse_space_response,
    parse_terminal_response,
    parse_vessel_response,
)

BASE_URL = "https://www.wsdot.wa.gov/Ferries/API"
TIMEOUT = 15


class WSDOTAPIError(Exception):
    pass


class WSDOTClient:
    def __init__(self, api_key: str | None = None):
        self.api_key = api_key or os.environ.get("WSDOT_API_KEY")
        if not self.api_key:
            raise WSDOTAPIError(
                "No API key provided. Set WSDOT_API_KEY environment variable "
                "or pass api_key to WSDOTClient."
            )

    def _get(self, url: str) -> dict | list:
        sep = "&" if "?" in url else "?"
        full_url = f"{url}{sep}apiaccesscode={self.api_key}"
        try:
            resp = requests.get(full_url, timeout=TIMEOUT)
        except (requests.ConnectionError, requests.Timeout, ConnectionError) as e:
            raise WSDOTAPIError(f"Connection error: {e}") from e
        if resp.status_code != 200:
            raise WSDOTAPIError(
                f"API returned {resp.status_code}: {resp.text[:200]}"
            )
        return resp.json()

    def get_schedule(
        self, date: str, departing_id: int, arriving_id: int
    ) -> list[Sailing]:
        url = f"{BASE_URL}/Schedule/rest/schedule/{date}/{departing_id}/{arriving_id}"
        data = self._get(url)
        return parse_schedule_response(data)

    def get_vessels(self, sji_only: bool = False) -> list[Vessel]:
        url = f"{BASE_URL}/Vessels/rest/vessellocations"
        data = self._get(url)
        vessels = parse_vessel_response(data)
        if sji_only:
            vessels = [v for v in vessels if v.route and v.route.startswith("ana-sj")]
        return vessels

    def get_space(
        self, terminal_id: int | None = None, arriving_id: int | None = None
    ) -> list[SpaceAvailability]:
        url = f"{BASE_URL}/Terminals/rest/terminalsailingspace"
        data = self._get(url)
        spaces = parse_space_response(data)
        if terminal_id is not None:
            spaces = [s for s in spaces if s.terminal_id == terminal_id]
        if arriving_id is not None:
            spaces = [
                s for s in spaces
                if s.arrival_terminal_ids and arriving_id in s.arrival_terminal_ids
            ]
        return spaces

    def get_terminals(self, date: str) -> list[Terminal]:
        url = f"{BASE_URL}/Schedule/rest/terminals/{date}"
        data = self._get(url)
        return parse_terminal_response(data)
