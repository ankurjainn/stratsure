"""The app handles client data, so Streamlit must not send usage statistics."""
import tomllib
from pathlib import Path

CONFIG = Path(__file__).resolve().parents[1] / ".streamlit" / "config.toml"


def test_usage_stats_disabled():
    assert tomllib.loads(CONFIG.read_text(encoding="utf-8"))["browser"]["gatherUsageStats"] is False
