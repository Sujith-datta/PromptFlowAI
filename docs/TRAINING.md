# Optional local LoRA workflow

This is experimental developer tooling. The Windows desktop preview does not bundle PyTorch, PEFT, a trainable checkpoint or a converter. This host has no validated CUDA training configuration. No training has been performed. Core inference and My AI remain independent of this workflow.

Review a generated prompt before choosing Feedback → Approve for training. Training records are distinct from history, ratings and saved memories. Imported records require fresh consent. The script requires ten distinct approved conversations. Review the data for secrets, private information, accidental approvals, low quality or inaccurate answers before training. Never enter a personal credential. Keep backups and adapter files private.

Use an isolated training environment with the app dependencies, a compatible CUDA build of PyTorch, Transformers, PEFT, safetensors and the dependencies of a trusted, locally reviewed [llama.cpp LoRA converter](https://github.com/ggml-org/llama.cpp/blob/master/convert_lora_to_gguf.py). Version compatibility must be qualified on the target GPU. No arbitrary checkpoint code is enabled. Provision the official Qwen3-4B-Instruct-2507 safetensors checkpoint separately. The GGUF copy is used only for evaluation and inference.

The command below requires a separate explicit opt-in per run and launches an interactive local review. Use the optional --at argument with a local ISO date and time for a delayed start. The process must remain open.

```
python -m scripts.train --opt-in --checkpoint "path/to/local/safetensors-directory" --converter "path/to/convert_lora_to_gguf.py"
```

Run with the desktop app closed. Before starting and between optimizer steps, the trainer checks RAM, free disk and power. CUDA and 14 GiB free VRAM are required. A pause-training file in the application data directory pauses between batches. Remove it to resume. A cancel-training file stops the next unpaused batch or use Ctrl+C. Remove control files before another run. Scheduling is per invocation. There is no background training service.

The trainer leaves out every fifth distinct example, adapts attention projections, converts only the adapter, and compares the base and candidate against held-out inputs and general tasks. A human must compare quality, adherence, preference accuracy and general capability. Any regression or missing verdict rejects the candidate. Preference accuracy must improve, and mean candidate latency must stay within 125% of baseline. The lightweight evaluation is a release gate for personal experiments and does not establish broad quality or safety. The trainer writes versioned directories. My AI lists accepted adapters for manual selection. Select another version or None for rollback. My AI can delete the training data and adapters. The original model is never overwritten.
