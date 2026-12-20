from __future__ import annotations

from collections import Counter
from pathlib import Path
import hashlib
import json
import math
import random
import statistics
import time

import pandas as pd

WORK = Path(__file__).resolve().parent / "results"
WORK.mkdir(parents=True, exist_ok=True)

MIB = 1024 * 1024
FIXED_SIZE = 4 * MIB
CDC_MIN_SIZE = 1 * MIB
CDC_TARGET_SIZE = 4 * MIB
CDC_MAX_SIZE = 8 * MIB
CDC_MASK_BITS = 22
REPEATS = 3
MASK64 = (1 << 64) - 1

# This is a throwaway Gear-hash CDC, not a production FastCDC implementation.
GEAR = [
    int.from_bytes(
        hashlib.sha256(f"open-storage-s3-gear-{i}".encode()).digest()[:8],
        "little",
    )
    for i in range(256)
]

REAL_FILES = [
    Path("/usr/lib/x86_64-linux-gnu/libcrypto.so.3"),
    Path("/usr/bin/rg"),
    Path("/usr/bin/perl5.40.1"),
    Path("/usr/lib/x86_64-linux-gnu/libapt-pkg.so.7.0.0"),
    Path("/usr/lib/x86_64-linux-gnu/libstdc++.so.6.0.33"),
    Path("/usr/lib/x86_64-linux-gnu/libgnutls.so.30.40.3"),
    Path("/usr/bin/bash"),
    Path("/usr/bin/zstd"),
    Path("/usr/share/doc/perl-base/copyright"),
    Path("/usr/share/doc/libc-bin/copyright"),
]

# Manifest planning scenario, not an ADR-0015 byte-layout decision.
# 32-byte chunk ID + 8-byte plaintext size + 8-byte ciphertext size = 48.
# The remaining fields are varied to show sensitivity to wrapping and suite IDs.
FIXED_MANIFEST_FIELDS_BYTES = 48
ALGORITHM_IDS_BYTES = 8
BASELINE_WRAPPED_KEY_BYTES = 64
BASELINE_ENTRY_BYTES = FIXED_MANIFEST_FIELDS_BYTES + BASELINE_WRAPPED_KEY_BYTES + ALGORITHM_IDS_BYTES
WRAPPED_KEY_SENSITIVITY_BYTES = [64, 128, 1088]

LATENCY_SCENARIOS = {
    "lan_planning": {"rtt_ms": 1, "bandwidth_mib_s": 100},
    "wan_planning": {"rtt_ms": 50, "bandwidth_mib_s": 10},
    "mobile_planning": {"rtt_ms": 100, "bandwidth_mib_s": 5},
}

ALGORITHMS = {
    "fixed_4mib": "fixed",
    "cdc_gear_1_4_8mib": "cdc",
}


def fixed_chunks(data: bytes) -> list[bytes]:
    if not data:
        return []
    return [data[start:start + FIXED_SIZE] for start in range(0, len(data), FIXED_SIZE)]


def cdc_chunks(data: bytes) -> list[bytes]:
    if not data:
        return []
    mask = (1 << CDC_MASK_BITS) - 1
    chunks: list[bytes] = []
    start = 0
    hash_value = 0
    gear = GEAR
    for index, byte in enumerate(data):
        hash_value = ((hash_value << 1) + gear[byte]) & MASK64
        size = index + 1 - start
        if size >= CDC_MAX_SIZE or (size >= CDC_MIN_SIZE and (hash_value & mask) == 0):
            chunks.append(data[start:index + 1])
            start = index + 1
            hash_value = 0
    if start < len(data):
        chunks.append(data[start:])
    return chunks


def chunk_function(algorithm: str):
    return fixed_chunks if ALGORITHMS[algorithm] == "fixed" else cdc_chunks


