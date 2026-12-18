#!/usr/bin/env bash
set -Eeuo pipefail

SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd -- "${SCRIPT_DIR}/.." && pwd)"

ASYN="${REPO_ROOT}/Support/asyn"
STREAMDEVICE="${REPO_ROOT}/Support/StreamDevice"

echo "=========================================="
echo " Building EPICS support modules"
echo "=========================================="

for module in "${ASYN}" "${STREAMDEVICE}"; do
    if [[ ! -f "${module}/Makefile" ]]; then
        echo "ERROR: Makefile not found in ${module}"
        exit 1
    fi
done

echo
echo "===== Building ASYN ====="
make -C "${ASYN}"

echo
echo "===== Building StreamDevice ====="
make -C "${STREAMDEVICE}"

echo
echo "SUCCESS: ASYN and StreamDevice builds completed."
