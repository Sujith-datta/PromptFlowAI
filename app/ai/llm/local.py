import gc, time
from pathlib import Path
import psutil
from app.hardware.runtime import plan, threads, GIB
from app.services.models import check


class Local:
    def __init__(self, models):
        self.models = models
        self.handle = None
        self.key = None
        self.metrics = {}
        self.benchmarks = {}

    def close(self):
        if self.handle:
            self.handle.close()
        self.key = self.handle = None
        gc.collect()

    def load(self, cfg, stop):
        key = (
            cfg.personalization,
            cfg.adapter,
            cfg.model,
            cfg.context,
            cfg.threads,
            cfg.backend,
            cfg.budget,
            cfg.low,
            cfg.battery,
            cfg.custom,
        )
        if (
            self.handle
            and self.key == key
            and psutil.virtual_memory().available > 1.4 * GIB
        ):
            return
        self.close()
        name, ctx = plan(cfg, self.models, psutil.virtual_memory().available / GIB)
        path = (
            Path(cfg.custom)
            if name == "Advanced"
            else self.models.validated(name, stop)
        )
        with path.open("rb") as f:
            if f.read(4) != b"GGUF":
                raise ValueError("Invalid GGUF header")
        import llama_cpp as lc

        check(stop)
        t = time.monotonic()
        gpu = (
            lc.llama_supports_gpu_offload()
            and cfg.backend != "CPU"
            and not cfg.battery
            and not cfg.low
        )
        from app.services.adapters import approved

        selected = (
            approved(self.models.root.parent).get(cfg.adapter)
            if name == "Balanced" and cfg.personalization
            else None
        )

        def create(layers):
            return lc.Llama(
                lora_path=str(selected) if selected else None,
                model_path=str(path),
                n_ctx=ctx,
                n_threads=threads(cfg),
                n_threads_batch=threads(cfg),
                n_batch=min(512, ctx),
                n_gpu_layers=layers,
                use_mmap=True,
                verbose=False,
            )

        if gpu and cfg.backend == "Auto":
            bench_key = (str(path), ctx, threads(cfg), str(selected))
            if bench_key not in self.benchmarks:
                samples = {}
                for layers in (0, -1):
                    check(stop)
                    try:
                        with create(layers) as candidate:
                            candidate("Local benchmark", max_tokens=2, temperature=0)
                            start = time.monotonic()
                            candidate(
                                "List the integers from 1 to 100:",
                                max_tokens=12,
                                temperature=0,
                            )
                            samples[layers] = time.monotonic() - start
                    except (RuntimeError, ValueError, MemoryError):
                        continue
                self.benchmarks[bench_key] = (
                    samples.get(-1, float("inf")) < samples.get(0, float("inf")) * 0.95
                )
            gpu = self.benchmarks[bench_key]
        check(stop)
        try:
            self.handle = create(-1 if gpu else 0)
        except (RuntimeError, ValueError, MemoryError):
            if not gpu:
                raise
            self.handle = create(0)
            gpu = False
        self.key = key
        self.metrics.update(
            {
                "Adapter": cfg.adapter if selected else "None",
                "Active model": name,
                "Backend": "GPU offload" if gpu else "CPU",
                "Context": str(ctx),
                "Model load": f"{time.monotonic() - t:.2f} s",
                "Threads": str(threads(cfg)),
            }
        )

    def complete(self, system, content, stop, structured=False, emit=None):
        check(stop)
        start = time.monotonic()
        opts = {"response_format": {"type": "json_object"}} if structured else {}
        if isinstance(structured, dict):
            opts["response_format"]["schema"] = structured
        llm = self.handle
        remaining = llm.n_ctx() - len(llm.tokenize((system + content).encode())) - 128
        if remaining < 256:
            raise ValueError(
                "Input too long. Shorten it or increase context in Settings."
            )
        chunks = llm.create_chat_completion(
            messages=[
                dict(role="system", content=system),
                dict(role="user", content=content),
            ],
            temperature=0.15 if structured else 0.55,
            max_tokens=min(512 if structured else 1600, remaining),
            stream=True,
            **opts,
        )
        first = None
        text = ""
        for chunk in chunks:
            check(stop)
            choice = chunk["choices"][0]
            if choice.get("finish_reason") == "length" and not structured:
                raise ValueError(
                    "Output reached context limit. Increase context or shorten the brief."
                )
            token = choice["delta"].get("content", "")
            if not token:
                continue
            if first is None:
                first = time.monotonic()
            text += token
            if emit:
                emit(text)
        if not text.strip():
            raise ValueError("Empty response. Try regenerating.")
        n = len(llm.tokenize(text.encode(), add_bos=False))
        self.metrics.update(
            {
                "First token": f"{first - start:.2f} s",
                "Generation": f"{(n - 1) / max(0.001, time.monotonic() - first):.1f} tokens/s",
            }
        )
        return text.strip()
