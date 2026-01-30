import tempfile
from pathlib import Path

from ident.cache import ResponseCache, make_cache_key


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
    key1 = make_cache_key(b"file content", deep=False, model="gpt-5.1")
    key2 = make_cache_key(b"file content", deep=True, model="gpt-5.1")
    key3 = make_cache_key(b"file content", deep=False, model="gpt-4o")
    assert key1 != key2
    assert key1 != key3
