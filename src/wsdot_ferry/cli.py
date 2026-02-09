import sys
from datetime import date, timedelta

import click

from wsdot_ferry.client import WSDOTAPIError, WSDOTClient
from wsdot_ferry.formatters import (
    format_empty_message,
    format_schedule_table,
    format_space_table,
    format_terminal_list,
    format_vessel_status,
)
from wsdot_ferry.parsers import resolve_terminal_name


def resolve_date(value: str | None) -> str:
    """Resolve a date string to ISO format. Supports 'today', 'tomorrow', weekday names, ISO dates."""
    if value is None:
        return date.today().isoformat()

    lower = value.lower().strip()
    if lower == "today":
        return date.today().isoformat()
    if lower == "tomorrow":
        return (date.today() + timedelta(days=1)).isoformat()

    # Try weekday name
    weekdays = {
        "monday": 0, "tuesday": 1, "wednesday": 2, "thursday": 3,
        "friday": 4, "saturday": 5, "sunday": 6,
    }
    if lower in weekdays:
        today = date.today()
        target = weekdays[lower]
        days_ahead = target - today.weekday()
        if days_ahead <= 0:
            days_ahead += 7
        return (today + timedelta(days=days_ahead)).isoformat()

    # Try ISO date
    try:
        return date.fromisoformat(value).isoformat()
    except ValueError:
        raise click.BadParameter(f"Cannot parse date: '{value}'. Use YYYY-MM-DD, 'today', 'tomorrow', or a weekday name.")


def _make_client() -> WSDOTClient:
    try:
        return WSDOTClient()
    except WSDOTAPIError as e:
        click.echo(f"Error: {e}", err=True)
        sys.exit(1)


@click.group()
def cli():
    """WSDOT Ferry schedule and status tool."""
    pass


@cli.command()
@click.argument("departing")
@click.argument("arriving")
@click.option("--date", "-d", "date_str", default=None, help="Date (YYYY-MM-DD, today, tomorrow, weekday)")
@click.option("--route", "-r", "route_id", type=int, default=None, help="Route ID for full route schedule")
def schedule(departing, arriving, date_str, route_id):
    """Show ferry schedule between terminals."""
    try:
        dep_id = resolve_terminal_name(departing)
        arr_id = resolve_terminal_name(arriving)
    except ValueError as e:
        click.echo(f"Error: {e}", err=True)
        sys.exit(1)

    try:
        resolved_date = resolve_date(date_str)
    except click.BadParameter as e:
        click.echo(f"Error: {e}", err=True)
        sys.exit(1)

    client = _make_client()
    try:
        sailings = client.get_schedule(resolved_date, departing_id=dep_id, arriving_id=arr_id)
    except WSDOTAPIError as e:
        click.echo(f"Error: {e}", err=True)
        sys.exit(1)

    if not sailings:
        click.echo(format_empty_message("schedule"))
    else:
        click.echo(format_schedule_table(sailings))


@cli.command()
@click.option("--vessel", "-v", "vessel_name", default=None, help="Filter to specific vessel")
def vessels(vessel_name):
    """Show vessel locations (San Juan Islands)."""
    client = _make_client()
    try:
        vessel_list = client.get_vessels(sji_only=True)
    except WSDOTAPIError as e:
        click.echo(f"Error: {e}", err=True)
        sys.exit(1)

    if vessel_name:
        vessel_list = [v for v in vessel_list if v.name.lower() == vessel_name.lower()]

    if not vessel_list:
        click.echo(format_empty_message("vessels"))
    else:
        click.echo(format_vessel_status(vessel_list))


@cli.command()
@click.argument("departing")
@click.argument("arriving")
def space(departing, arriving):
    """Show space availability for upcoming sailings."""
    try:
        dep_id = resolve_terminal_name(departing)
        arr_id = resolve_terminal_name(arriving)
    except ValueError as e:
        click.echo(f"Error: {e}", err=True)
        sys.exit(1)

    client = _make_client()
    try:
        spaces = client.get_space(terminal_id=dep_id, arriving_id=arr_id)
    except WSDOTAPIError as e:
        click.echo(f"Error: {e}", err=True)
        sys.exit(1)

    if not spaces:
        click.echo(format_empty_message("space"))
    else:
        click.echo(format_space_table(spaces))


@cli.command()
@click.option("--date", "-d", "date_str", default=None, help="Date (YYYY-MM-DD)")
def terminals(date_str):
    """List all ferry terminals."""
    resolved_date = resolve_date(date_str)
    client = _make_client()
    try:
        terminal_list = client.get_terminals(resolved_date)
    except WSDOTAPIError as e:
        click.echo(f"Error: {e}", err=True)
        sys.exit(1)

    if not terminal_list:
        click.echo(format_empty_message("terminals"))
    else:
        click.echo(format_terminal_list(terminal_list))


@cli.command()
def routes():
    """List known routes (static)."""
    known_routes = [
        ("9", "Anacortes / San Juan Islands"),
        ("1", "Seattle / Bainbridge Island"),
        ("3", "Seattle / Bremerton"),
        ("6", "Edmonds / Kingston"),
        ("7", "Fauntleroy / Vashon / Southworth"),
        ("8", "Mukilteo / Clinton"),
        ("10", "Point Defiance / Tahlequah"),
        ("13", "Coupeville / Port Townsend"),
    ]
    from rich.table import Table
    from wsdot_ferry.formatters import _render

    table = Table(title="WSF Routes")
    table.add_column("Route ID", style="dim")
    table.add_column("Description", style="green")
    for rid, desc in known_routes:
        table.add_row(rid, desc)
    click.echo(_render(table))
