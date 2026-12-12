#!/usr/bin/env bash
# Start Codex workers, one git worktree and branch per work package, in the background.
# Usage (on the team server, from the repo root): docs/build/tasks/launch.sh WP2 WP3 WP7 WP8 WP9 WP10
# Wave 1: WP2 WP3 WP7 WP8 WP9 WP10. WP4 after WP3 is merged. WP5 after the CR texts are approved.
set -euo pipefail
repo=$(git rev-parse --show-toplevel)
wt_root="$repo/../team8-wt"
mkdir -p "$wt_root" "$repo/docs/build/tasks/logs"
gitdir=$(git -C "$repo" rev-parse --git-common-dir | xargs realpath)
for wp in "$@"; do
  n=${wp#WP}; branch="wp$n"; wt="$wt_root/$branch"
  [ -f "$repo/docs/build/tasks/$wp.md" ] || { echo "no docs/build/tasks/$wp.md" >&2; exit 1; }
  [ -d "$wt" ] || git -C "$repo" worktree add -q -b "$branch" "$wt" main
  prompt="$(echo "You are a Codex worker on the team8-experiments repository. Carry out the task below now, end to end: read the files it names, write the code and tests, run them, commit on your branch. Do not just describe what you could do."; echo; cat "$repo/docs/build/tasks/_common.md"; echo; sed "s/WPn/$wp/g; s/wp<n>/$branch/g" "$repo/docs/build/tasks/$wp.md")"
  # workspace-write keeps Codex inside its worktree; the git dir is added so it can commit.
  # Network is allowed for uv/pip. WP2 also needs the Docker socket: run it with
  # SANDBOX=danger-full-access only on the dedicated server.
  nohup codex exec -C "$wt" -s "${SANDBOX:-workspace-write}" --add-dir "$gitdir" \
    -c sandbox_workspace_write.network_access=true \
    -o "$repo/docs/build/tasks/logs/$wp.last.md" "$prompt" > "$repo/docs/build/tasks/logs/$wp.log" 2>&1 &
  echo "$wp started (pid $!) in $wt on branch $branch"
done
