from __future__ import annotations

import json

from rich.text import Text
from rich.console import Console

from ident.analyzer import FileInfo, DirectoryInfo

console = Console(highlight=False)


def _type_label(info: FileInfo) -> str:
    ext_map = {
        ".yaml": "YAML", ".yml": "YAML", ".json": "JSON", ".toml": "TOML",
        ".py": "Python", ".js": "JavaScript", ".ts": "TypeScript",
        ".rs": "Rust", ".go": "Go", ".java": "Java", ".c": "C", ".cpp": "C++",
        ".rb": "Ruby", ".sh": "Shell", ".bash": "Shell",
        ".md": "Markdown", ".txt": "Text", ".csv": "CSV",
        ".html": "HTML", ".css": "CSS", ".xml": "XML",
        ".sql": "SQL", ".dockerfile": "Dockerfile",
        ".png": "PNG Image", ".jpg": "JPEG Image", ".gif": "GIF Image",
        ".svg": "SVG", ".pdf": "PDF", ".zip": "ZIP Archive",
        ".tar": "TAR Archive", ".gz": "Gzip Archive",
    }
    ext = info.extension.lower()
    if ext in ext_map:
        return ext_map[ext]
    if info.name.lower() == "dockerfile":
        return "Dockerfile"
    if info.name.lower() == "makefile":
        return "Makefile"
    return ext.lstrip(".").upper() if ext else info.mime_type


def format_default(info: FileInfo | DirectoryInfo, purpose: str) -> str:
    if isinstance(info, DirectoryInfo):
        header = f"{info.name}/ · {info.file_count} files · {info.total_size_human}"
    else:
        label = _type_label(info)
        header = f"{info.name} · {label} · {info.size_human}"

    text = Text()
    text.append(header + "\n", style="dim")
    text.append("→ ", style="green")
    text.append(purpose)

    with console.capture() as capture:
        console.print(text)
    return capture.get().rstrip()


def format_deep(info: FileInfo | DirectoryInfo, purpose: str, analysis: str) -> str:
    text = Text()

    # Header line
    if isinstance(info, DirectoryInfo):
        text.append(f"{info.name}/", style="bold")
        text.append(f"  {info.file_count} files · {info.total_size_human}", style="dim")
    else:
        label = _type_label(info)
        text.append(info.name, style="bold")
        text.append(f"  {label} · {info.size_human}", style="dim")
        if info.modified:
            text.append(f" · Modified {info.modified.strftime('%b %d, %Y')}", style="dim")

    text.append("\n\n")

    # Summary paragraph
    text.append(purpose)
    text.append("\n")

    # Analysis bullets with color-coded labels
    if analysis:
        text.append("\n")
        for line in analysis.strip().splitlines():
            stripped = line.strip()
            if stripped.startswith(("- ", "* ")):
                bullet_content = stripped[2:]
                text.append("  ")
                if ": " in bullet_content:
                    label_part, value_part = bullet_content.split(": ", 1)
                    text.append(f"{label_part}", style="bold cyan")
                    text.append(f"  {value_part}", style="")
                else:
                    text.append(bullet_content)
                text.append("\n")
            elif stripped:
                text.append(f"  {stripped}\n")

    with console.capture() as capture:
        console.print(text)
    return capture.get().rstrip()


def format_json(info: FileInfo | DirectoryInfo, purpose: str, analysis: str | None) -> str:
    if isinstance(info, DirectoryInfo):
        data = {
            "directory": info.name,
            "path": info.path,
            "file_count": info.file_count,
            "total_size": info.total_size,
            "total_size_human": info.total_size_human,
            "extension_counts": info.extension_counts,
            "purpose": purpose,
            "analysis": analysis,
        }
    else:
        data = {
            "file": info.name,
            "path": info.path,
            "type": _type_label(info),
            "mime": info.mime_type,
            "size": info.size,
            "size_human": info.size_human,
            "modified": info.modified.isoformat() if info.modified else None,
            "purpose": purpose,
            "analysis": analysis,
        }
    return json.dumps(data, indent=2)


def format_offline(info: FileInfo | DirectoryInfo) -> str:
    if isinstance(info, DirectoryInfo):
        header = f"{info.name}/ · {info.file_count} files · {info.total_size_human}"
        ext_summary = ", ".join(
            f"{count} {ext}" for ext, count in
            sorted(info.extension_counts.items(), key=lambda x: -x[1])[:8]
        )
        text = Text()
        text.append(header + "\n", style="dim")
        text.append(f"  {ext_summary}")
    else:
        label = _type_label(info)
        text = Text()
        text.append(f"{info.name} · {label} · {info.size_human}", style="dim")
        text.append(f"\n  MIME: {info.mime_type}")
        if info.encoding:
            text.append(f" · Encoding: {info.encoding}")

    with console.capture() as capture:
        console.print(text)
    return capture.get().rstrip()