def validate_chunks(data: bytes, chunks: list[bytes], algorithm: str) -> None:
    assert b"".join(chunks) == data, (algorithm, "reconstruction failed")
    if not data:
        assert chunks == []
        return
    assert chunks
    assert all(0 < len(chunk) <= CDC_MAX_SIZE for chunk in chunks) if algorithm == "cdc_gear_1_4_8mib" else True
    if algorithm == "fixed_4mib":
        assert all(len(chunk) == FIXED_SIZE for chunk in chunks[:-1])
        assert 0 < len(chunks[-1]) <= FIXED_SIZE
        assert len(chunks) == math.ceil(len(data) / FIXED_SIZE)
    else:
        assert all(CDC_MIN_SIZE <= len(chunk) <= CDC_MAX_SIZE for chunk in chunks[:-1])
        assert 0 < len(chunks[-1]) <= CDC_MAX_SIZE


def sizes_stats(sizes: list[int]) -> dict[str, float | int]:
    if not sizes:
        return {"mean_chunk_bytes": 0, "median_chunk_bytes": 0, "min_chunk_bytes": 0, "max_chunk_bytes": 0}
    return {
        "mean_chunk_bytes": statistics.mean(sizes),
        "median_chunk_bytes": statistics.median(sizes),
        "min_chunk_bytes": min(sizes),
        "max_chunk_bytes": max(sizes),
    }


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def make_varied_text(size: int) -> bytes:
    words = (
        "storage vault chunk sync encrypted peer device manifest backup restore file folder "
        "network home node archive snapshot version conflict recovery encryption decryption "
        "packet stream disk memory processor router provider snapshot durability replica "
        "latency throughput boundary insertion content defined chunking fixed size"
    ).split()
    rng = random.Random(42)
    parts: list[bytes] = []
    total = 0
    while total < size:
        part = (rng.choice(words) + " ").encode()
        parts.append(part)
        total += len(part)
    return b"".join(parts)[:size]


