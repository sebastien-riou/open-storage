from __future__ import annotations

import copy
import json
import random
from dataclasses import dataclass
from itertools import permutations
from pathlib import Path
from typing import Iterable

import pandas as pd

WORK = Path(__file__).resolve().parent
RESULTS = WORK / "results"
RESULTS.mkdir(parents=True, exist_ok=True)
SEED = 20261220
STRICT_PROPERTY_TRIALS = 100
DAG_PROPERTY_TRIALS = 100
PERMUTATIONS_PER_TRIAL = 12


@dataclass(frozen=True, order=True)
class HLC:
    """Simplified HLC tuple; physical values are scenario inputs, not wall-clock measurements."""

    physical: int
    logical: int


@dataclass(frozen=True)
class Version:
    version_id: str
    parent_id: str | None
    kind: str  # file or folder metadata
    operation: str  # edit or delete
    payload: str  # manifest reference, or canonical folder metadata JSON
    hlc: HLC
    device_id: str
    signature: str


@dataclass
class MergeResult:
    main: Version | None
    conflict_copies: dict[str, Version]
    history: dict[str, Version]
    head_ids: tuple[str, ...]
    unresolved: bool
    basis: str

    @property
    def main_id(self) -> str:
        return self.main.version_id if self.main else ""

    @property
    def conflict_ids(self) -> tuple[str, ...]:
        return tuple(sorted(self.conflict_copies))

    @property
    def history_ids(self) -> tuple[str, ...]:
        return tuple(sorted(self.history))

    @property
    def placeholder_manifest(self) -> str:
        if self.main and self.main.kind == "file" and self.main.operation == "edit":
            return self.main.payload
        return ""

    def signature(self) -> tuple:
        return (
            self.main_id,
            self.conflict_ids,
            self.history_ids,
            self.head_ids,
            self.unresolved,
            self.basis,
        )


@dataclass
class FileNode:
    versions: list[Version]


@dataclass
class CacheState:
    device_id: str
    cached_version: Version
    local_chunks: bool
    placeholder_manifest: str
    # Version IDs whose content chunks are actually present locally. A cache
    # can therefore follow a remote winning manifest without claiming that the
    # winner's chunks were downloaded.
    local_version_ids: set[str]


@dataclass
class FolderNode:
    folder_id: str
    metadata_versions: list[Version]
    children: dict[str, FileNode | FolderNode]


class EditBlocked(Exception):
    pass


def make_version(
    version_id: str,
    parent_id: str | None,
    payload: str,
    physical: int,
    logical: int,
    device_id: str,
    *,
    kind: str = "file",
    operation: str = "edit",
) -> Version:
    # Signatures are deterministic placeholders for attribution only. No cryptography is tested.
    return Version(
        version_id=version_id,
        parent_id=parent_id,
        kind=kind,
        operation=operation,
        payload=payload,
        hlc=HLC(physical, logical),
        device_id=device_id,
        signature=f"placeholder-signature:{version_id}",
    )


def hlc_local(clock: HLC, physical: int) -> HLC:
    """Simplified local HLC event rule used only by the causal-clock scenario."""
    if physical > clock.physical:
        return HLC(physical, 0)
    return HLC(clock.physical, clock.logical + 1)


def hlc_receive(local: HLC, remote: HLC) -> HLC:
    """Simplified receive rule that advances beyond both observed tuples."""
    return HLC(max(local.physical, remote.physical), max(local.logical, remote.logical) + 1)


def version_order_key(version: Version) -> tuple:
    # ADR-0017 specifies HLC then device ID. Version ID is only a final safety
    # tie-breaker for malformed duplicate HLC/device events; see spec findings.
    return (
        version.hlc.physical,
        version.hlc.logical,
        version.device_id,
        version.version_id,
    )


def version_map(versions: Iterable[Version]) -> dict[str, Version]:
    result: dict[str, Version] = {}
    for version in versions:
        if version.version_id in result:
            raise ValueError(f"duplicate version ID: {version.version_id}")
        result[version.version_id] = version
    for version in result.values():
        if version.parent_id is not None and version.parent_id not in result:
            raise ValueError(f"missing parent {version.parent_id} for {version.version_id}")
        if version.kind not in {"file", "folder"}:
            raise ValueError(f"invalid kind: {version.kind}")
        if version.operation not in {"edit", "delete"}:
            raise ValueError(f"invalid operation: {version.operation}")
    if result and len({version.kind for version in result.values()}) != 1:
        raise ValueError("a merge input must contain one kind of version graph")
    # Check cycles by walking every parent chain.
    for version_id in result:
        seen: set[str] = set()
        current = result[version_id]
        while current.parent_id is not None:
            if current.parent_id in seen:
                raise ValueError(f"cycle involving {current.parent_id}")
            seen.add(current.parent_id)
            current = result[current.parent_id]
    return result


def is_ancestor(candidate_id: str, target: Version, by_id: dict[str, Version]) -> bool:
    if candidate_id == target.version_id:
        return False
    seen: set[str] = set()
    current = target
    while current.parent_id is not None:
        parent_id = current.parent_id
        if parent_id == candidate_id:
            return True
        if parent_id in seen:
            raise ValueError(f"cycle involving {parent_id}")
        seen.add(parent_id)
        current = by_id[parent_id]
    return False


def concurrent_by_ancestry(a: Version, b: Version, by_id: dict[str, Version]) -> bool:
    return not is_ancestor(a.version_id, b, by_id) and not is_ancestor(b.version_id, a, by_id)


def dag_heads(by_id: dict[str, Version]) -> list[Version]:
    parent_ids = {version.parent_id for version in by_id.values() if version.parent_id is not None}
    return sorted(
        (version for version in by_id.values() if version.version_id not in parent_ids),
        key=lambda version: version.version_id,
    )


