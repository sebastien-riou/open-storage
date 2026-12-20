# Spike S8: conflict-resolution validation

Status: completed throwaway reference model on 2026-12-20. The four review items were subsequently resolved by ADR-0021, which supersedes ADR-0017. Raw results are preserved as historical spike evidence. This is not production sync code and does not validate network, mobile/device, real-clock, encryption, or cryptographic-signature behavior.

## Question

Does the version model handle deterministic conflict resolution, clock-skew scenarios, delete/edit cases, recursive folder conflicts, selective-sync caches, and conflict-copy retention without silently changing the accepted design?

## Method

- **Version graph:** deterministic parent-linked DAGs with explicit scenario inputs. The simplified HLC is a lexicographic `(physical, logical)` tuple, followed by device ID. Version ID is used only as a final safety tie-breaker in the reference model; that extra rule is not an ADR-0017 requirement.
- **Strict ADR mode:** `adr_same_parent` implemented ADR-0017's literal same-immediate-parent concurrency rule and returned unresolved for multiple heads with different immediate parents. It is retained only as historical comparison.
- **Reference extension:** `dag_ancestry` was separately labeled to expose the different-parent DAG specification gap. ADR-0021 subsequently made this ancestry-based rule normative.
- **Scenarios:** sequential chains, same-parent HLC/device ties, physical-clock skew and reversed skew, concurrent delete versus edit, sequential delete/edit review, different-parent DAG review/reference, online-only caches with both winner directions, blocked edits without local chunks, recursive folder conflicts, retention/idempotence, and a post-conflict sequential child.
- **Randomized checks:** 100 strict same-parent trials and 100 ancestry-reference trials, each with a baseline plus 12 shuffled arrival orders. Folder metadata and children receive 24 shuffled permutations. These are complete-DAG model checks, not incremental network synchronization tests.
- **Cache model:** explicit local-version IDs track which content chunks are actually local. A remote winning manifest can update an online-only placeholder without granting local chunks; editing the cached version requires its chunks.
- **Retention model:** repeated merges and an explicitly supplied prior state check that referenced conflict copies and history are preserved.

The reproducible implementation is [analysis.py](analysis.py). Raw outputs are under [results](results/).

## Results

### Executable checks

- All **22 validation checks** passed.
- All **200 randomized property trials** passed permutation consistency and repeated-merge idempotence checks.
- The 16 scenario rows comprise **13 pass rows and 3 intentional review rows**. Review rows are not counted as successful ADR claims.
- Folder merging produced the expected recursive winners and conflict copies across all 24 shuffled folder permutations.
- Cycle and missing-parent graph inputs were rejected.
- The simplified causal HLC receive/local sequence remained ordered in the scenario. This is not a complete HLC implementation or a real-clock measurement.

See [validation.csv](results/validation.csv), [property_results.csv](results/property_results.csv), [scenarios.csv](results/scenarios.csv), and [summary.json](results/summary.json).

### Conflict and cache behavior

- Equal HLC tuples used device ID as the deterministic tie-breaker; different HLC tuples selected the higher tuple. Losing versions were retained as conflict copies.
- Reversing the physical inputs reversed the concurrent winner while arrival-order convergence remained intact. Thus deterministic convergence does not make the winner independent of physical clock skew.
- Concurrent delete versus edit put the deletion in the main view and preserved the edited version as a conflict copy.
- A sequential delete followed by an edit selected the later edit in the reference model, but this is marked **review** because resurrection semantics are unspecified.
- For different-parent DAG heads, strict ADR mode returned unresolved. The separate ancestry reference selected `dag-a2` and preserved `dag-b1`; this is also marked **review**.
- When the remote version won, the cache placeholder followed its manifest, `local_chunks` became false, and an edit attempt raised `EditBlocked`. When the older offline edit won, its local chunks remained available and the placeholder followed its manifest.
- A sequential child of a conflict winner retained the earlier conflict copy and complete history when prior state was supplied.

Detailed outcomes are in [hlc_cases.csv](results/hlc_cases.csv), [folder_results.csv](results/folder_results.csv), and [scenarios.csv](results/scenarios.csv).

## Specification review items

| ID | Severity | Finding | Recommended review action |
|---|---|---|---|
| S8-F1 | high | ADR-0017 defines concurrency as the same immediate parent, but DAG branches can be concurrent by ancestry with different immediate parents. | Clarify whether concurrency means DAG ancestry. If the decision changes, use a superseding ADR and align [docs/04](../../docs/04-sync-protocol.md). |
| S8-F2 | high | Sequential delete-then-edit resurrection semantics are unspecified. | Define whether a later edit resurrects a deleted file, how explicit recreation differs, and when a conflict copy is required. |
| S8-F3 | medium | Physical clock skew changes the concurrent winner even though arrival-order convergence is deterministic. | Document that HLC ordering is not accurate wall-clock recency and define clock-skew expectations or review the ordering rule. |
| S8-F4 | medium | ADR-0017 does not specify a final tie-breaker when HLC and device ID are identical but content differs. | Require unique HLC/device events or specify a final deterministic tie-breaker and its version-format implications. |

The findings and recommended actions are preserved in [spec_findings.csv](results/spec_findings.csv) as historical review evidence. [ADR-0021](../../adr/0021-conflict-resolution-dag.md) subsequently resolved all four items.

## Assumptions and limitations

- This is a throwaway planning model, not production sync code or a network/device test.
- The simplified HLC tuple rules are not a complete HLC implementation and do not measure clock behavior.
- Randomized permutation checks recompute merges over complete supplied DAGs. The post-conflict case supplies prior state explicitly. Neither proves incremental synchronization, message delivery, or crash recovery.
- Folder merging uses stable child IDs and atomic metadata versions; it does not implement a full filesystem namespace or per-field CRDT.
- Online-only cache behavior is modeled with explicit local-chunk flags; no placeholder download or eviction was executed.
- Conflict-copy retention is checked for repeated merges and one explicit prior-state case, not vault-policy retention duration or storage reclamation.
- No cryptographic signatures, encryption, manifests, real device clocks, or network transport were validated.

## Review outcome and next step

[ADR-0021](../../adr/0021-conflict-resolution-dag.md) supersedes ADR-0017 and records the reviewed decisions: ancestry-based concurrency, resurrection by a later sequential edit, optional time synchronization with documented residual skew, and version ID as the final safety tie-breaker. The `dag_ancestry` reference extension is now normative; `adr_same_parent` is retained only for historical comparison.

The raw CSV and JSON outputs are unchanged. Implementation and protocol-level tests should use ADR-0021. A later protocol-level spike can test real HLC behavior, signed version attribution, incremental message delivery, and selective-sync downloads on actual devices. Those tests are outside this spike's scope.

## Reproduce

Run `python analysis.py` from this directory. The script uses a fixed seed (`20261220`) and writes CSV and JSON outputs under `results/`.
