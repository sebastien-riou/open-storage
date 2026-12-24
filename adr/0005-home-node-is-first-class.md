# ADR-0005: The home node (internet box and friends) is a first-class device class in the MVP

Status: superseded by ADR-0029

## Context

The durability model requires at least one mostly-online device per user. Phones cannot provide this, and many users do not leave a desktop on. Meanwhile, virtually every French household has an always-on internet box, and the dominant high-end model (Freebox Delta/Pop/Ultra) runs Freebox OS with a documented REST API plus Docker/VM support. Other major boxes (Orange Livebox, SFR Box, Bouygues Bbox) are closed platforms. NAS devices and Raspberry Pis offer the same always-on profile.

## Decision

1.  The MVP includes a **home node**: a headless Linux agent running the same peer stack (chunk store, placement, transport) with no GUI.
2.  Distribution is portable, not per-operator: one Docker image plus one Linux package/binary. This covers Freebox (via Docker/VM), NAS, Raspberry Pi, mini-PCs, and old PCs with one artifact.
3.  No native apps inside operator box firmware, and no per-box code paths. Freebox OS native packaging may come later as packaging only, not as a fork.
4.  The home node is a peer, not a server: it holds no unique keys, is not required for confidentiality, and the vault stays readable if it dies. It is the preferred *durability anchor* and the LAN sync hub.

## Consequences

*   MVP scope grows by one deliverable (headless agent), but it shares nearly all code with the desktop app.
*   Footprint budget: agent must run comfortably on box-class hardware (modest RAM/CPU, ARM builds); this constrains library choices from spike S2 onward.
*   The user journey gains a powerful step: "plug your storage anchor into the box you already own", which directly serves the "easy and reliable" goals.
*   Testing must include at least one real Freebox (Beta milestone).