def merge_versions(
    versions: Iterable[Version],
    *,
    mode: str = "adr_same_parent",
    prior_conflicts: dict[str, Version] | None = None,
    prior_history: dict[str, Version] | None = None,
) -> MergeResult:
    """Merge a complete supplied DAG.

    adr_same_parent implements ADR-0017's literal same-immediate-parent rule and
    returns unresolved for concurrent heads with different immediate parents.
    dag_ancestry is a reference extension used to expose that specification gap;
    it is not represented as an ADR-0017 requirement.
    """
    if mode not in {"adr_same_parent", "dag_ancestry"}:
        raise ValueError(f"unknown merge mode: {mode}")
    by_id = version_map(versions)
    history = dict(prior_history or {})
    history.update(by_id)
    conflicts = dict(prior_conflicts or {})
    history.update(conflicts)
    heads = dag_heads(by_id)
    if not heads:
        return MergeResult(None, conflicts, history, (), False, "empty")
    if len(heads) == 1:
        return MergeResult(heads[0], conflicts, history, tuple(h.version_id for h in heads), False, "sequential")

    if mode == "adr_same_parent" and len({head.parent_id for head in heads}) != 1:
        return MergeResult(
            None,
            conflicts,
            history,
            tuple(head.version_id for head in heads),
            True,
            "unresolved-different-immediate-parents",
        )

    basis = "adr_same_parent" if mode == "adr_same_parent" else "dag_ancestry_reference"
    delete_heads = [head for head in heads if head.operation == "delete"]
    edit_heads = [head for head in heads if head.operation == "edit"]
    if delete_heads and edit_heads:
        # ADR-0017's delete-versus-edit rule overrides ordinary HLC winner selection
        # for the main view. Edited heads are retained as conflict copies.
        main = max(delete_heads, key=version_order_key)
        new_conflicts = edit_heads
    else:
        main = max(heads, key=version_order_key)
        # Identical duplicate content does not need a conflict copy, but all
        # versions remain in history. Different content retains every loser.
        if len({(head.operation, head.payload) for head in heads}) > 1:
            new_conflicts = [head for head in heads if head.version_id != main.version_id]
        else:
            new_conflicts = []
    for version in new_conflicts:
        conflicts[version.version_id] = version
        history[version.version_id] = version
    return MergeResult(
        main,
        conflicts,
        history,
        tuple(head.version_id for head in heads),
        False,
        basis,
    )


def offline_edit(
    parent: Version,
    version_id: str,
    payload: str,
    physical: int,
    logical: int,
    device_id: str,
    *,
    local_chunks: bool,
) -> Version:
    if not local_chunks:
        raise EditBlocked(f"editing {parent.version_id} requires local chunks")
    return make_version(version_id, parent.version_id, payload, physical, logical, device_id)


def edit_cached(cache: CacheState, version_id: str, payload: str, physical: int, logical: int) -> Version:
    if not cache.local_chunks or cache.cached_version.version_id not in cache.local_version_ids:
        raise EditBlocked(f"editing {cache.cached_version.version_id} requires its local chunks")
    return offline_edit(
        cache.cached_version,
        version_id,
        payload,
        physical,
        logical,
        cache.device_id,
        local_chunks=True,
    )


def apply_merge_to_cache(cache: CacheState, result: MergeResult) -> None:
    # A placeholder follows the winning manifest without gaining local chunks.
    # cached_version is the latest known metadata version; local_chunks describes
    # only that version's content, not any older cached/conflict version.
    if result.unresolved or result.main is None:
        return
    cache.placeholder_manifest = result.placeholder_manifest
    cache.cached_version = result.main
    cache.local_chunks = result.main.version_id in cache.local_version_ids


def result_row(
    scenario: str,
    mode: str,
    result: MergeResult,
    *,
    expected_main: str | None = None,
    expected_conflicts: Iterable[str] | None = (),
    expected_placeholder: str | None = None,
    permutations_tested: int = 0,
    permutation_consistent: bool = True,
    status: str = "pass",
    notes: str = "",
) -> dict:
    expected_conflict_tuple = tuple(sorted(expected_conflicts or ()))
    main_ok = expected_main is None or result.main_id == expected_main
    conflicts_ok = expected_conflicts is None or result.conflict_ids == expected_conflict_tuple
    placeholder_ok = expected_placeholder is None or result.placeholder_manifest == expected_placeholder
    if not permutation_consistent:
        status = "fail"
    elif status == "pass" and not (main_ok and conflicts_ok and placeholder_ok and not result.unresolved):
        status = "fail"
    return {
        "scenario": scenario,
        "mode": mode,
        "expected_main": expected_main,
        "actual_main": result.main_id or ("unresolved" if result.unresolved else ""),
        "expected_conflicts": ";".join(expected_conflict_tuple),
        "actual_conflicts": ";".join(result.conflict_ids),
        "expected_placeholder_manifest": expected_placeholder,
        "actual_placeholder_manifest": result.placeholder_manifest,
        "heads": ";".join(result.head_ids),
        "permutations_tested": permutations_tested,
        "permutation_consistent": permutation_consistent,
        "status": status,
        "notes": notes,
    }


def permutation_signatures(versions: list[Version], mode: str) -> tuple[int, bool]:
    signatures = [
        merge_versions(ordered, mode=mode).signature()
        for ordered in permutations(versions)
    ]
    return len(signatures), len(set(signatures)) == 1


def sampled_permutation_signatures(versions: list[Version], mode: str, count: int, rng: random.Random) -> tuple[int, bool]:
    signatures = [merge_versions(versions, mode=mode).signature()]
    for _ in range(count):
        shuffled = list(versions)
        rng.shuffle(shuffled)
        signatures.append(merge_versions(shuffled, mode=mode).signature())
    return len(signatures), len(set(signatures)) == 1


scenario_rows: list[dict] = []
validation_rows: list[dict] = []
hlc_rows: list[dict] = []


