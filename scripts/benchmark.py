import sys, threading, time, psutil, json
from pathlib import Path
from app.ai.conversation.interview import run, Memory
from app.ai.prompt_engine.profiles import Profiles
from app.ai.llm.local import Local
from app.core.config import Settings, data_path
from app.services.models import Models


def benchmark(folder, model):
    proc = psutil.Process()
    samples = []
    end = threading.Event()

    def sample():
        while not end.wait(0.2):
            samples.append((proc.memory_info().rss, proc.cpu_percent()))

    threading.Thread(target=sample, daemon=True).start()
    cfg = Settings(model=model)
    engine = Local(Models(folder))
    profiles = Profiles(folder)
    start = time.monotonic()
    state = Memory()
    for text, mode in [
        ("I want to make an AI receptionist.", "turn"),
        (
            "A dental clinic. Handle calls and chat, appointments and cancellations. Use Python with SQLite and deliver a tested application.",
            "generate",
        ),
    ]:
        if mode == "generate":
            cfg.platform = "OpenAI Codex"
        state = run(
            engine, profiles, cfg, state, text, mode, end, print, lambda value: None
        )
        print(state.model_dump_json(), engine.metrics, flush=True)
    end.set()
    print(
        json.dumps(
            {
                "elapsed_s": time.monotonic() - start,
                "peak_mib": max(x for x, _ in samples) / 2**20,
                "cpu_percent_one_core": sum(x for _, x in samples) / len(samples),
                **engine.metrics,
            },
            indent=2,
        )
    )
    engine.close()


if __name__ == "__main__":
    benchmark(
        Path(sys.argv[1]) if len(sys.argv) > 1 else data_path(),
        sys.argv[2] if len(sys.argv) > 2 else "Balanced",
    )
