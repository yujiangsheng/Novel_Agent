from __future__ import annotations

from pathlib import Path

from novel_agent.models import NovelState
from novel_agent.utils.io import load_model, save_model


class StateStore:
    def __init__(self, root: Path) -> None:
        self.state_path = root / "state" / "novel_state.json"

    def save(self, state: NovelState) -> None:
        state.touch()
        save_model(self.state_path, state)

    def load(self) -> NovelState:
        return load_model(self.state_path, NovelState)

    def exists(self) -> bool:
        return self.state_path.exists()
