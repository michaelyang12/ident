import tempfile
from pathlib import Path
from click.testing import CliRunner

from ident.cli import main


def test_help():
    runner = CliRunner()
    result = runner.invoke(main, ["--help"])
    assert result.exit_code == 0
    assert "Identify files" in result.output


def test_no_args():
    runner = CliRunner()
    result = runner.invoke(main, [])
    assert result.exit_code == 1


def test_file_not_found():
    runner = CliRunner()
    result = runner.invoke(main, ["/nonexistent/file.txt"])
    assert result.exit_code == 1
    assert "not found" in result.output


def test_offline_file():
    with tempfile.NamedTemporaryFile(suffix=".json", mode="w", delete=False) as f:
        f.write('{"key": "value"}')
        f.flush()
        runner = CliRunner()
        result = runner.invoke(main, [f.name, "--offline"])
        assert result.exit_code == 0
        assert "JSON" in result.output or "json" in result.output


def test_offline_directory():
    with tempfile.TemporaryDirectory() as d:
        (Path(d) / "app.py").write_text("print('hi')")
        runner = CliRunner()
        result = runner.invoke(main, [d, "--offline"])
        assert result.exit_code == 0
        assert "1 files" in result.output or "1 file" in result.output
