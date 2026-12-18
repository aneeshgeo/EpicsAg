#!/usr/bin/env bash
set -Eeuo pipefail

SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd -- "${SCRIPT_DIR}/.." && pwd)"

AVL733="${REPO_ROOT}/Devices/AVL733"

echo "=========================================="
echo " Building EPICS device applications"
echo "=========================================="

if [[ ! -f "${AVL733}/Makefile" ]]; then
    echo "ERROR: AVL733 Makefile not found."
    exit 1
fi

echo
echo "===== Building AVL733 IOC ====="
make -C "${AVL733}"

echo
echo "SUCCESS: EPICS device application builds completed."
