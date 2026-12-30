from app.services.adapters import approved
from app.core.config import Settings, write_json, read_settings


def test_adapter_gate(tmp_path):
    folder = tmp_path / "adapters" / "100"
    folder.mkdir(parents=True)
    path = folder / "adapter.gguf"
    path.touch()
    assert not approved(tmp_path)
    write_json(folder / "validation.json", {"accepted": False})
    assert not approved(tmp_path)
    write_json(folder / "validation.json", {"accepted": True})
    assert approved(tmp_path) == {"100": path}


def test_long_preference(tmp_path):
    cfg = Settings(instructions="A" * 1980)
    write_json(tmp_path / "settings.json", cfg.model_dump())
    assert read_settings(tmp_path) == cfg
