import pytest
from app.core.config import Settings, read_settings, write_json


def test_config(tmp_path):
    settings = Settings()
    with pytest.raises(ValueError):
        settings.budget = 0
    write_json(tmp_path / "settings.json", settings.model_dump())
    assert read_settings(tmp_path) == settings
    (tmp_path / "settings.json").write_text("invalid")
    assert read_settings(tmp_path) == Settings()
    assert (tmp_path / "settings.invalid.json").exists()
