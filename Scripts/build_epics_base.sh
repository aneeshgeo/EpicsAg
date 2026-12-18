#!/usr/bin/env bash
set -Eeuo pipefail

SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd -- "${SCRIPT_DIR}/.." && pwd)"
EPICS_BASE="${REPO_ROOT}/Support/epics-base"

echo "=========================================="
echo " EPICS Base Build"
echo "=========================================="
echo "Repository : ${REPO_ROOT}"
echo "EPICS Base : ${EPICS_BASE}"
echo

if ! command -v make >/dev/null 2>&1; then
    echo "ERROR: GNU Make is not installed."
    exit 1
fi

if [[ ! -f "${EPICS_BASE}/Makefile" ]]; then
    echo "ERROR: EPICS Base Makefile not found."
    exit 1
fi

echo "Make version:"
make --version | sed -n '1p'
echo
echo "Starting EPICS Base build..."
echo

make -C "${EPICS_BASE}"

echo
echo "SUCCESS: EPICS Base build completed."
