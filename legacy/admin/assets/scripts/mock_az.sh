#!/usr/bin/env bash

mock_az_path="$(cd "$(dirname "${BASH_SOURCE[0]}")/../../simulator" && pwd)/mock_az.py"
az() {
  python3 "$mock_az_path" "$@"
}
