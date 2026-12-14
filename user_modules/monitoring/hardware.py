# -- AI GENERATED CODE (Gemini 4 Neon) :: 2026-11-22 22:22 +08:00 harness:Antigravity
"""Read-only hardware collector, run on the inference host."""

import argparse
import csv
import hmac
import ipaddress
import json
import math
import os
import re
import shutil
import subprocess
import time
from functools import cache
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

try:
    import psutil
except ImportError:
    psutil = None

GPU_FIELDS = (
    "name", "used_mib", "total_mib", "utilization", "temperature", "vram_temperature",
    "power_w", "power_limit_w", "clock_mhz", "pcie_gen", "pcie_width", "fan_pct",
)
MEMORY_FIELDS = (
    "ram_used_mib", "ram_total_mib", "ram_available_mib", "ram_cached_mib",
    "ram_buffers_mib", "ram_free_mib", "ram_shared_mib", "ram_temp_c",
    "ram_ecc_ce", "ram_ecc_ue", "swap_used_mib", "swap_total_mib", "cpu",
)
GPU_HWMON_DRIVERS = {"amdgpu", "radeon", "nouveau", "nvidia", "i915", "xe"}
RAM_HWMON_DRIVERS = {"jc42", "spd5118", "ee1004", "imc_temp"}
RAM_TEMP_KEYWORDS = ("dimm", "dram", "ddr", "ram", "mem", "tsod")
HOST_FIELDS = ("root_used_mib", "root_total_mib", "load_1m", "load_5m", "load_15m", "host_uptime_s")
PRIVATE_IPV4 = tuple(ipaddress.ip_network(network) for network in ("10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16"))
CACHE_TTL_SECONDS = 3


def private_ipv4(value):
    try:
        address = ipaddress.IPv4Address(value)
    except ValueError:
        return False
    return any(address in network for network in PRIVATE_IPV4)


def number(value):
    try:
        result = float(value)
        return result if math.isfinite(result) and result >= 0 else None
    except (ValueError, TypeError):
        return None


@cache
def nvidia_executable():
    return shutil.which("nvidia-smi")


@cache
def linux_cpu_model():
    try:
        with open("/proc/cpuinfo", encoding="utf-8", errors="ignore") as info:
            for line in info:
                if line.startswith("model name"):
                    return line.partition(":")[2].strip()[:120]
    except OSError:
        return ""
    return ""


def nvidia_gpus():
    executable = nvidia_executable()
    if not executable:
        return []
    query = ",".join((
        "name", "memory.used", "memory.total", "utilization.gpu", "temperature.gpu", "temperature.memory",
        "power.draw", "power.limit", "clocks.current.graphics",
        "pcie.link.gen.current", "pcie.link.width.current", "fan.speed",
    ))
    try:
        output = subprocess.run(
            [executable, f"--query-gpu={query}", "--format=csv,noheader,nounits"],
            capture_output=True, text=True, timeout=3, check=True,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        ).stdout
    except (OSError, subprocess.SubprocessError):
        return []
    return [
        dict(zip(GPU_FIELDS, [row[0].strip(), *(number(field) for field in row[1:])]))
        for row in csv.reader(output.splitlines()) if len(row) == len(GPU_FIELDS)
    ]


def sysfs_number(path, scale=1):
    try:
        value = number(path.read_text().strip())
        return value / scale if value is not None else None
    except OSError:
        return None


def amd_gpus():
    gpus = []
    for card in sorted(Path("/sys/class/drm").glob("card[0-9]*")):
        device = card / "device"
        total = sysfs_number(device / "mem_info_vram_total", 2**20)
        if not total:
            continue
        sensors = next((device / "hwmon").glob("hwmon*"), device / "hwmon")
        pwm = sysfs_number(sensors / "pwm1")
        vram_temp = None
        for label_path in sorted(sensors.glob("temp*_label")):
            try:
                if label_path.read_text().strip().lower() == "mem":
                    vram_temp = sysfs_number(label_path.with_name(label_path.name.replace("_label", "_input")), 1000)
                    break
            except OSError:
                continue
        gpus.append({
            "name": f"AMD GPU ({card.name})",
            "used_mib": sysfs_number(device / "mem_info_vram_used", 2**20),
            "total_mib": total,
            "utilization": sysfs_number(device / "gpu_busy_percent"),
            "temperature": sysfs_number(sensors / "temp1_input", 1000),
            "vram_temperature": vram_temp,
            "power_w": sysfs_number(sensors / "power1_average", 10**6),
            "power_limit_w": sysfs_number(sensors / "power1_cap", 10**6),
            "clock_mhz": sysfs_number(sensors / "freq1_input", 10**6),
            "pcie_gen": None,
            "pcie_width": None,
            "fan_pct": round(pwm * 100 / 255, 1) if pwm is not None else None,
        })
    return gpus


