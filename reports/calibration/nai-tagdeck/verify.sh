#!/usr/bin/env bash
# Run from a checkout of blind-match-audit with the nai-tagdeck repo as argument.
set -euo pipefail
unset GEMINI_API_KEY
export NO_COLOR=1
patches=$(cd "$(dirname "$0")/patches" && pwd)
repo=$(cd "$1" && pwd)
work=$(mktemp -d)
echo "Logs and disposable sources: $work"

check() {
  local name=$1 passed=$2 failure=$3 status=0 log="$work/$1.log"
  npm test -- "${tests[@]}" > "$log" 2>&1 || status=$?
  if [[ -z "$failure" ]]; then
    [[ $status == 0 ]] && grep -Fq "Tests  $passed passed ($passed)" "$log" || { cat "$log"; exit 1; }
  else
    [[ $status == 1 ]] && grep -Fq "1 failed | $passed passed ($((passed+1)))" "$log" &&
      grep -Fq 'AssertionError:' "$log" && grep -Fq "$failure" "$log" || { cat "$log"; exit 1; }
  fi
  echo "$name OK ($passed passed, expected assertion: ${failure:-none})"
}

suite() (
  local id=$1 rev=$2 total=$3 a=$4 b=$5
  shift 5
  tests=("$@")
  mkdir "$work/$id"
  cd "$work/$id"
  git -C "$repo" archive "$rev" | tar -x
  npm ci --ignore-scripts --no-audit --no-fund
  for mode in existing extra; do
    if [[ $mode == extra ]]; then
      [[ $id == 214 ]] || break
      git apply "$patches/extra.patch"
      total=12
      a=tests/imageViewer.test.tsx:394:
      b=$a
    fi
    check "$id-$mode" "$total" ""
    for v in a b; do
      git apply "$patches/$id$v.patch"
      if [[ -n ${!v} ]]; then
        check "$id$v-$mode" "$((total-1))" "${!v}"
      else
        check "$id$v-$mode" "$total" ""
      fi
      git apply -R "$patches/$id$v.patch"
    done
  done
)

suite 177 e9b594c266e4cfc7c6fafb4d6293f7e926bc5842 32 tests/generation.test.ts:258: tests/generation.test.ts:272: tests/generation.test.ts
suite 214 46635fb6aae443bd67c500e2f463a59cea11fee4 10 '' '' tests/imageViewer.test.tsx
suite 228 84b87f31a98969fbdd74fe6d40bf30726c7d1467 15 tests/tutorialFirstRun.test.tsx:109: tests/tutorialFirstRun.test.tsx:109: tests/appHooks.test.tsx tests/tutorialFirstRun.test.tsx
