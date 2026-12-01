#!/usr/bin/env bash
# Builds and checks the x86-64 Wails AppImage from an already built binary.
# Requires linuxdeploy and linuxdeploy-plugin-gtk on PATH.
set -Eeuo pipefail

if [[ $# -ne 2 ]]; then
    echo "usage: $0 <binary> <output-dir>" >&2
    exit 2
fi

BINARY="$1"
OUTPUT_DIR="$2"
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
APPDIR="$(mktemp -d)"
trap 'rm -rf "$APPDIR"' EXIT
trap 'status=$?; echo "ERROR: AppImage packaging failed at line ${BASH_LINENO[0]}: ${BASH_COMMAND} (exit $status)" >&2; exit "$status"' ERR

[[ -x "$BINARY" ]] || { echo "executable not found: $BINARY" >&2; exit 1; }
BINARY="$(realpath "$BINARY")"
file "$HERE/bgit-desktop.png" | grep -F "256 x 256" >/dev/null || {
    echo "desktop/build/linux/bgit-desktop.png must be exactly 256x256 pixels" >&2
    exit 1
}
mkdir -p "$OUTPUT_DIR"
OUTPUT_DIR="$(cd "$OUTPUT_DIR" && pwd -P)"

# Stage the launcher metadata and use linuxdeploy's GTK plugin to collect GTK
# resources and shared libraries discovered from the Wails executable.
install -D -m 0755 "$BINARY" "$APPDIR/usr/bin/bgit-desktop"
install -D -m 0644 "$HERE/bgit-desktop.desktop" "$APPDIR/usr/share/applications/bgit-desktop.desktop"
install -D -m 0644 "$HERE/bgit-desktop.png" "$APPDIR/usr/share/icons/hicolor/256x256/apps/bgit-desktop.png"

export APPIMAGE_EXTRACT_AND_RUN=1
export DEPLOY_GTK_VERSION=3
rm -f "$OUTPUT_DIR/bgit-desktop-linux-amd64.AppImage"
(
    cd "$OUTPUT_DIR"
    linuxdeploy --appdir "$APPDIR" \
        --executable "$APPDIR/usr/bin/bgit-desktop" \
        --desktop-file "$APPDIR/usr/share/applications/bgit-desktop.desktop" \
        --icon-file "$APPDIR/usr/share/icons/hicolor/256x256/apps/bgit-desktop.png" \
        --plugin gtk
)

# mktemp creates the AppDir as private (0700), and linuxdeploy may leave its
# generated AppRun without execute permission. appimagetool rejects either
# condition, so make the staged tree readable/traversable before packaging.
[[ -f "$APPDIR/AppRun" ]] || { echo "linuxdeploy did not create AppRun" >&2; exit 1; }
chmod -R a+rX "$APPDIR"
chmod a+rx "$APPDIR/AppRun"

(
    cd "$OUTPUT_DIR"
    linuxdeploy --appdir "$APPDIR" --output appimage
)

APPIMAGE="$OUTPUT_DIR/bgit-desktop-linux-amd64.AppImage"
shopt -s nullglob
GENERATED=("$OUTPUT_DIR"/*.AppImage)
if [[ ${#GENERATED[@]} -ne 1 ]]; then
    echo "expected linuxdeploy to create one AppImage in $OUTPUT_DIR, found ${#GENERATED[@]}" >&2
    exit 1
fi
mv "${GENERATED[0]}" "$APPIMAGE"
chmod 0755 "$APPIMAGE"
[[ -x "$APPIMAGE" ]] || { echo "AppImage is not executable: $APPIMAGE" >&2; exit 1; }

file "$APPIMAGE" | grep -F "ELF 64-bit" >/dev/null
EXTRACT_DIR="$(mktemp -d)"
trap 'rm -rf "$APPDIR" "$EXTRACT_DIR"' EXIT
(
    cd "$EXTRACT_DIR"
    "$APPIMAGE" --appimage-extract >/dev/null
    [[ -x squashfs-root/usr/bin/bgit-desktop ]] || { echo "AppImage is missing its executable" >&2; exit 1; }
    ./squashfs-root/usr/bin/bgit-desktop help >/dev/null
)
"$APPIMAGE" --appimage-version >/dev/null
echo "Created and validated $APPIMAGE"
