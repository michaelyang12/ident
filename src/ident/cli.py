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
