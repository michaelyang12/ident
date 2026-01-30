from __future__ import annotations

import os
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path

import magic
from charset_normalizer import from_bytes


@dataclass
class FileInfo:
    name: str
    path: str
    extension: str
    size: int
    size_human: str
    mime_type: str
    modified: datetime
    is_binary: bool
    preview_lines: list[str] = field(default_factory=list)
    encoding: str | None = None

    def to_metadata_str(self) -> str:
        lines = [
            f"Name: {self.name}",
            f"Extension: {self.extension or '(none)'}",
            f"MIME type: {self.mime_type}",
            f"Size: {self.size_human}",
        ]
        if not self.is_binary and self.preview_lines:
            preview = "\n".join(self.preview_lines)
            lines.append(f"Preview:\n{preview}")
        return "\n".join(lines)


@dataclass
class DirectoryInfo:
    name: str
    path: str
    file_count: int
    total_size: int
    total_size_human: str
    extension_counts: dict[str, int] = field(default_factory=dict)
    file_names: list[str] = field(default_factory=list)

    def to_metadata_str(self) -> str:
        ext_summary = ", ".join(
            f"{count} {ext}" for ext, count in
            sorted(self.extension_counts.items(), key=lambda x: -x[1])[:10]
        )
        return (
            f"Directory: {self.name}\n"
            f"Files: {self.file_count}\n"
            f"Total size: {self.total_size_human}\n"
            f"Extensions: {ext_summary}\n"
            f"Sample files: {', '.join(self.file_names[:20])}"
        )


def _human_size(size: int) -> str:
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if size < 1024:
            if unit == "B":
                return f"{size} {unit}"
            return f"{size:.1f} {unit}"
        size /= 1024
    return f"{size:.1f} PB"


def _is_binary(data: bytes) -> bool:
    return b"\x00" in data[:8192]


def analyze_file(path: Path, deep: bool = False) -> FileInfo:
    st = path.stat()
    raw = path.read_bytes()
    mime = magic.from_buffer(raw[:4096], mime=True)
    binary = _is_binary(raw)

    preview: list[str] = []
    encoding = None
    if not binary:
        result = from_bytes(raw[:65536]).best()
        encoding = str(result.encoding) if result else "utf-8"
        try:
            text = raw.decode(encoding or "utf-8", errors="replace")
        except (UnicodeDecodeError, LookupError):
            text = raw.decode("utf-8", errors="replace")
        lines = text.splitlines()
        limit = 100 if deep else 10
        preview = lines[:limit]

    return FileInfo(
        name=path.name,
        path=str(path.resolve()),
        extension=path.suffix,
        size=st.st_size,
        size_human=_human_size(st.st_size),
        mime_type=mime,
        modified=datetime.fromtimestamp(st.st_mtime, tz=timezone.utc),
        is_binary=binary,
        preview_lines=preview,
        encoding=encoding,
    )


def analyze_directory(path: Path) -> DirectoryInfo:
    files: list[str] = []
    total_size = 0
    ext_counts: dict[str, int] = {}

    for item in sorted(path.rglob("*")):
        if item.is_file() and not item.name.startswith("."):
            files.append(item.name)
            total_size += item.stat().st_size
            ext = item.suffix or "(no ext)"
            ext_counts[ext] = ext_counts.get(ext, 0) + 1

    return DirectoryInfo(
        name=path.name,
        path=str(path.resolve()),
        file_count=len(files),
        total_size=total_size,
        total_size_human=_human_size(total_size),
        extension_counts=ext_counts,
        file_names=files[:30],
    )
