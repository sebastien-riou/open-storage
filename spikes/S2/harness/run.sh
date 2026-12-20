#!/usr/bin/env bash
# Build and run the throwaway S2 LeanCrypto smoke test on Linux.
# Required host tools: git, meson, ninja, a C compiler, and bash.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../../.." && pwd)"
WORK="${S2_WORKDIR:-$ROOT/.s2-work}"
LC_SRC="$WORK/leancrypto"
LC_PREFIX="$WORK/install"
LC_COMMIT="3184e78d1a50a6d4763c49348877fc3ea47bfb95"

mkdir -p "$WORK"
if [ ! -d "$LC_SRC/.git" ]; then
    git clone https://github.com/smuellerDD/leancrypto.git "$LC_SRC"
fi
git -C "$LC_SRC" checkout --detach "$LC_COMMIT"

rm -rf "$LC_SRC/build" "$LC_PREFIX"
meson setup "$LC_SRC/build" "$LC_SRC" \
    --prefix="$LC_PREFIX" \
    --libdir=lib \
    --default-library=shared
meson compile -C "$LC_SRC/build"
meson install -C "$LC_SRC/build"

"${CC:-cc}" -std=c11 -Wall -Wextra \
    -I"$LC_PREFIX/include/leancrypto" \
    "$ROOT/spikes/S2/harness/leancrypto_smoke.c" \
    -L"$LC_PREFIX/lib" \
    -Wl,-rpath,"$LC_PREFIX/lib" \
    -lleancrypto \
    -o "$WORK/leancrypto_smoke"

"$WORK/leancrypto_smoke"
