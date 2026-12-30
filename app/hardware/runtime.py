import platform, os, subprocess, json, sys
import psutil
from app.core.config import CATALOG
from pathlib import Path

GIB = 1024**3


def hardware():
    mem = psutil.virtual_memory()
    result = {
        "OS": platform.platform(),
        "Processor": platform.processor() or platform.machine(),
        "Architecture": platform.machine(),
        "RAM": f"{mem.total / GIB:.1f} GiB",
        "GPU": "Unknown",
        "NPU": "Not detected",
        "Graphics memory": "Unknown",
        "CPU features": "Unknown",
    }

    def run(*args):
        return (
            subprocess.check_output(
                args,
                timeout=12,
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
                stderr=subprocess.DEVNULL,
            )
            .decode(errors="replace")
            .strip()
        )

    try:
        if os.name == "nt":
            import ctypes
            from app.hardware.dxgi import graphics

            if sys.getwindowsversion().build >= 22000:
                result["OS"] = f"Windows 11 · build {sys.getwindowsversion().build}"
            result.update(graphics())
            result["CPU features"] = ", ".join(
                k
                for k, n in {
                    "SSE2": 10,
                    "AVX": 39,
                    "AVX2": 40,
                    "AVX512F": 41,
                    "NEON": 19,
                }.items()
                if ctypes.windll.kernel32.IsProcessorFeaturePresent(n)
            )
            cmd = r"""$g=Get-CimInstance Win32_VideoController; $n=Get-CimInstance Win32_PnPEntity | Where-Object {$_.Name -match 'Neural Processing|AI Boost|\bNPU\b|Ryzen AI'}; [PSCustomObject]@{GPU=($g.Name -join ', ');NPU=($n.Name -join ', ');Processor=(Get-CimInstance Win32_Processor).Name} | ConvertTo-Json -Compress"""
            result.update(
                {
                    k: v
                    for k, v in json.loads(
                        run("powershell.exe", "-NoProfile", "-Command", cmd)
                    ).items()
                    if v
                }
            )
        elif sys.platform == "darwin":
            result["Processor"] = run("sysctl", "-n", "machdep.cpu.brand_string")
            result["GPU"] = (
                run("system_profiler", "SPDisplaysDataType")
                .split("Chipset Model:")[-1]
                .splitlines()[0]
                .strip()
            )
            result["CPU features"] = (
                "NEON"
                if platform.machine() == "arm64"
                else run("sysctl", "-n", "machdep.cpu.features")
            )
        else:
            result["CPU features"] = next(
                l.split(":")[-1].strip()
                for l in Path("/proc/cpuinfo").read_text().splitlines()
                if l.startswith(("flags", "Features"))
            )
            names = run("lspci").splitlines()
            for key, match in [
                ("GPU", ("VGA", "3D controller")),
                ("NPU", ("Neural", " NPU")),
            ]:
                result[key] = (
                    ", ".join(l for l in names if any(s in l for s in match))
                    or "Not detected"
                )
    except (OSError, ValueError, StopIteration, subprocess.SubprocessError):
        pass
    return result


def threads(cfg):
    cores = max(1, (psutil.cpu_count(logical=False) or 4) - 1)
    return min(cores, 2 if cfg.battery or cfg.low else cfg.threads or 6)


def plan(config, models, available):
    key = config.model
    limit = min(config.budget, available - 1.25)
    candidates = [key]
    if key == "Quality":
        candidates.append("Balanced")
    if key != "Lite":
        candidates.append("Lite")
    if config.low and models.ready("Lite"):
        candidates = ["Lite"]
    for name in candidates:
        if name == "Advanced":
            path = Path(config.custom)
            if not path.is_file() or path.suffix.lower() != ".gguf":
                raise ValueError("Select a trusted local GGUF file first.")
            estimate = path.stat().st_size / GIB + 1.8
        else:
            if not models.ready(name):
                continue
            estimate = CATALOG[name]["ram"]
        ctx = 2048 if config.low else config.context
        while ctx > 2048 and estimate + (ctx - 4096) * 0.00018 > limit:
            ctx //= 2
        if estimate + (ctx - 4096) * 0.00018 <= limit:
            return name, ctx
    if any(models.ready(k) for k in candidates if k in CATALOG) or key == "Advanced":
        raise MemoryError("Insufficient free memory. Close other apps or install Lite.")
    raise ValueError("Open Models to download a language model or import a GGUF.")
