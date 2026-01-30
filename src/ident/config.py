from __future__ import annotations

import json
import os
from dataclasses import asdict, dataclass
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
    if cli_provider:
        model = cli_model or getattr(config, MODEL_FIELD_MAP.get(cli_provider, ""), None)
        return cli_provider, model

    if config.provider:
        model = cli_model or getattr(config, MODEL_FIELD_MAP.get(config.provider, ""), None)
        return config.provider, model

    env_order = [
        ("openai", "OPENAI_API_KEY"),
        ("anthropic", "ANTHROPIC_API_KEY"),
        ("gemini", "GEMINI_API_KEY"),
    ]
    for name, key in env_order:
        if os.environ.get(key):
            model = cli_model or getattr(config, MODEL_FIELD_MAP[name], None)
            return name, model

    return None, None
