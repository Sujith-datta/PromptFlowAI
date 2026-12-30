"""Build a portable source handoff without environment files, caches, data or weights."""

from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "dist" / "PromptFlowAI-0.1.5-source.zip"


def main():
    sources = [*ROOT.glob("*.md")]
    sources += [
        ROOT / name
        for name in (
            "LICENSE",
            ".gitignore",
            "launch.py",
            "pyproject.toml",
            "requirements-windows.lock",
        )
    ]
    for folder in (
        ".github",
        "app",
        "assets",
        "config",
        "docs",
        "packaging",
        "scripts",
        "templates",
        "tests",
    ):
        sources.extend(
            path
            for path in (ROOT / folder).rglob("*")
            if path.is_file()
            and not path.is_symlink()
            and "__pycache__" not in path.parts
            and path.suffix
            in {
                ".py",
                ".qml",
                ".json",
                ".md",
                ".yml",
                ".png",
                ".svg",
                ".iss",
                ".sh",
                ".html",
            }
        )
    OUT.parent.mkdir(exist_ok=True)
    with ZipFile(OUT, "w", ZIP_DEFLATED) as archive:
        for path in sorted(sources):
            archive.write(path, Path("PromptFlowAI") / path.relative_to(ROOT))
    with ZipFile(OUT) as archive:
        assert archive.testzip() is None
        print(f"Validated {len(archive.namelist())} source files in {OUT.name}")


if __name__ == "__main__":
    main()
