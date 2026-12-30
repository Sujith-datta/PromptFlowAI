import json, os, sys
from pathlib import Path
from typing import Literal
from platformdirs import user_data_path
from app.core.protect import protect, reveal
from pydantic import BaseModel, Field, ConfigDict, ValidationError

ROOT = Path(__file__).resolve().parents[2]
CATALOG = json.loads((ROOT / "config/models.json").read_bytes())
MAC = sys.platform == "darwin"
MOD = "Cmd+Alt+" if MAC else "Ctrl+Alt+"


class Settings(BaseModel):
    model_config = ConfigDict(validate_assignment=True, extra="forbid")
    onboarded: bool = False
    model: Literal["Balanced", "Lite", "Quality", "Advanced"] = "Balanced"
    custom: str = ""
    speech: Literal["Small", "Base"] = "Small"
    context: Literal[2048, 4096, 8192, 16384] = 4096
    threads: int = Field(0, ge=0, le=64)
    budget: int = Field(7, ge=3, le=64)
    unload: int = Field(5, ge=1, le=60)
    backend: Literal["Auto", "CPU", "GPU"] = "Auto"
    battery: bool = False
    low: bool = False
    language: Literal["Auto", "English", "Hindi", "Telugu"] = "Auto"
    voice: str = ""
    speaker: str = "Default"
    microphone: str = "Default"
    volume: int = Field(80, ge=0, le=100)
    speed: int = Field(0, ge=-80, le=80)
    speak: bool = True
    handsfree: bool = False
    followups: bool = False
    autoInsert: bool = False
    chatgptInsert: bool = sys.platform == "win32"
    voiceAuto: bool = sys.platform == "win32"
    inputMode: Literal["Prompt", "Dictation"] = "Prompt"
    handsKey: str = MOD + "D"
    ballX: int = -1
    ballY: int = -1
    history: bool = True
    insertion: bool = False
    checklist: bool = True
    instructions: str = Field("", max_length=2000)
    theme: Literal["Dark", "Light", "System"] = "Dark"
    accent: str = Field("#73E1BC", pattern=r"^#[0-9a-fA-F]{6}$")
    reduced: bool = False
    opacity: int = Field(96, ge=60, le=100)
    top: bool = True
    platform: str = "Auto"
    template: str = "Auto"
    toggle: str = MOD + "Space"
    generate: str = MOD + "Enter"
    copyKey: str = MOD + "C"
    insert: str = MOD + "V"
    startup: bool = False
    storage: int = Field(2000, ge=50, le=1000000)
    retention: int = Field(0, ge=0, le=3650)
    personalization: bool = True
    adapter: str = "None"


def data_path():
    path = user_data_path("PromptFlowAI", appauthor=False)
    path.mkdir(parents=True, exist_ok=True, mode=0o700)
    return path


def read_settings(folder):
    file = folder / "settings.json"
    if not file.exists():
        return Settings()
    try:
        values = json.loads(file.read_bytes())
        if isinstance(values, dict) and isinstance(values.get("instructions"), str):
            values["instructions"] = reveal(values["instructions"])
        return Settings.model_validate(values)
    except (ValidationError, ValueError):
        file.replace(folder / "settings.invalid.json")
        return Settings()


def write_json(path, data):
    if path.name == "settings.json" and "instructions" in data:
        data = dict(data, instructions=protect(data["instructions"]))
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf8")
    if os.name != "nt":
        tmp.chmod(0o600)
    tmp.replace(path)