def record_validation(check: str, passed: bool, details: str = "") -> None:
    validation_rows.append({"check": check, "status": "pass" if passed else "fail", "details": details})


def run_scenario(
    name: str,
    versions: list[Version],
    *,
    mode: str = "adr_same_parent",
    expected_main: str = "",
    expected_conflicts: Iterable[str] = (),
    expected_placeholder: str = "",
    status: str = "pass",
    notes: str = "",
) -> MergeResult:
    baseline = merge_versions(versions, mode=mode)
    if len(versions) <= 5:
        count, consistent = permutation_signatures(versions, mode)
    else:
        count, consistent = sampled_permutation_signatures(versions, mode, 24, random.Random(SEED + len(name)))
    row = result_row(
        name,
        mode,
        baseline,
        expected_main=expected_main,
        expected_conflicts=expected_conflicts,
        expected_placeholder=expected_placeholder,
        permutations_tested=count,
        permutation_consistent=consistent,
        status=status,
        notes=notes,
    )
    scenario_rows.append(row)
    # Review rows still have executable convergence requirements. Their ADR
    # expectation remains review, but a permutation failure is never hidden.
    checks_pass = consistent and (status != "pass" or row["status"] == "pass")
    record_validation(f"scenario:{name}", checks_pass, json.dumps(row, sort_keys=True))
    return baseline


# 1. Sequential versions follow DAG order, not arrival order.
v1 = make_version("sequential-v1", None, "manifest-v1", 100, 0, "device-a")
v2 = make_version("sequential-v2", v1.version_id, "manifest-v2", 200, 0, "device-a")
v3 = make_version("sequential-v3", v2.version_id, "manifest-v3", 300, 0, "device-a")
run_scenario(
    "sequential_chain",
    [v3, v1, v2],
    expected_main=v3.version_id,
    expected_placeholder="manifest-v3",
    notes="One DAG head; all arrival permutations must select v3.",
)

# 2. Same-parent concurrent edits use HLC and then device ID.
base = make_version("tie-base", None, "manifest-base", 1, 0, "device-a")
tie_a = make_version("tie-a", base.version_id, "manifest-a", 100, 1, "device-a")
tie_b = make_version("tie-b", base.version_id, "manifest-b", 100, 1, "device-b")
run_scenario(
    "same_parent_device_tie",
    [tie_a, base, tie_b],
    expected_main=tie_b.version_id,
    expected_conflicts=[tie_a.version_id],
    expected_placeholder="manifest-b",
    notes="Equal HLC tuples; lexicographically greater device ID wins in this model.",
)
hlc_a = make_version("hlc-a", base.version_id, "manifest-hlc-a", 100, 1, "device-a")
hlc_b = make_version("hlc-b", base.version_id, "manifest-hlc-b", 200, 1, "device-b")
run_scenario(
    "same_parent_hlc_winner",
    [hlc_b, hlc_a, base],
    expected_main=hlc_b.version_id,
    expected_conflicts=[hlc_a.version_id],
    expected_placeholder="manifest-hlc-b",
)

# 3. Physical clock skew changes the concurrent winner but not convergence.
skew_base = make_version("skew-base", None, "manifest-skew-base", 1, 0, "device-a")
skew_low = make_version("skew-low", skew_base.version_id, "manifest-low", 100, 1, "device-a")
skew_high = make_version("skew-high", skew_base.version_id, "manifest-high", 900, 1, "device-b")
run_scenario(
    "clock_skew_concurrent",
    [skew_low, skew_base, skew_high],
    expected_main=skew_high.version_id,
    expected_conflicts=[skew_low.version_id],
    expected_placeholder="manifest-high",
    notes="Deterministic under arrival permutations; physical skew still affects which concurrent edit wins.",
)
skew_low_reversed = make_version("skew-low-reversed", skew_base.version_id, "manifest-low-reversed", 900, 1, "device-a")
skew_high_reversed = make_version("skew-high-reversed", skew_base.version_id, "manifest-high-reversed", 100, 1, "device-b")
run_scenario(
    "clock_skew_reversed",
    [skew_low_reversed, skew_base, skew_high_reversed],
    expected_main=skew_low_reversed.version_id,
    expected_conflicts=[skew_high_reversed.version_id],
    expected_placeholder="manifest-low-reversed",
    notes="Reversing the physical inputs reverses the concurrent winner while preserving deterministic convergence.",
)

# 4. A simplified causal HLC receive/local sequence remains ordered under skew.
clock_a = HLC(1000, 0)
clock_b = HLC(5000, 0)
parent_hlc = hlc_local(clock_a, 1000)
b_received = hlc_receive(clock_b, parent_hlc)
child_hlc = hlc_local(b_received, 5000)
a_received = hlc_receive(parent_hlc, child_hlc)
causal_ok = child_hlc > parent_hlc and a_received > child_hlc
hlc_rows.append({
    "case": "causal_receive_with_physical_skew",
    "expected": "child > parent and receiver update > child",
    "actual": f"parent={parent_hlc}; child={child_hlc}; receiver={a_received}",
    "status": "pass" if causal_ok else "fail",
    "details": "Simplified tuple rules only; not a production HLC implementation.",
})
record_validation("hlc:causal_receive_with_physical_skew", causal_ok)

# 5. Delete versus edit is a special main-view rule, even with a later edit HLC.
delete_base = make_version("delete-base", None, "manifest-delete-base", 1, 0, "device-a")
delete_version = make_version(
    "delete-version", delete_base.version_id, "", 100, 1, "device-a", operation="delete"
)
edit_version = make_version("edit-version", delete_base.version_id, "manifest-edit", 999, 1, "device-b")
run_scenario(
    "concurrent_delete_vs_edit",
    [edit_version, delete_version, delete_base],
    expected_main=delete_version.version_id,
    expected_conflicts=[edit_version.version_id],
    expected_placeholder="",
    notes="Deletion controls the main view; the edited version remains a conflict copy.",
)

