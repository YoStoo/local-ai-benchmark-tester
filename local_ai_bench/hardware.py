"""Capture CPU, RAM, GPU, and OS details for the benchmark report."""

from __future__ import annotations

import os
import platform
import shutil
import subprocess
from typing import Any


SAMPLE_RTX_5080_PROFILE: dict[str, Any] = {
    "hostname": "shervin-rtx5080",
    "os": "Windows 11",
    "os_release": "Windows 11 Pro",
    "python": platform.python_version(),
    "cpu": "AMD Ryzen 7 9800X3D",
    "cpu_cores_logical": 16,
    "ram_gb": 32.0,
    "ram_detail": "32 GB DDR5",
    "gpu_name": "NVIDIA GeForce RTX 5080",
    "gpu_vram_gb": 16.0,
    "gpu_driver": "sample-profile",
    "gpu_source": "sample_profile",
    "hardware_source": "sample_profile",
}


def _run(command: list[str], timeout: float = 8.0) -> str | None:
    try:
        completed = subprocess.run(
            command,
            capture_output=True,
            text=True,
            timeout=timeout,
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired):
        return None
    if completed.returncode != 0:
        return None
    return (completed.stdout or "").strip() or None


def _cpu_name() -> str:
    system = platform.system()
    if system == "Linux":
        try:
            with open("/proc/cpuinfo", encoding="utf-8", errors="replace") as handle:
                for line in handle:
                    if line.lower().startswith("model name"):
                        return line.split(":", 1)[1].strip()
        except OSError:
            pass
    if system == "Windows":
        output = _run(
            [
                "powershell",
                "-NoProfile",
                "-Command",
                "(Get-CimInstance Win32_Processor).Name",
            ]
        )
        if output:
            return output.splitlines()[0].strip()
        output = _run(["wmic", "cpu", "get", "Name"])
        if output:
            lines = [line.strip() for line in output.splitlines() if line.strip() and line.strip() != "Name"]
            if lines:
                return lines[0]
    if system == "Darwin":
        output = _run(["sysctl", "-n", "machdep.cpu.brand_string"])
        if output:
            return output
    processor = platform.processor()
    return processor or platform.machine() or "Unknown CPU"


def _ram_gb() -> float | None:
    system = platform.system()
    if system == "Linux":
        try:
            with open("/proc/meminfo", encoding="utf-8") as handle:
                for line in handle:
                    if line.startswith("MemTotal:"):
                        kb = int(line.split()[1])
                        return round(kb / (1024 * 1024), 1)
        except (OSError, ValueError, IndexError):
            return None
    if system == "Windows":
        output = _run(
            [
                "powershell",
                "-NoProfile",
                "-Command",
                "(Get-CimInstance Win32_ComputerSystem).TotalPhysicalMemory",
            ]
        )
        if output:
            try:
                return round(int(output.splitlines()[0].strip()) / (1024**3), 1)
            except ValueError:
                pass
        output = _run(["wmic", "ComputerSystem", "get", "TotalPhysicalMemory"])
        if output:
            for line in output.splitlines():
                line = line.strip()
                if line.isdigit():
                    return round(int(line) / (1024**3), 1)
    if system == "Darwin":
        output = _run(["sysctl", "-n", "hw.memsize"])
        if output and output.isdigit():
            return round(int(output) / (1024**3), 1)
    if hasattr(os, "sysconf"):
        try:
            pages = os.sysconf("SC_PHYS_PAGES")
            page_size = os.sysconf("SC_PAGE_SIZE")
            if pages > 0 and page_size > 0:
                return round((pages * page_size) / (1024**3), 1)
        except (ValueError, OSError):
            pass
    return None


def _gpu_info() -> dict[str, Any]:
    nvidia_smi = shutil.which("nvidia-smi")
    if not nvidia_smi:
        return {
            "gpu_name": None,
            "gpu_vram_gb": None,
            "gpu_driver": None,
            "gpu_source": "not_found",
        }
    output = _run(
        [
            nvidia_smi,
            "--query-gpu=name,memory.total,driver_version",
            "--format=csv,noheader,nounits",
        ]
    )
    if not output:
        return {
            "gpu_name": None,
            "gpu_vram_gb": None,
            "gpu_driver": None,
            "gpu_source": "nvidia-smi_failed",
        }
    first = output.splitlines()[0]
    parts = [part.strip() for part in first.split(",")]
    name = parts[0] if parts else None
    vram_gb = None
    driver = parts[2] if len(parts) > 2 else None
    if len(parts) > 1:
        try:
            vram_gb = round(float(parts[1]) / 1024.0, 1)
        except ValueError:
            vram_gb = None
    return {
        "gpu_name": name,
        "gpu_vram_gb": vram_gb,
        "gpu_driver": driver,
        "gpu_source": "nvidia-smi",
    }


def capture_hardware() -> dict[str, Any]:
    """Return a JSON-serializable snapshot of the current machine."""
    ram = _ram_gb()
    gpu = _gpu_info()
    uname = platform.uname()
    snapshot = {
        "hostname": uname.node,
        "os": f"{uname.system} {uname.release}".strip(),
        "os_release": platform.platform(),
        "python": platform.python_version(),
        "cpu": _cpu_name(),
        "cpu_cores_logical": os.cpu_count(),
        "ram_gb": ram,
        "ram_detail": f"{ram} GB" if ram is not None else "unknown",
        "hardware_source": "live_capture",
        **gpu,
    }
    return snapshot


def hardware_for_run(*, demo: bool, sample_profile: bool) -> dict[str, Any]:
    live = capture_hardware()
    if demo and sample_profile:
        profile = dict(SAMPLE_RTX_5080_PROFILE)
        profile["python"] = live.get("python")
        profile["runner_host"] = live
        return profile
    if demo:
        live = dict(live)
        live["hardware_source"] = "live_capture_demo"
        return live
    return live
