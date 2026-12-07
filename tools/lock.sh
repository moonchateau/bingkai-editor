#!/usr/bin/env bash
# Portable `flock <lockfile> <command…>`: run the command while holding an exclusive lock on <lockfile>.
# Linux uses flock(1); elsewhere (macOS, Git Bash on Windows) Python holds the lock (fcntl, or msvcrt on Windows) for
# the command's lifetime.
#   tools/lock.sh out/.render.lock npx remotion render …
#   tools/lock.sh out/.render.lock true          # just wait until whoever holds the lock is done
set -euo pipefail
[ $# -ge 2 ] || { echo "usage: $0 <lockfile> <command> [args…]" >&2; exit 2; }
lock="$1"; shift
mkdir -p "$(dirname "$lock")"
if command -v flock >/dev/null 2>&1; then exec flock "$lock" "$@"; fi
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
exec "$here/py" -c 'import os, shutil, subprocess, sys, time
fd = os.open(sys.argv[1], os.O_RDWR | os.O_CREAT, 0o644)
try:
    import fcntl
    fcntl.flock(fd, fcntl.LOCK_EX)
except ImportError:  # Windows
    import msvcrt
    while True:
        try:
            msvcrt.locking(fd, msvcrt.LK_NBLCK, 1)
            break
        except OSError:
            time.sleep(0.5)
cmd = sys.argv[2:]
exe = shutil.which(cmd[0]) or cmd[0]  # Windows: npx is npx.cmd
sys.exit(subprocess.call([exe] + cmd[1:]))' "$lock" "$@"
