from __future__ import annotations

import hashlib
import json
import os
import platform
import resource
import subprocess
import sys
import tempfile
import time
from pathlib import Path

WORK = Path(__file__).resolve().parent
RESULTS = WORK / "results"
MIB = 1024 * 1024
CHUNK_SIZE = 4 * MIB
IO_CHUNKS = 16
IDLE_SECONDS = 5.0
MEMORY_LIMITS_MIB = [None, 256, 128]


def proc_io(pid: int) -> dict[str, int]:
    values: dict[str, int] = {}
    for line in Path(f"/proc/{pid}/io").read_text().splitlines():
        key, value = line.split(":", 1)
        values[key] = int(value.strip())
    return values


def proc_cpu_seconds(pid: int) -> float:
    text = Path(f"/proc/{pid}/stat").read_text()
    fields = text[text.rfind(")") + 1 :].split()
    ticks = os.sysconf("SC_CLK_TCK")
    return (int(fields[11]) + int(fields[12])) / ticks


def proc_memory(pid: int) -> dict[str, int]:
    values: dict[str, int] = {}
    for line in Path(f"/proc/{pid}/status").read_text().splitlines():
        if line.startswith(("VmRSS:", "VmHWM:")):
            key, value = line.split(":", 1)
            values[key] = int(value.strip().split()[0])
    return values


def apply_limit(limit_mib: int | None) -> int | None:
    if limit_mib is None:
        return None
    limit = limit_mib * MIB
    resource.setrlimit(resource.RLIMIT_AS, (limit, limit))
    return limit


def child_idle(limit_mib: int | None) -> None:
    apply_limit(limit_mib)
    while True:
        time.sleep(1)


