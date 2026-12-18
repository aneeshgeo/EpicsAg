#!/usr/bin/env bash
set -Eeuo pipefail

SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd -- "${SCRIPT_DIR}/.." && pwd)"

echo "=========================================="
echo " EPICS Standalone Installation"
echo "=========================================="
echo "Repository: ${REPO_ROOT}"

# Check required tools
echo
echo "===== Checking prerequisites ====="

for cmd in make java mvn python3; do
    if ! command -v "${cmd}" >/dev/null 2>&1; then
        echo "ERROR: Required command not found: ${cmd}"
        exit 1
    fi
    echo "Found: ${cmd}"
done

# Check all build scripts
SCRIPTS=(
    build_epics_base.sh
    build_support_modules.sh
    build_all_devices.sh
    build_phoebus.sh
    verify_installation.sh
)

for script in "${SCRIPTS[@]}"; do
    if [[ ! -x "${SCRIPT_DIR}/${script}" ]]; then
        echo "ERROR: Script missing or not executable: ${script}"
        exit 1
    fi
done

echo
echo "All prerequisites and scripts are available."

run_step() {
    local script="$1"
    echo
    echo "=========================================="
    echo " Running: ${script}"
    echo "=========================================="
    "${SCRIPT_DIR}/${script}"
}

run_step build_epics_base.sh
run_step build_support_modules.sh
run_step build_all_devices.sh
run_step build_phoebus.sh
run_step verify_installation.sh

echo
echo "=========================================="
echo " SUCCESS: EPICS installation completed"
echo "=========================================="
