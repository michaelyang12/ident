# ident — AI-powered file identification CLI

## Overview

`ident` is a CLI tool that identifies files and explains their purpose using LLM APIs. It goes beyond the unix `file` command by providing context-aware, human-readable explanations.

## CLI Interface

```bash
ident <file>                    # Quick identification (metadata → LLM one-liner)
ident <file> --deep             # Deep content analysis (metadata + content → LLM)
ident <directory>               # Directory/project identification
ident <file> --json             # JSON output
ident <file> --deep --json      # Deep analysis as JSON
ident <file> --offline          # No LLM, metadata + MIME only
ident <file> --provider X       # Override provider
ident <file> --model X          # Override model
ident --config                  # Interactive provider/model setup
ident --no-cache                # Skip response cache
```

## Output Format

### Default mode

```
somefile.yaml · YAML · 2.4 KB
→ Docker Compose config that orchestrates 3 services (postgres, redis, api)
```

File info on first line (dim), arrow + LLM-generated purpose on second line.

### Deep mode

```
 somefile.yaml  YAML · 2.4 KB · Modified Dec 15, 2025

 Docker Compose configuration defining 3 services
 (postgres, redis, api) with volume mounts and a shared network.

 Details
  - Services: postgres (5432), redis (6379), api (8080)
  - api builds from ./Dockerfile
  - Named volumes for data persistence
  - Environment from .env file
  - Startup order: postgres → redis → api
```

Expanded summary paragraph + structured bullet details. Color-coded sections (dim for file info, normal for summary, accent for details).

### Directory mode

Default:
```
my-project/ · 47 files · 1.2 MB
→ Next.js 14 app with TypeScript, Prisma ORM, and Tailwind CSS
```

Deep:
```
 my-project/  47 files · 1.2 MB

 Next.js 14 application using App Router with TypeScript.
 Prisma ORM for database access, Tailwind CSS for styling.

 Structure
  - 12 .ts files (components + API routes)
  - 8 .json configs (package.json, tsconfig, etc.)
  - 6 .yaml (CI/CD workflows)
  - Prisma schema with 4 models
```

### JSON output

```json
{
  "file": "somefile.yaml",
  "type": "YAML",
  "mime": "text/yaml",
  "size": 2413,
  "size_human": "2.4 KB",
  "modified": "2025-12-15T14:30:00Z",
  "purpose": "Docker Compose config that orchestrates 3 services (postgres, redis, api)",
  "analysis": null
}
```

`analysis` populated in `--deep` mode with the detailed breakdown.

## Architecture

### Project structure

```
ident/
├── pyproject.toml
├── src/
│   └── ident/
│       ├── __init__.py
│       ├── cli.py           # CLI parsing (click)
│       ├── analyzer.py      # Metadata extraction + magic bytes
│       ├── providers/
│       │   ├── __init__.py
│       │   ├── base.py      # Abstract provider interface
│       │   ├── openai.py
│       │   ├── anthropic.py
│       │   ├── ollama.py
│       │   └── gemini.py
│       ├── config.py        # Config loading/saving + interactive setup
│       ├── output.py        # Terminal formatting
│       └── cache.py         # SHA256-based response cache
```

### Analyzer (`analyzer.py`)

Extracts file metadata:
- Name, extension, full path
- Size (bytes + human-readable)
- MIME type via `python-magic` (libmagic)
- Created/modified timestamps
- Permissions
- For text files: first 10 lines (default) or 100 lines (deep)
- For directories: file listing, count by extension, total size
- Encoding detection via `charset-normalizer`

### Provider interface (`providers/base.py`)

```python
class Provider(ABC):
    @abstractmethod
    async def identify(self, prompt: str) -> str: ...

    @classmethod
    def env_key(cls) -> str | None: ...
```

Each provider wraps its official SDK.

### LLM prompt strategy

**Default mode** — metadata only:
> Given this file metadata, identify what this file is and what it's used for. One sentence.

**Deep mode** — metadata + content:
> Analyze this file in detail. Provide a summary paragraph and structured bullet points covering key details.

**Directory mode** — file tree + type distribution:
> Identify what this project/directory is. Summarize its purpose and tech stack.

### Provider config

**Config file:** `~/.config/ident/config.json`

```json
{
  "provider": "openai",
  "openai_model": "gpt-5.1",
  "anthropic_model": "claude-sonnet-4-20250514",
  "ollama_model": "llama3.2",
  "ollama_url": "http://localhost:11434",
  "gemini_model": "gemini-2.0-flash"
}
```

**Resolution order:**
1. CLI flags (`--provider`, `--model`)
2. Config file
3. Auto-detect from env vars (OPENAI_API_KEY → ANTHROPIC_API_KEY → GEMINI_API_KEY → Ollama localhost)
4. Error: "Run `ident --config` to set up"

**`ident --config` flow** (matching knock's pattern):
1. Show current config
2. Select provider
3. Validate API key / Ollama connection
4. Select model (Ollama: fetch available models dynamically)
5. Save config

### Cache (`cache.py`)

- Key: SHA256(file content + mode + model name)
- Location: `~/.cache/ident/`
- Bypass with `--no-cache`

## Dependencies

- `click` — CLI framework
- `python-magic` — MIME/magic byte detection
- `charset-normalizer` — encoding detection
- `openai` — OpenAI SDK
- `anthropic` — Anthropic SDK
- `google-genai` — Gemini SDK
- `ollama` — Ollama SDK
- `httpx` — async HTTP (used by SDKs)
- `rich` — terminal colors (just Colors/Style, no panels)

## Installation

```bash
cd ident && uv tool install .
# or
pip install .
```

Entry point defined in `pyproject.toml`:
```toml
[project.scripts]
ident = "ident.cli:main"
```
