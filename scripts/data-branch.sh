#!/usr/bin/env bash
# Keeps data/ on its own branch, "data", so the bot never has to push to main.
#   scripts/data-branch.sh load   replace ./data with the branch's files
#   scripts/data-branch.sh save   commit ./data to the branch
set -euo pipefail
cd "$(git rev-parse --show-toplevel)"

# Prints nothing if the branch does not exist. Any other failure stops the script:
# treating a network error as "no branch yet" would start the history again.
remote_tip() {
  local out status=0
  out=$(git ls-remote --exit-code origin refs/heads/data) || status=$?
  if [ "$status" -ne 0 ] && [ "$status" -ne 2 ]; then exit "$status"; fi
  cut -f1 <<<"$out"
}

tip=$(remote_tip)
if [ -n "$tip" ]; then git fetch --quiet --depth=1 origin "$tip"; fi

case "${1:-}" in
  load)
    if [ -z "$tip" ]; then
      echo "No data branch yet. Starting from the files in this checkout."
      exit 0
    fi
    rm -rf data
    mkdir data
    git archive "$tip" | tar -x -C data
    ;;
  save)
    index=$(mktemp -d)
    trap 'rm -rf "$index"' EXIT
    export GIT_INDEX_FILE="$index/index" # leaves the normal index alone
    git --work-tree=data add --all
    tree=$(git write-tree)
    if [ -n "$tip" ] && [ "$tree" = "$(git rev-parse "$tip^{tree}")" ]; then
      echo "Data has not changed."
      exit 0
    fi
    commit=$(git commit-tree "$tree" ${tip:+-p "$tip"} -m "Update data")
    git push --quiet origin "$commit:refs/heads/data"
    ;;
  *)
    echo "Usage: $0 load|save" >&2
    exit 64
    ;;
esac
