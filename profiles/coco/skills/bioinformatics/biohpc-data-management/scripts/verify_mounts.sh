#!/usr/bin/env bash
set -euo pipefail

ROOT_MOUNTS=("/srv/data/biohpc/work" "/srv/data/biohpc/project" "/srv/data/biohpc/home2" "/srv/data/gao_lab_nas")

echo "Verifying mounts..."
for mp in "${ROOT_MOUNTS[@]}"; do
  if mountpoint -q "$mp"; then
    echo "OK: $mp mounted"
  else
    echo "WARN: $mp not mounted"
  fi
done

# Basic read test on each mount if accessible
for mp in "${ROOT_MOUNTS[@]}"; do
  if [ -d "$mp" ]; then
    test_file="$mp/.probe.tmp"
    if (set -o pipefail; echo test > "$test_file" && cat "$test_file" > /dev/null); then
      echo "WRITE-READ OK on $mp"
      rm -f "$test_file"
    else
      echo "READ/WRITE test failed on $mp"
    fi
  fi
done
