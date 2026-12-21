from __future__ import annotations

import json
import os
import select
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import analysis

WORK = Path(__file__).resolve().parent
RESULTS = WORK / "results"
PROTOTYPE_MEMORY_LIMITS_MIB = [512, 256, 128]
STARTUP_ACCEPTANCE_SECONDS = 30.0


def read_line_with_timeout(stream, timeout: float) -> str:
    ready, _, _ = select.select([stream], [], [], timeout)
    if not ready:
        raise TimeoutError(f"timed out after {timeout} seconds")
    line = stream.readline()
    if not line:
        raise RuntimeError("process closed stdout")
    return line


def child_prototype(limit_mib: int | None, work_dir: str) -> None:
    started = time.perf_counter()
    analysis.apply_limit(limit_mib)
    # Keep a representative chunk buffer alive while the parent samples idle state.
    chunk_buffer = bytes(range(256)) * (analysis.CHUNK_SIZE // 256)
    ready = time.perf_counter()
    memory = analysis.proc_memory(os.getpid())
    print(json.dumps({
        "event": "ready",
        "startup_seconds": ready - started,
        "ready_rss_kib": memory.get("VmRSS", 0),
        "chunk_buffer_bytes": len(chunk_buffer),
    }, sort_keys=True), flush=True)
    sys.stdin.readline()
    # Reuse the validated chunk I/O workload. The existing address-space limit stays in force.
    analysis.child_io(None, work_dir)


def run_prototype(limit_mib: int | None) -> dict:
    case = "prototype_unconstrained" if limit_mib is None else f"prototype_{limit_mib}mib_address_space"
    command = [sys.executable, str(Path(__file__).resolve()), "--child", str(limit_mib)]
    with tempfile.TemporaryDirectory(prefix="s6-prototype-", dir=WORK) as work_dir:
        command += [work_dir]
        process = subprocess.Popen(
            command,
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
        )
        try:
            ready = json.loads(read_line_with_timeout(process.stdout, STARTUP_ACCEPTANCE_SECONDS))
            idle_start_cpu = analysis.proc_cpu_seconds(process.pid)
            idle_start_memory = analysis.proc_memory(process.pid)
            idle_start_wall = time.perf_counter()
            time.sleep(analysis.IDLE_SECONDS)
            idle_end_wall = time.perf_counter()
            idle_end_cpu = analysis.proc_cpu_seconds(process.pid)
            idle_end_memory = analysis.proc_memory(process.pid)
            idle_seconds = idle_end_wall - idle_start_wall
            idle_cpu_seconds = idle_end_cpu - idle_start_cpu

            process.stdin.write("go\n")
            process.stdin.flush()
            io_result = json.loads(read_line_with_timeout(process.stdout, 120))
            process.wait(timeout=10)
            if process.returncode != 0:
                raise RuntimeError(process.stderr.read() or f"prototype exited with {process.returncode}")

            row = {
                "case": case,
                "memory_limit_mib": limit_mib,
                "address_space_limit_bytes": limit_mib * analysis.MIB if limit_mib is not None else None,
                "startup_seconds": ready["startup_seconds"],
                "ready_rss_kib": ready["ready_rss_kib"],
                "chunk_buffer_bytes": ready["chunk_buffer_bytes"],
                "idle_sample_seconds": idle_seconds,
                "idle_rss_start_kib": idle_start_memory.get("VmRSS", 0),
                "idle_rss_end_kib": idle_end_memory.get("VmRSS", 0),
                "idle_cpu_seconds": idle_cpu_seconds,
                "idle_cpu_percent_of_one_cpu": 100 * idle_cpu_seconds / idle_seconds,
                "idle_cpu_sample_resolution_percent": 100 / (os.sysconf("SC_CLK_TCK") * idle_seconds),
                **io_result,
            }
            # The I/O helper reports no new limit; preserve the prototype's actual limit.
            row["address_space_limit_bytes"] = limit_mib * analysis.MIB if limit_mib is not None else None
            return row
        finally:
            if process.poll() is None:
                process.terminate()
                try:
                    process.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    process.kill()
                    process.wait(timeout=5)
            for stream in (process.stdin, process.stdout, process.stderr):
                if stream:
                    stream.close()


def parent() -> None:
    import pandas as pd

    RESULTS.mkdir(parents=True, exist_ok=True)
    rows = [run_prototype(limit) for limit in PROTOTYPE_MEMORY_LIMITS_MIB]
    frame = pd.DataFrame(rows)
    frame.to_csv(RESULTS / "prototype.csv", index=False)

    validation_rows = []
    for row in rows:
        limit_kib = row["memory_limit_mib"] * 1024 if row["memory_limit_mib"] is not None else None
        checks = {
            "startup_within_30_seconds": row["startup_seconds"] <= STARTUP_ACCEPTANCE_SECONDS,
            "idle_sample_completed": row["idle_sample_seconds"] >= analysis.IDLE_SECONDS,
            "io_reconstruction_valid": bool(
                row["hash_match"]
                and row["file_size_bytes"] == analysis.CHUNK_SIZE * analysis.IO_CHUNKS
                and row["application_bytes_read"] == row["application_bytes_written"]
            ),
            "within_address_space_budget": limit_kib is None or row["max_rss_kib"] <= limit_kib,
        }
        for name, passed in checks.items():
            validation_rows.append({"check": f"{name}:{row['case']}", "status": "pass" if passed else "fail"})
    validation = pd.DataFrame(validation_rows)
    validation.to_csv(RESULTS / "prototype_validation.csv", index=False)

    summary = {
        "status": "local throwaway lifecycle prototype baseline; not a product agent or target-hardware measurement",
        "environment": analysis.environment(),
        "parameters": {
            "memory_limits_mib": PROTOTYPE_MEMORY_LIMITS_MIB,
            "startup_acceptance_seconds": STARTUP_ACCEPTANCE_SECONDS,
            "idle_seconds": analysis.IDLE_SECONDS,
            "io_chunks": analysis.IO_CHUNKS,
            "chunk_size_bytes": analysis.CHUNK_SIZE,
            "memory_limit_semantics": "RLIMIT_AS address-space limit, not a cgroup RSS limit",
        },
        "prototype": rows,
        "validation": {
            "all_pass": bool((validation["status"] == "pass").all()),
            "checks": validation_rows,
        },
        "limitations": [
            "This is a Python lifecycle harness, not the representative product agent or its distribution image/package.",
            "RLIMIT_AS does not reproduce a container or device memory limit.",
            "The sandbox is x86_64; no ARM, Freebox, Raspberry Pi, Docker, or target-disk validation was performed.",
            "Filesystem and page-cache behavior may differ from SD cards, USB disks, and Freebox storage.",
        ],
    }
    (RESULTS / "prototype_summary.json").write_text(json.dumps(summary, indent=2, sort_keys=True) + "\n")
    print(json.dumps(summary, indent=2, sort_keys=True))
    if not summary["validation"]["all_pass"]:
        raise SystemExit(1)


if __name__ == "__main__":
    if "--child" in sys.argv:
        index = sys.argv.index("--child")
        limit = int(sys.argv[index + 1])
        work_dir = sys.argv[index + 2]
        child_prototype(limit if limit > 0 else None, work_dir)
    else:
        parent()
