"""Optional per-user Google Colab GPU. No publisher tokens or shared service."""

import base64
import hashlib
import json
import secrets
import threading
import time
import uuid
import webbrowser
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import parse_qs, urlencode, urlsplit

import requests

from app.services.models import check

SCOPE = "https://www.googleapis.com/auth/colaboratory"
ENDPOINT = "https://colaboratory.googleapis.com/mcp"

# The same fixed inference code is included in the interactive notebook.
BOOT = """
import torch
if not torch.cuda.is_available():
    raise RuntimeError("Select a GPU in Runtime > Change runtime type.")
from transformers import AutoTokenizer, AutoModelForCausalLM
model_id = "Qwen/Qwen3-4B-Instruct-2507"
tokenizer = AutoTokenizer.from_pretrained(model_id, trust_remote_code=False)
model = AutoModelForCausalLM.from_pretrained(
    model_id, torch_dtype=torch.float16, device_map={"": 0},
    trust_remote_code=False, use_safetensors=True
).eval()

@torch.inference_mode()
def promptflow(system, content):
    chat = [{"role":"system","content":system},{"role":"user","content":content}]
    prompt = tokenizer.apply_chat_template(chat, tokenize=False, add_generation_prompt=True)
    batch = tokenizer(prompt, add_special_tokens=False, return_tensors="pt").to("cuda")
    count = batch.input_ids.shape[-1]
    if count > 6144:
        raise ValueError("Shorten the input to fit the GPU context.")
    ids = model.generate(**batch, do_sample=False, max_new_tokens=1024,
                         pad_token_id=tokenizer.eos_token_id)[0, count:]
    if len(ids) >= 1024:
        raise ValueError("Generation exceeded the output limit.")
    return tokenizer.decode(ids, skip_special_tokens=True).strip()
print("PF_READY", torch.cuda.get_device_name(0))
"""


def inference_code(system, content):
    # Only the constant template is executable. Text is decoded into data.
    payload = base64.b64encode(json.dumps([system, content]).encode()).decode()
    return (
        "import base64, json\nprint('PF_RESULT', json.dumps(promptflow(*json.loads("
        f"base64.b64decode('{payload}'))), ensure_ascii=True))"
    )


def authorize(client, stop):
    verifier = secrets.token_urlsafe(64)
    state = secrets.token_urlsafe(32)
    challenge = (
        base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest())
        .decode()
        .rstrip("=")
    )
    result = {}

    class Callback(BaseHTTPRequestHandler):
        def setup(self):
            super().setup()
            self.connection.settimeout(3)

        def log_message(self, *args):
            pass

        def do_GET(self):
            url = urlsplit(self.path)
            params = parse_qs(url.query)
            if url.path != "/" or params.get("state") != [state]:
                self.send_error(400)
                return
            result["code"] = params.get("code", [""])[0]
            self.send_response(200)
            self.send_header("Content-Type", "text/plain; charset=utf-8")
            self.send_header("Cache-Control", "no-store")
            self.send_header("Referrer-Policy", "no-referrer")
            self.end_headers()
            self.wfile.write(
                b"Return to PromptFlow AI to check your connection. You can close this tab."
            )

    with HTTPServer(("127.0.0.1", 0), Callback) as server:
        redirect = f"http://127.0.0.1:{server.server_port}/"
        args = dict(client_id=client["client_id"], redirect_uri=redirect)
        query = urlencode(
            dict(
                **args,
                scope=SCOPE,
                response_type="code",
                prompt="select_account",
                state=state,
                code_challenge=challenge,
                code_challenge_method="S256",
            )
        )
        if not webbrowser.open("https://accounts.google.com/o/oauth2/v2/auth?" + query):
            raise ValueError("Open your default browser and try again.")
        server.timeout = 0.25
        deadline = time.monotonic() + 180
        while not result and time.monotonic() < deadline:
            check(stop)
            server.handle_request()
    if not result.get("code"):
        raise ValueError("Google sign-in was declined or timed out.")
    check(stop)
    response = requests.post(
        "https://oauth2.googleapis.com/token",
        data=dict(
            **args,
            client_secret=client["client_secret"],
            code=result["code"],
            code_verifier=verifier,
            grant_type="authorization_code",
        ),
        timeout=20,
        allow_redirects=False,
    )
    if response.status_code != 200:
        raise ValueError(
            "Google rejected sign-in. Check the Desktop OAuth client and test users."
        )
    return response.json()["access_token"]


