from __future__ import annotations

import json
from pathlib import Path

import pytest

from src.signalpilot.models import RawItem


@pytest.fixture
def project_root() -> Path:
    return Path(__file__).resolve().parents[1]


@pytest.fixture
def raw_item(project_root: Path) -> RawItem:
    raw_path = project_root / "data" / "mock" / "raw_items.json"
    data = json.loads(raw_path.read_text(encoding="utf-8"))
    return RawItem.from_dict(data[0])

