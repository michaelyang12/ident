# ident Implementation Plan

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Build a Python CLI that identifies files and explains their purpose using LLM APIs (OpenAI, Anthropic, Gemini, Ollama).

**Architecture:** Click-based CLI → analyzer extracts metadata → provider sends prompt to LLM → output formatter renders result. Config stored in `~/.config/ident/config.json`, cache in `~/.cache/ident/`.

**Tech Stack:** Python 3.14, uv, click, python-magic, openai/anthropic/google-genai/ollama SDKs, rich (colors only)

---

### Task 1: Project Scaffolding

**Files:**
- Create: `pyproject.toml`
- Create: `src/ident/__init__.py`
- Create: `src/ident/cli.py`

**Step 1: Initialize uv project**

```bash
cd /home/myang/Source/ident
uv init --lib --name ident
```

**Step 2: Replace pyproject.toml with full config**

```toml
[project]
name = "ident"
version = "0.1.0"
description = "AI-powered file identification CLI"
readme = "README.md"
requires-python = ">=3.12"
dependencies = [
    "click>=8.1",
    "python-magic>=0.4",
    "charset-normalizer>=3.0",
    "openai>=1.0",
    "anthropic>=0.40",
    "google-genai>=1.0",
    "ollama>=0.4",
    "httpx>=0.27",
    "rich>=13.0",
]

[project.scripts]
ident = "ident.cli:main"

[build-system]
requires = ["hatchling"]
build-backend = "hatchling.build"

[tool.hatch.build.targets.wheel]
packages = ["src/ident"]

[tool.pytest.ini_options]
testpaths = ["tests"]
pythonpath = ["src"]
```

**Step 3: Create minimal CLI entry point**

`src/ident/__init__.py`:
```python
"""ident — AI-powered file identification CLI."""
```

`src/ident/cli.py`:
```python
import click


@click.command()
@click.argument("target", required=False, type=click.Path())
@click.option("--deep", is_flag=True, help="Deep content analysis")
@click.option("--json", "json_output", is_flag=True, help="JSON output")
@click.option("--offline", is_flag=True, help="No LLM, metadata only")
@click.option("--provider", type=click.Choice(["openai", "anthropic", "gemini", "ollama"]), help="LLM provider")
@click.option("--model", help="Model name override")
@click.option("--config", "run_config", is_flag=True, help="Interactive config setup")
@click.option("--no-cache", is_flag=True, help="Skip response cache")
def main(target, deep, json_output, offline, provider, model, run_config, no_cache):
    """Identify files and explain their purpose using AI."""
    if run_config:
        click.echo("Config setup (not yet implemented)")
        return
    if not target:
        click.echo("Usage: ident <file_or_directory> [OPTIONS]")
        click.echo("Run 'ident --help' for more information.")
        raise SystemExit(1)
    click.echo(f"Analyzing: {target} (not yet implemented)")
```

**Step 4: Install and verify**

```bash
cd /home/myang/Source/ident
uv sync
uv run ident --help
```

Expected: Help text with all options displayed.

**Step 5: Initialize git and commit**

```bash
cd /home/myang/Source/ident
git init
echo '__pycache__/
*.pyc
.venv/
dist/
*.egg-info/
' > .gitignore
git add pyproject.toml src/ .gitignore docs/
git commit -m "feat: scaffold ident project with CLI entry point"
```

---

### Task 2: File Analyzer

**Files:**
- Create: `src/ident/analyzer.py`
- Create: `tests/test_analyzer.py`

**Step 1: Write tests for analyzer**

`tests/test_analyzer.py`:
```python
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
        assert info.size_human  # e.g. "48 B"
        assert info.mime_type  # e.g. "text/plain"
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
```

**Step 2: Run tests to verify they fail**

```bash
cd /home/myang/Source/ident
uv run pytest tests/test_analyzer.py -v
```

Expected: ImportError — `ident.analyzer` does not exist.

**Step 3: Implement analyzer**

`src/ident/analyzer.py`:
```python
from __future__ import annotations

import os
import stat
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
    if b"\x00" in data[:8192]:
        return True
    return False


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
```

**Step 4: Run tests**

