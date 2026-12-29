#!/usr/bin/env bash
# Runs the tests that patches/ adds or changes, and checks our translations and the types in every file a patch touches.
# A patch can still apply to a new Thunderbolt release and no longer do its work.
#   ./test.sh <folder prepare.sh made>
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
cd "$1"
mapfile -t files < <(sed -nE 's|^\+\+\+ b/(.*\.tsx?)$|\1|p' "$here"/patches/*.patch | sort -u)
bun install --frozen-lockfile >/dev/null
failed=0
bun "$here/translate.ts" || failed=1
for part in src shared/agent-core; do # each has test settings of its own
  mapfile -t tests < <(printf '%s\n' "${files[@]}" | sed -nE "s|^$part/(.*\.test\.tsx?)$|./\1|p")
  (cd "$part" && bun test "${tests[@]}") || failed=1
done
NODE_OPTIONS=--max-old-space-size=8192 bunx tsc --noEmit > tsc.txt || [ $? -le 2 ] # 1 and 2: errors in the code; more: tsc itself failed
if grep -F "$(printf '%s(\n' "${files[@]}")" tsc.txt; then failed=1; fi
[ "$failed" = 0 ] || { echo "::error title=A patch no longer works::a test, a type check or a translation of ours fails"; exit 1; }