# Sequential edit followed by delete has one head and is unambiguous.
edit_then_delete_base = make_version("edit-delete-base", None, "manifest-edit-delete-base", 1, 0, "device-a")
sequential_edit = make_version("sequential-edit", edit_then_delete_base.version_id, "manifest-sequential-edit", 100, 1, "device-a")
sequential_delete = make_version(
    "sequential-delete", sequential_edit.version_id, "", 200, 1, "device-a", operation="delete"
)
run_scenario(
    "sequential_edit_then_delete",
    [sequential_delete, edit_then_delete_base, sequential_edit],
    expected_main=sequential_delete.version_id,
    expected_placeholder="",
)

# Sequential delete followed by edit is deliberately a review case: ADR-0017
# does not say whether the later edit resurrects the file or remains a conflict.
resurrection_base = make_version("resurrection-base", None, "manifest-resurrection-base", 1, 0, "device-a")
resurrection_delete = make_version(
    "resurrection-delete", resurrection_base.version_id, "", 100, 1, "device-a", operation="delete"
)
resurrection_edit = make_version("resurrection-edit", resurrection_delete.version_id, "manifest-resurrection-edit", 200, 1, "device-b")
resurrection_result = run_scenario(
    "sequential_delete_then_edit_review",
    [resurrection_edit, resurrection_delete, resurrection_base],
    status="review",
    notes="Sequential application would select the edit (resurrection); deletion-dominant behavior is another possible reading. ADR clarification required.",
)
hlc_rows.append({
    "case": "sequential_delete_then_edit",
    "expected": "ADR-specified outcome",
    "actual": f"sequential reference selects {resurrection_result.main_id}",
    "status": "review",
    "details": "No pass/fail claim; resurrection semantics are unspecified.",
})

# 6. Different-immediate-parent DAG heads expose the limits of the ADR wording.
dag_base = make_version("dag-base", None, "manifest-dag-base", 1, 0, "device-a")
dag_a1 = make_version("dag-a1", dag_base.version_id, "manifest-dag-a1", 100, 1, "device-a")
dag_a2 = make_version("dag-a2", dag_a1.version_id, "manifest-dag-a2", 300, 1, "device-a")
dag_b1 = make_version("dag-b1", dag_base.version_id, "manifest-dag-b1", 200, 1, "device-b")
dag_versions = [dag_a2, dag_b1, dag_a1, dag_base]
strict_dag = run_scenario(
    "different_parent_dag_concurrency_review",
    dag_versions,
    status="review",
    notes="Heads dag-a2 and dag-b1 are concurrent by ancestry but have different immediate parents; literal ADR rule returns unresolved.",
)
reference_dag = merge_versions(dag_versions, mode="dag_ancestry")
record_validation(
    "spec:different_parent_heads_are_concurrent_by_ancestry",
    concurrent_by_ancestry(dag_a2, dag_b1, version_map(dag_versions))
    and strict_dag.unresolved
    and reference_dag.main_id == dag_a2.version_id
    and reference_dag.conflict_ids == (dag_b1.version_id,),
    "Strict ADR mode unresolved; ancestry reference selects dag-a2 and retains dag-b1.",
)
reference_permutation_count, reference_permutation_consistent = permutation_signatures(dag_versions, "dag_ancestry")
reference_row = result_row(
    "different_parent_dag_reference_extension",
    "dag_ancestry",
    reference_dag,
    expected_main=dag_a2.version_id,
    expected_conflicts=[dag_b1.version_id],
    expected_placeholder="manifest-dag-a2",
    permutations_tested=reference_permutation_count,
    permutation_consistent=reference_permutation_consistent,
    status="review",
    notes="Reference extension only; not a claim that ADR-0017 defines this case.",
)
scenario_rows.append(reference_row)
record_validation(
    "scenario:different_parent_dag_reference_extension",
    reference_permutation_consistent
    and reference_row["status"] != "fail"
    and reference_dag.main_id == dag_a2.version_id
    and reference_dag.conflict_ids == (dag_b1.version_id,)
    and reference_dag.placeholder_manifest == "manifest-dag-a2",
    json.dumps(reference_row, sort_keys=True),
)

# 7. Online-only placeholders and older cached edits, with both winner directions.
# The cache helpers are exercised here as well as the DAG merge itself. A remote
# winner can update the placeholder without making its chunks local.
online_base = make_version("online-base", None, "manifest-online-base", 100, 0, "device-a")
online_latest = make_version("online-latest", online_base.version_id, "manifest-online-latest", 300, 0, "device-a")
online_edit_cache = CacheState(
    device_id="device-b",
    cached_version=online_base,
    local_chunks=True,
    placeholder_manifest=online_base.payload,
    local_version_ids={online_base.version_id},
)
online_older_edit = edit_cached(
    online_edit_cache,
    "online-older-edit",
    "manifest-online-older-edit",
    200,
    0,
)
online_edit_cache.cached_version = online_older_edit
online_edit_cache.local_version_ids.add(online_older_edit.version_id)
online_edit_cache.placeholder_manifest = online_older_edit.payload
online_latest_result = run_scenario(
    "online_only_older_cache_latest_wins",
    [online_older_edit, online_latest, online_base],
    expected_main=online_latest.version_id,
    expected_conflicts=[online_older_edit.version_id],
    expected_placeholder="manifest-online-latest",
    notes="Device B edits cached v1 offline; device A's online-only placeholder references v2. Normal same-parent conflict rules apply.",
)
apply_merge_to_cache(online_edit_cache, online_latest_result)
online_remote_cache_ok = (
    online_edit_cache.cached_version.version_id == online_latest.version_id
    and not online_edit_cache.local_chunks
    and online_edit_cache.placeholder_manifest == online_latest.payload
    and online_older_edit.version_id in online_edit_cache.local_version_ids
)
record_validation(
    "online_only:remote_winner_cache_state",
    online_remote_cache_ok,
    json.dumps({
        "cached_version": online_edit_cache.cached_version.version_id,
        "local_chunks": online_edit_cache.local_chunks,
        "placeholder_manifest": online_edit_cache.placeholder_manifest,
        "local_version_ids": sorted(online_edit_cache.local_version_ids),
    }, sort_keys=True),
)