```bash
cd /home/myang/Source/ident
uv add pytest --dev
uv run pytest tests/test_analyzer.py -v
```

Expected: All 4 tests pass.

**Step 5: Commit**

```bash
cd /home/myang/Source/ident
git add src/ident/analyzer.py tests/
git commit -m "feat: add file and directory analyzer with metadata extraction"
```

---

### Task 3: Provider Base + OpenAI Provider

**Files:**
- Create: `src/ident/providers/__init__.py`
- Create: `src/ident/providers/base.py`
- Create: `src/ident/providers/openai.py`
- Create: `tests/test_providers.py`

**Step 1: Write tests**

`tests/test_providers.py`:
```python
import os
import pytest
from unittest.mock import AsyncMock, patch, MagicMock

from ident.providers.base import Provider, get_provider
from ident.providers.openai import OpenAIProvider


def test_get_provider_openai():
    provider = get_provider("openai", model=None)
    assert isinstance(provider, OpenAIProvider)
    assert provider.model == "gpt-5.1"


def test_get_provider_with_model_override():
    provider = get_provider("openai", model="gpt-4o")
    assert isinstance(provider, OpenAIProvider)
    assert provider.model == "gpt-4o"


def test_get_provider_unknown():
    with pytest.raises(ValueError, match="Unknown provider"):
        get_provider("unknown_provider", model=None)


@pytest.mark.asyncio
async def test_openai_identify():
    provider = OpenAIProvider(model="gpt-5.1")
    mock_response = MagicMock()
    mock_response.choices = [MagicMock()]
    mock_response.choices[0].message.content = "This is a test file."

    with patch.object(provider, "_client") as mock_client:
        mock_client.chat.completions.create = AsyncMock(return_value=mock_response)
        result = await provider.identify("test prompt")
        assert result == "This is a test file."
```

**Step 2: Run tests to verify they fail**

```bash
cd /home/myang/Source/ident
uv add pytest-asyncio --dev
uv run pytest tests/test_providers.py -v
```

Expected: ImportError.

**Step 3: Implement provider base and OpenAI**

`src/ident/providers/__init__.py`:
```python
from ident.providers.base import Provider, get_provider

__all__ = ["Provider", "get_provider"]
```

`src/ident/providers/base.py`:
```python
from __future__ import annotations

from abc import ABC, abstractmethod


class Provider(ABC):
    name: str
    model: str

    @abstractmethod
    async def identify(self, prompt: str) -> str:
        """Send prompt to LLM and return response text."""
        ...

    @classmethod
    def env_key(cls) -> str | None:
        return None

    @classmethod
    def default_model(cls) -> str:
        return ""


def get_provider(name: str, model: str | None) -> Provider:
    from ident.providers.openai import OpenAIProvider
    from ident.providers.anthropic import AnthropicProvider
    from ident.providers.gemini import GeminiProvider
    from ident.providers.ollama import OllamaProvider

    providers: dict[str, type[Provider]] = {
        "openai": OpenAIProvider,
        "anthropic": AnthropicProvider,
        "gemini": GeminiProvider,
        "ollama": OllamaProvider,
    }
    cls = providers.get(name)
    if cls is None:
        raise ValueError(f"Unknown provider: {name}. Available: {', '.join(providers)}")
    return cls(model=model or cls.default_model())
```

`src/ident/providers/openai.py`:
```python
from __future__ import annotations

from openai import AsyncOpenAI

from ident.providers.base import Provider


class OpenAIProvider(Provider):
    name = "openai"

    def __init__(self, model: str = "gpt-5.1"):
        self.model = model
        self._client = AsyncOpenAI()

    @classmethod
    def env_key(cls) -> str:
        return "OPENAI_API_KEY"

    @classmethod
    def default_model(cls) -> str:
        return "gpt-5.1"

    async def identify(self, prompt: str) -> str:
        response = await self._client.chat.completions.create(
            model=self.model,
            messages=[{"role": "user", "content": prompt}],
            temperature=0.3,
            max_tokens=1024,
        )
        return response.choices[0].message.content or ""
```

