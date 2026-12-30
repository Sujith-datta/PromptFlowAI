"""Run from the project root, inside the build environment."""

import sys, subprocess, os, shutil
from pathlib import Path
from importlib.metadata import distributions
from PySide6.QtGui import QGuiApplication, QIcon
from PySide6.QtCore import QSize

folder = Path(".build")
folder.mkdir(exist_ok=True)
app = QGuiApplication([])
icon = QIcon("assets/logo/mark.svg")
if os.name == "nt":
    assert icon.pixmap(QSize(256, 256)).save(str(folder / "mark.ico"), "ICO")
notices = folder / "notices"
notices.mkdir(exist_ok=True)
with (notices / "INVENTORY.txt").open("w", encoding="utf8") as out:
    for dist in distributions():
        name = dist.metadata["Name"]
        print(
            name,
            dist.version,
            dist.metadata.get("License-Expression")
            or dist.metadata.get("License", "See upstream"),
            file=out,
        )
        for entry in dist.files or []:
            if "dist-info/" in str(entry) and any(
                k in entry.name.lower() for k in ("license", "copying", "notice")
            ):
                dest = notices / name / str(entry).split("dist-info/")[-1]
                dest.parent.mkdir(exist_ok=True, parents=True)
                if Path(dist.locate_file(entry)).is_file():
                    shutil.copyfile(dist.locate_file(entry), dest)
cmd = [
    sys.executable,
    "-m",
    "PyInstaller",
    "--noconfirm",
    "--windowed",
    "--onedir",
    "--name",
    "PromptFlowAI",
    "--noupx",
    "--collect-all",
    "llama_cpp",
    "--collect-all",
    "faster_whisper",
    "--collect-binaries",
    "ctranslate2",
    "--collect-binaries",
    "onnxruntime",
    "--hidden-import",
    "PySide6.QtSvg",
    "--hidden-import",
    "PySide6.QtQuick",
    "--hidden-import",
    "PySide6.QtQuickControls2",
    "--exclude-module",
    "torch",
    "--exclude-module",
    "tensorflow",
    "--exclude-module",
    "pytest",
    "--exclude-module",
    "matplotlib",
]
if os.name == "nt":
    import comtypes.client

    comtypes.client.GetModule("UIAutomationCore.dll")
    cmd += [
        "--hidden-import",
        "comtypes.gen.UIAutomationClient",
        "--hidden-import",
        "comtypes.gen._944DE083_8FB8_45CF_BCB7_C477ACB2F897_0_1_0",
        "--icon",
        str(folder / "mark.ico"),
        "--hidden-import",
        "win32com.client",
        "--hidden-import",
        "pythoncom",
    ]
if sys.platform == "darwin":
    notebook = Path("docs/PromptFlow GPU.ipynb")
    if notebook.exists():
        cmd += ["--add-data", str(notebook) + os.pathsep + "docs"]
    iconset = folder / "mark.iconset"
    iconset.mkdir(exist_ok=True)
    for size in (16, 32, 128, 256, 512):
        for scale in (1, 2):
            suffix = "@2x" if scale == 2 else ""
            name = iconset / f"icon_{size}x{size}{suffix}.png"
            if not icon.pixmap(size * scale, size * scale).save(str(name)):
                raise RuntimeError(f"Failed to render {name}")
    subprocess.run(["iconutil", "-c", "icns", str(iconset)], check=True)
    cmd += ["--osx-bundle-identifier", "local.promptflow.ai",
            "--icon", str(folder / "mark.icns"),
            "--hidden-import", "pynput.keyboard._darwin",
            "--hidden-import", "pynput.mouse._darwin",
            "--hidden-import", "pynput._util.darwin",
            "--collect-all", "_sounddevice_data"]
for path in ["app/ui", "assets", "templates", "config", ".build/notices"]:
    cmd += ["--add-data", path + os.pathsep + path.replace(".build/", "")]
if "--stage" in sys.argv:
    cmd += ["--distpath", str(folder / "stage")]
subprocess.run(cmd + ["launch.py"], check=True)
