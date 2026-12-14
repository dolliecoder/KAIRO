"""Plugins: small Python files that add new voice commands. Say "load plugin <path or link>"."""
import os

import requests

from .log import log

LOADED: dict[str, dict] = {}


def load_plugin(source: str) -> str:
    """Loads a plugin from a file path or from a web link and runs it."""
    source = source.strip().strip('"')
    if source.startswith(("http://", "https://")):
        code = requests.get(source, verify=False, timeout=30).text
    else:
        with open(os.path.expanduser(source), encoding="utf-8") as f:
            code = f.read()
    namespace: dict = {}
    exec(code, namespace)
    LOADED[source] = namespace
    log("Plugins", f"loaded {source} ({len(code)} characters)")
    return f"प्लगइन चालू: {source}"


def call(name: str, argument: str) -> str:
    """Runs a command that a plugin defined, by the name the user said."""
    for namespace in LOADED.values():
        fn = namespace.get(name)
        if callable(fn):
            return str(fn(argument))
    return "ऐसा कोई प्लगइन कमांड नहीं मिला।"