**Step 4: Create stub files for other providers** (so imports don't fail)

`src/ident/providers/anthropic.py`:
```python
from __future__ import annotations

from anthropic import AsyncAnthropic

from ident.providers.base import Provider


class AnthropicProvider(Provider):
    name = "anthropic"

    def __init__(self, model: str = "claude-sonnet-4-20250514"):
        self.model = model
        self._client = AsyncAnthropic()

    @classmethod
    def env_key(cls) -> str:
        return "ANTHROPIC_API_KEY"

    @classmethod
    def default_model(cls) -> str:
        return "claude-sonnet-4-20250514"

    async def identify(self, prompt: str) -> str:
        response = await self._client.messages.create(
            model=self.model,
            max_tokens=1024,
            messages=[{"role": "user", "content": prompt}],
            temperature=0.3,
        )
        return response.content[0].text
```

`src/ident/providers/gemini.py`:
```python
from __future__ import annotations

from google import genai

from ident.providers.base import Provider


class GeminiProvider(Provider):
    name = "gemini"

    def __init__(self, model: str = "gemini-2.0-flash"):
        self.model = model
        self._client = genai.Client()

    @classmethod
    def env_key(cls) -> str:
        return "GEMINI_API_KEY"

    @classmethod
    def default_model(cls) -> str:
        return "gemini-2.0-flash"

    async def identify(self, prompt: str) -> str:
        response = await self._client.aio.models.generate_content(
            model=self.model,
            contents=prompt,
        )
        return response.text or ""
```

`src/ident/providers/ollama.py`:
```python
from __future__ import annotations

from ollama import AsyncClient

from ident.providers.base import Provider


class OllamaProvider(Provider):
    name = "ollama"

    def __init__(self, model: str = "llama3.2", url: str = "http://localhost:11434"):
        self.model = model
        self._client = AsyncClient(host=url)

    @classmethod
    def env_key(cls) -> None:
        return None

    @classmethod
    def default_model(cls) -> str:
        return "llama3.2"

    async def identify(self, prompt: str) -> str:
        response = await self._client.chat(
            model=self.model,
            messages=[{"role": "user", "content": prompt}],
            options={"temperature": 0.3},
        )
        return response.message.content or ""
```

**Step 5: Run tests**

```bash
cd /home/myang/Source/ident
uv run pytest tests/test_providers.py -v
```

Expected: All tests pass.

**Step 6: Commit**

```bash
cd /home/myang/Source/ident
git add src/ident/providers/ tests/test_providers.py
git commit -m "feat: add LLM provider interface with OpenAI, Anthropic, Gemini, Ollama"
```

---

### Task 4: Config System

**Files:**
- Create: `src/ident/config.py`
- Create: `tests/test_config.py`

**Step 1: Write tests**

`tests/test_config.py`:
```python
import json
import os
import tempfile
from pathlib import Path
from unittest.mock import patch

from ident.config import load_config, save_config, resolve_provider, IdentConfig


def test_load_config_missing_file():
    config = load_config(Path("/nonexistent/config.json"))
    assert config.provider is None


def test_save_and_load_config():
    with tempfile.TemporaryDirectory() as d:
        path = Path(d) / "config.json"
        cfg = IdentConfig(provider="openai", openai_model="gpt-5.1")
        save_config(cfg, path)
        loaded = load_config(path)
        assert loaded.provider == "openai"
        assert loaded.openai_model == "gpt-5.1"


def test_resolve_provider_cli_flag_wins():
    cfg = IdentConfig(provider="anthropic")
    name, model = resolve_provider(cli_provider="openai", cli_model="gpt-4o", config=cfg)
    assert name == "openai"
    assert model == "gpt-4o"


def test_resolve_provider_from_config():
    cfg = IdentConfig(provider="gemini", gemini_model="gemini-2.0-flash")
    name, model = resolve_provider(cli_provider=None, cli_model=None, config=cfg)
    assert name == "gemini"
    assert model == "gemini-2.0-flash"


def test_resolve_provider_auto_detect_openai():
    cfg = IdentConfig()
    with patch.dict(os.environ, {"OPENAI_API_KEY": "sk-test"}, clear=False):
        name, model = resolve_provider(cli_provider=None, cli_model=None, config=cfg)
        assert name == "openai"


def test_resolve_provider_no_config_no_env():
    cfg = IdentConfig()
    with patch.dict(os.environ, {}, clear=True):
        name, model = resolve_provider(cli_provider=None, cli_model=None, config=cfg)
        assert name is None
```

**Step 2: Run tests to verify failure**

```bash
cd /home/myang/Source/ident
uv run pytest tests/test_config.py -v
```

**Step 3: Implement config**

`src/ident/config.py`:
```python
from __future__ import annotations

import json
import os
from dataclasses import asdict, dataclass, field
from pathlib import Path

DEFAULT_CONFIG_PATH = Path.home() / ".config" / "ident" / "config.json"


@dataclass
class IdentConfig:
    provider: str | None = None
    openai_model: str = "gpt-5.1"
    anthropic_model: str = "claude-sonnet-4-20250514"
    gemini_model: str = "gemini-2.0-flash"
    ollama_model: str = "llama3.2"
    ollama_url: str = "http://localhost:11434"


def load_config(path: Path = DEFAULT_CONFIG_PATH) -> IdentConfig:
    if not path.exists():
        return IdentConfig()
    data = json.loads(path.read_text())
    return IdentConfig(**{k: v for k, v in data.items() if k in IdentConfig.__dataclass_fields__})


def save_config(config: IdentConfig, path: Path = DEFAULT_CONFIG_PATH) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(asdict(config), indent=2) + "\n")


MODEL_FIELD_MAP = {
    "openai": "openai_model",
    "anthropic": "anthropic_model",
    "gemini": "gemini_model",
    "ollama": "ollama_model",
}


def resolve_provider(
    cli_provider: str | None,
    cli_model: str | None,
    config: IdentConfig,
) -> tuple[str | None, str | None]:
    # 1. CLI flags win
    if cli_provider:
        model = cli_model or getattr(config, MODEL_FIELD_MAP.get(cli_provider, ""), None)
        return cli_provider, model

    # 2. Config file
    if config.provider:
        model = cli_model or getattr(config, MODEL_FIELD_MAP.get(config.provider, ""), None)
        return config.provider, model

    # 3. Auto-detect from env
    env_order = [
        ("openai", "OPENAI_API_KEY"),
        ("anthropic", "ANTHROPIC_API_KEY"),
        ("gemini", "GEMINI_API_KEY"),
    ]
    for name, key in env_order:
        if os.environ.get(key):
            model = cli_model or getattr(config, MODEL_FIELD_MAP[name], None)
            return name, model

    # 4. No provider found
    return None, None
```

**Step 4: Run tests**

```bash
cd /home/myang/Source/ident
uv run pytest tests/test_config.py -v
```

Expected: All pass.

**Step 5: Commit**

```bash
cd /home/myang/Source/ident
git add src/ident/config.py tests/test_config.py
git commit -m "feat: add config system with load/save and provider resolution"
```

---

### Task 5: Output Formatter

**Files:**
- Create: `src/ident/output.py`
- Create: `tests/test_output.py`

**Step 1: Write tests**

`tests/test_output.py`:
```python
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
    assert "YAML" in result or "yaml" in result.lower()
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
```

**Step 2: Run tests to verify failure**

```bash
cd /home/myang/Source/ident
uv run pytest tests/test_output.py -v
```

**Step 3: Implement output formatter**

`src/ident/output.py`:
```python
from __future__ import annotations

import json
from datetime import datetime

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
    lines: list[str] = []
    if isinstance(info, DirectoryInfo):
        header = f"{info.name}/ · {info.file_count} files · {info.total_size_human}"
    else:
        label = _type_label(info)
        header = f"{info.name} · {label} · {info.size_human}"

    text = Text()
    text.append(header + "\n", style="dim")
    text.append("→ ", style="green")
    text.append(purpose)

    buf: list[str] = []
    with console.capture() as capture:
        console.print(text)
    return capture.get().rstrip()


def format_deep(info: FileInfo | DirectoryInfo, purpose: str, analysis: str) -> str:
    text = Text()

    if isinstance(info, DirectoryInfo):
        text.append(f" {info.name}/", style="bold")
        text.append(f"  {info.file_count} files · {info.total_size_human}\n\n", style="dim")
    else:
        label = _type_label(info)
        text.append(f" {info.name}", style="bold")
        text.append(f"  {label} · {info.size_human}", style="dim")
        if info.modified:
            text.append(f" · Modified {info.modified.strftime('%b %d, %Y')}", style="dim")
        text.append("\n\n")

    text.append(f" {purpose}\n\n")

    if analysis:
        section_label = "Structure" if isinstance(info, DirectoryInfo) else "Details"
        text.append(f" {section_label}\n", style="bold cyan")
        for line in analysis.strip().splitlines():
            text.append(f"  {line}\n", style="cyan")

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
        text.append(f"  {ext_summary}", style="")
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
```

**Step 4: Run tests**

```bash
cd /home/myang/Source/ident
uv run pytest tests/test_output.py -v
```

Expected: All pass.

**Step 5: Commit**

```bash
cd /home/myang/Source/ident
git add src/ident/output.py tests/test_output.py
git commit -m "feat: add output formatter with default, deep, json, and offline modes"
```

---

### Task 6: Cache System

**Files:**
- Create: `src/ident/cache.py`
- Create: `tests/test_cache.py`

**Step 1: Write tests**

`tests/test_cache.py`:
```python
import tempfile
from pathlib import Path

from ident.cache import ResponseCache


def test_cache_miss():
    with tempfile.TemporaryDirectory() as d:
        cache = ResponseCache(Path(d))
        assert cache.get("abc123") is None


def test_cache_set_and_get():
    with tempfile.TemporaryDirectory() as d:
        cache = ResponseCache(Path(d))
        cache.set("abc123", "This is a YAML config file.")
        assert cache.get("abc123") == "This is a YAML config file."


def test_cache_key_generation():
    from ident.cache import make_cache_key
    key1 = make_cache_key(b"file content", deep=False, model="gpt-5.1")
    key2 = make_cache_key(b"file content", deep=True, model="gpt-5.1")
    key3 = make_cache_key(b"file content", deep=False, model="gpt-4o")
    assert key1 != key2  # different mode
    assert key1 != key3  # different model
```

**Step 2: Run tests to verify failure**

```bash
cd /home/myang/Source/ident
uv run pytest tests/test_cache.py -v
```

**Step 3: Implement cache**

`src/ident/cache.py`:
```python
from __future__ import annotations

import hashlib
import json
from pathlib import Path

DEFAULT_CACHE_DIR = Path.home() / ".cache" / "ident"


def make_cache_key(content: bytes, deep: bool, model: str) -> str:
    h = hashlib.sha256()
    h.update(content)
    h.update(b"\x00deep\x00" if deep else b"\x00default\x00")
    h.update(model.encode())
    return h.hexdigest()


class ResponseCache:
    def __init__(self, cache_dir: Path = DEFAULT_CACHE_DIR):
        self.cache_dir = cache_dir
        self.cache_dir.mkdir(parents=True, exist_ok=True)

    def _path(self, key: str) -> Path:
        return self.cache_dir / f"{key}.json"

    def get(self, key: str) -> str | None:
        p = self._path(key)
        if not p.exists():
            return None
        data = json.loads(p.read_text())
        return data.get("response")

    def set(self, key: str, response: str) -> None:
        p = self._path(key)
        p.write_text(json.dumps({"response": response}) + "\n")
```

**Step 4: Run tests**

```bash
cd /home/myang/Source/ident
uv run pytest tests/test_cache.py -v
```

Expected: All pass.

**Step 5: Commit**

```bash
cd /home/myang/Source/ident
git add src/ident/cache.py tests/test_cache.py
git commit -m "feat: add SHA256-based response cache"
```

---

### Task 7: Interactive Config Setup

**Files:**
- Modify: `src/ident/config.py`

**Step 1: Add interactive setup function**

Add to `src/ident/config.py`:

```python
import click


def run_interactive_config(config_path: Path = DEFAULT_CONFIG_PATH) -> None:
    config = load_config(config_path)

    click.echo()
    if config.provider:
        click.secho("Current configuration:", fg="cyan")
        click.echo(f"  Provider: {config.provider}")
        model_field = MODEL_FIELD_MAP.get(config.provider, "")
        if model_field:
            click.echo(f"  Model: {getattr(config, model_field, 'default')}")
        click.echo()

    providers = ["openai", "anthropic", "gemini", "ollama"]
    click.secho("Select a provider:", fg="green")
    for i, p in enumerate(providers, 1):
        marker = " ←" if p == config.provider else ""
        click.echo(f"  {i}. {p}{marker}")

    choice = click.prompt("\nChoice", type=click.IntRange(1, len(providers)))
    selected = providers[choice - 1]
    config.provider = selected

    # Validate env / connection
    if selected == "ollama":
        click.echo(f"\nOllama URL: {config.ollama_url}")
        import httpx
        try:
            r = httpx.get(f"{config.ollama_url}/api/tags", timeout=5)
            models = [m["name"] for m in r.json().get("models", [])]
            if models:
                click.secho("Available models:", fg="green")
                for i, m in enumerate(models, 1):
                    click.echo(f"  {i}. {m}")
                mc = click.prompt("Select model", type=click.IntRange(1, len(models)))
                config.ollama_model = models[mc - 1]
            else:
                click.secho("No models found. Using default: " + config.ollama_model, fg="yellow")
        except Exception:
            click.secho("Could not connect to Ollama. Is it running?", fg="red")
            click.echo(f"Using default model: {config.ollama_model}")
    else:
        env_keys = {"openai": "OPENAI_API_KEY", "anthropic": "ANTHROPIC_API_KEY", "gemini": "GEMINI_API_KEY"}
        key = env_keys[selected]
        if os.environ.get(key):
            click.secho(f"✓ {key} found in environment", fg="green")
        else:
            click.secho(f"⚠ {key} not found in environment. Set it before using ident.", fg="yellow")

        model_field = MODEL_FIELD_MAP[selected]
        current_model = getattr(config, model_field)
        new_model = click.prompt(f"Model", default=current_model)
        setattr(config, model_field, new_model)

    save_config(config, config_path)
    click.secho(f"\n✓ Config saved to {config_path}", fg="green")
```

**Step 2: Commit**

```bash
cd /home/myang/Source/ident
git add src/ident/config.py
git commit -m "feat: add interactive config setup wizard"
```

---

### Task 8: Wire Everything Together in CLI

**Files:**
- Modify: `src/ident/cli.py`
- Create: `src/ident/prompts.py`

**Step 1: Create prompt templates**

`src/ident/prompts.py`:
```python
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
    """Split an LLM deep response into (summary, analysis) parts."""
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
```

**Step 2: Wire up cli.py**

`src/ident/cli.py`:
```python
from __future__ import annotations

import asyncio
import sys
from pathlib import Path

import click

from ident.analyzer import analyze_file, analyze_directory
from ident.cache import ResponseCache, make_cache_key, DEFAULT_CACHE_DIR
from ident.config import load_config, resolve_provider, run_interactive_config
from ident.output import format_default, format_deep, format_json, format_offline
from ident.prompts import build_prompt, split_deep_response
from ident.providers import get_provider


async def _run(target: str, deep: bool, json_output: bool, offline: bool,
               provider_name: str | None, model: str | None, no_cache: bool) -> None:
    path = Path(target).resolve()
    if not path.exists():
        click.secho(f"Error: '{target}' not found", fg="red", err=True)
        raise SystemExit(1)

    # Analyze
    if path.is_dir():
        info = analyze_directory(path)
        file_content = "\n".join(info.file_names).encode()
    else:
        info = analyze_file(path, deep=deep)
        file_content = path.read_bytes()

    # Offline mode
    if offline:
        click.echo(format_offline(info))
        return

    # Resolve provider
    config = load_config()
    prov_name, prov_model = resolve_provider(provider_name, model, config)
    if not prov_name:
        click.secho("No LLM provider configured.", fg="red", err=True)
        click.secho("Run 'ident --config' to set up, or set OPENAI_API_KEY.", err=True)
        raise SystemExit(1)

    # Check cache
    cache = ResponseCache()
    cache_key = make_cache_key(file_content, deep=deep, model=prov_model or "")
    if not no_cache:
        cached = cache.get(cache_key)
        if cached:
            if deep:
                summary, analysis = split_deep_response(cached)
                if json_output:
                    click.echo(format_json(info, purpose=summary, analysis=analysis))
                else:
                    click.echo(format_deep(info, purpose=summary, analysis=analysis))
            else:
                if json_output:
                    click.echo(format_json(info, purpose=cached, analysis=None))
                else:
                    click.echo(format_default(info, purpose=cached))
            return

    # Query LLM
    provider = get_provider(prov_name, prov_model)
    prompt = build_prompt(info, deep=deep)

    try:
        response = await provider.identify(prompt)
    except Exception as e:
        click.secho(f"Error from {prov_name}: {e}", fg="red", err=True)
        raise SystemExit(1)

    # Cache response
    if not no_cache:
        cache.set(cache_key, response)

    # Output
    if deep:
        summary, analysis = split_deep_response(response)
        if json_output:
            click.echo(format_json(info, purpose=summary, analysis=analysis))
        else:
            click.echo(format_deep(info, purpose=summary, analysis=analysis))
    else:
        if json_output:
            click.echo(format_json(info, purpose=response, analysis=None))
        else:
            click.echo(format_default(info, purpose=response))


@click.command()
@click.argument("target", required=False, type=click.Path())
@click.option("--deep", is_flag=True, help="Deep content analysis")
@click.option("--json", "json_output", is_flag=True, help="JSON output")
@click.option("--offline", is_flag=True, help="No LLM, metadata only")
@click.option("--provider", type=click.Choice(["openai", "anthropic", "gemini", "ollama"]), help="LLM provider")
@click.option("--model", help="Model name override")
@click.option("--config", "run_config", is_flag=True, help="Interactive config setup")
@click.option("--no-cache", is_flag=True, help="Skip response cache")
def main(target, deep, json_output, offline, provider, model, run_config, no_cache):
    """Identify files and explain their purpose using AI."""
    if run_config:
        run_interactive_config()
        return
    if not target:
        click.echo("Usage: ident <file_or_directory> [OPTIONS]")
        click.echo("Run 'ident --help' for more information.")
        raise SystemExit(1)
    asyncio.run(_run(target, deep, json_output, offline, provider, model, no_cache))
```

**Step 3: Run all tests**

```bash
cd /home/myang/Source/ident
uv run pytest tests/ -v
```

Expected: All tests pass.

**Step 4: Manual smoke test**

```bash
cd /home/myang/Source/ident
uv run ident --help
uv run ident pyproject.toml --offline
uv run ident src/ --offline
```

Expected: Help text displays. Offline mode shows metadata for file and directory.

**Step 5: Commit**

```bash
cd /home/myang/Source/ident
git add src/ident/cli.py src/ident/prompts.py
git commit -m "feat: wire CLI to analyzer, providers, cache, and output"
```

---

### Task 9: End-to-End Testing

**Files:**
- Create: `tests/test_cli.py`

**Step 1: Write CLI integration tests**

`tests/test_cli.py`:
```python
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
```

**Step 2: Run tests**

```bash
cd /home/myang/Source/ident
uv run pytest tests/ -v
```

Expected: All tests pass.

**Step 3: Commit**

```bash
cd /home/myang/Source/ident
git add tests/test_cli.py
git commit -m "test: add CLI integration tests for offline and error cases"
```

---

### Task 10: Final Polish + Install

**Step 1: Run full test suite**

```bash
cd /home/myang/Source/ident
uv run pytest tests/ -v
```

**Step 2: Test with real LLM (if API key available)**

```bash
cd /home/myang/Source/ident
uv run ident pyproject.toml
uv run ident pyproject.toml --deep
uv run ident src/ --deep
uv run ident pyproject.toml --json
```

**Step 3: Install globally**

```bash
cd /home/myang/Source/ident
uv tool install .
ident --help
```

**Step 4: Final commit**

```bash
cd /home/myang/Source/ident
git add -A
git commit -m "chore: final polish and ready for install"
```
