"""Optional source-only LoRA workflow. Never imports model code, never downloads checkpoints."""

import argparse, datetime, json, os, shutil, subprocess, sys, time, threading
from pathlib import Path
import psutil
from app.core.config import data_path, read_settings, write_json
from app.core.protect import reveal
from app.database.history import History
from app.database.personal import Personal, safe
from app.ai.conversation.interview import GENERATE


def gate(folder, cfg):
    power = psutil.sensors_battery()
    if power and not power.power_plugged:
        raise RuntimeError("Connect AC power before training.")
    if psutil.virtual_memory().available < 6 * 2**30:
        raise MemoryError("Training requires 6 GiB free host RAM.")
    if shutil.disk_usage(folder).free < 2 * 2**30:
        raise RuntimeError("Training requires 2 GiB free disk space.")
    if cfg.model != "Balanced":
        raise RuntimeError("Trainer supports Balanced Qwen3 4B only.")


def run(args):
    folder = data_path()
    cfg = read_settings(folder)
    if not args.opt_in:
        raise PermissionError("Provide explicit --opt-in for this run.")
    if args.at:
        start = datetime.datetime.fromisoformat(args.at)
        while datetime.datetime.now() < start:
            time.sleep(5)
    gate(folder, cfg)
    h = History(folder)
    p = Personal(h, folder)
    p.reserve(cfg, 65_000_000)
    examples = [
        json.loads(safe(reveal(row[0])))
        for row in p.db.execute("SELECT body FROM examples ORDER BY thread")
    ]
    examples = list(
        {json.dumps(pair["input"], sort_keys=True): pair for pair in examples}.values()
    )
    if len(examples) < 10:
        raise ValueError("Approve at least ten distinct examples.")
    from app.services.models import Models

    model = Models(folder).validated("Balanced", threading.Event())
    checkpoint = args.checkpoint.resolve(strict=True)
    if not checkpoint.is_dir() or not list(checkpoint.glob("*.safetensors")):
        raise ValueError("Supply a complete local safetensors checkpoint.")
    os.environ.update(HF_HUB_OFFLINE="1", HF_HUB_DISABLE_TELEMETRY="1")
    import torch
    from peft import LoraConfig, get_peft_model
    from transformers import AutoModelForCausalLM, AutoTokenizer

    if not torch.cuda.is_available() or torch.cuda.mem_get_info()[0] < 14 * 2**30:
        raise RuntimeError("CUDA with 14 GiB free VRAM required.")
    tokenizer = AutoTokenizer.from_pretrained(
        checkpoint, local_files_only=True, trust_remote_code=False
    )
    base = AutoModelForCausalLM.from_pretrained(
        checkpoint,
        torch_dtype=torch.float16,
        use_safetensors=True,
        local_files_only=True,
        trust_remote_code=False,
    ).to("cuda")
    if base.config.model_type != "qwen3" or base.config.hidden_size != 2560:
        raise ValueError("Expected a Qwen3-4B-Instruct-2507 checkpoint.")
    adapter = get_peft_model(
        base,
        LoraConfig(
            task_type="CAUSAL_LM",
            r=8,
            lora_alpha=16,
            target_modules=["q_proj", "v_proj"],
            lora_dropout=0.05,
        ),
    )
    optimizer = torch.optim.AdamW(
        (v for v in adapter.parameters() if v.requires_grad), lr=2e-5
    )

    def messages(pair):
        return [
            {"role": "system", "content": GENERATE},
            {
                "role": "user",
                "content": json.dumps(
                    {"transcript": pair["input"], "selected_platform": pair["target"]},
                    ensure_ascii=False,
                ),
            },
        ]

    held = examples[::5]
    adapter.train()
    for i, pair in enumerate(examples):
        if i % 5 == 0:
            continue
        while (folder / "pause-training").exists():
            time.sleep(1)
        if (folder / "cancel-training").exists():
            return
        gate(folder, cfg)
        turns = messages(pair)
        prefix = tokenizer.apply_chat_template(turns, add_generation_prompt=True)
        full = tokenizer.apply_chat_template(
            turns + [{"role": "assistant", "content": pair["output"]}]
        )
        if len(full) > 2048 or full[: len(prefix)] != prefix:
            raise ValueError("Example too long or incompatible tokenizer template.")
        tokens = torch.tensor([full], device="cuda")
        labels = tokens.clone()
        labels[:, : len(prefix)] = -100
        optimizer.zero_grad()
        loss = adapter(input_ids=tokens, labels=labels, use_cache=False).loss
        if not torch.isfinite(loss):
            raise RuntimeError("Training diverged.")
        loss.backward()
        torch.nn.utils.clip_grad_norm_(adapter.parameters(), 1.0)
        optimizer.step()
    version = folder / "adapters" / str(time.time_ns())
    version.mkdir(parents=True, mode=0o700)
    adapter.save_pretrained(version, safe_serialization=True)
    del adapter, base, optimizer, loss
    torch.cuda.empty_cache()
    out = version / "adapter.gguf"
    subprocess.run(
        [
            sys.executable,
            str(args.converter.resolve(strict=True)),
            "--base",
            str(checkpoint),
            "--outfile",
            str(out),
            str(version),
        ],
        check=True,
    )
    from llama_cpp import Llama

    evaluation = [messages(x) for x in held] + [
        [{"role": "user", "content": "Return only the result of 13 times 11."}],
        [
            {
                "role": "user",
                "content": "Summarize the water cycle in exactly three short bullet points.",
            }
        ],
    ]
    results = []
    for lora in (None, str(out)):
        with Llama(
            model_path=str(model), lora_path=lora, n_ctx=4096, verbose=False
        ) as runner:
            samples = []
            for turns in evaluation:
                start = time.monotonic()
                result = runner.create_chat_completion(
                    messages=turns, max_tokens=768, temperature=0.0
                )
                samples.append(
                    (
                        result["choices"][0]["message"]["content"],
                        time.monotonic() - start,
                    )
                )
            results.append(samples)
    for i, turns in enumerate(evaluation):
        print("INPUT", turns[-1]["content"])
        if i < len(held):
            print("REFERENCE", held[i]["output"])
        print("BASE", results[0][i], "CANDIDATE", results[1][i])
    # Require the operator to compare held-out results. No automatic quality scores.
    checks = {
        k: input(k + " [better/equal/worse] ").strip().lower()
        for k in (
            "quality",
            "instruction following",
            "preference accuracy",
            "general capability",
        )
    }
    latency = [sum(t for _, t in batch) / len(batch) for batch in results]
    accepted = (
        all(v in ("better", "equal") for v in checks.values())
        and checks["preference accuracy"] == "better"
        and latency[1] <= latency[0] * 1.25
    )
    write_json(
        version / "validation.json",
        dict(accepted=accepted, checks=checks, latency=latency, held=len(held)),
    )
    print(version, "available for selection" if accepted else "rejected")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--opt-in", action="store_true")
    parser.add_argument("--checkpoint", required=True, type=Path)
    parser.add_argument(
        "--converter",
        required=True,
        type=Path,
        help="Trusted local llama.cpp convert_lora_to_gguf.py",
    )
    parser.add_argument("--at", help="Local ISO datetime for this run")
    run(parser.parse_args())
