"""US-014 — CLI tests using click.testing.CliRunner."""

from pathlib import Path

from click.testing import CliRunner

from protocol_to_ecrf.cli.main import cli

SYNTHETIC = (
    Path(__file__).resolve().parent
    / "fixtures"
    / "protocols"
    / "synthetic"
    / "minimal_oncology.docx"
)


def test_version_flag() -> None:
    runner = CliRunner()
    result = runner.invoke(cli, ["--version"])
    assert result.exit_code == 0
    assert "protocol2ecrf" in result.output
    assert "0.1.0" in result.output


def test_parse_happy_path_produces_outputs(tmp_path: Path) -> None:
    runner = CliRunner()
    out = tmp_path / "out"
    result = runner.invoke(
        cli,
        ["parse", str(SYNTHETIC), "--out", str(out), "--quiet"],
    )
    assert result.exit_code == 0, result.stderr
    assert (out / "study.xml").exists()
    assert (out / "redcap_dict.csv").exists()
    assert (out / "extracted.json").exists()


def test_parse_banner_prints_by_default(tmp_path: Path) -> None:
    runner = CliRunner()
    out = tmp_path / "out"
    result = runner.invoke(
        cli,
        ["parse", str(SYNTHETIC), "--out", str(out)],
    )
    assert result.exit_code == 0
    assert "WARNING" in result.stderr
    assert "assistive, not autonomous" in result.stderr


def test_parse_quiet_suppresses_banner(tmp_path: Path) -> None:
    runner = CliRunner()
    out = tmp_path / "out"
    result = runner.invoke(
        cli,
        ["parse", str(SYNTHETIC), "--out", str(out), "--quiet"],
    )
    assert result.exit_code == 0
    assert "WARNING" not in result.stderr


def test_help_epilog_mentions_exit_codes() -> None:
    runner = CliRunner()
    result = runner.invoke(cli, ["--help"])
    assert result.exit_code == 0
    assert "Exit codes" in result.output or "exit code" in result.output.lower()
