"""Measure two process launches in a fixed Qt environment, with no recording."""

import time, sys, subprocess, json
import psutil


def launch():
    cmd = (
        [sys.argv[1], "--smoke"]
        if len(sys.argv) > 1
        else [sys.executable, "-m", "app.main", "--smoke"]
    )
    now = time.monotonic()
    process = subprocess.Popen(cmd, stdout=subprocess.PIPE, text=True)
    metrics = psutil.Process(process.pid)
    peak = 0
    while process.poll() is None:
        try:
            peak = max(
                peak,
                sum(
                    p.memory_info().rss
                    for p in [metrics, *metrics.children(recursive=True)]
                    if p.is_running()
                ),
            )
        except psutil.NoSuchProcess:
            break
        time.sleep(0.025)
    text = process.communicate()[0]
    assert process.returncode == 0
    return dict(
        process_seconds=time.monotonic() - now,
        peak_mib=round(peak / 2**20, 1),
        report=text.strip(),
    )


if __name__ == "__main__":
    print(json.dumps({"first": launch(), "repeat": launch()}, indent=2))
