#!/bin/bash
# Build the BactoMate DMG on this Mac, then test it. Everything stays in ~/BactoMate_dmg_build:
# no administrator password, nothing installed on the Mac, nothing uploaded.
# Can be run again after a failure; a finished installation is reused.
#
#   bash -c "$(curl -fsSL https://raw.githubusercontent.com/santinlab-code/BactoMate/BactoMate_Custom_New-Analyses/build/macos/make_and_test_dmg.sh)"

set -euo pipefail

BRANCH="BactoMate_Custom_New-Analyses"
WORK="$HOME/BactoMate_dmg_build"
SRC="$WORK/src"
HIDDEN="$WORK/src_hidden_during_test"
MOUNT="$WORK/dmg"
PYTHON_BIN="/Library/Frameworks/Python.framework/Versions/3.11/bin"
DMG="$WORK/Bactomate_custom-macOS.dmg"
MAX_BYTES=2147000000
APP_PID=""

stop() { echo; echo "STOP: $1"; exit 1; }
step() { echo; echo "=== $(date +%H:%M) $1"; }

[ "$(uname -s)" = Darwin ] || stop "this script runs on a Mac."
[ "$(uname -m)" = arm64 ] || stop "an Apple Silicon Mac (M1 or later) is needed."
[ "$(sw_vers -productVersion | cut -d. -f1)" -ge 14 ] || stop "macOS 14 or later is needed."
[ -x "$PYTHON_BIN/python3.11" ] || stop "install Python 3.11 from https://www.python.org/downloads/release/python-3119/ (macOS 64-bit universal2 installer)."
xcode-select -p >/dev/null 2>&1 || stop "run  xcode-select --install  in Terminal, accept, then start again."
mkdir -p "$WORK"
FREE_GB="$(df -g "$WORK" | awk 'NR==2 {print $4}')"
[ -d "$SRC/venv" ] || [ "$FREE_GB" -ge 20 ] || stop "20 GB of free space are needed (found $FREE_GB GB)."

cleanup() {
    code=$?
    [ -z "$APP_PID" ] || kill "$APP_PID" 2>/dev/null || true
    [ ! -d "$MOUNT/Bactomate_custom.app" ] || hdiutil detach "$MOUNT" -force >/dev/null 2>&1 || true
    [ ! -d "$HIDDEN" ] || [ -e "$SRC" ] || mv "$HIDDEN" "$SRC"
    [ "$code" -eq 0 ] || { echo; echo "FAILED. Please send this file: $WORK/build.log"; }
}
trap cleanup EXIT
exec > >(tee "$WORK/build.log") 2>&1 </dev/null
caffeinate -i -w $$ &
[ ! -d "$HIDDEN" ] || [ -e "$SRC" ] || mv "$HIDDEN" "$SRC"

step "1/5 Download the code"
rm -rf "${WORK:?}/download"
mkdir "$WORK/download"
curl -fsSL -o "$WORK/download/source.zip" "https://github.com/santinlab-code/BactoMate/archive/refs/heads/$BRANCH.zip"
unzip -q "$WORK/download/source.zip" -d "$WORK/download"
mkdir -p "$SRC"
rsync -a --delete --exclude /venv/ --exclude /dist/ "$WORK/download/BactoMate-$BRANCH/" "$SRC/"
cd "$SRC"

step "2/5 Install the components (10 to 30 minutes the first time)"
export PATH="$PYTHON_BIN:/usr/bin:/bin:/usr/sbin:/sbin"
WANTED="$(cat setup/locks/macos.txt requirements.txt setup/install_dependencies.py | shasum -a 256)"
if [ -d venv ] && [ "$(cat "$WORK/installed.txt" 2>/dev/null)" = "$WANTED" ]; then
    echo "Already installed."
else
    ./setup/macos/install.sh
    echo "$WANTED" > "$WORK/installed.txt"
fi

step "3/5 Build the app"
./build/macos/build_app_bundle.sh

step "4/5 Create the DMG"
./build/macos/create_dmg.sh
SIZE="$(stat -f%z dist/BactoMate.dmg)"
echo "Size: $((SIZE / 1000000)) MB"
[ "$SIZE" -lt "$MAX_BYTES" ] || stop "the DMG is above GitHub's 2 GB limit."

step "5/5 Test the DMG away from the build folder"
rm -rf "${WORK:?}/test"
mkdir -p "$WORK/test" "$MOUNT"
hdiutil attach -nobrowse -readonly -mountpoint "$MOUNT" dist/BactoMate.dmg >/dev/null
cp -R "$MOUNT/Bactomate_custom.app" "$WORK/test/"
hdiutil detach "$MOUNT" >/dev/null
cd "$WORK"
mv "$SRC" "$HIDDEN"
APP="$WORK/test/Bactomate_custom.app"
RES="$APP/Contents/Resources"
codesign --verify --strict --verbose=2 "$APP"
"$APP/Contents/MacOS/Bactomate_custom" --version
"$APP/Contents/MacOS/Bactomate_custom" --smoke-test
cd "$RES"
venv/bin/python3 - "$APP" <<'PY'
import sqlite3, ssl, sys
assert sys.base_prefix.startswith(sys.argv[1]), f"the app uses the Python of this Mac: {sys.base_prefix}"
print("Python inside the app:", sys.version.split()[0], ssl.OPENSSL_VERSION, "SQLite", sqlite3.sqlite_version)
PY
for option in --segmentation-only --segmentation-smoke-test --features; do
    venv/bin/python3 -m bactomate.scripts.check_environment "$option"
done

echo "Opening the window..."
find "$RES/Logs" -name '*.log' -delete
"$APP/Contents/MacOS/Bactomate_custom" >/dev/null 2>&1 &
APP_PID=$!
SHOWN=0
for _ in $(seq 36); do
    sleep 5
    if grep -qs "window shown" "$RES/Logs/"*.log; then SHOWN=1; break; fi
done
kill "$APP_PID" 2>/dev/null || true
APP_PID=""
[ "$SHOWN" = 1 ] || stop "the window did not open within 3 minutes."
echo "The window opens."

echo "Full tests (a few minutes)..."
rm -rf "${WORK:?}/pytest-only"
venv/bin/python3 -m pip install -q --target "$WORK/pytest-only" pytest
QT_QPA_PLATFORM=offscreen PYTHONPATH="$WORK/pytest-only" \
    venv/bin/python3 -m pytest tests -q --tb=short -p no:cacheprovider

cd "$WORK"
mv "$HIDDEN" "$SRC"
cp "$SRC/dist/BactoMate.dmg" "$DMG"
echo
echo "SUCCESS: $DMG"
shasum -a 256 "$DMG"
open -R "$DMG"
