from __future__ import annotations

import json
from pathlib import Path
from typing import Any, TypeVar

from pydantic import BaseModel

T = TypeVar("T", bound=BaseModel)


def ensure_dir(path: Path) -> None:
    """Ensure directory exists (mkdir -p behavior)."""

    path.mkdir(parents=True, exist_ok=True)


def load_json(path: Path) -> dict[str, Any]:
    """Load JSON file into dictionary payload."""

    return json.loads(path.read_text(encoding="utf-8"))


def save_json(path: Path, payload: dict[str, Any]) -> None:
    """Serialize dictionary payload to UTF-8 JSON with stable indentation."""

    ensure_dir(path.parent)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


def save_model(path: Path, model: BaseModel) -> None:
    """Dump pydantic model to JSON file."""

    save_json(path, model.model_dump())


def load_model(path: Path, model_cls: type[T]) -> T:
    """Load and validate model instance from JSON file."""

    data = load_json(path)
    return model_cls.model_validate(data)


def save_text(path: Path, text: str) -> None:
    """Save plain text file with UTF-8 encoding."""

    ensure_dir(path.parent)
    path.write_text(text, encoding="utf-8")
