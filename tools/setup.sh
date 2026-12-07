#!/usr/bin/env bash
# One-command setup of the talking-head editor (Linux, macOS, and Windows in Git Bash).
# Safe to re-run: every step skips what is already done.
#   bash tools/setup.sh                # everything
#   bash tools/setup.sh --no-assets    # skip the kit asset pack (generated textures/SFX + downloaded test images)
#   bash tools/setup.sh --locked       # install the exact Python versions of tools/requirements.lock.txt
#   bash tools/setup.sh --check        # only check the prerequisites
set -euo pipefail
cd "$(dirname "$0")/.."
ASSETS=1 LOCKED=0 CHECK=0
for a in "$@"; do
  case "$a" in
    --no-assets) ASSETS=0 ;; --locked) LOCKED=1 ;; --check) CHECK=1 ;;
    -h|--help) sed -n '2,8p' "$0"; exit 0 ;;
    *) echo "unknown option: $a (see --help)" >&2; exit 2 ;;
  esac
done

say() { printf '\n== %s\n' "$*"; }
ok() { printf '   ok  %s\n' "$*"; }
warn() { printf '   --  %s\n' "$*"; }
MISSING=()
need() { MISSING+=("$1"); printf '   !!  %s\n' "$2"; }

case "$(uname -s)" in
  Linux) OS=linux ;; Darwin) OS=mac ;; MINGW*|MSYS*|CYGWIN*) OS=windows ;; *) OS=other ;;
esac
PM=""
for p in apt-get dnf pacman zypper brew winget; do command -v "$p" >/dev/null 2>&1 && { PM=$p; break; }; done

# the Python to build the venv with: python3, else python (Windows), checked to be a real 3.10+
PY=""
for c in python3 python py; do
  if command -v "$c" >/dev/null 2>&1 && "$c" -c 'import sys; sys.exit(0 if sys.version_info >= (3, 10) else 1)' >/dev/null 2>&1; then PY=$c; break; fi
done

say "Prerequisites"
if command -v node >/dev/null 2>&1 && [ "$(node -p 'process.versions.node.split(".")[0]')" -ge 18 ]; then ok "node $(node --version)"
else need node "Node.js 18 or newer"; fi
command -v npm >/dev/null 2>&1 && ok "npm $(npm --version)" || need node "npm (comes with Node.js)"
if [ -n "$PY" ]; then
  ok "python $("$PY" -c 'import platform; print(platform.python_version())')"
  "$PY" -c 'import venv, ensurepip' 2>/dev/null || need python3-venv "the Python venv module (Debian/Ubuntu: python3-venv)"
else need python3 "Python 3.10 or newer"; fi
for t in ffmpeg ffprobe; do command -v $t >/dev/null 2>&1 && ok "$t" || need ffmpeg "$t (FFmpeg)"; done
command -v git >/dev/null 2>&1 && ok "git" || need git "git"
command -v curl >/dev/null 2>&1 && ok "curl" || need curl "curl"
if command -v magick >/dev/null 2>&1; then ok "ImageMagick $(magick -version | head -1 | awk '{print $3}')"
else warn "ImageMagick 7 not found: optional (a few kit cut-outs and cut-out recipes need it)"; fi

if [ ${#MISSING[@]} -gt 0 ]; then
  echo
  echo "Missing: $(printf '%s\n' "${MISSING[@]}" | sort -u | tr '\n' ' ')"
  echo "Install them, then run this script again. Typical commands:"
  case "$PM" in
    apt-get) echo "  sudo apt-get install -y nodejs npm python3 python3-venv ffmpeg git curl" ;;
    dnf) echo "  sudo dnf install -y nodejs python3 ffmpeg git curl" ;;
    pacman) echo "  sudo pacman -S --needed nodejs npm python ffmpeg git curl" ;;
    zypper) echo "  sudo zypper install nodejs npm python3 ffmpeg git curl" ;;
    brew) echo "  brew install node python ffmpeg git" ;;
    winget) echo "  winget install OpenJS.NodeJS.LTS Python.Python.3.12 Gyan.FFmpeg Git.Git   (then open a new Git Bash)" ;;
    *) echo "  Node.js 18+ (https://nodejs.org), Python 3.10+, FFmpeg, git, curl" ;;
  esac
  exit 1
fi
[ $CHECK = 1 ] && { echo; echo "Prerequisites are all there."; exit 0; }

say "Node packages"
if [ ! -d node_modules ] || [ package-lock.json -nt node_modules/.package-lock.json ]; then
  npm ci --no-audit --no-fund
else ok "node_modules is up to date"; fi

say "Python environment (tools/.venv)"
VPY=tools/.venv/bin/python
[ "$OS" = windows ] && VPY=tools/.venv/Scripts/python.exe
[ -x "$VPY" ] || "$PY" -m venv tools/.venv
REQ=tools/requirements.txt; [ $LOCKED = 1 ] && REQ=tools/requirements.lock.txt
want=$( (cat "$REQ"; "$VPY" -c 'import sys; print(sys.version)') | cksum | cut -d' ' -f1)
if [ "$(cat tools/.venv/.requirements-stamp 2>/dev/null)" != "$want" ]; then
  "$VPY" -m pip install --quiet --upgrade pip
  "$VPY" -m pip install --quiet -r "$REQ"
  echo "$want" > tools/.venv/.requirements-stamp
  ok "installed $REQ"
else ok "packages are up to date ($REQ)"; fi

say "Machine settings (tools/local.env)"
if [ -f tools/local.env ]; then ok "kept your tools/local.env"
else
  "$VPY" - <<'EOF'
import ctypes, os, sys
if sys.platform == "win32":
    class M(ctypes.Structure):
        _fields_ = [("l", ctypes.c_ulong), ("load", ctypes.c_ulong), ("total", ctypes.c_ulonglong), ("avail", ctypes.c_ulonglong),
                    ("tp", ctypes.c_ulonglong), ("ap", ctypes.c_ulonglong), ("tv", ctypes.c_ulonglong), ("av", ctypes.c_ulonglong), ("ae", ctypes.c_ulonglong)]
    m = M(); m.l = ctypes.sizeof(M); ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m))
    ram_gb = m.total / 2**30
else:
    ram_gb = os.sysconf("SC_PAGE_SIZE") * os.sysconf("SC_PHYS_PAGES") / 2**30
cores = os.cpu_count() or 2
c = max(1, min(8, cores // 2, int(ram_gb // 5)))
open("tools/local.env", "w").write(
    "# Machine-local settings (git-ignored), written by tools/setup.sh. Edit freely.\n"
    f"# Parallel frames per render, from {ram_gb:.0f} GB RAM and {cores} cores. Lower it if renders run out of memory.\n"
    f"VOX_CONCURRENCY={c}\n")
print(f"   ok  VOX_CONCURRENCY={c} ({ram_gb:.0f} GB RAM, {cores} cores)")
EOF
fi

if [ $ASSETS = 1 ]; then
  say "Kit asset pack (generated textures and SFX; downloaded test images and cut-outs)"
  tools/py tools/library/fetch.py --pack core || warn "some kit assets failed (see above); editing still works"
fi

say "Check"
tools/py tools/doctor.py --quick || true
cat <<'EOF'

Next:
  claude                    # then: "edit my video: D:/raw/episode-12.mp4, script D:/raw/episode-12.md"
  bash tools/dev/smoke_test.sh   # optional: the whole pipeline on generated test footage
EOF
