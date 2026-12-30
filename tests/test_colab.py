import json
import threading
from types import SimpleNamespace

import pytest

from app.ai.llm import colab
from scripts.colab_bundle import notebook


def test_code_data_boundary(capsys):
    injection = "' ); raise Exception('bad') #\nతెలుగు"
    code = colab.inference_code("instruction", injection)
    assert injection not in code
    exec(code, {"promptflow": lambda system, content: content})
    assert json.loads(capsys.readouterr().out[10:]) == injection


def test_notebook():
    cells = notebook()["cells"]
    for cell in cells[2:]:
        compile("".join(cell["source"]), "notebook", "exec")
        assert not cell["outputs"]


@pytest.mark.parametrize("accelerator", ["T4", "NONE"])
def test_session(monkeypatch, tmp_path, accelerator):
    path = tmp_path / "client.json"
    path.write_text(
        json.dumps(
            {
                "installed": {
                    "client_id": "test.apps.googleusercontent.com",
                    "client_secret": "fixture",
                }
            }
        )
    )
    monkeypatch.setattr(colab, "authorize", lambda *_: "fixture")
    calls = []

    def post(url, headers, json, **kw):
        assert url == colab.ENDPOINT and headers["Authorization"] == "Bearer fixture"
        args = json["params"]
        calls.append(args)
        result = {
            "list_runtimes": {
                "runtimes": [
                    {
                        "runtimeSpec": {"accelerator": accelerator},
                        "name": "runtimes/test",
                    }
                ]
            },
            "execute_code": {
                "stdout": "PF_READY T4"
                if args["arguments"].get("code") == colab.BOOT
                else 'PF_RESULT "draft"'
            },
            "delete_session": {},
        }[args["name"]]
        return SimpleNamespace(
            status_code=200,
            headers={},
            json=lambda: {"result": {"structuredContent": result}},
        )

    monkeypatch.setattr(colab.requests, "post", post)
    model = colab.Colab()
    stop = threading.Event()
    if accelerator == "NONE":
        with pytest.raises(ValueError, match="dedicated"):
            model.connect(path, stop, lambda *_: None)
        assert len(calls) == 1
        return
    model.connect(path, stop, lambda *_: None)
    assert model.complete("instruction", "idea", stop) == "draft"
    session = model.session
    model.close()
    assert calls[-1] == {"name": "delete_session", "arguments": {"name": session}}
    assert not model.token and not model.session


@pytest.mark.parametrize("status", [401, 403, 429, 500])
def test_google_failure(status):
    with pytest.raises(ValueError):
        colab.decode_reply(SimpleNamespace(status_code=status))
