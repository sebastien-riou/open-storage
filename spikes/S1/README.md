# Spike S1: mobile storage provider and on-demand synchronization

Status: in progress. The product model was revised on 2026-12-20. Official-source review is complete, but no device, file-provider, explorer, or editor integration tests have been run in the development sandbox. This is a throwaway feasibility spike, not production code.

## Question

Can the official mobile app expose the vault as a system-visible storage location for regular file browsers and external editors without continuous background sync?

## Product model

- The official app is storage-only and does not expose an editor.
- The app must expose the vault as a system-visible storage location. On Android this points to a Storage Access Framework `DocumentsProvider`; on iOS it points to a File Provider extension.
- A regular explorer or external editor can browse, open, and modify files through that provider, subject to user authorization and the other app's platform integration support.
- Mobile devices are consumers in the official UI. A phone does not need to keep an always-current authoritative replica or run continuous background synchronization.
- The provider may still need to run on demand when Files, an explorer, or an editor requests metadata or content while the main app is backgrounded.
- A home node or another always-on peer can handle replication and durability. Online-only content is materialized when a provider reads it.
- The exact provider type, minimum OS versions, and third-party explorer compatibility remain open integration questions.

## Why continuous background sync is not required

- A provider can fetch the latest manifest and requested content when another app asks for them.
- An external edit can be captured during the provider write, when the app returns to the foreground, or during an explicit synchronization.
- A durable outbox preserves pending changes until one of those opportunities occurs.
- Background tasks and push notifications can reduce latency, but they are optimizations rather than correctness requirements.
- On-demand provider execution is still required; eliminating continuous sync does not eliminate all background execution.

## Official-source findings

### Android

Android's [Storage Access Framework overview](https://developer.android.com/guide/topics/providers/document-provider) says SAF lets users browse and open documents across preferred document storage providers. A custom `DocumentsProvider` exposes a traditional file hierarchy, and the system picker presents its roots to client apps. Providers can support persistent access and operations such as add, edit, save, and delete when their document capabilities allow them.

The [custom document provider guide](https://developer.android.com/guide/topics/providers/create-document-provider) describes the manifest, stable document IDs, URI permission grants, and the `MANAGE_DOCUMENTS` permission. It also notes that provider visibility in the system picker does not replace testing with each client app.

### Apple

Apple's [File Provider overview](https://developer.apple.com/documentation/fileprovider) describes an extension other apps use to access files and folders managed by an app and synced with remote storage. Files appear in the Files app and document browser. The replicated extension is available on iOS 16 and later, while the nonreplicated extension is available on iOS 11 and later and manages local copies and placeholders.

Apple also describes sharing a local `Documents` directory through app settings. That local-only mechanism is not sufficient for an online-only vault because remote content must be materialized when requested.

## Proposed v1 behavior

1. Keep the official mobile UI editor-free.
2. Expose vault roots and stable document identifiers through the selected platform provider, with explicit read and write capabilities.
3. When a provider reads an online-only item, fetch and materialize the required local content before returning it.
4. When a provider write completes, detect the change, create a parent-linked version under ADR-0017, and persist the outbox before scheduling synchronization.
5. Allow the provider or extension process to run on demand when Files, an explorer, or an editor requests it. Do not require continuous background synchronization.
6. Synchronize on foreground, explicit user action, provider writes, or occasional scheduled work. Treat push notifications only as optional wake-up hints.
7. Require user authorization and platform permission grants for access. Do not expose plaintext files to unauthorized apps.
8. Test the system file browser and each supported third-party explorer or editor separately.

## Device and integration test matrix

See [device_test_matrix.csv](device_test_matrix.csv). Record the device model, OS version, provider or extension type, explorer or editor app, requested operation, scheduled and actual timestamps, outbox state, transfer bytes, and final vault state for every run.

The matrix covers provider visibility, on-demand materialization, external edits, background provider execution, process death, Doze and Battery Saver, reboot persistence, permissions, offline recovery, and interrupted transfers.

## Acceptance criteria

- The vault is visible as a storage location in the system file browser on each supported platform, or the platform limitation is documented.
- A regular explorer or external editor can open and modify a file through the provider with user authorization.
- Online-only content is materialized before an editor receives it.
- External writes become versions and eventually synchronize without continuous background sync.
- On-demand provider execution works when the main app is backgrounded, within OS limits.
- Pending changes survive process death and device reboot without loss.
- Foreground reconciliation converges when a peer is reachable, and concurrent edits follow ADR-0017.
- Third-party explorer compatibility is recorded per app rather than assumed.
- Actual device, provider, explorer, and editor results are recorded before this spike is marked completed.

## Current result and next step

The official documentation supports a system-visible provider model, but visibility and background behavior vary by platform and client app. The next step is to choose Android `DocumentsProvider` and an iOS File Provider extension type with minimum OS versions, then test with the system browser and real explorer and editor apps. No provider behavior has been validated in this sandbox.