def make_repetitive_text(size: int) -> bytes:
    block = (b"The quick brown fox jumps over the lazy dog.\n" * 100)[:4096]
    return (block * (size // len(block) + 1))[:size]


def random_bytes(rng: random.Random, size: int) -> bytes:
    # random.randbytes() overflows for very large requests on this Python build.
    parts: list[bytes] = []
    remaining = size
    while remaining:
        part_size = min(remaining, MIB)
        parts.append(rng.randbytes(part_size))
        remaining -= part_size
    return b"".join(parts)


def make_synthetic(kind: str, size: int) -> bytes:
    if kind == "random":
        return random_bytes(random.Random(12345), size)
    if kind == "varied_text":
        return make_varied_text(size)
    if kind == "repetitive_text":
        return make_repetitive_text(size)
    raise ValueError(kind)


def reuse_metrics(old_chunks: list[bytes], new_chunks: list[bytes]) -> dict[str, float | int]:
    old_hashes = Counter(sha256(chunk) for chunk in old_chunks)
    reused_chunks = 0
    new_ciphertext_chunks = 0
    reused_bytes = 0
    reupload_bytes = 0
    for chunk in new_chunks:
        digest = sha256(chunk)
        if old_hashes[digest] > 0:
            old_hashes[digest] -= 1
            reused_chunks += 1
            reused_bytes += len(chunk)
        else:
            new_ciphertext_chunks += 1
            reupload_bytes += len(chunk)
    new_total_bytes = sum(len(chunk) for chunk in new_chunks)
    assert reused_chunks + new_ciphertext_chunks == len(new_chunks)
    assert reused_bytes + reupload_bytes == new_total_bytes
    return {
        "old_chunk_count": len(old_chunks),
        "new_chunk_count": len(new_chunks),
        "reused_plaintext_chunks": reused_chunks,
        "new_ciphertext_chunks": new_ciphertext_chunks,
        "reused_bytes": reused_bytes,
        "modeled_reupload_bytes": reupload_bytes,
        "new_total_bytes": new_total_bytes,
        "reused_fraction_of_new": reused_chunks / len(new_chunks) if new_chunks else 0,
        "reupload_fraction_of_new": reupload_bytes / new_total_bytes if new_total_bytes else 0,
    }


# Edge checks for empty and exact-boundary inputs.
assert fixed_chunks(b"") == []
assert cdc_chunks(b"") == []
assert len(fixed_chunks(b"x" * FIXED_SIZE)) == 1
assert len(fixed_chunks(b"x" * (FIXED_SIZE + 1))) == 2

corpus_rows: list[dict] = []
throughput_rows: list[dict] = []
chunk_rows: list[dict] = []
manifest_rows: list[dict] = []
latency_rows: list[dict] = []
validation_rows: list[dict] = []

for path in REAL_FILES:
    if not path.is_file():
        raise FileNotFoundError(path)
    data = path.read_bytes()
    file_id = str(path).lstrip("/").replace("/", "__")
    corpus_rows.append({
        "file_id": file_id,
        "source_path": str(path),
        "size_bytes": len(data),
        "sha256": sha256(data),
    })
    for algorithm in ALGORITHMS:
        function = chunk_function(algorithm)
        first_sizes: list[int] | None = None
        for repeat in range(REPEATS):
            started = time.perf_counter()
            chunks = function(data)
            elapsed = time.perf_counter() - started
            validate_chunks(data, chunks, algorithm)
            sizes = [len(chunk) for chunk in chunks]
            if first_sizes is None:
                first_sizes = sizes
            throughput_rows.append({
                "file_id": file_id,
                "algorithm": algorithm,
                "repeat": repeat + 1,
                "size_bytes": len(data),
                "chunk_count": len(chunks),
                "elapsed_seconds": elapsed,
                "throughput_mib_s": len(data) / elapsed / MIB if elapsed > 0 else 0,
            })
        assert first_sizes is not None
        chunk_count = len(first_sizes)
        chunk_rows.append({
            "file_id": file_id,
            "algorithm": algorithm,
            "size_bytes": len(data),
            "chunk_count": chunk_count,
            **sizes_stats(first_sizes),
        })
        entry_bytes = chunk_count * BASELINE_ENTRY_BYTES
        manifest_rows.append({
            "file_id": file_id,
            "algorithm": algorithm,
            "size_bytes": len(data),
            "chunk_count": chunk_count,
            "baseline_entry_bytes": BASELINE_ENTRY_BYTES,
            "manifest_entry_bytes": entry_bytes,
            "manifest_overhead_ratio": entry_bytes / len(data) if data else 0,
            "entries_per_mib": chunk_count / (len(data) / MIB) if data else 0,
        })
        for scenario, parameters in LATENCY_SCENARIOS.items():
            rtt_seconds = parameters["rtt_ms"] / 1000
            bandwidth_bytes_s = parameters["bandwidth_mib_s"] * MIB
            modeled_latency = chunk_count * rtt_seconds + len(data) / bandwidth_bytes_s
            latency_rows.append({
                "file_id": file_id,
                "algorithm": algorithm,
                "scenario": scenario,
                "chunk_count": chunk_count,
                "fetch_bytes": len(data),
                "rtt_ms": parameters["rtt_ms"],
                "bandwidth_mib_s": parameters["bandwidth_mib_s"],
                "modeled_latency_seconds": modeled_latency,
            })
    validation_rows.append({"check": f"reconstruction:{file_id}", "status": "pass"})

corpus_df = pd.DataFrame(corpus_rows)
throughput_df = pd.DataFrame(throughput_rows)
chunk_df = pd.DataFrame(chunk_rows)
manifest_df = pd.DataFrame(manifest_rows)
latency_df = pd.DataFrame(latency_rows)

corpus_df.to_csv(WORK / "corpus.csv", index=False)
throughput_df.to_csv(WORK / "throughput_by_file.csv", index=False)
chunk_df.to_csv(WORK / "chunk_stats.csv", index=False)
manifest_df.to_csv(WORK / "manifest_overhead.csv", index=False)
latency_df.to_csv(WORK / "latency_model.csv", index=False)

throughput_summary = (
    throughput_df.groupby("algorithm")
    .agg(
        total_bytes=("size_bytes", "sum"),
        total_elapsed_seconds=("elapsed_seconds", "sum"),
        mean_file_throughput_mib_s=("throughput_mib_s", "mean"),
        median_file_throughput_mib_s=("throughput_mib_s", "median"),
        min_file_throughput_mib_s=("throughput_mib_s", "min"),
        max_file_throughput_mib_s=("throughput_mib_s", "max"),
    )
    .reset_index()
)
throughput_summary["weighted_throughput_mib_s"] = (
    throughput_summary["total_bytes"] / throughput_summary["total_elapsed_seconds"] / MIB
)
throughput_summary.to_csv(WORK / "throughput_summary.csv", index=False)

chunk_summary = (
    chunk_df.groupby("algorithm")
    .agg(
        files=("file_id", "count"),
        total_bytes=("size_bytes", "sum"),
        total_chunks=("chunk_count", "sum"),
        mean_chunks_per_file=("chunk_count", "mean"),
        mean_file_mean_chunk_bytes=("mean_chunk_bytes", "mean"),
    )
    .reset_index()
)
chunk_summary["corpus_mean_chunk_bytes"] = chunk_summary["total_bytes"] / chunk_summary["total_chunks"]
chunk_summary.to_csv(WORK / "chunk_summary.csv", index=False)

manifest_summary = (
    manifest_df.groupby("algorithm")
    .agg(
        total_bytes=("size_bytes", "sum"),
        total_chunks=("chunk_count", "sum"),
        total_manifest_entry_bytes=("manifest_entry_bytes", "sum"),
    )
    .reset_index()
)
manifest_summary["manifest_overhead_ratio"] = (
    manifest_summary["total_manifest_entry_bytes"] / manifest_summary["total_bytes"]
)
manifest_summary.to_csv(WORK / "manifest_summary.csv", index=False)

sensitivity_rows: list[dict] = []
for algorithm in ALGORITHMS:
    subset = chunk_df[chunk_df["algorithm"] == algorithm]
    total_bytes = int(subset["size_bytes"].sum())
    total_chunks = int(subset["chunk_count"].sum())
    for wrapped_key_bytes in WRAPPED_KEY_SENSITIVITY_BYTES:
        entry_bytes = FIXED_MANIFEST_FIELDS_BYTES + wrapped_key_bytes + ALGORITHM_IDS_BYTES
        total_entry_bytes = total_chunks * entry_bytes
        sensitivity_rows.append({
            "algorithm": algorithm,
            "wrapped_key_bytes": wrapped_key_bytes,
            "modeled_entry_bytes": entry_bytes,
            "total_chunks": total_chunks,
            "total_manifest_entry_bytes": total_entry_bytes,
            "manifest_overhead_ratio": total_entry_bytes / total_bytes,
        })
pd.DataFrame(sensitivity_rows).to_csv(WORK / "manifest_sensitivity.csv", index=False)

latency_summary = (
    latency_df.groupby(["algorithm", "scenario"])
    .agg(
        total_chunks=("chunk_count", "sum"),
        total_fetch_bytes=("fetch_bytes", "sum"),
        total_modeled_latency_seconds=("modeled_latency_seconds", "sum"),
        mean_file_latency_seconds=("modeled_latency_seconds", "mean"),
    )
    .reset_index()
)
latency_summary.to_csv(WORK / "latency_summary.csv", index=False)

# Controlled insertion cases. Reuse is based on plaintext chunk content and
# assumes unchanged chunk blobs are retained; it does not assume cross-file dedup.
insertion_rows: list[dict] = []
synthetic_chunk_rows: list[dict] = []
synthetic_manifest_rows: list[dict] = []
synthetic_latency_rows: list[dict] = []
SYNTHETIC_SIZE = 12 * MIB + 123
INSERT_PAYLOAD_SIZE = 256 * 1024 + 17
for kind in ["random", "varied_text", "repetitive_text"]:
    base = make_synthetic(kind, SYNTHETIC_SIZE)
    payload = random_bytes(random.Random(999), INSERT_PAYLOAD_SIZE)
    for algorithm in ALGORITHMS:
        function = chunk_function(algorithm)
        old_chunks = function(base)
        validate_chunks(base, old_chunks, algorithm)
        synthetic_sizes = [len(chunk) for chunk in old_chunks]
        synthetic_chunk_count = len(synthetic_sizes)
        synthetic_chunk_rows.append({
            "case": kind,
            "algorithm": algorithm,
            "size_bytes": len(base),
            "chunk_count": synthetic_chunk_count,
            **sizes_stats(synthetic_sizes),
        })
        synthetic_manifest_rows.append({
            "case": kind,
            "algorithm": algorithm,
            "size_bytes": len(base),
            "chunk_count": synthetic_chunk_count,
            "baseline_entry_bytes": BASELINE_ENTRY_BYTES,
            "manifest_entry_bytes": synthetic_chunk_count * BASELINE_ENTRY_BYTES,
            "manifest_overhead_ratio": synthetic_chunk_count * BASELINE_ENTRY_BYTES / len(base),
            "entries_per_mib": synthetic_chunk_count / (len(base) / MIB),
        })
        for scenario, parameters in LATENCY_SCENARIOS.items():
            synthetic_latency_rows.append({
                "case": kind,
                "algorithm": algorithm,
                "scenario": scenario,
                "chunk_count": synthetic_chunk_count,
                "fetch_bytes": len(base),
                "rtt_ms": parameters["rtt_ms"],
                "bandwidth_mib_s": parameters["bandwidth_mib_s"],
                "modeled_latency_seconds": synthetic_chunk_count * parameters["rtt_ms"] / 1000 + len(base) / (parameters["bandwidth_mib_s"] * MIB),
            })
        for position_name, position in [
            ("start", 0),
            ("middle", len(base) // 2),
            ("end", len(base)),
        ]:
            modified = base[:position] + payload + base[position:]
            new_chunks = function(modified)
            validate_chunks(modified, new_chunks, algorithm)
            metrics = reuse_metrics(old_chunks, new_chunks)
            insertion_rows.append({
                "case": kind,
                "insertion_position": position_name,
                "algorithm": algorithm,
                "insertion_offset": position,
                "insertion_bytes": len(payload),
                **metrics,
            })
            del modified, new_chunks
    validation_rows.append({"check": f"insertion_reconstruction:{kind}", "status": "pass"})

insertion_df = pd.DataFrame(insertion_rows)
insertion_df.to_csv(WORK / "insertion_results.csv", index=False)
insertion_summary = (
    insertion_df.groupby(["algorithm", "insertion_position"])
    .agg(
        cases=("case", "count"),
        mean_reused_fraction=("reused_fraction_of_new", "mean"),
        mean_reupload_fraction=("reupload_fraction_of_new", "mean"),
        total_modeled_reupload_bytes=("modeled_reupload_bytes", "sum"),
    )
    .reset_index()
)
insertion_summary.to_csv(WORK / "insertion_summary.csv", index=False)

synthetic_chunk_df = pd.DataFrame(synthetic_chunk_rows)
synthetic_chunk_df.to_csv(WORK / "synthetic_chunk_stats.csv", index=False)
synthetic_chunk_summary = (
    synthetic_chunk_df.groupby("algorithm")
    .agg(
        cases=("case", "count"),
        total_bytes=("size_bytes", "sum"),
        total_chunks=("chunk_count", "sum"),
        mean_chunks_per_case=("chunk_count", "mean"),
    )
    .reset_index()
)
synthetic_chunk_summary["corpus_mean_chunk_bytes"] = synthetic_chunk_summary["total_bytes"] / synthetic_chunk_summary["total_chunks"]
synthetic_chunk_summary.to_csv(WORK / "synthetic_chunk_summary.csv", index=False)

synthetic_manifest_df = pd.DataFrame(synthetic_manifest_rows)
synthetic_manifest_df.to_csv(WORK / "synthetic_manifest_overhead.csv", index=False)
synthetic_manifest_summary = (
    synthetic_manifest_df.groupby("algorithm")
    .agg(
        total_bytes=("size_bytes", "sum"),
        total_chunks=("chunk_count", "sum"),
        total_manifest_entry_bytes=("manifest_entry_bytes", "sum"),
    )
    .reset_index()
)
synthetic_manifest_summary["manifest_overhead_ratio"] = synthetic_manifest_summary["total_manifest_entry_bytes"] / synthetic_manifest_summary["total_bytes"]
synthetic_manifest_summary.to_csv(WORK / "synthetic_manifest_summary.csv", index=False)

synthetic_latency_df = pd.DataFrame(synthetic_latency_rows)
synthetic_latency_df.to_csv(WORK / "synthetic_latency_model.csv", index=False)
synthetic_latency_summary = (
    synthetic_latency_df.groupby(["algorithm", "scenario"])
    .agg(
        total_chunks=("chunk_count", "sum"),
        total_fetch_bytes=("fetch_bytes", "sum"),
        total_modeled_latency_seconds=("modeled_latency_seconds", "sum"),
        mean_case_latency_seconds=("modeled_latency_seconds", "mean"),
    )
    .reset_index()
)
synthetic_latency_summary.to_csv(WORK / "synthetic_latency_summary.csv", index=False)

validation_df = pd.DataFrame(validation_rows)
validation_df.to_csv(WORK / "validation.csv", index=False)

summary = {
    "status": "completed throwaway benchmark; ADR-0015 unchanged pending review",
    "parameters": {
        "fixed_chunk_bytes": FIXED_SIZE,
        "cdc": {
            "type": "throwaway Gear hash",
            "min_bytes": CDC_MIN_SIZE,
            "target_bytes_approx": CDC_TARGET_SIZE,
            "max_bytes": CDC_MAX_SIZE,
            "mask_bits": CDC_MASK_BITS,
        },
        "repeat_count": REPEATS,
        "baseline_manifest_entry_bytes": BASELINE_ENTRY_BYTES,
        "manifest_model": "48 fixed field bytes + wrapped key bytes + 8 algorithm ID bytes; not an ADR byte-layout decision",
        "latency_model": "sequential requests: chunk_count * RTT + file_bytes / bandwidth; no manifest, encryption, or transport overhead",
        "insertion_model": "plaintext chunk hash reuse with retained old blobs; fresh ciphertext for new chunks; no cross-file dedup assumption",
    },
    "corpus": {
        "files": len(corpus_df),
        "total_bytes": int(corpus_df["size_bytes"].sum()),
        "source": "local Linux binaries and text files; environment-specific paths and hashes are in corpus.csv",
    },
    "throughput_summary": throughput_summary.to_dict(orient="records"),
    "chunk_summary": chunk_summary.to_dict(orient="records"),
    "manifest_summary": manifest_summary.to_dict(orient="records"),
    "latency_summary": latency_summary.to_dict(orient="records"),
    "insertion_summary": insertion_summary.to_dict(orient="records"),
    "synthetic_chunk_summary": synthetic_chunk_summary.to_dict(orient="records"),
    "synthetic_manifest_summary": synthetic_manifest_summary.to_dict(orient="records"),
    "synthetic_latency_summary": synthetic_latency_summary.to_dict(orient="records"),
    "validation": {
        "rows": len(validation_df),
        "all_pass": bool((validation_df["status"] == "pass").all()),
        "checks": validation_rows,
    },
    "limitations": [
        "In-memory chunking only; disk I/O, AES-GCM, key wrapping, manifest encryption/signatures, and network transport are excluded.",
        "Real-file corpus is environment-specific and not a representative measurement of all user data.",
        "Throughput compares these two throwaway Python implementations, not intrinsic algorithm speed: fixed chunking uses C-level slicing while Gear CDC uses a per-byte Python loop.",
        "Latency scenarios are planning assumptions, not measured network conditions.",
        "CDC parameters are provisional and the Gear implementation is not a production FastCDC implementation.",
        "Random per-chunk encryption prevents assuming cross-file deduplication of independently encrypted chunks.",
    ],
}
(WORK / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")

print("Corpus files:", len(corpus_df), "bytes:", int(corpus_df["size_bytes"].sum()))
print("\nThroughput summary:")
print(throughput_summary.to_string(index=False))
print("\nChunk summary:")
print(chunk_summary.to_string(index=False))
print("\nManifest summary:")
print(manifest_summary.to_string(index=False))
print("\nLatency summary:")
print(latency_summary.to_string(index=False))
print("\nInsertion summary:")
print(insertion_summary.to_string(index=False))
print("\nSynthetic chunk summary:")
print(synthetic_chunk_summary.to_string(index=False))
print("\nSynthetic manifest summary:")
print(synthetic_manifest_summary.to_string(index=False))
print("\nSynthetic latency summary:")
print(synthetic_latency_summary.to_string(index=False))
print("\nValidation:", summary["validation"]["all_pass"], "checks:", len(validation_df))
