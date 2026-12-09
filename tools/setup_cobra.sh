#!/usr/bin/env bash
# Fetch and build Gerard Holzmann's Cobra (NASA/JPL-origin Power of 10 / JPL checker).
# Upstream: https://github.com/nimble-code/Cobra
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
COBRA_DIR="${ROOT}/third_party/cobra"
MAC_CFLAGS='-I. -Wall -O2 -pedantic -Werror -Wshadow -std=c99 -DYY_NO_INPUT'

if [[ ! -d "${COBRA_DIR}/.git" && ! -f "${COBRA_DIR}/.git" ]]; then
  echo "Initializing Cobra submodule..."
  git -C "${ROOT}" submodule update --init --recursive third_party/cobra
fi

if [[ ! -d "${COBRA_DIR}/src" ]]; then
  echo "error: Cobra sources missing at ${COBRA_DIR}" >&2
  exit 1
fi

uname_s="$(uname -s)"
echo "Building Cobra in ${COBRA_DIR} (${uname_s})..."

cd "${COBRA_DIR}/src"
make clean >/dev/null 2>&1 || true

case "${uname_s}" in
  Darwin)
    # Apple Clang rejects GCC-only -Wformat-truncation=1 in default CFLAGS.
    make mac CFLAGS="${MAC_CFLAGS}"
    make c.ar CFLAGS="${MAC_CFLAGS}"
    cd "${COBRA_DIR}/src_app"
    make scope_check LDFLAGS='c.ar'
    ;;
  Linux)
    make all
    make c.ar
    cd "${COBRA_DIR}/src_app"
    make scope_check
    ;;
  *)
    echo "Unsupported platform: ${uname_s}. Build manually per third_party/cobra/README.md" >&2
    exit 1
    ;;
esac

BIN_DIR="${ROOT}/third_party/cobra_bin"
mkdir -p "${BIN_DIR}"
cp -f "${COBRA_DIR}/src/cobra" "${BIN_DIR}/cobra"
cp -f "${COBRA_DIR}/src_app/scope_check" "${BIN_DIR}/scope_check"
chmod +x "${BIN_DIR}/cobra" "${BIN_DIR}/scope_check"

echo "Cobra ready:"
echo "  binary:  ${BIN_DIR}/cobra"
echo "  helper:  ${BIN_DIR}/scope_check"
echo "  rules:   ${COBRA_DIR}/rules"
echo "Run: tools/cobra_check.py --ruleset p10 path/to/file.c"
