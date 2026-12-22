# ADR-0025: Rust core and agent with Tauri desktop and native mobile clients

Status: accepted

## Context

ADR-0024 keeps the project in one repository and leaves implementation languages and tools open. The project needs a shared core for protocol, cryptography, and storage code, a home-node agent, desktop clients, and official mobile clients.

Tauri 2 targets Android and iOS and supports native Swift and Kotlin plugins. However, mobile OS integration still needs validation, especially for a system-visible vault that other file browsers and editors can open, secure key storage, QR enrollment, and mobile background or on-demand execution. ([Tauri 2.0 release](https://v2.tauri.app/blog/tauri-20/), [mobile plugin development](https://v2.tauri.app/develop/plugins/develop-mobile/), [Tauri file-system plugin](https://v2.tauri.app/plugin/file-system/))

## Decision

1. **Core implementation language.** The reference implementation for protocol, cryptography, and storage code uses Rust. Cryptography remains behind the ADR-0009 abstraction; this ADR does not select a production cryptography library.
2. **Home-node agent.** The home-node agent uses Rust. A native Linux package or binary remains the minimum installation path under ADR-0020, and a Docker image remains a distribution artifact.
3. **Desktop client.** The desktop client uses Tauri with the Rust core and a web-based UI.
4. **Official mobile clients.** The official iOS app uses native Swift, and the official Android app uses native Kotlin. Both share the Rust core through FFI rather than reimplementing protocol or storage logic.
5. **Tauri mobile is not the default.** Tauri mobile may be evaluated in a separate spike if code reuse becomes the priority. Adoption requires evidence for system-visible storage, secure key storage, mobile lifecycle behavior, QR enrollment, and app-store packaging.
6. **Documentation and analysis.** Documentation, ADRs, and spike reports use Markdown. Python is allowed for models and benchmarks, but not as the product implementation language.
7. **Changes require a new ADR.** A different language or framework choice requires a superseding ADR rather than silent changes to this decision.

## Consequences

- The shared Rust core reduces duplication across agent and clients but requires stable FFI boundaries.
- Native mobile development increases platform-specific code but gives more direct control over OS storage and lifecycle integration.
- Tauri desktop uses a web UI and a Rust backend; the frontend framework remains a separate implementation choice.
- CI and packaging need Rust tooling, Tauri desktop tooling, Xcode for iOS, and Android SDK and Gradle tooling for Android.
- Spike S2 remains parked; selecting Rust does not select or validate a cryptography library.
