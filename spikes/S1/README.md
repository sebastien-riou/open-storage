# Spike S1: mobile on-demand access and external-editor changes

Status: in progress. The product model was revised on 2026-12-20. Official-source review is complete, but no device or external-editor integration tests have been run in the development sandbox. This is a throwaway feasibility spike, not production code.

## Question

Can the official mobile app support storage consumption and external-editor modifications without continuous background sync?

## Product model

- The official app is storage-only and does not expose an editor.
- Mobile devices are consumers in the official UI. A phone does not need to keep an always-current authoritative replica.
- External editor apps must still be able to open a file and modify it. Such an edit is a new vault version and must eventually synchronize.
- A home node or another always-on peer can handle replication and durability. A phone can fetch manifests and chunks on demand.
- The exact external-editor file-access mechanism and change-detection mechanism remain open integration questions.

## Why continuous background sync is not required

- A consumer-only phone can download the latest manifest when opened and download content when requested.
- If an external editor changes a file, the change can be captured when the editor returns, the app moves to the foreground, or an explicit synchronization runs.
- A durable outbox preserves pending changes until one of those opportunities occurs.
- Background tasks and push notifications can reduce latency, but they are optimizations rather than correctness requirements.

## Official-source findings

### Apple

Apple's [Choosing Background Strategies for Your App](https://developer.apple.com/documentation/backgroundtasks/choosing-background-strategies-for-your-app.md) says the system may place an app in the background at any time. A background task receives limited time and must handle expiration. `BGAppRefreshTask` is intended for short content refresh, while `BGProcessingTask` is intended for deferred or intensive work and the system decides when to launch it. Background pushes can wake an app, but the system decides when to launch it.

These APIs can provide occasional synchronization opportunities, but they do not guarantee when synchronization will run.

### Android

Android's [background tasks overview](https://developer.android.com/develop/background-work/background-tasks) recommends WorkManager for most background tasks and suggests FCM as an optional update notification followed by on-demand WorkManager.

The [task scheduling documentation](https://developer.android.com/develop/background-work/background-tasks/persistent) says WorkManager persists and reschedules work across app restarts and device reboots. The [work request documentation](https://developer.android.com/develop/background-work/background-tasks/persistent/getting-started/define-work) says periodic work has a minimum repeat interval of 15 minutes, and exact execution depends on constraints and system optimizations. Constraints can delay or skip a run. Expedited work is for short, important tasks and is subject to quotas and power restrictions.

The [background restrictions documentation](https://developer.android.com/develop/background-work/background-tasks/bg-work-restrictions) describes restrictions on background network activity. Doze, Battery Saver, standby, and network constraints can therefore affect execution.

## Proposed v1 behavior

1. Keep the official mobile UI editor-free.
2. Fetch the latest manifest when the app moves to the foreground. Download chunks when the user opens content.
3. Before an external editor opens an online-only file, materialize the required local chunks. The editor then works on a local copy through the selected operating-system integration.
4. If direct folder access is supported, use a foreground scan as a fallback to detect external changes when OS events are unavailable.
5. When an external edit is detected, create a parent-linked version under ADR-0017 and persist the outbox before scheduling synchronization.
6. Synchronize on foreground, explicit user action, or occasional scheduled work. Continuous background synchronization is not required.
7. Treat push notifications only as optional wake-up hints. Preserve ADR-0017 conflict handling for concurrent external edits.

## Device and integration test matrix

See [device_test_matrix.csv](device_test_matrix.csv). Record the device model, OS version, editor app, file-access mechanism, task or worker name, scheduled and actual timestamps, outbox state, transfer bytes, and final vault state for every run.

The matrix covers on-demand materialization, external-editor saves, foreground change detection, process death, Doze and Battery Saver, reboot persistence, optional background tasks, offline recovery, and interrupted transfers.

## Acceptance criteria

- The official app exposes no editor.
- An external editor can open and modify a file, including a file that was online-only before the edit.
- External edits are captured as versions and eventually synchronize without continuous background sync.
- Pending changes survive process death and device reboot without loss.
- Foreground reconciliation converges when a peer is reachable.
- Concurrent edits follow ADR-0017, including preserved conflict copies.
- No correctness requirement depends on a background task or push running at a particular time.
- Actual device and editor-integration results are recorded before this spike is marked completed.

## Current result and next step

The revised product model removes the need for continuous background sync in the official mobile app. External-editor change capture still needs a specific file-access integration decision and device validation.

Next, choose the external-editor integration mechanism on iOS and Android, then run the matrix with a real editor app. No mobile or editor behavior has been validated in this sandbox.
