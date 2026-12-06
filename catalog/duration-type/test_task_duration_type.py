import datetime as dt

import click
import pytest
from click.testing import CliRunner

D = dt.timedelta


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("90s", D(seconds=90)),
        ("1h30m", D(hours=1, minutes=30)),
        ("2d", D(days=2)),
        ("1w", D(weeks=1)),
        ("250ms", D(milliseconds=250)),
        ("1.5h", D(hours=1, minutes=30)),
        ("1d12h30m15s", D(days=1, hours=12, minutes=30, seconds=15)),
        ("  45M ", D(minutes=45)),
        ("0s", D(0)),
        ("1m30s", D(minutes=1, seconds=30)),
        ("30s30s", D(minutes=1)),
    ],
)
def test_convert_valid(text, expected):
    assert click.DURATION.convert(text, None, None) == expected


@pytest.mark.parametrize(
    "text",
    ["", "   ", "abc", "10", "h", "1x", "1h 30m", "-5s", "1h-5m", "1.s", "1.5.5h", "s1"],
)
def test_convert_invalid(text):
    with pytest.raises(click.BadParameter):
        click.DURATION.convert(text, None, None)


def test_timedelta_passthrough():
    value = D(seconds=5)
    assert click.DURATION.convert(value, None, None) is value


def test_name_and_repr():
    assert click.DURATION.name == "duration"
    assert repr(click.DURATION) == "DURATION"


def make_cli():
    @click.command()
    @click.option("--timeout", type=click.DURATION, default="30s")
    def cli(timeout):
        click.echo(f"{type(timeout).__name__}:{timeout.total_seconds()}")

    return cli


def test_option_value():
    result = CliRunner().invoke(make_cli(), ["--timeout", "1h30m"])
    assert result.exit_code == 0
    assert result.output.strip() == "timedelta:5400.0"


def test_option_default_is_converted():
    result = CliRunner().invoke(make_cli(), [])
    assert result.exit_code == 0
    assert result.output.strip() == "timedelta:30.0"


def test_option_invalid_value_is_usage_error():
    result = CliRunner().invoke(make_cli(), ["--timeout", "soon"])
    assert result.exit_code == 2
    assert "is not a valid duration" in result.output
    assert "'soon'" in result.output
