import click
import pytest
from click.testing import CliRunner


def make_cli(**group_kwargs):
    @click.group(default_command="status", **group_kwargs)
    @click.option("--verbose", is_flag=True)
    @click.pass_context
    def cli(ctx, verbose):
        click.echo(f"group verbose={verbose} sub={ctx.invoked_subcommand}")

    @cli.command()
    def status():
        click.echo("status!")

    @cli.command()
    def init():
        click.echo("init!")

    return cli


def test_attribute():
    assert make_cli().default_command == "status"
    assert click.Group("g").default_command is None


def test_default_runs_without_args():
    result = CliRunner().invoke(make_cli(), [])
    assert result.exit_code == 0, result.output
    assert "status!" in result.output
    assert "group verbose=False sub=status" in result.output


def test_explicit_command_overrides_default():
    result = CliRunner().invoke(make_cli(), ["init"])
    assert result.exit_code == 0
    assert "init!" in result.output
    assert "status!" not in result.output


def test_group_options_still_apply():
    result = CliRunner().invoke(make_cli(), ["--verbose"])
    assert result.exit_code == 0
    assert "group verbose=True sub=status" in result.output
    assert "status!" in result.output


def test_unknown_command_is_still_an_error():
    result = CliRunner().invoke(make_cli(), ["nope"])
    assert result.exit_code == 2
    assert "No such command" in result.output


def test_help_does_not_run_default():
    result = CliRunner().invoke(make_cli(), ["--help"])
    assert result.exit_code == 0
    assert "Usage:" in result.output
    assert "status!" not in result.output


def test_usage_marks_command_optional():
    result = CliRunner().invoke(make_cli(), ["--help"])
    assert "[COMMAND]" in result.output


def test_default_wins_with_invoke_without_command():
    result = CliRunner().invoke(make_cli(invoke_without_command=True), [])
    assert "status!" in result.output


def test_missing_default_command_is_reported():
    @click.group(default_command="ghost")
    def cli():
        pass

    result = CliRunner().invoke(cli, [])
    assert result.exit_code == 2
    assert "No such command 'ghost'" in result.output


def test_chain_is_rejected():
    assert click.Group("g", default_command="x").default_command == "x"

    with pytest.raises(TypeError, match="chain"):
        click.Group("g", chain=True, default_command="x")


def test_group_without_default_still_shows_help():
    @click.group()
    def cli():
        pass

    @cli.command()
    def status():
        click.echo("status!")

    result = CliRunner().invoke(cli, [])
    assert "Usage:" in result.output
    assert "Commands:" in result.output
    assert "Missing command" not in result.output
    assert "status!" not in result.output
