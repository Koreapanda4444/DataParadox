"""Safe configuration files and atomic, non-overwriting local writes."""

import json
import os
import tempfile
from pathlib import Path

import yaml
from .identity import normalize


class ConfigError(ValueError):
    pass


class UniqueKeyLoader(yaml.SafeLoader):
    pass


def _mapping(loader, node, deep=False):
    result = {}
    for keynode, valnode in node.value:
        key = loader.construct_object(keynode, deep=deep)
        if not isinstance(key, str) or key in result:
            raise ConfigError("configuration keys must be unique strings")
        result[key] = loader.construct_object(valnode, deep=deep)
    return result


UniqueKeyLoader.add_constructor(yaml.resolver.BaseResolver.DEFAULT_MAPPING_TAG, _mapping)


def load_config(path):
    path = Path(path)
    if path.stat().st_size > 1024 * 1024:
        raise ConfigError("configuration exceeds 1 MiB")
    try:
        data = yaml.load(path.read_text(encoding="utf-8"), Loader=UniqueKeyLoader)
    except yaml.YAMLError as exc:
        raise ConfigError("invalid or unsafe YAML/JSON") from exc
    if not isinstance(data, dict):
        raise ConfigError("configuration must be an object")
    return data


def atomic_write(path, content: str | bytes, *, overwrite=False):
    path = Path(path).absolute()
    if path.is_symlink() or (path.exists() and not overwrite):
        raise ConfigError("output_exists_or_is_symlink")
    path.parent.mkdir(parents=True, exist_ok=True)
    raw = content.encode("utf-8") if isinstance(content, str) else content
    fd, tmp = tempfile.mkstemp(prefix=".dataparadox-", dir=path.parent)
    try:
        with os.fdopen(fd, "wb") as stream:
            stream.write(raw)
            stream.flush()
            os.fsync(stream.fileno())
        if overwrite:
            os.replace(tmp, path)
        else:
            os.link(tmp, path)
    finally:
        Path(tmp).unlink(missing_ok=True)


def save_config(path, data):
    path = Path(path)
    normalized = normalize(data)
    if path.suffix.lower() in (".yaml", ".yml"):
        content = yaml.safe_dump(normalized, allow_unicode=True, sort_keys=True)
    elif path.suffix.lower() == ".json":
        content = json.dumps(normalized, ensure_ascii=False, indent=2, allow_nan=False) + "\n"
    else:
        raise ConfigError("configuration output must be JSON or YAML")
    atomic_write(path, content)
