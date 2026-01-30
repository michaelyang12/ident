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