def child_io(limit_mib: int | None, work_dir: str) -> None:
    address_space_limit = apply_limit(limit_mib)
    path = Path(work_dir) / "s6-io.bin"
    chunk = bytes(range(256)) * (CHUNK_SIZE // 256)
    expected = hashlib.sha256()
    actual = hashlib.sha256()
    io_start = proc_io(os.getpid())
    cpu_start = os.times()
    bytes_written = 0
    bytes_read = 0

    write_start = time.perf_counter()
    with path.open("wb", buffering=0) as handle:
        for _ in range(IO_CHUNKS):
            written = handle.write(chunk)
            if written != CHUNK_SIZE:
                raise OSError(f"short write: {written}")
            expected.update(chunk)
            bytes_written += written
        write_loop_end = time.perf_counter()
        handle.flush()
        os.fsync(handle.fileno())
    write_end = time.perf_counter()

    read_start = time.perf_counter()
    with path.open("rb", buffering=0) as handle:
        while True:
            data = handle.read(CHUNK_SIZE)
            if not data:
                break
            actual.update(data)
            bytes_read += len(data)
    read_end = time.perf_counter()
    file_size = path.stat().st_size
    path.unlink()

    io_end = proc_io(os.getpid())
    cpu_end = os.times()
    usage = resource.getrusage(resource.RUSAGE_SELF)
    result = {
        "application_bytes_written": bytes_written,
        "application_bytes_read": bytes_read,
        "file_size_bytes": file_size,
        "hash_match": expected.hexdigest() == actual.hexdigest(),
        "expected_sha256": expected.hexdigest(),
        "actual_sha256": actual.hexdigest(),
        "write_loop_seconds": write_loop_end - write_start,
        "fsync_seconds": write_end - write_loop_end,
        "write_seconds": write_end - write_start,
        "read_hash_seconds": read_end - read_start,
        "total_seconds": read_end - write_start,
        "write_mib_s": bytes_written / MIB / (write_end - write_start),
        "read_hash_mib_s": bytes_read / MIB / (read_end - read_start),
        "cpu_user_seconds": cpu_end.user - cpu_start.user,
        "cpu_system_seconds": cpu_end.system - cpu_start.system,
        "max_rss_kib": usage.ru_maxrss,
        "address_space_limit_bytes": address_space_limit,
        "read_bytes_delta": io_end["read_bytes"] - io_start["read_bytes"],
        "write_bytes_delta": io_end["write_bytes"] - io_start["write_bytes"],
        "rchar_delta": io_end["rchar"] - io_start["rchar"],
        "wchar_delta": io_end["wchar"] - io_start["wchar"],
    }
    print(json.dumps(result, sort_keys=True))


def read_mem_total_kib() -> int | None:
    for line in Path("/proc/meminfo").read_text().splitlines():
        if line.startswith("MemTotal:"):
            return int(line.split()[1])
    return None


def read_first(path: str) -> str | None:
    try:
        return Path(path).read_text().strip()
    except (FileNotFoundError, PermissionError):
        return None


def work_mount() -> dict[str, str]:
    best: tuple[int, list[str]] | None = None
    for line in Path("/proc/mounts").read_text().splitlines():
        fields = line.split()
        if len(fields) < 3:
            continue
        mount_point = fields[1].replace("\\040", " ")
        try:
            inside = WORK == Path(mount_point) or WORK.is_relative_to(mount_point)
        except ValueError:
            inside = False
        if inside and (best is None or len(mount_point) > len(best[1][1])):
            best = (len(mount_point), fields)
    if best is None:
        return {"mount_point": "unknown", "filesystem_type": "unknown"}
    fields = best[1]
    return {"mount_point": fields[1], "filesystem_type": fields[2]}


def environment() -> dict:
    mount = work_mount()
    return {
        "platform": platform.platform(),
        "machine": platform.machine(),
        "python": sys.version.split()[0],
        "logical_cpus": os.cpu_count(),
        "mem_total_kib": read_mem_total_kib(),
        "cgroup_memory_max_bytes": read_first("/sys/fs/cgroup/memory.max"),
        "cgroup_cpu_max": read_first("/sys/fs/cgroup/cpu.max"),
        "work_filesystem": mount,
        "note": "Sandbox baseline only; not Freebox, Raspberry Pi, Docker, or agent measurements.",
    }


def command_for(mode: str, limit_mib: int | None, work_dir: str | None = None) -> list[str]:
    command = [sys.executable, str(Path(__file__).resolve()), mode]
    if limit_mib is not None:
        command += ["--memory-limit-mib", str(limit_mib)]
    if work_dir is not None:
        command += ["--work-dir", work_dir]
    return command


def run_idle(limit_mib: int | None) -> dict:
    process = subprocess.Popen(
        command_for("--child-idle", limit_mib),
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )
    try:
        time.sleep(0.5)
        if process.poll() is not None:
            raise RuntimeError(f"idle child exited early: {process.stderr.read()}")
        start_wall = time.perf_counter()
        start_cpu = proc_cpu_seconds(process.pid)
        start_io = proc_io(process.pid)
        start_memory = proc_memory(process.pid)
        time.sleep(IDLE_SECONDS)
        end_wall = time.perf_counter()
        end_cpu = proc_cpu_seconds(process.pid)
        end_io = proc_io(process.pid)
        end_memory = proc_memory(process.pid)
        elapsed = end_wall - start_wall
        cpu_seconds = end_cpu - start_cpu
        return {
            "case": "idle_unconstrained" if limit_mib is None else f"idle_{limit_mib}mib_address_space",
            "memory_limit_mib": limit_mib,
            "sample_seconds": elapsed,
            "rss_start_kib": start_memory.get("VmRSS", 0),
            "rss_end_kib": end_memory.get("VmRSS", 0),
            "rss_high_water_kib": end_memory.get("VmHWM", 0),
            "cpu_seconds": cpu_seconds,
            "cpu_percent_of_one_cpu": 100 * cpu_seconds / elapsed,
            "cpu_tick_hz": os.sysconf("SC_CLK_TCK"),
            "cpu_sample_resolution_percent": 100 / (os.sysconf("SC_CLK_TCK") * elapsed),
            "read_bytes_delta": end_io["read_bytes"] - start_io["read_bytes"],
            "write_bytes_delta": end_io["write_bytes"] - start_io["write_bytes"],
            "rchar_delta": end_io["rchar"] - start_io["rchar"],
            "wchar_delta": end_io["wchar"] - start_io["wchar"],
        }
    finally:
        if process.poll() is None:
            process.terminate()
            try:
                process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait(timeout=5)
        if process.stdout:
            process.stdout.close()
        if process.stderr:
            process.stderr.close()


def run_io(limit_mib: int | None) -> dict:
    case = "io_unconstrained" if limit_mib is None else f"io_{limit_mib}mib_address_space"
    with tempfile.TemporaryDirectory(prefix="s6-io-", dir=WORK) as work_dir:
        completed = subprocess.run(
            command_for("--child-io", limit_mib, work_dir),
            capture_output=True,
            text=True,
            timeout=120,
        )
    row: dict = {
        "case": case,
        "memory_limit_mib": limit_mib,
        "returncode": completed.returncode,
        "stderr": completed.stderr.strip(),
    }
    if completed.returncode == 0:
        row.update(json.loads(completed.stdout.strip().splitlines()[-1]))
    else:
        row["error"] = completed.stderr.strip() or completed.stdout.strip()
    return row


def parent() -> None:
    import pandas as pd

    RESULTS.mkdir(parents=True, exist_ok=True)
    env = environment()
    idle_rows = [run_idle(limit) for limit in MEMORY_LIMITS_MIB]
    io_rows = [run_io(limit) for limit in MEMORY_LIMITS_MIB]

    idle_df = pd.DataFrame(idle_rows)
    io_df = pd.DataFrame(io_rows)
    idle_df.to_csv(RESULTS / "idle.csv", index=False)
    io_df.to_csv(RESULTS / "io.csv", index=False)
    (RESULTS / "environment.json").write_text(json.dumps(env, indent=2, sort_keys=True) + "\n")

    validation_rows = []
    for row in idle_rows:
        validation_rows.append({
            "check": f"idle_sample:{row['case']}",
            "status": "pass" if row["sample_seconds"] >= IDLE_SECONDS else "fail",
        })
    for row in io_rows:
        if row["returncode"] == 0:
            validation_rows.append({
                "check": f"io_reconstruction:{row['case']}",
                "status": "pass" if row["hash_match"] and row["file_size_bytes"] == CHUNK_SIZE * IO_CHUNKS and row["application_bytes_read"] == row["application_bytes_written"] else "fail",
            })
        else:
            validation_rows.append({
                "check": f"io_execution:{row['case']}",
                "status": "fail",
            })
    validation_df = pd.DataFrame(validation_rows)
    validation_df.to_csv(RESULTS / "validation.csv", index=False)

    summary = {
        "status": "local throwaway baseline; target hardware and agent validation pending",
        "parameters": {
            "chunk_size_bytes": CHUNK_SIZE,
            "io_chunks": IO_CHUNKS,
            "io_bytes": CHUNK_SIZE * IO_CHUNKS,
            "idle_seconds": IDLE_SECONDS,
            "memory_limits_mib": MEMORY_LIMITS_MIB,
            "memory_limit_semantics": "RLIMIT_AS address-space limit, not a cgroup RSS limit",
        },
        "environment": env,
        "idle": idle_rows,
        "io": io_rows,
        "validation": {
            "all_pass": bool((validation_df["status"] == "pass").all()),
            "checks": validation_rows,
        },
        "limitations": [
            "No home-node agent implementation exists in this docs-first spike.",
            "The idle process and I/O workload are harness baselines, not product measurements.",
            "RLIMIT_AS does not reproduce a container or device memory limit.",
            "The sandbox is x86_64 KVM; no ARM, Freebox, Docker, or target-disk validation was performed.",
            "Filesystem and page-cache behavior may differ from SD cards, USB disks, and Freebox storage.",
        ],
    }
    (RESULTS / "summary.json").write_text(json.dumps(summary, indent=2, sort_keys=True) + "\n")
    print(json.dumps(summary, indent=2, sort_keys=True))
    if not summary["validation"]["all_pass"]:
        raise SystemExit(1)


if __name__ == "__main__":
    args = sys.argv[1:]
    if "--child-idle" in args:
        limit = int(args[args.index("--memory-limit-mib") + 1]) if "--memory-limit-mib" in args else None
        child_idle(limit)
    elif "--child-io" in args:
        limit = int(args[args.index("--memory-limit-mib") + 1]) if "--memory-limit-mib" in args else None
        work_dir = args[args.index("--work-dir") + 1]
        child_io(limit, work_dir)
    else:
        parent()
