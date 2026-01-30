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
