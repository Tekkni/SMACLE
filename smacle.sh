#!/bin/sh
# SMACLE launcher for Linux (advanced users). Double-click it (mark it as executable first), or run ./smacle.sh.
# Keep its window open while you use SMACLE. The first start also puts SMACLE in your applications menu.
cd "$(dirname "$0")" || exit 1
here="$(pwd)"
entry="${XDG_DATA_HOME:-$HOME/.local/share}/applications/smacle.desktop"
if ! grep -qsxF "Path=$here" "$entry"; then
    mkdir -p "$(dirname "$entry")" && cat > "$entry" <<DESKTOP
[Desktop Entry]
Type=Application
Name=SMACLE
Comment=Start SMACLE (keep its window open while you use it)
Exec="$here/smacle.sh"
Path=$here
Terminal=true
Icon=applications-graphics
Categories=Graphics;
DESKTOP
    echo "SMACLE is now in your applications menu (search for SMACLE). To remove it from there: delete $entry"
fi
exec python3 smacle.py "$@"
