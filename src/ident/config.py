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


def run_interactive_config(config_path: Path = DEFAULT_CONFIG_PATH) -> None:
    import click
    import httpx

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
        marker = " <-" if p == config.provider else ""
        click.echo(f"  {i}. {p}{marker}")

    choice = click.prompt("\nChoice", type=click.IntRange(1, len(providers)))
    selected = providers[choice - 1]
    config.provider = selected

    if selected == "ollama":
        click.echo(f"\nOllama URL: {config.ollama_url}")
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
            click.secho(f"  {key} found in environment", fg="green")
        else:
            click.secho(f"  {key} not found in environment. Set it before using ident.", fg="yellow")

        model_field = MODEL_FIELD_MAP[selected]
        current_model = getattr(config, model_field)
        new_model = click.prompt(f"Model", default=current_model)
        setattr(config, model_field, new_model)

    save_config(config, config_path)
    click.secho(f"\nConfig saved to {config_path}", fg="green")