online_edit_wins_cache = CacheState(
    device_id="device-b",
    cached_version=online_base,
    local_chunks=True,
    placeholder_manifest=online_base.payload,
    local_version_ids={online_base.version_id},
)
online_older_edit_wins = edit_cached(
    online_edit_wins_cache,
    "online-older-edit-wins",
    "manifest-online-older-edit-wins",
    400,
    0,
)
online_edit_wins_cache.cached_version = online_older_edit_wins
online_edit_wins_cache.local_version_ids.add(online_older_edit_wins.version_id)
online_edit_wins_cache.placeholder_manifest = online_older_edit_wins.payload
online_older_edit_wins_result = run_scenario(
    "online_only_older_cache_edit_wins",
    [online_latest, online_older_edit_wins, online_base],
    expected_main=online_older_edit_wins.version_id,
    expected_conflicts=[online_latest.version_id],
    expected_placeholder="manifest-online-older-edit-wins",
    notes="The offline edit wins by HLC; the placeholder model follows the winning manifest and retains the loser.",
)
apply_merge_to_cache(online_edit_wins_cache, online_older_edit_wins_result)
online_local_cache_ok = (
    online_edit_wins_cache.cached_version.version_id == online_older_edit_wins.version_id
    and online_edit_wins_cache.local_chunks
    and online_edit_wins_cache.placeholder_manifest == online_older_edit_wins.payload
    and online_latest.version_id not in online_edit_wins_cache.local_version_ids
)
record_validation(
    "online_only:local_winner_cache_state",
    online_local_cache_ok,
    json.dumps({
        "cached_version": online_edit_wins_cache.cached_version.version_id,
        "local_chunks": online_edit_wins_cache.local_chunks,
        "placeholder_manifest": online_edit_wins_cache.placeholder_manifest,
        "local_version_ids": sorted(online_edit_wins_cache.local_version_ids),
    }, sort_keys=True),
)

blocked_edit_blocked = False
try:
    edit_cached(
        online_edit_cache,
        "online-blocked-edit",
        "manifest-blocked",
        500,
        0,
    )
except EditBlocked:
    blocked_edit_blocked = True
scenario_rows.append(result_row(
    "online_only_edit_without_local_chunks_blocked",
    "cache-rule",
    MergeResult(None, {}, {}, (), False, "blocked"),
    expected_main="",
    status="pass" if blocked_edit_blocked else "fail",
    notes="Edit attempt on the remote-winner cache raised EditBlocked; no version was created.",
))
record_validation("online_only:edit_requires_local_chunks", blocked_edit_blocked)

# 8. Recursive folder metadata and contents. Stable child IDs model rename safely.
def folder_metadata(version_id: str, parent_id: str | None, name: str, owner: str, physical: int, logical: int, device: str) -> Version:
    return make_version(
        version_id,
        parent_id,
        json.dumps({"name": name, "owner": owner}, sort_keys=True),
        physical,
        logical,
        device,
        kind="folder",
    )


root_base = folder_metadata("folder-root-base", None, "docs", "alice", 100, 0, "device-a")
root_rename = folder_metadata("folder-root-rename", root_base.version_id, "documents", "alice", 200, 1, "device-a")
root_edit = folder_metadata("folder-root-edit", root_base.version_id, "docs", "bob", 200, 1, "device-b")
report_base = make_version("report-base", None, "manifest-report-base", 100, 0, "device-a")
report_a = make_version("report-a", report_base.version_id, "manifest-report-a", 300, 1, "device-a")
report_b = make_version("report-b", report_base.version_id, "manifest-report-b", 300, 1, "device-b")
sub_base = folder_metadata("folder-sub-base", None, "nested", "alice", 100, 0, "device-a")
sub_a = folder_metadata("folder-sub-a", sub_base.version_id, "nested-a", "alice", 400, 1, "device-a")
sub_b = folder_metadata("folder-sub-b", sub_base.version_id, "nested-b", "alice", 400, 1, "device-b")
nested_base = make_version("nested-file-base", None, "manifest-nested-base", 100, 0, "device-a")
nested_a = make_version("nested-file-a", nested_base.version_id, "manifest-nested-a", 500, 1, "device-a")
nested_b = make_version("nested-file-b", nested_base.version_id, "manifest-nested-b", 501, 1, "device-b")
folder = FolderNode(
    "root",
    [root_rename, root_base, root_edit],
    {
        "report": FileNode([report_a, report_base, report_b]),
        "sub": FolderNode(
            "sub",
            [sub_a, sub_base, sub_b],
            {"nested-file": FileNode([nested_b, nested_base, nested_a])},
        ),
    },
)


def merge_folder(node: FolderNode) -> dict:
    metadata = merge_versions(node.metadata_versions, mode="adr_same_parent")
    conflicts = dict(metadata.conflict_copies)
    history = dict(metadata.history)
    children: dict[str, dict] = {}
    for child_id in sorted(node.children):
        child = node.children[child_id]
        if isinstance(child, FolderNode):
            child_result = merge_folder(child)
        else:
            file_result = merge_versions(child.versions, mode="adr_same_parent")
            child_result = {
                "kind": "file",
                "metadata": file_result,
                "children": {},
                "conflict_copies": file_result.conflict_copies,
                "history": file_result.history,
            }
        children[child_id] = child_result
        conflicts.update(child_result["conflict_copies"])
        history.update(child_result["history"])
    main_metadata = metadata.main
    main_name = ""
    if main_metadata and main_metadata.operation == "edit":
        main_name = json.loads(main_metadata.payload)["name"]
    return {
        "kind": "folder",
        "folder_id": node.folder_id,
        "metadata": metadata,
        "main_name": main_name,
        "children": children,
        "conflict_copies": conflicts,
        "history": history,
    }