def cpu_temperatures():
    cores, sensors = {}, []
    for device in sorted(Path("/sys/class/hwmon").glob("hwmon*")):
        try:
            driver = (device / "name").read_text().strip()
            if driver not in ("coretemp", "k10temp", "zenpower"):
                continue
            labels = {path: path.read_text().strip() for path in sorted(device.glob("temp*_label"))}
        except OSError:
            continue
        package = next((match[1] for label in labels.values()
                        if (match := re.fullmatch(r"(?:Package|Physical) id (\d+)", label))), None)
        if package is None and driver == "coretemp":
            match = re.fullmatch(r"coretemp\.(\d+)", device.resolve().parent.name)
            if match:
                package = match[1]
        if not labels:
            labels = {device / "temp1_label": driver}
        for path, label in labels.items():
            temperature = sysfs_number(path.with_name(path.name.replace("_label", "_input")), 1000)
            if temperature is None:
                continue
            core = re.fullmatch(r"Core (\d+)", label)
            if core and package is not None:
                cores[int(package), int(core[1])] = temperature
            else:
                sensors.append({"name": label, "temperature": temperature})
    return cores, sensors


@cache
def linux_ram_spec():
    """Read populated DIMM summary from Linux EDAC sysfs (no root required)."""
    dimms = []
    mem_types = []
    for dimm_dir in sorted(Path("/sys/devices/system/edac/mc").glob("mc*/dimm*")):
        size_mb = sysfs_number(dimm_dir / "size")
        if not size_mb:
            continue
        dimms.append(round(size_mb / 1024))
        try:
            mtype = (dimm_dir / "dimm_mem_type").read_text(encoding="ascii", errors="ignore").strip()
            if mtype and mtype.lower() not in {"unknown", "empty", "unbuffered"}:
                mem_types.append(mtype.replace("Registered-", "").replace("Unbuffered-", ""))
        except OSError:
            pass
    if not dimms:
        return ""
    type_tag = mem_types[0] if mem_types else ""
    unique_sizes = sorted(set(dimms))
    size_part = f"{len(dimms)}×{unique_sizes[0]} GiB" if len(unique_sizes) == 1 else f"{len(dimms)} DIMMs"
    return f"{size_part} {type_tag}".strip()[:60]


def linux_ecc_counts():
    """Read total correctable/uncorrectable ECC counts from Linux EDAC sysfs."""
    mcs = sorted(Path("/sys/devices/system/edac/mc").glob("mc[0-9]*"))
    if not mcs:
        return None, None
    ce_total = ue_total = 0
    found = False
    for mc_dir in mcs:
        ce = sysfs_number(mc_dir / "ce_count")
        ue = sysfs_number(mc_dir / "ue_count")
        if ce is not None or ue is not None:
            found = True
            ce_total += int(ce or 0)
            ue_total += int(ue or 0)
    return (ce_total, ue_total) if found else (None, None)


def _valid_ram_temp(value):
    return value is not None and 5.0 <= value <= 120.0


def ram_temperatures():
    sensors = []
    seen = set()
    dimm_index = 0
    for device in sorted(Path("/sys/class/hwmon").glob("hwmon*")):
        try:
            driver = (device / "name").read_text().strip().lower()
        except OSError:
            continue
        if driver in GPU_HWMON_DRIVERS:
            continue
        if driver in RAM_HWMON_DRIVERS:
            for input_path in sorted(device.glob("temp*_input")):
                temperature = sysfs_number(input_path, 1000)
                if not _valid_ram_temp(temperature):
                    continue
                label_path = input_path.with_name(input_path.name.replace("_input", "_label"))
                try:
                    label = label_path.read_text().strip() if label_path.is_file() else ""
                except OSError:
                    label = ""
                if not label:
                    label = f"DIMM {dimm_index}"
                key = (label, round(temperature, 1))
                if key not in seen:
                    seen.add(key)
                    sensors.append({"name": label[:40], "temperature": round(temperature, 1)})
                dimm_index += 1
            continue
        for label_path in sorted(device.glob("temp*_label")):
            try:
                label = label_path.read_text().strip()
            except OSError:
                continue
            low = label.lower()
            if any(keyword in low for keyword in RAM_TEMP_KEYWORDS) and "vram" not in low:
                temperature = sysfs_number(label_path.with_name(label_path.name.replace("_label", "_input")), 1000)
                if _valid_ram_temp(temperature):
                    key = (label, round(temperature, 1))
                    if key not in seen:
                        seen.add(key)
                        sensors.append({"name": label[:40], "temperature": round(temperature, 1)})
    if not sensors and psutil and hasattr(psutil, "sensors_temperatures"):
        try:
            for chip, entries in (psutil.sensors_temperatures() or {}).items():
                if chip.lower() in GPU_HWMON_DRIVERS:
                    continue
                is_ram_chip = chip.lower() in RAM_HWMON_DRIVERS
                for idx, entry in enumerate(entries):
                    label = (entry.label or "").strip()
                    if not (is_ram_chip or any(k in label.lower() for k in RAM_TEMP_KEYWORDS)):
                        continue
                    temp = number(entry.current)
                    if _valid_ram_temp(temp):
                        sensors.append({"name": (label or f"DIMM {idx}")[:40], "temperature": round(temp, 1)})
        except Exception:
            pass
    return sensors


