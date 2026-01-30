import json
from datetime import datetime, timezone

from ident.analyzer import FileInfo, DirectoryInfo
from ident.output import format_default, format_deep, format_json


def _make_file_info(**overrides) -> FileInfo:
    defaults = dict(
        name="config.yaml",
        path="/tmp/config.yaml",
        extension=".yaml",
        size=2413,
        size_human="2.4 KB",
        mime_type="text/yaml",
        modified=datetime(2025, 12, 15, 14, 30, tzinfo=timezone.utc),
        is_binary=False,
        preview_lines=["version: '3'", "services:", "  web:", "    image: nginx"],
        encoding="utf-8",
    )
    defaults.update(overrides)
    return FileInfo(**defaults)


def test_format_default_file():
    info = _make_file_info()
    result = format_default(info, purpose="Docker Compose config for 3 services")
    assert "config.yaml" in result
    assert "2.4 KB" in result
    assert "Docker Compose config" in result


def test_format_deep_file():
    info = _make_file_info()
    result = format_deep(info, purpose="Docker Compose config", analysis="- 3 services\n- Uses volumes")
    assert "config.yaml" in result
    assert "Docker Compose config" in result
    assert "3 services" in result


def test_format_json_file():
    info = _make_file_info()
    result = format_json(info, purpose="Docker Compose config", analysis=None)
    data = json.loads(result)
    assert data["file"] == "config.yaml"
    assert data["purpose"] == "Docker Compose config"
    assert data["analysis"] is None


def test_format_json_deep():
    info = _make_file_info()
    result = format_json(info, purpose="Docker Compose config", analysis="detailed analysis")
    data = json.loads(result)
    assert data["analysis"] == "detailed analysis"


def test_format_default_directory():
    info = DirectoryInfo(
        name="my-project",
        path="/tmp/my-project",
        file_count=47,
        total_size=1200000,
        total_size_human="1.1 MB",
        extension_counts={".ts": 12, ".json": 8},
        file_names=["app.ts", "config.json"],
    )
    result = format_default(info, purpose="Next.js app with TypeScript")
    assert "my-project" in result
    assert "47 files" in result
    assert "Next.js" in result
