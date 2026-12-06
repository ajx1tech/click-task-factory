import click
from click.testing import CliRunner


def make_cli():
    @click.group()
    @click.pass_context
    def cli(ctx):
        click.echo(f"group sees {ctx.invoked_subcommand}")

    @cli.command("list", aliases=["ls", "l"])
    def list_cmd():
        ctx = click.get_current_context()
        click.echo(f"listing as {ctx.info_name}")

    @cli.command("status")
    def status():
        click.echo("status")

    return cli


def test_default_aliases_empty():
    assert click.Command("x").aliases == ()


def test_aliases_stored_as_tuple():
    assert click.Command("x", aliases=["a", "b"]).aliases == ("a", "b")


def test_registered_name_and_aliases_run_command():
    runner = CliRunner()
    for name in ("list", "ls", "l"):
        result = runner.invoke(make_cli(), [name])
        assert result.exit_code == 0, result.output
        assert "listing as list" in result.output


def test_invoked_subcommand_is_registered_name():
    result = CliRunner().invoke(make_cli(), ["ls"])
    assert "group sees list" in result.output


def test_unknown_command_still_fails():
    result = CliRunner().invoke(make_cli(), ["nope"])
    assert result.exit_code == 2
    assert "No such command" in result.output


def test_help_lists_aliases():
    result = CliRunner().invoke(make_cli(), ["--help"])
    assert "list (ls, l)" in result.output
    lines = [ln.strip() for ln in result.output.splitlines()]
    assert any(ln.startswith("status") and "(" not in ln for ln in lines)


def test_subcommand_usage_uses_registered_name():
    result = CliRunner().invoke(make_cli(), ["ls", "--help"])
    assert result.exit_code == 0
    assert "Usage: cli list" in result.output


def test_registered_name_wins_over_alias():
    @click.group()
    def cli():
        pass

    @cli.command("first", aliases=["go"])
    def first():
        click.echo("first")

    @cli.command("go")
    def go():
        click.echo("real go")

    result = CliRunner().invoke(cli, ["go"])
    assert result.output.strip() == "real go"


def test_alias_with_add_command_and_hidden():
    @click.group()
    def cli():
        pass

    @click.command("secret", aliases=["s"], hidden=True)
    def secret():
        click.echo("secret")

    cli.add_command(secret)
    runner = CliRunner()
    assert runner.invoke(cli, ["s"]).output.strip() == "secret"
    assert "secret" not in runner.invoke(cli, ["--help"]).output


def test_first_registered_command_wins_shared_alias():
    @click.group()
    def cli():
        pass

    @cli.command("one", aliases=["x"])
    def one():
        click.echo("one")

    @cli.command("two", aliases=["x"])
    def two():
        click.echo("two")

    assert CliRunner().invoke(cli, ["x"]).output.strip() == "one"


def test_command_registered_under_two_names_is_unchanged():
    @click.group()
    def cli():
        pass

    @click.command()
    def tool():
        click.echo(click.get_current_context().info_name)

    cli.add_command(tool, "a")
    cli.add_command(tool, "b")
    assert CliRunner().invoke(cli, ["b"]).output.strip() == "b"
