#!/usr/bin/env bash
set -euo pipefail

PROJECT_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
IMAGE_NAME="autotestdesign-bootcamp-qa:py36"

cd "${PROJECT_ROOT}"

docker build \
  --platform linux/amd64 \
  -f test_scripts/qa/Dockerfile.bootcamp-qa \
  -t "${IMAGE_NAME}" \
  .

docker run --rm --platform linux/amd64 "${IMAGE_NAME}"
