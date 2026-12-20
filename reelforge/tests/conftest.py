import os
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))


@pytest.fixture(autouse=True)
def isolated_data(tmp_path, monkeypatch):
    """Every test gets its own data dir and offline config; never touches real data or secrets."""
    from reelforge import paths
    from reelforge.config import reload_config

    monkeypatch.setenv("REELFORGE_OFFLINE", "1")
    # Never read the developer's real keychain in tests (also avoids macOS Keychain prompts).
    monkeypatch.setattr("reelforge.secrets.keyring.get_password", lambda *a, **k: None)
    paths.use_data_dir(tmp_path / "data")
    reload_config()
    yield
    os.environ.pop("REELFORGE_OFFLINE", None)
    reload_config()