class HostSampler:
    def __init__(self):
        self.previous_cpu = {}
        self.previous_io = {}
        self.payload = b""
        self.sampled = float("-inf")

    def _linux_host(self):
        try:
            memory = {}
            wanted = {
                "MemTotal", "MemAvailable", "MemFree", "Buffers", "Cached",
                "SReclaimable", "Shmem", "SwapTotal", "SwapFree",
            }
            with open("/proc/meminfo", encoding="ascii") as info:
                for line in info:
                    name, _, value = line.partition(":")
                    if name in wanted:
                        memory[name] = int(value.split()[0]) / 1024
            ecc_ce, ecc_ue = linux_ecc_counts()
            data = {
                "ram_used_mib": memory["MemTotal"] - memory["MemAvailable"],
                "ram_total_mib": memory["MemTotal"],
                "ram_available_mib": memory["MemAvailable"],
                "ram_free_mib": memory.get("MemFree"),
                "ram_buffers_mib": memory.get("Buffers"),
                "ram_cached_mib": memory.get("Cached", 0.0) + memory.get("SReclaimable", 0.0),
                "ram_shared_mib": memory.get("Shmem"),
                "ram_ecc_ce": ecc_ce,
                "ram_ecc_ue": ecc_ue,
                "swap_used_mib": memory["SwapTotal"] - memory["SwapFree"],
                "swap_total_mib": memory["SwapTotal"],
                "ram_spec": linux_ram_spec(),
            }
            try:
                loads = Path("/proc/loadavg").read_text(encoding="ascii").split()
                data.update(
                    load_1m=number(loads[0]),
                    load_5m=number(loads[1]),
                    load_15m=number(loads[2]),
                )
            except (OSError, IndexError):
                pass
            try:
                data["host_uptime_s"] = number(Path("/proc/uptime").read_text(encoding="ascii").split()[0])
            except (OSError, IndexError):
                pass
            return data
        except (OSError, KeyError, ValueError, IndexError):
            return None

    def _linux_cpu(self):
        counters, grouped = {}, {}
        with open("/proc/stat", encoding="ascii") as stat:
            for line in stat:
                if not line.startswith("cpu"):
                    break
                name, *values = line.split()
                ticks = [int(value) for value in values[:8]]
                counters[name] = (sum(ticks), sum(ticks[3:5]))
        temperatures, sensors = cpu_temperatures()
        for name in counters:
            if name == "cpu":
                continue
            cpu = Path("/sys/devices/system/cpu") / name
            package = sysfs_number(cpu / "topology/physical_package_id")
            core = sysfs_number(cpu / "topology/core_id")
            key = (int(package), int(core)) if package is not None and core is not None else (None, int(name[3:]))
            grouped.setdefault(key, []).append((name, sysfs_number(cpu / "cpufreq/scaling_cur_freq", 1000)))

        def utilization(names):
            total = idle = 0
            for name in names:
                if name in self.previous_cpu:
                    total += counters[name][0] - self.previous_cpu[name][0]
                    idle += counters[name][1] - self.previous_cpu[name][1]
            return round(max(0, min(100, 100 * (total - idle) / total)), 1) if total > 0 else None

        multiple_packages = len({package for package, _ in grouped if package is not None}) > 1
        cores = []
        ordered_groups = sorted(grouped.items(), key=lambda item: (item[0][0] if item[0][0] is not None else -1, item[0][1]))
        for (package, core), threads in ordered_groups:
            label = f"Core {core}" if package is not None else f"CPU {core}"
            if multiple_packages and package is not None:
                label = f"P{package} · {label}"
            cores.append({
                "name": label,
                "threads": len(threads),
                "utilization": utilization(name for name, _ in threads),
                "temperature": temperatures.get((package, core)),
                "clock_mhz": max((clock for _, clock in threads if clock is not None), default=None),
            })
        result = {
            "cpu": utilization(("cpu",)),
            "cpu_model": linux_cpu_model(),
            "cores": cores,
            "cpu_sensors": sensors,
        }
        self.previous_cpu = counters
        return result

    def _linux_mounts(self, disk_names):
        # -- AI GENERATED CODE (Gemini 4 Neon) :: 2026-12-14 10:02 +08:00 harness:Antigravity
        part_to_disk = {}
        for disk_name in disk_names:
            part_to_disk[disk_name] = disk_name
            disk_sys = Path("/sys/block") / disk_name
            try:
                for child in disk_sys.iterdir():
                    if child.is_dir() and (child / "partition").exists():
                        part_to_disk[child.name] = disk_name
            except OSError:
                continue

        skip_fs = {"tmpfs", "devtmpfs", "squashfs", "overlay", "proc", "sysfs", "efivarfs", "autofs", "ramfs"}
        seen_devices = set()
        raw_mounts = []
        try:
            with open("/proc/mounts", encoding="utf-8", errors="replace") as proc_mounts:
                for line in proc_mounts:
                    parts = line.split()
                    if len(parts) < 3:
                        continue
                    source, target, fstype = parts[0], parts[1].replace("\\040", " "), parts[2]
                    if not source.startswith("/dev/") or fstype in skip_fs:
                        continue
                    dev_name = Path(os.path.realpath(source)).name
                    parent_disk = part_to_disk.get(dev_name)
                    if not parent_disk or dev_name in seen_devices:
                        continue
                    try:
                        usage = shutil.disk_usage(target)
                    except OSError:
                        continue
                    if usage.total <= 0:
                        continue
                    seen_devices.add(dev_name)
                    raw_mounts.append({
                        "name": target,
                        "disk": parent_disk,
                        "used_mib": round(usage.used / 2**20, 1),
                        "total_mib": round(usage.total / 2**20, 1),
                    })
        except OSError:
            return []

        boot_targets = {"/boot", "/boot/efi", "/efi"}
        disks_with_data = {item["disk"] for item in raw_mounts if item["name"] not in boot_targets}
        mounts = [
            item for item in raw_mounts
            if not (item["name"] in boot_targets and item["disk"] in disks_with_data)
        ]
        mounts.sort(key=lambda item: (0 if item["name"] == "/" else 1, item["name"]))
        return mounts

    def _linux_io(self):
        now = time.monotonic()
        current = {}

        def rate(group, name, first, second, fields):
            key = (group, name)
            current[key] = (now, first, second)
            previous = self.previous_io.get(key)
            values = (None, None)
            if previous and now > previous[0]:
                values = tuple(round((count - old) / (now - previous[0])) if count >= old else None
                               for count, old in zip((first, second), previous[1:]))
            return {"name": name, **dict(zip(fields, values))}

        disks, network = [], []
        for device in sorted(Path("/sys/block").iterdir()):
            device_dir = device / "device"
            if not device_dir.exists():
                continue
            try:
                values = (device / "stat").read_text().split()
                entry = rate("disk", device.name, int(values[2]) * 512, int(values[6]) * 512,
                             ("read_bps", "write_bps"))
                sensor_path = (
                    next(device_dir.glob("hwmon*/temp1_input"), None)
                    or next(device_dir.glob("hwmon/hwmon*/temp1_input"), None)
                )
                entry["temperature"] = sysfs_number(sensor_path, 1000) if sensor_path else None
                try:
                    entry["size_mib"] = round(int((device / "size").read_text().strip()) * 512 / 2**20, 1)
                except (OSError, ValueError):
                    entry["size_mib"] = None
                try:
                    entry["model"] = (device_dir / "model").read_text(encoding="utf-8", errors="replace").strip()[:80]
                except OSError:
                    entry["model"] = ""
                disks.append(entry)
            except (OSError, IndexError, ValueError):
                continue

        mounts = self._linux_mounts([disk["name"] for disk in disks])
        mounts_by_disk = {}
        for item in mounts:
            mounts_by_disk.setdefault(item["disk"], []).append(item)
        for disk in disks:
            disk_mounts = mounts_by_disk.get(disk["name"]) or []
            if disk_mounts:
                primary = max(disk_mounts, key=lambda item: item["total_mib"])
                disk["mount"] = primary["name"]
                disk["used_mib"] = round(sum(item["used_mib"] for item in disk_mounts), 1)
                disk["total_mib"] = round(sum(item["total_mib"] for item in disk_mounts), 1)
            else:
                disk["mount"] = ""
                disk["used_mib"] = None
                disk["total_mib"] = None

        with open("/proc/net/dev", encoding="ascii") as interfaces:
            for line in interfaces.readlines()[2:]:
                name, _, values = line.rpartition(":")
                name = name.strip()
                if name and name != "lo":
                    counters = values.split()
                    network.append(rate("network", name, int(counters[0]), int(counters[8]),
                                        ("receive_bps", "transmit_bps")))
        self.previous_io = current
        return {"disks": disks, "mounts": mounts, "network": network}

    def read(self):
        if time.monotonic() - self.sampled >= CACHE_TTL_SECONDS:
            result = self._linux_host()
            if result is None:
                result = {}
                if psutil:
                    ram = psutil.virtual_memory()
                    swap = psutil.swap_memory()
                    result.update(
                        ram_used_mib=(ram.total - ram.available) / 2**20,
                        ram_total_mib=ram.total / 2**20,
                        ram_available_mib=ram.available / 2**20,
                        ram_free_mib=getattr(ram, "free", 0) / 2**20,
                        ram_cached_mib=getattr(ram, "cached", 0) / 2**20 if hasattr(ram, "cached") else None,
                        ram_buffers_mib=getattr(ram, "buffers", 0) / 2**20 if hasattr(ram, "buffers") else None,
                        ram_shared_mib=getattr(ram, "shared", 0) / 2**20 if hasattr(ram, "shared") else None,
                        swap_used_mib=swap.used / 2**20,
                        swap_total_mib=swap.total / 2**20,
                        cpu=psutil.cpu_percent(interval=None),
                    )
            for collect in (self._linux_cpu, self._linux_io):
                try:
                    result.update(collect())
                except (OSError, ValueError, IndexError):
                    continue
            try:
                storage = shutil.disk_usage(os.path.abspath(os.sep))
                result.update(root_used_mib=storage.used / 2**20, root_total_mib=storage.total / 2**20)
            except OSError:
                pass
            ram_sensors = ram_temperatures()
            result["ram_sensors"] = ram_sensors
            result["ram_temp_c"] = max((sensor["temperature"] for sensor in ram_sensors), default=None)
            result["gpus"] = nvidia_gpus() + amd_gpus()
            self.payload = json.dumps(result, allow_nan=False, separators=(",", ":")).encode()
            self.sampled = time.monotonic()
        return self.payload


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--bind", default="127.0.0.1", help="Loopback or the collector's private WireGuard IPv4 address.")
    parser.add_argument("--allow-peer", help="WireGuard IPv4 address of the OpenLumara server.")
    args = parser.parse_args()
    if args.bind != "127.0.0.1" and not (
        private_ipv4(args.bind) and args.allow_peer and private_ipv4(args.allow_peer)
    ):
        parser.error("A non-loopback bind requires private IPv4 addresses for --bind and --allow-peer.")
    token = os.environ.get("OPENLUMARA_MONITOR_TOKEN", "")
    if not token and (credentials := os.environ.get("CREDENTIALS_DIRECTORY")):
        token_path = Path(credentials) / "monitor-token"
        if token_path.is_file():
            token = token_path.read_text(encoding="ascii").strip()
    if len(token) < 24 or not token.isascii():
        parser.error("Set OPENLUMARA_MONITOR_TOKEN to a random ASCII token of at least 24 characters.")
    credential = f"Bearer {token}".encode()
    sampler = HostSampler()

    class Handler(BaseHTTPRequestHandler):
        def setup(self):
            self.request.settimeout(6)
            super().setup()

        def log_request(self, code="-", size="-"):
            if code != 200:
                super().log_request(code, size)

        def do_GET(self):
            if args.allow_peer and self.client_address[0] != args.allow_peer:
                self.send_error(403)
                return
            if self.path != "/stats":
                self.send_error(404)
                return
            if not hmac.compare_digest(self.headers.get("Authorization", "").encode(), credential):
                self.send_error(401)
                return
            payload = sampler.read()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Cache-Control", "no-store")
            self.send_header("Content-Length", str(len(payload)))
            self.end_headers()
            self.wfile.write(payload)

    with HTTPServer((args.bind, args.port), Handler) as server:
        print(f"Inference host monitor listening on {args.bind}:{args.port}", flush=True)
        server.serve_forever()


if __name__ == "__main__":
    main()
