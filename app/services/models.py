import hashlib, shutil
from app.core.config import CATALOG


class Cancelled(Exception):
    pass


def check(stop):
    if stop.is_set():
        raise Cancelled()


def verify(path, info, stop):
    if not path.is_file() or path.stat().st_size != info["size"]:
        return False
    digest = info["digest"]
    h = (
        hashlib.sha256()
        if len(digest) == 64
        else hashlib.sha1(b"blob %d\0" % info["size"])
    )
    with path.open("rb") as f:
        while buf := f.read(1024 * 1024):
            check(stop)
            h.update(buf)
    return h.hexdigest() == digest


class Models:
    def __init__(self, folder):
        self.root = folder / "models"
        self.root.mkdir(exist_ok=True)
        self.checked = {}

    def path(self, key):
        d = self.root / key
        return (
            d
            if key in ("Small", "Base", "Memory")
            else d / CATALOG[key]["files"][0]["name"]
        )

    def ready(self, key):
        return all(
            (p := self.root / key / f["name"]).is_file()
            and p.stat().st_size == f["size"]
            for f in CATALOG[key]["files"]
        )

    def validated(self, key, stop):
        for info in CATALOG[key]["files"]:
            p = self.root / key / info["name"]
            if not p.is_file():
                raise ValueError(f"Install {key} in Models first.")
            stat = p.stat()
            stamp = (stat.st_size, stat.st_mtime_ns)
            if self.checked.get(p) != stamp:
                if not verify(p, info, stop):
                    raise ValueError(
                        f"{key} failed integrity check. Repair it in Models."
                    )
                self.checked[p] = stamp
        return self.path(key)

    def remove(self, key):
        for f in CATALOG[key]["files"]:
            p = self.root / key / f["name"]
            for item in [p, p.with_suffix(p.suffix + ".part")]:
                item.unlink(missing_ok=True)
            self.checked.pop(p, None)

    def download(self, key, stop, progress):
        import requests

        model = CATALOG[key]
        folder = self.root / key
        folder.mkdir(exist_ok=True)
        total = sum(f["size"] for f in model["files"])
        done = 0
        for f in model["files"]:
            check(stop)
            dest = folder / f["name"]
            if verify(dest, f, stop):
                done += f["size"]
                continue
            part = dest.with_suffix(dest.suffix + ".part")
            start = part.stat().st_size if part.exists() else 0
            if start > f["size"]:
                start = 0
            if start < f["size"]:
                if shutil.disk_usage(folder).free < f["size"] - start + 100_000_000:
                    raise ValueError("Free up disk space to resume.")
                url = f"https://huggingface.co/{model['repo']}/resolve/{model['revision']}/{f.get('remote', f['name'])}?download=true"
                headers = {"Range": f"bytes={start}-"} if start else {}
                with requests.get(
                    url, headers=headers, timeout=(10, 45), stream=True
                ) as response:
                    response.raise_for_status()
                    if response.status_code == 206:
                        if not response.headers.get("Content-Range", "").startswith(
                            f"bytes {start}-"
                        ):
                            raise ValueError("Mismatched download range")
                    else:
                        start = 0
                    with part.open("ab" if start else "wb") as out:
                        for chunk in response.iter_content(512 * 1024):
                            check(stop)
                            if out.tell() + len(chunk) > f["size"]:
                                raise ValueError("Unexpected model size")
                            out.write(chunk)
                            progress(int(100 * (done + out.tell()) / total))
            if not verify(part, f, stop):
                if part.stat().st_size >= f["size"]:
                    part.unlink()
                raise ValueError(
                    "Incomplete or corrupt download. Retry to resume or restart."
                )
            part.replace(dest)
            done += f["size"]
        progress(100)
