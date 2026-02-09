import json
from pathlib import Path

import pytest

FIXTURES_DIR = Path(__file__).parent / "fixtures"


@pytest.fixture
def fixture_dir():
    return FIXTURES_DIR


def load_fixture(name: str) -> dict | list:
    with open(FIXTURES_DIR / name) as f:
        return json.load(f)


@pytest.fixture
def schedule_fixture():
    return load_fixture("schedule.json")


@pytest.fixture
def vessels_fixture():
    return load_fixture("vessels.json")


@pytest.fixture
def space_fixture():
    return load_fixture("space.json")


@pytest.fixture
def terminals_fixture():
    return load_fixture("terminals.json")
