#!/usr/bin/env bash
set -Eeuo pipefail

SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd -- "${SCRIPT_DIR}/.." && pwd)"

SGX_PYTHON="${REPO_ROOT}/Devices/SGX-BLD1/python"

echo "=========================================="
echo " Verifying EPICS installation sources"
echo "=========================================="

if ! command -v python3 >/dev/null 2>&1; then
    echo "ERROR: Python 3 is not installed."
    exit 1
fi

echo
echo "===== Python version ====="
python3 --version

echo
echo "===== Python syntax checks ====="
python3 -m compileall -q "${SGX_PYTHON}"
echo "SUCCESS: Python syntax checks passed."

echo
echo "===== JSON configuration checks ====="
python3 - "${SGX_PYTHON}" <<'PY'
import json
import sys
from pathlib import Path

root = Path(sys.argv[1])

files = [
    root / "decoder" / "sgx_bld1.json",
    root / "config" / "sgx_bld1.json",
]

for path in files:
    if not path.is_file():
        raise SystemExit(f"ERROR: Missing configuration: {path}")
    with path.open(encoding="utf-8") as file:
        json.load(file)
    print(f"Valid JSON: {path.relative_to(root)}")
PY

echo
echo "===== SGX-BLD1 unit tests ====="
python3 -m unittest discover \
    -s "${SGX_PYTHON}/tests" \
    -p 'test_*.py' \
    -v

echo
echo "SUCCESS: Installation source verification completed."
