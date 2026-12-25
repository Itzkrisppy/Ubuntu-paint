#!/bin/bash
# Builds the package, installs it, and gives it the Print Screen key.
set -euo pipefail
cd "$(dirname "$(readlink -f "$0")")"
stop() { echo "$*" >&2; exit 1; }

[ "$(id -u)" -ne 0 ] || stop "Run this as yourself, without sudo. It asks for your password when it needs it."
command -v gnome-shell >/dev/null || stop "This needs Ubuntu Desktop (GNOME)."

./build.sh
# From a folder apt's own user can read.
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
chmod 755 "$tmp"
cp "dist/krisppy-paint_$(cat VERSION)_all.deb" "$tmp/krisppy-paint.deb"
sudo apt-get install -y --reinstall "$tmp/krisppy-paint.deb"

# A copy put in the home folder by hand would be used instead of the package: set it aside.
data=${XDG_DATA_HOME:-$HOME/.local/share}
aside=$data/krisppy-paint/replaced-$(date +%Y%m%d-%H%M%S)
set_aside() {
    mkdir -p "$aside/$2"
    mv "$1" "$aside/$2/"
    echo "Set aside an older copy: $aside/$2/$(basename "$1")"
}
app=local.krisppy.Paint
if [ -e "$data/applications/$app.desktop" ]; then set_aside "$data/applications/$app.desktop" menu; fi
if [ -e "$data/icons/hicolor/scalable/apps/$app.svg" ]; then set_aside "$data/icons/hicolor/scalable/apps/$app.svg" icon; fi
if [ -e "$data/paint/paint.py" ]; then set_aside "$data/paint" program; fi
# An icon on the desktop that started the old copy: point it at the package.
icon=$(xdg-user-dir DESKTOP 2>/dev/null || echo "$HOME/Desktop")/$app.desktop
if [ -e "$icon" ] && ! cmp -s "$icon" "data/$app.desktop"; then
    set_aside "$icon" desktop
    install -m 755 "data/$app.desktop" "$icon"
    gio set "$icon" metadata::trusted true 2>/dev/null || echo "Right-click the desktop icon and choose Allow Launching."
fi

krisppy-paint on
echo "The first time, Ubuntu asks whether Paint may take screenshots."
