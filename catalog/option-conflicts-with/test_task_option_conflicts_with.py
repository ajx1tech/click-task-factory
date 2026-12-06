import click
import pytest
from click.testing import CliRunner


def make_cli():
    @click.command()
    @click.option("--json", "as_json", is_flag=True, conflicts_with=["as_csv"])
    @click.option("--csv", "as_csv", is_flag=True, envvar="TASK_CSV")
    @click.option("--name", default="x")
    def cli(as_json, as_csv, name):
        click.echo(f"json={as_json} csv={as_csv}")

    return cli


def test_default_is_empty_tuple():
    assert click.Option(["--x"]).conflicts_with == ()


def test_list_is_stored_as_tuple():
    opt = click.Option(["--x"], conflicts_with=["a", "b"])
    assert opt.conflicts_with == ("a", "b")


def test_single_string_is_one_name():
    opt = click.Option(["--x"], conflicts_with="other")
    assert opt.conflicts_with == ("other",)


@pytest.mark.parametrize("args", [["--json"], ["--csv"], ["--name", "y"], []])
def test_non_conflicting_usage_works(args):
    result = CliRunner().invoke(make_cli(), args)
    assert result.exit_code == 0, result.output


@pytest.mark.parametrize("args", [["--json", "--csv"], ["--csv", "--json"]])
def test_conflict_is_usage_error(args):
    result = CliRunner().invoke(make_cli(), args)
    assert result.exit_code == 2
    assert "mutually exclusive" in result.output
    assert "--json" in result.output
    assert "--csv" in result.output
    assert "json=" not in result.output


def test_only_command_line_counts_not_environment():
    result = CliRunner().invoke(make_cli(), ["--json"], env={"TASK_CSV": "1"})
    assert result.exit_code == 0, result.output
    assert result.output.strip() == "json=True csv=True"


def test_unknown_names_are_ignored():
    @click.command()
    @click.option("--a", is_flag=True, conflicts_with=["does_not_exist"])
    @click.option("--b", is_flag=True)
    def cli(a, b):
        click.echo("ok")

    result = CliRunner().invoke(cli, ["--a", "--b"])
    assert result.exit_code == 0
    assert result.output.strip() == "ok"


def test_conflicts_with_count_option():
    @click.command()
    @click.option("-v", "--verbose", count=True)
    @click.option("-q", "--quiet", is_flag=True, conflicts_with="verbose")
    def cli(verbose, quiet):
        click.echo(f"{verbose} {quiet}")

    runner = CliRunner()
    assert runner.invoke(cli, ["-vv"]).output.strip() == "2 False"
    assert runner.invoke(cli, ["-q"]).output.strip() == "0 True"
    result = runner.invoke(cli, ["-q", "-v"])
    assert result.exit_code == 2
    assert "mutually exclusive" in result.output


def test_multiple_conflicts_are_all_checked():
    @click.command()
    @click.option("--a", is_flag=True, conflicts_with=["b", "c"])
    @click.option("--b", is_flag=True)
    @click.option("--c", is_flag=True)
    def cli(a, b, c):
        click.echo("ok")

    runner = CliRunner()
    assert runner.invoke(cli, ["--a", "--b"]).exit_code == 2
    assert runner.invoke(cli, ["--a", "--c"]).exit_code == 2
    assert runner.invoke(cli, ["--b", "--c"]).exit_code == 0