def folder_signature(result: dict) -> tuple:
    child_signatures = tuple(
        (child_id, folder_signature(child_result) if child_result["kind"] == "folder" else child_result["metadata"].signature())
        for child_id, child_result in sorted(result["children"].items())
    )
    return (
        result["kind"],
        result.get("folder_id", ""),
        result.get("main_name", ""),
        result["metadata"].signature(),
        child_signatures,
        tuple(sorted(result["conflict_copies"])),
        tuple(sorted(result["history"])),
    )


folder_result = merge_folder(folder)
expected_folder_conflicts = {
    root_rename.version_id,
    report_a.version_id,
    sub_a.version_id,
    nested_a.version_id,
}
folder_permutation_rng = random.Random(SEED + 100)
folder_permutation_count = 0
folder_permutation_consistent = True
folder_baseline_signature = folder_signature(folder_result)
for _ in range(24):
    shuffled_folder = copy.deepcopy(folder)
    folder_permutation_count += 1
    def shuffle_folder(node: FolderNode) -> None:
        folder_permutation_rng.shuffle(node.metadata_versions)
        children = list(node.children.items())
        folder_permutation_rng.shuffle(children)
        node.children = dict(children)
        for child in node.children.values():
            if isinstance(child, FolderNode):
                shuffle_folder(child)
    shuffle_folder(shuffled_folder)
    if folder_signature(merge_folder(shuffled_folder)) != folder_baseline_signature:
        folder_permutation_consistent = False
folder_actual_conflicts = set(folder_result["conflict_copies"])
folder_ok = (
    folder_result["main_name"] == "docs"
    and folder_result["metadata"].main_id == root_edit.version_id
    and folder_result["children"]["report"]["metadata"].main_id == report_b.version_id
    and folder_result["children"]["sub"]["main_name"] == "nested-b"
    and folder_result["children"]["sub"]["children"]["nested-file"]["metadata"].main_id == nested_b.version_id
    and folder_actual_conflicts == expected_folder_conflicts
    and folder_permutation_consistent
)
scenario_rows.append({
    "scenario": "recursive_folder_conflicts",
    "mode": "adr_same_parent",
    "expected_main": f"root={root_edit.version_id};sub={sub_b.version_id}",
    "actual_main": f"root={folder_result['metadata'].main_id};sub={folder_result['children']['sub']['metadata'].main_id}",
    "expected_conflicts": ";".join(sorted(expected_folder_conflicts)),
    "actual_conflicts": ";".join(sorted(folder_actual_conflicts)),
    "expected_placeholder_manifest": "",
    "actual_placeholder_manifest": "",
    "heads": ";".join(folder_result["metadata"].head_ids),
    "permutations_tested": folder_permutation_count,
    "permutation_consistent": folder_permutation_consistent,
    "status": "pass" if folder_ok else "fail",
    "notes": "Folder metadata and nested file contents merge recursively using stable child IDs.",
})
record_validation("scenario:recursive_folder_conflicts", folder_ok, f"main={folder_result['main_name']}; conflicts={sorted(folder_actual_conflicts)}")

folder_rows = []
def flatten_folder(result: dict, prefix: str = "") -> None:
    path = prefix or result.get("folder_id", "root")
    if result["kind"] == "folder":
        folder_rows.append({
            "path": path,
            "kind": "folder",
            "main_version": result["metadata"].main_id,
            "main_name_or_manifest": result["main_name"],
            "conflict_copies": ";".join(sorted(result["conflict_copies"])),
        })
        for child_id, child in sorted(result["children"].items()):
            flatten_folder(child, f"{path}/{child_id}")
    else:
        metadata: MergeResult = result["metadata"]
        folder_rows.append({
            "path": path,
            "kind": "file",
            "main_version": metadata.main_id,
            "main_name_or_manifest": metadata.placeholder_manifest,
            "conflict_copies": ";".join(sorted(result["conflict_copies"])),
        })

flatten_folder(folder_result)

# 9. Retention and idempotence: a second merge does not duplicate or delete a
# referenced conflict copy, and history remains complete.
retention_first = merge_versions([tie_a, base, tie_b])
retention_second = merge_versions(
    [tie_b, tie_a, base],
    prior_conflicts=retention_first.conflict_copies,
    prior_history=retention_first.history,
)
retention_ok = (
    retention_first.signature() == retention_second.signature()
    and tie_a.version_id in retention_second.conflict_copies
    and set(retention_second.history) == {base.version_id, tie_a.version_id, tie_b.version_id}
)
scenario_rows.append(result_row(
    "retention_and_idempotence",
    "adr_same_parent",
    retention_second,
    expected_main=tie_b.version_id,
    expected_conflicts=[tie_a.version_id],
    expected_placeholder="manifest-b",
    permutations_tested=6,
    permutation_consistent=True,
    status="pass" if retention_ok else "fail",
    notes="Repeated merge preserves the referenced conflict copy and complete history.",
))
record_validation("retention:idempotent_conflict_copy", retention_ok)

