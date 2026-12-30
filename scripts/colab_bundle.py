"""Generate a self-contained notebook with no account credentials or saved outputs."""

import json
from pathlib import Path

from app.ai.conversation.interview import DIRECT
from app.ai.llm.colab import BOOT


def notebook():
    cells = []

    def add(source, kind="code"):
        cell = dict(cell_type=kind, metadata={}, source=source.strip().splitlines(True))
        if kind == "code":
            cell.update(execution_count=None, outputs=[])
        cells.append(cell)

    add(
        """# PromptFlow AI · Personal GPU
Sign in to your own Google account. Choose **Runtime → Change runtime type → GPU** and connect.
Google processes the text you enter. Avoid confidential information. GPU availability and charges depend on your account.

**Desktop connection** — Run only the first setup cell if dependencies are needed, then connect from PromptFlow. Leave this runtime open. The app loads Qwen in its own session.

**Notebook only** — Run all three cells. Repeat the final cell for another prompt. Loading Qwen3 4B downloads about 8 GB into the runtime. Avoid running both modes together.

When done, disconnect the app, clear any saved outputs and choose **Runtime → Disconnect and delete runtime**.""",
        "markdown",
    )
    add('%pip install -q "transformers==4.57.3" "accelerate==1.12.0"')
    add(BOOT)
    add(f"""brief = input("Describe your idea and any constraints: ").strip()
if brief:
    print(promptflow({DIRECT!r}, brief))""")
    return dict(
        nbformat=4,
        nbformat_minor=4,
        cells=cells,
        metadata=dict(
            accelerator="GPU",
            kernelspec=dict(name="python3", display_name="Python 3", language="python"),
        ),
    )


if __name__ == "__main__":
    Path(".build").mkdir(exist_ok=True)
    Path(".build/PromptFlow GPU.ipynb").write_text(
        json.dumps(notebook(), indent=2), encoding="utf8"
    )
