import datetime as dt
import io
import pathlib
import uuid

import click
import pytest


def test_defaults_sorted_indent_2(capsys):
    click.echo_json({"b": 1, "a": [1, 2]})
    assert capsys.readouterr().out == '{\n  "a": [\n    1,\n    2\n  ],\n  "b": 1\n}\n'


def test_indent_none_is_compact(capsys):
    click.echo_json({"b": 1, "a": [1, 2]}, indent=None)
    assert capsys.readouterr().out == '{"a":[1,2],"b":1}\n'


def test_sort_keys_false_keeps_order(capsys):
    click.echo_json({"b": 1, "a": 2}, indent=None, sort_keys=False)
    assert capsys.readouterr().out == '{"b":1,"a":2}\n'


def test_custom_indent(capsys):
    click.echo_json({"a": 1}, indent=4)
    assert capsys.readouterr().out == '{\n    "a": 1\n}\n'


def test_unicode_is_not_escaped(capsys):
    click.echo_json({"name": "café ☕"}, indent=None)
    assert capsys.readouterr().out == '{"name":"café ☕"}\n'


def test_dates_paths_uuids(capsys):
    uid = uuid.UUID("12345678-1234-5678-1234-567812345678")
    click.echo_json(
        {
            "dt": dt.datetime(2026, 1, 2, 3, 4, 5),
            "d": dt.date(2026, 1, 2),
            "t": dt.time(3, 4, 5),
            "p": pathlib.PurePosixPath("/tmp/x"),
            "u": uid,
        },
        indent=None,
    )
    assert capsys.readouterr().out == (
        '{"d":"2026-01-02","dt":"2026-01-02T03:04:05","p":"/tmp/x",'
        '"t":"03:04:05","u":"12345678-1234-5678-1234-567812345678"}\n'
    )


def test_sets_become_sorted_lists(capsys):
    click.echo_json({"s": {3, 1, 2}, "f": frozenset({"b", "a"})}, indent=None)
    assert capsys.readouterr().out == '{"f":["a","b"],"s":[1,2,3]}\n'


def test_nested_unsupported_values_in_containers(capsys):
    click.echo_json([{"when": dt.date(2026, 1, 1)}], indent=None)
    assert capsys.readouterr().out == '[{"when":"2026-01-01"}]\n'


def test_unsupported_object_raises_and_prints_nothing(capsys):
    with pytest.raises(TypeError):
        click.echo_json({"x": object()})
    assert capsys.readouterr().out == ""


def test_err_goes_to_stderr(capsys):
    click.echo_json({"a": 1}, indent=None, err=True)
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err == '{"a":1}\n'


def test_file_argument():
    buffer = io.StringIO()
    click.echo_json([1, 2], indent=None, file=buffer)
    assert buffer.getvalue() == "[1,2]\n"


def test_options_are_keyword_only():
    with pytest.raises(TypeError):
        click.echo_json({}, 2)
