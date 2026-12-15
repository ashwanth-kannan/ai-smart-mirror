import shutil
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


@pytest.fixture
def cfg(tmp_path):
    from smart_mirror.config import load_config

    path = tmp_path / "config.yaml"
    shutil.copy(ROOT / "config.example.yaml", path)
    return load_config(path)
