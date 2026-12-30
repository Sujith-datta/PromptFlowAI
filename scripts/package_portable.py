"""Archive and verify the existing portable Windows build in place."""

import tomllib
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

ROOT = Path(__file__).resolve().parents[1]
DIST = ROOT / "dist"


def main():
    version = tomllib.loads((ROOT / "pyproject.toml").read_text("utf-8"))["project"][
        "version"
    ]
    app = DIST / "PromptFlowAI"
    output = DIST / f"PromptFlowAI-{version}-win-x64-Portable.zip"
    files = [p for p in app.rglob("*") if p.is_file()]
    if any(
        p.is_symlink()
        or p.suffix.lower() in {".sqlite3", ".gguf", ".wav", ".part", ".lock"}
        or p.name == "settings.json"
        for p in files
    ):
        raise RuntimeError("Unexpected user data in bundle")
    with ZipFile(output, "x", compression=ZIP_DEFLATED, compresslevel=2) as archive:
        for path in sorted(files):
            archive.write(path, path.relative_to(DIST).as_posix())
        archive.write(ROOT / "LICENSE", "PromptFlowAI/LICENSE.txt")
        archive.writestr(
            "PromptFlowAI/Start here.txt",
            f"PromptFlow AI {version} for Windows x64\r\n\r\n"
            "Extract the full ZIP before opening PromptFlowAI.exe. Keep _internal next to it. "
            "Your models, history and preferences remain in your Windows user profile. "
            "On a new computer use Models to install local model files.\r\n",
        )
    with ZipFile(output) as archive:
        assert archive.testzip() is None
        assert (
            archive.read("PromptFlowAI/PromptFlowAI.exe")
            == (app / "PromptFlowAI.exe").read_bytes()
        )
        assert version.encode() in archive.read(
            "PromptFlowAI/_internal/app/ui/pages/SystemInfo.qml"
        )
        print(output, "verified", len(archive.namelist()), "files")


if __name__ == "__main__":
    main()
