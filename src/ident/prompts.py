from __future__ import annotations

from ident.analyzer import FileInfo, DirectoryInfo


def build_prompt(info: FileInfo | DirectoryInfo, deep: bool) -> str:
    metadata = info.to_metadata_str()

    if isinstance(info, DirectoryInfo):
        if deep:
            return (
                "You are a file identification tool. Given this directory metadata, "
                "provide:\n"
                "1. A summary paragraph (2-3 sentences) explaining what this project/directory is.\n"
                "2. A flat list of key details as bullet points. Rules:\n"
                "   - Each bullet MUST be '- Label: value' (no nested sub-bullets)\n"
                "   - Do NOT use markdown formatting (no backticks, bold, links)\n"
                "   - Keep each bullet to one line\n"
                "   - 4-8 bullets max\n"
                "Example:\n"
                "- Framework: Next.js 14 with App Router\n"
                "- Database: Prisma ORM with PostgreSQL\n"
                "- Files: 12 TypeScript, 8 JSON, 6 YAML\n\n"
                f"{metadata}"
            )
        return (
            "You are a file identification tool. Given this directory metadata, "
            "identify what this project or directory is and its purpose. "
            "Reply with a single concise sentence.\n\n"
            f"{metadata}"
        )

    if deep:
        return (
            "You are a file identification tool. Given this file's metadata and content preview, "
            "provide:\n"
            "1. A summary (2-3 sentences) of what this file is and does. Do NOT end with a colon or 'Details:'.\n"
            "2. A flat list of key details as bullet points. Rules:\n"
            "   - Each bullet MUST be '- Label: value' (no nested sub-bullets)\n"
            "   - Do NOT use markdown formatting (no backticks, bold, links)\n"
            "   - Keep each bullet to one line\n"
            "   - Group related items into a single bullet (e.g. list deps in one bullet, not one per dep)\n"
            "   - 4-8 bullets max\n"
            "Example:\n"
            "- Language: Python 3.12\n"
            "- Dependencies: click, openai, anthropic, rich\n"
            "- Entry point: ident.cli:main\n"
            "- Build system: hatchling\n\n"
            f"{metadata}"
        )

    return (
        "You are a file identification tool. Given this file's metadata, "
        "identify what the file is and what it's used for. "
        "Reply with a single concise sentence. Do not include the filename in your response.\n\n"
        f"{metadata}"
    )


def _clean_markdown(text: str) -> str:
    """Strip markdown artifacts that look bad in terminal output."""
    import re
    # Remove backticks
    text = text.replace("`", "")
    # Remove bold/italic markers
    text = re.sub(r"\*{1,3}(.+?)\*{1,3}", r"\1", text)
    return text


def split_deep_response(response: str) -> tuple[str, str]:
    lines = response.strip().splitlines()
    summary_lines: list[str] = []
    analysis_lines: list[str] = []
    in_analysis = False

    for line in lines:
        stripped = line.strip()
        # Detect start of bullet section
        if stripped.startswith(("- ", "* ")):
            in_analysis = True

        if in_analysis:
            # Skip nested sub-bullets (indented bullets) — they clutter output
            if stripped.startswith(("- ", "* ")):
                analysis_lines.append(_clean_markdown(stripped))
            # Skip lines that are just section headers like "Details:" or "Structure:"
        else:
            if stripped and not stripped.endswith(":"):
                summary_lines.append(stripped)

    summary = _clean_markdown(" ".join(summary_lines)) if summary_lines else _clean_markdown(response.strip())
    analysis = "\n".join(analysis_lines) if analysis_lines else ""
    return summary, analysis
