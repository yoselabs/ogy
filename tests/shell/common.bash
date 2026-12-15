bats_require_minimum_version 1.5.0 # `run !` (a command that must fail) needs it

# Shared setup: stubs first on PATH, a hermetic git, a log the stubs write to.
# shellcheck disable=SC2034 # read by the suites that load this file
ROOT=$(cd "$BATS_TEST_DIRNAME/../.." && pwd)

hermetic() {
  PATH="$BATS_TEST_DIRNAME/stubs:$PATH"
  export PATH
  export STUB_LOG="$BATS_TEST_TMPDIR/stub.log"
  : >"$STUB_LOG"
  unset GIT_DIR GIT_INDEX_FILE GIT_WORK_TREE
  export GIT_CONFIG_GLOBAL=/dev/null GIT_CONFIG_SYSTEM=/dev/null
  export TMPDIR="$BATS_TEST_TMPDIR/tmpdir" # the scripts' own temporary folders land here, where `temp_is_empty` can see them (ogy-x2sn)
  mkdir -p "$TMPDIR"
  export GIT_AUTHOR_NAME=t GIT_AUTHOR_EMAIL=t@example.com GIT_COMMITTER_NAME=t GIT_COMMITTER_EMAIL=t@example.com
}

# A repository in "$1" with everything already there committed.
commit_all() {
  git -C "$1" init -q
  git -C "$1" add -A
  git -C "$1" commit -q -m init
}

# Every suite that loads this file: the scripts' temporary folders are removed (the RAM disk ran out of inodes, ogy-x2sn). A suite
# that defines its own `teardown` calls `temp_is_empty` from it.
temp_is_empty() {
  local left
  left=$(ls -A "$TMPDIR")
  [ -z "$left" ] || { echo "left in TMPDIR: $left" >&2; return 1; }
}

teardown() {
  temp_is_empty
}
