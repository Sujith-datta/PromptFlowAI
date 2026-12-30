"""Fetch only official catalog files for local integration tests, with bounded HTTP ranges."""

from app.core.config import data_path, CATALOG
from app.services.models import verify
import requests, threading, time
from concurrent.futures import ThreadPoolExecutor


def fetch(key):
    meta = CATALOG[key]
    folder = data_path() / "models" / key
    folder.mkdir(exist_ok=True, parents=True)
    for f in meta["files"]:
        path = folder / f["name"]
        if verify(path, f, threading.Event()):
            continue
        size = f["size"]
        url = f"https://huggingface.co/{meta['repo']}/resolve/{meta['revision']}/{path.name}?download=true"
        step = 8388608

        def read(i):
            end = min(size, i + step) - 1
            for trial in range(5):
                try:
                    r = requests.get(
                        url, headers={"Range": f"bytes={i}-{end}"}, timeout=60
                    )
                    r.raise_for_status()
                    if len(r.content) != end - i + 1:
                        raise ValueError((len(r.content), i, end))
                    return r.content
                except Exception as e:
                    print(type(e).__name__, str(e)[:70], flush=True)
                    if trial == 4:
                        raise
                    time.sleep(2)

        tmp = path.with_suffix(".testdownload")
        with ThreadPoolExecutor(4) as pool, tmp.open("wb") as stream:
            for i, b in enumerate(pool.map(read, range(0, size, step))):
                stream.write(b)
                if i % 20 == 0:
                    print(key, stream.tell(), size, flush=True)
        assert verify(tmp, f, threading.Event())
        tmp.replace(path)
        print("Verified", path)


if __name__ == "__main__":
    import sys

    for model in sys.argv[1:]:
        fetch(model)
