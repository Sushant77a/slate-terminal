#!/usr/bin/env bash
set -euo pipefail
cd -- "$(dirname -- "$0")"
root=$PWD
data=${XDG_DATA_HOME:-$HOME/.local/share}
id=local.slate.Terminal
if [[ ! -f /usr/lib64/girepository-1.0/Vte-3.91.typelib && ! -f .runtime/usr/lib64/girepository-1.0/Vte-3.91.typelib ]]; then
    mkdir -p .runtime
    dnf -q --repo=fedora --repo=updates download --destdir=.runtime \
        "vte291-gtk4.$(uname -m)" "vte291.$(uname -m)" "simdutf.$(uname -m)"
    rpmkeys --checksig .runtime/*.rpm
    for package in .runtime/*.rpm; do
        rpm2cpio "$package" | (cd .runtime && cpio -id --quiet --no-absolute-filenames)
    done
fi
icons="$data/icons/hicolor"
/usr/bin/python3 - "$icons" "$id" <<'PY'
import sys
from pathlib import Path
import gi

gi.require_version("GdkPixbuf", "2.0")
from gi.repository import GdkPixbuf

root, app_id = Path(sys.argv[1]), sys.argv[2]
logo = GdkPixbuf.Pixbuf.new_from_file("slate-logo.png")
for size in (16, 22, 24, 32, 48, 64, 128, 256, 512):
    target = root / f"{size}x{size}" / "apps" / f"{app_id}.png"
    target.parent.mkdir(parents=True, exist_ok=True)
    image = logo.scale_simple(size, size, GdkPixbuf.InterpType.HYPER)
    image.savev(str(target), "png", [], [])
PY
mkdir -p "$data/applications"
cat > "$data/applications/$id.desktop" <<EOF
[Desktop Entry]
Type=Application
Name=Slate Terminal
Comment=Open a terminal in your home directory
Exec="$root/slate" "$HOME"
Icon=$id
Terminal=false
Categories=System;TerminalEmulator;
StartupNotify=true
StartupWMClass=$id
EOF
if command -v gtk-update-icon-cache >/dev/null; then
    gtk-update-icon-cache -f -t "$icons"
fi
if command -v kbuildsycoca6 >/dev/null; then
    kbuildsycoca6 --noincremental
fi
