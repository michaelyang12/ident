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
                "2. A 'Structure' section with bullet points (prefix each with '- ') covering "
                "key components, tech stack details, and notable files.\n\n"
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
            "1. A summary paragraph (2-3 sentences) explaining what the file is and what it does.\n"
            "2. A 'Details' section with bullet points (prefix each with '- ') covering "
            "key configuration, dependencies, patterns, or notable aspects.\n\n"
            f"{metadata}"
        )

    return (
        "You are a file identification tool. Given this file's metadata, "
        "identify what the file is and what it's used for. "
        "Reply with a single concise sentence. Do not include the filename in your response.\n\n"
        f"{metadata}"
    )


def split_deep_response(response: str) -> tuple[str, str]:
    lines = response.strip().splitlines()
    summary_lines: list[str] = []
    analysis_lines: list[str] = []
    in_analysis = False

    for line in lines:
        stripped = line.strip()
        if stripped.startswith("- ") or stripped.startswith("* "):
            in_analysis = True
        if in_analysis:
            analysis_lines.append(line)
        else:
            if stripped:
                summary_lines.append(stripped)

    summary = " ".join(summary_lines) if summary_lines else response.strip()
    analysis = "\n".join(analysis_lines) if analysis_lines else ""
    return summary, analysis
