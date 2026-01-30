import os
import tempfile
from pathlib import Path

from ident.analyzer import analyze_file, analyze_directory, FileInfo, DirectoryInfo


def test_analyze_file_basic():
    with tempfile.NamedTemporaryFile(suffix=".yaml", mode="w", delete=False) as f:
        f.write("version: '3'\nservices:\n  web:\n    image: nginx\n")
        f.flush()
        info = analyze_file(Path(f.name))
        assert info.name == os.path.basename(f.name)
        assert info.extension == ".yaml"
        assert info.size > 0
        assert info.size_human
        assert info.mime_type
        assert isinstance(info.preview_lines, list)
        assert len(info.preview_lines) > 0
    os.unlink(f.name)


def test_analyze_file_deep_gets_more_lines():
    with tempfile.NamedTemporaryFile(suffix=".txt", mode="w", delete=False) as f:
        for i in range(200):
            f.write(f"line {i}\n")
        f.flush()
        info_default = analyze_file(Path(f.name), deep=False)
        info_deep = analyze_file(Path(f.name), deep=True)
        assert len(info_default.preview_lines) <= 10
        assert len(info_deep.preview_lines) <= 100
        assert len(info_deep.preview_lines) > len(info_default.preview_lines)
    os.unlink(f.name)


def test_analyze_file_binary():
    with tempfile.NamedTemporaryFile(suffix=".bin", delete=False) as f:
        f.write(b"\x89PNG\r\n\x1a\n" + b"\x00" * 100)
        f.flush()
        info = analyze_file(Path(f.name))
        assert info.is_binary
        assert info.preview_lines == []
    os.unlink(f.name)


def test_analyze_directory():
    with tempfile.TemporaryDirectory() as d:
        (Path(d) / "app.py").write_text("print('hi')")
        (Path(d) / "config.yaml").write_text("key: val")
        (Path(d) / "README.md").write_text("# Hello")
        info = analyze_directory(Path(d))
        assert info.file_count == 3
        assert info.total_size > 0
        assert ".py" in info.extension_counts
        assert ".yaml" in info.extension_counts