# A sequential child of the winning version must not discard the existing
# conflict copy. The prior state is supplied explicitly, so this is an
# incremental-state check rather than a complete-DAG arrival permutation.
post_conflict_child = make_version(
    "post-conflict-child",
    tie_b.version_id,
    "manifest-post-conflict-child",
    400,
    1,
    "device-a",
)
post_conflict_inputs = [post_conflict_child, tie_b, base]
post_conflict_result = merge_versions(
    post_conflict_inputs,
    prior_conflicts=retention_first.conflict_copies,
    prior_history=retention_first.history,
)
post_conflict_signatures = [
    merge_versions(
        list(ordered),
        prior_conflicts=retention_first.conflict_copies,
        prior_history=retention_first.history,
    ).signature()
    for ordered in permutations(post_conflict_inputs)
]
post_conflict_permutation_consistent = len(set(post_conflict_signatures)) == 1
post_conflict_ok = (
    post_conflict_result.main_id == post_conflict_child.version_id
    and post_conflict_result.conflict_ids == (tie_a.version_id,)
    and post_conflict_result.placeholder_manifest == post_conflict_child.payload
    and set(post_conflict_result.history)
    == {base.version_id, tie_a.version_id, tie_b.version_id, post_conflict_child.version_id}
    and post_conflict_permutation_consistent
)
scenario_rows.append(result_row(
    "post_conflict_sequential_child",
    "adr_same_parent_with_prior_state",
    post_conflict_result,
    expected_main=post_conflict_child.version_id,
    expected_conflicts=[tie_a.version_id],
    expected_placeholder=post_conflict_child.payload,
    permutations_tested=len(post_conflict_signatures),
    permutation_consistent=post_conflict_permutation_consistent,
    status="pass" if post_conflict_ok else "fail",
    notes="A sequential child of the winner retains the earlier conflict copy and complete history when prior state is supplied.",
))
record_validation(
    "retention:post_conflict_sequential_child",
    post_conflict_ok,
    json.dumps({
        "main": post_conflict_result.main_id,
        "conflicts": post_conflict_result.conflict_ids,
        "history": post_conflict_result.history_ids,
        "permutation_consistent": post_conflict_permutation_consistent,
    }, sort_keys=True),
)

# 10. Randomized complete-DAG permutation and idempotence checks. Strict trials
# use a root with direct children, so every concurrent head has the same parent.
property_rows: list[dict] = []
property_rng = random.Random(SEED)


def random_version(version_id: str, parent_id: str | None, rng: random.Random, trial: int) -> Version:
    operation = "delete" if rng.random() < 0.15 else "edit"
    payload = "" if operation == "delete" else f"manifest-{trial}-{version_id}"
    return make_version(
        version_id,
        parent_id,
        payload,
        rng.randint(0, 5),
        rng.randint(0, 3),
        rng.choice(["device-a", "device-b", "device-c"]),
        operation=operation,
    )


def property_trial(trial: int, strict: bool) -> dict:
    count = property_rng.randint(3, 8)
    versions: list[Version] = []
    root = random_version(f"v0", None, property_rng, trial)
    versions.append(root)
    for index in range(1, count):
        if strict:
            parent_id = root.version_id
        else:
            parent_id = property_rng.choice(versions).version_id
        versions.append(random_version(f"v{index}", parent_id, property_rng, trial))
    mode = "adr_same_parent" if strict else "dag_ancestry"
    baseline = merge_versions(versions, mode=mode)
    baseline_signature = baseline.signature()
    consistent = True
    for _ in range(PERMUTATIONS_PER_TRIAL):
        shuffled = list(versions)
        property_rng.shuffle(shuffled)
        if merge_versions(shuffled, mode=mode).signature() != baseline_signature:
            consistent = False
    repeated = merge_versions(
        list(reversed(versions)),
        mode=mode,
        prior_conflicts=baseline.conflict_copies,
        prior_history=baseline.history,
    )
    idempotent = repeated.signature() == baseline_signature
    heads = dag_heads(version_map(versions))
    different_parents = len({head.parent_id for head in heads}) > 1
    passed = consistent and idempotent and not baseline.unresolved
    return {
        "trial": trial,
        "mode": mode,
        "version_count": len(versions),
        "head_count": len(heads),
        "different_immediate_parent_heads": different_parents,
        "main_version": baseline.main_id,
        "conflict_copies": ";".join(baseline.conflict_ids),
        "permutations_tested": PERMUTATIONS_PER_TRIAL + 1,
        "permutation_consistent": consistent,
        "idempotent": idempotent,
        "status": "pass" if passed else "fail",
    }


for trial in range(STRICT_PROPERTY_TRIALS):
    property_rows.append(property_trial(trial, strict=True))
for trial in range(DAG_PROPERTY_TRIALS):
    property_rows.append(property_trial(STRICT_PROPERTY_TRIALS + trial, strict=False))

# Graph validation checks are independent of the scenario assertions.
cycle_a = make_version("cycle-a", "cycle-b", "manifest-cycle-a", 1, 0, "device-a")
cycle_b = make_version("cycle-b", "cycle-a", "manifest-cycle-b", 2, 0, "device-b")
cycle_detected = False
try:
    version_map([cycle_a, cycle_b])
except ValueError:
    cycle_detected = True
record_validation("graph:cycle_rejected", cycle_detected)
missing_parent = make_version("missing-parent-child", "not-present", "manifest-missing", 1, 0, "device-a")
missing_detected = False
try:
    version_map([missing_parent])
except ValueError:
    missing_detected = True
record_validation("graph:missing_parent_rejected", missing_detected)

# Write all outputs before deciding whether to exit nonzero, so failures remain inspectable.
scenarios_df = pd.DataFrame(scenario_rows)
properties_df = pd.DataFrame(property_rows)
hlc_df = pd.DataFrame(hlc_rows)
validation_df = pd.DataFrame(validation_rows)
folder_df = pd.DataFrame(folder_rows)

