#!/bin/bash
# Create a distributable DMG containing Bactomate_custom.app and an Applications symlink.
# Run from project root: ./build/macos/create_dmg.sh
# Prerequisite: Bactomate_custom.app must exist (run ./build/macos/build_app_bundle.sh first).

set -e
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
PROJECT_ROOT="$(cd "$SCRIPT_DIR/../.." && pwd)"
APP_NAME="Bactomate_custom"
APP_DIR="$PROJECT_ROOT/$APP_NAME.app"
DMG_NAME="Bactomate_custom"
DIST_DIR="$PROJECT_ROOT/dist"
DMG_PATH="$DIST_DIR/BactoMate.dmg"

RELEASE_TAG_SH="$SCRIPT_DIR/release_tag.sh"
if [[ -f "$RELEASE_TAG_SH" ]]; then
    # shellcheck source=release_tag.sh
    source "$RELEASE_TAG_SH"
fi

if [ ! -d "$APP_DIR" ]; then
    echo "Error: $APP_DIR not found. Run ./build/macos/build_app_bundle.sh first."
    exit 1
fi

mkdir -p "$DIST_DIR"

# Temporary layout directory for DMG contents
DMG_LAYOUT=$(mktemp -d "${TMPDIR:-/tmp}/bactomate_dmg.XXXXXX")
trap "rm -rf '$DMG_LAYOUT'" EXIT

echo "Preparing DMG contents..."
cp -R "$APP_DIR" "$DMG_LAYOUT/"
ln -s /Applications "$DMG_LAYOUT/Applications"

# Plain-language steps for people who only receive BactoMate.dmg (no repo, no Terminal required).
DMG_README="$DMG_LAYOUT/00 - READ THIS FIRST (macOS install).txt"
cat > "$DMG_README" << 'READMEEOF'
Bactomate_custom - ready-to-run version for macOS
=================================================

Requires an Apple Silicon Mac (M1 or later) with macOS 14.4 or later.
Nothing else to install: Python and every component are inside the app.

1. Drag Bactomate_custom onto the Applications shortcut. It does not replace the original BactoMate.

2. Open Bactomate_custom from Applications. macOS blocks it the first time, because this laboratory
   version is not registered with Apple. Close the message (do not move the app to the Trash).

3. Open System Settings > Privacy & Security, scroll down to the message about Bactomate_custom,
   click "Open Anyway" and confirm. This is needed once per version.

If "Open Anyway" is not shown, or if macOS says that the app is damaged, open Terminal and
paste this line, then open Bactomate_custom again:

   xattr -cr /Applications/Bactomate_custom.app

On macOS 14 you can instead double-click "Open Bactomate_custom.command" in this window.
On a Mac managed by your institute, the IT service may need to allow the app.

The first start can take one or two minutes. Cellpose-SAM, Spotiflow and Trackastra download
their model the first time you use them, so they need Internet once. So does the Omnipose
model bact_phase_affinity; the phase and fluorescence models are included.

To report a problem, send the version shown in Help > About and the latest BactoMate log.
READMEEOF

# Helper script: clears macOS quarantine so the app opens on fresh Macs (no Apple Developer ID needed).
# Users run this once after copying the app from the DMG; then they can open BactoMate normally.
OPEN_SCRIPT="$DMG_LAYOUT/Open Bactomate_custom.command"
cat > "$OPEN_SCRIPT" << 'OPENEOF'
#!/bin/bash
set -e
APPLICATIONS_APP="/Applications/Bactomate_custom.app"
DMG_APP="$(dirname "$0")/Bactomate_custom.app"
if [ -d "$APPLICATIONS_APP" ]; then
  xattr -cr "$APPLICATIONS_APP" 2>/dev/null || true
  open "$APPLICATIONS_APP"
elif [ -d "$DMG_APP" ]; then
  xattr -cr "$DMG_APP" 2>/dev/null || true
  open "$DMG_APP"
else
  echo "Bactomate_custom.app not found. Drag it to Applications first, then run this again."
  echo "Press Enter to close."
  read -r
fi
OPENEOF
chmod +x "$OPEN_SCRIPT"

if declare -F bactomate_tag_release_artifacts >/dev/null; then
    bactomate_tag_release_artifacts "$PROJECT_ROOT" "$DMG_LAYOUT/$APP_NAME.app"
fi

echo "Creating disk image..."
# Remove existing DMG so hdiutil create doesn't prompt
rm -f "$DMG_PATH"
# ULMO (LZMA, macOS 10.15+) is ~20% smaller than UDZO; needed to stay under GitHub's 2 GiB asset limit.
hdiutil create -volname "$DMG_NAME" -srcfolder "$DMG_LAYOUT" -ov -format ULMO "$DMG_PATH"

if declare -F bactomate_tag_release_artifacts >/dev/null; then
    bactomate_tag_release_artifacts "$PROJECT_ROOT" "$DMG_PATH" "$APP_DIR"
fi

echo "Created: $DMG_PATH"
echo "  DMG-only users: see '00 - READ THIS FIRST (macOS install).txt' inside the image; drag app to Applications, then run 'Open Bactomate_custom.command' once if macOS blocks the app."