def decode_reply(response):
    if response.status_code in (401, 403):
        raise ValueError(
            "Google denied access. Check Colab API access, OAuth approval and account policy."
        )
    if response.status_code == 429:
        raise ValueError(
            "Colab quota reached. Wait before reconnecting or switch to local."
        )
    if response.status_code != 200:
        raise ValueError("Colab is unavailable. Check your runtime or switch to local.")
    try:
        if "text/event-stream" in response.headers.get("Content-Type", ""):
            reply = next(
                obj
                for line in response.text.splitlines()
                if line.startswith("data:") and "id" in (obj := json.loads(line[5:]))
            )
        else:
            reply = response.json()
        result = reply["result"]
        if result.get("isError"):
            raise KeyError
        if "structuredContent" in result:
            return result["structuredContent"]
        return json.loads(result["content"][0]["text"])
    except (KeyError, IndexError, ValueError, TypeError, StopIteration):
        raise ValueError(
            "Colab rejected the request. Check GPU access and reconnect."
        ) from None


class Colab:
    def __init__(self):
        self.token = self.session = self.gpu = ""

    def call(self, tool, timeout=30, **arguments):
        try:
            response = requests.post(
                ENDPOINT,
                headers={
                    "Authorization": "Bearer " + self.token,
                    "Accept": "application/json, text/event-stream",
                },
                json={
                    "jsonrpc": "2.0",
                    "id": str(uuid.uuid4()),
                    "method": "tools/call",
                    "params": {"name": tool, "arguments": arguments},
                },
                timeout=(10, timeout),
                allow_redirects=False,
            )
        except requests.RequestException:
            raise ValueError(
                "Could not reach Colab. Check your connection and reconnect."
            ) from None
        return decode_reply(response)

    def execute(self, code, stop):
        check(stop)
        output = []

        def invoke():
            try:
                output.append(
                    self.call(
                        "execute_code",
                        timeout=610,
                        session=self.session,
                        executionId=str(uuid.uuid4()),
                        code=code,
                    )
                )
            except Exception as exc:
                output.append(exc)

        task = threading.Thread(target=invoke, daemon=True)
        task.start()
        while task.is_alive():
            task.join(0.2)
            check(stop)
        check(stop)
        reply = output[0]
        if isinstance(reply, Exception):
            raise reply
        if reply.get("executionError") or reply.get("outputTruncated"):
            raise ValueError(
                "Colab could not finish. Check GPU memory, model download and input length."
            )
        return reply.get("stdout", "").strip()

    def connect(self, path, stop, stage):
        try:
            client = json.loads(path.read_bytes())["installed"]
            if (
                not client["client_id"].endswith(".apps.googleusercontent.com")
                or not client["client_secret"]
            ):
                raise ValueError
        except (OSError, TypeError, ValueError, KeyError, AttributeError):
            raise ValueError(
                "Choose a Google OAuth Desktop client JSON file."
            ) from None
        try:
            self.token = authorize(client, stop)
        except (requests.RequestException, KeyError):
            raise ValueError(
                "Google sign-in failed. Check the network and client configuration."
            ) from None
        check(stop)
        stage("Checking Colab GPU")
        runtimes = self.call("list_runtimes").get("runtimes", [])
        eligible = [
            r
            for r in runtimes
            if r.get("runtimeSpec", {}).get("accelerator")
            in ("T4", "L4", "A100", "V100", "H100", "P100", "A10G", "B200")
        ]
        if len(eligible) != 1:
            raise ValueError(
                "Start one dedicated GPU runtime in Colab, leave it connected, then retry."
            )
        runtime = eligible[0]
        self.session = runtime["name"] + "/sessions/pf-" + uuid.uuid4().hex
        stage("Loading Qwen on Colab")
        if "PF_READY " not in self.execute(BOOT, stop):
            raise ValueError("Could not verify the Colab GPU.")
        self.gpu = runtime["runtimeSpec"]["accelerator"]

    def close(self):
        try:
            if self.session and self.token:
                self.call("delete_session", timeout=8, name=self.session)
        except Exception:
            pass
        finally:
            self.token = self.session = self.gpu = ""

    def load(self, cfg, stop):
        check(stop)
        if not self.gpu:
            raise ValueError("Reconnect to Google Colab.")

    def complete(self, system, content, stop, structured=False, emit=None):
        if structured:
            system += (
                "\nReturn only a valid JSON object without Markdown. Schema: "
                + json.dumps(structured)
            )
        if len(content) + len(system) > 30000:
            raise ValueError("Shorten the request before sending it to Colab.")
        result = self.execute(inference_code(system, content), stop)
        try:
            if not result.startswith("PF_RESULT "):
                raise ValueError
            text = json.loads(result[10:])
            if not isinstance(text, str) or not text.strip():
                raise ValueError
            return text.strip()
        except ValueError:
            raise ValueError("Colab returned an incomplete draft. Try again.") from None
