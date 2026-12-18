#!/usr/bin/env bash
set -Eeuo pipefail

SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd -- "${SCRIPT_DIR}/.." && pwd)"
PHOEBUS="${REPO_ROOT}/Support/phoebus"

echo "=========================================="
echo " Building Phoebus"
echo "=========================================="

if ! command -v java >/dev/null 2>&1; then
    echo "ERROR: Java is not installed."
    exit 1
fi

if ! command -v mvn >/dev/null 2>&1; then
    echo "ERROR: Maven is not installed."
    exit 1
fi

if [[ ! -f "${PHOEBUS}/pom.xml" ]]; then
    echo "ERROR: Phoebus pom.xml not found."
    exit 1
fi

JAVA_VERSION="$(java -version 2>&1 | sed -n '1p')"
echo "Java: ${JAVA_VERSION}"
mvn -version | sed -n '1,4p'

echo
echo "===== Building Phoebus with Maven ====="
mvn -f "${PHOEBUS}/pom.xml" clean install

echo
echo "SUCCESS: Phoebus build completed."