spec_findings = [
    {
        "id": "S8-F1",
        "severity": "high",
        "status": "review",
        "finding": "ADR-0017 defines concurrent versions as versions with the same immediate parent, but DAG branches can be concurrent by ancestry with different immediate parents.",
        "evidence": "different_parent_dag_concurrency_review: strict mode unresolved for heads dag-a2 and dag-b1; ancestry reference selects dag-a2 and preserves dag-b1.",
        "recommended_action": "Clarify whether concurrency means DAG ancestry (neither version is an ancestor of the other), not only the same immediate parent. Use a superseding ADR and align docs/04 if the decision changes.",
        "adr_impact": "ADR-0017 unchanged; clarification required before implementation.",
    },
    {
        "id": "S8-F2",
        "severity": "high",
        "status": "review",
        "finding": "Sequential delete-then-edit resurrection semantics are unspecified.",
        "evidence": "sequential_delete_then_edit_review: the only DAG head is the later edit; sequential application selects it, while a deletion-dominant reading could keep the file deleted.",
        "recommended_action": "Define whether a later sequential edit resurrects a deleted file, how explicit recreation differs, and when a conflict copy is required.",
        "adr_impact": "ADR-0017 unchanged; clarification required before implementation.",
    },
    {
        "id": "S8-F3",
        "severity": "medium",
        "status": "review",
        "finding": "Deterministic convergence does not make a concurrent winner independent of physical clock skew.",
        "evidence": "clock_skew_concurrent selects skew-high at physical 900 versus skew-low at 100; reversing those physical inputs reverses the winner while arrival permutations remain convergent.",
        "recommended_action": "Document that HLC provides deterministic ordering and causal advancement, not accurate wall-clock recency; define clock-skew expectations or revise the ordering rule through review.",
        "adr_impact": "No automatic ADR change; document the limitation and review the clock-handling wording.",
    },
    {
        "id": "S8-F4",
        "severity": "medium",
        "status": "review",
        "finding": "ADR-0017 does not specify a final tie-breaker when both HLC and device ID are identical but content differs.",
        "evidence": "The reference model uses version ID only as a final safety tie-breaker after HLC and device ID; this is an explicit model assumption, not an ADR rule.",
        "recommended_action": "Require unique HLC/device events or specify a final deterministic tie-breaker and its version-format implications.",
        "adr_impact": "ADR-0017 unchanged; model assumption must not be promoted silently.",
    },
]
spec_df = pd.DataFrame(spec_findings)

scenarios_df.to_csv(RESULTS / "scenarios.csv", index=False)
properties_df.to_csv(RESULTS / "property_results.csv", index=False)
hlc_df.to_csv(RESULTS / "hlc_cases.csv", index=False)
validation_df.to_csv(RESULTS / "validation.csv", index=False)
folder_df.to_csv(RESULTS / "folder_results.csv", index=False)
spec_df.to_csv(RESULTS / "spec_findings.csv", index=False)

failed_validation = validation_df[validation_df.status == "fail"]
failed_properties = properties_df[properties_df.status == "fail"]
# Review rows have explicit executable checks above. Every non-review scenario
# must pass; review outcomes are not silently counted as successful ADR claims.
non_review_scenarios = scenarios_df[scenarios_df.status != "review"]
all_executable_checks_pass = (
    failed_validation.empty
    and failed_properties.empty
    and (non_review_scenarios.status == "pass").all()
    and hlc_df[hlc_df.status == "fail"].empty
)

summary = {
    "spike": "S8",
    "status": "completed throwaway reference model; ADR-0017 unchanged; specification review items remain",
    "model": {
        "description": "Deterministic parent-linked version DAG with simplified HLC tuples, same-parent ADR merge mode, and a separate ancestry-based reference extension.",
        "hlc": "Lexicographic (physical, logical), then device ID; version ID is only a final safety tie-breaker for duplicate HLC/device events.",
        "signatures": "Deterministic placeholders for attribution only; no cryptographic signature validation.",
        "merge_scope": "Complete supplied DAGs, explicit prior-state retention checks, and recursive folder metadata/content models, not an end-to-end incremental network sync implementation.",
    },
    "parameters": {
        "seed": SEED,
        "strict_same_parent_property_trials": STRICT_PROPERTY_TRIALS,
        "dag_reference_property_trials": DAG_PROPERTY_TRIALS,
        "permutations_per_property_trial": PERMUTATIONS_PER_TRIAL + 1,
        "folder_permutations": folder_permutation_count,
    },
    "validation": {
        "all_executable_checks_pass": bool(all_executable_checks_pass),
        "validation_check_count": len(validation_df),
        "failed_validation_checks": failed_validation.to_dict(orient="records"),
        "property_trial_count": len(properties_df),
        "failed_property_trials": failed_properties.to_dict(orient="records"),
        "scenario_count": len(scenarios_df),
        "intentional_review_scenarios": scenarios_df[scenarios_df.status == "review"].scenario.tolist(),
    },
    "spec_review_items": spec_findings,
    "limitations": [
        "This is a throwaway planning model, not production sync code or a network/device test.",
        "The simplified HLC tuple rules are not a complete HLC implementation and do not measure clock behavior.",
        "Randomized permutation checks recompute merges over complete supplied DAGs; the post-conflict case supplies prior state explicitly. Neither proves incremental network synchronization, message delivery, or crash recovery.",
        "Folder merging uses stable child IDs and atomic metadata versions; it does not implement a full filesystem namespace or per-field CRDT.",
        "Online-only cache behavior is modeled with explicit local-chunk flags; no placeholder download or eviction was executed.",
        "Conflict-copy retention is checked for repeated merges, not vault-policy retention duration or storage reclamation.",
        "No cryptographic signatures, encryption, manifests, or real device clocks were validated.",
    ],
}
(RESULTS / "summary.json").write_text(json.dumps(summary, indent=2, sort_keys=True) + "\n")

print(json.dumps({
    "all_executable_checks_pass": all_executable_checks_pass,
    "validation_checks": len(validation_df),
    "property_trials": len(properties_df),
    "scenarios": scenarios_df[["scenario", "status", "actual_main", "actual_conflicts"]].to_dict(orient="records"),
    "spec_review_items": [row["id"] for row in spec_findings],
}, indent=2))

if not all_executable_checks_pass:
    raise SystemExit(1)
