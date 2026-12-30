"""Rebuild the pinned manifest from reviewed Hugging Face metadata."""

import json
from pathlib import Path

models = {}
for key, name, ram in [
    ("Balanced", "Qwen3-4B-Instruct-2507-GGUF", 3.6),
    ("Lite", "Qwen2.5-1.5B-Instruct-GGUF", 2.0),
    ("Quality", "Qwen2.5-7B-Instruct-GGUF", 6.4),
    ("Small", "faster-whisper-small", 1.3),
    ("Base", "faster-whisper-base", 0.6),
]:
    data = json.loads(Path(".build", name + ".json").read_bytes())
    files = []
    for item in data["siblings"]:
        file = item["rfilename"]
        if "q4_k_m" in file.lower() or file in {
            "model.bin",
            "tokenizer.json",
            "vocabulary.txt",
            "config.json",
        }:
            files.append(
                dict(
                    name=file,
                    size=item["size"],
                    digest=item["lfs"]["sha256"] if item.get("lfs") else item["blobId"],
                )
            )
    assert files
    models[key] = dict(
        repo=data["id"],
        revision=data["sha"],
        license=data["cardData"]["license"],
        ram=ram,
        files=files,
    )
data = json.loads(Path(".build/e5.json").read_bytes())
files = [
    dict(
        name=Path(f["rfilename"]).name,
        remote=f["rfilename"],
        size=f["size"],
        digest=f["lfs"]["sha256"],
    )
    for f in data["siblings"]
    if f["rfilename"] in ("onnx/model_qint8_avx512_vnni.onnx", "tokenizer.json")
]
models["Memory"] = dict(
    repo=data["id"], revision=data["sha"], license="mit", ram=0.45, files=files
)
Path("config/models.json").write_text(json.dumps(models, indent=2))
