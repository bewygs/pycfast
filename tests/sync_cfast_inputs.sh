#!/bin/bash
# Download the Verification .in files of CFAST master into Verification_cfast8/
# Usage: ./sync_cfast_inputs.sh

set -euo pipefail

TARGET="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/verification_tests/Verification_cfast8"

rm -rf "$TARGET"
mkdir -p "$TARGET"
curl -fsSL https://github.com/firemodels/cfast/archive/refs/heads/master.tar.gz |
    tar -xz -C "$TARGET" --strip-components=2 cfast-master/Verification
find "$TARGET" -type f ! -name "*.in" -delete

echo "$(find "$TARGET" -name "*.in" | wc -l) .in files downloaded to $TARGET"
