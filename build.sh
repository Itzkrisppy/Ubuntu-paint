#!/bin/bash
# Makes dist/krisppy-paint_<version>_all.deb. Needs nothing beyond what Ubuntu Desktop comes with.
set -euo pipefail
cd "$(dirname "$(readlink -f "$0")")"
version=$(cat VERSION)
root=$(mktemp -d)
trap 'rm -rf "$root"' EXIT

install -d "$root/DEBIAN"
install -D -m 644 -t "$root/usr/share/krisppy-paint" app/paint.py app/keys.py
install -D -m 755 bin/krisppy-paint "$root/usr/bin/krisppy-paint"
install -D -m 644 data/local.krisppy.Paint.desktop "$root/usr/share/applications/local.krisppy.Paint.desktop"
install -D -m 644 data/local.krisppy.Paint.svg "$root/usr/share/icons/hicolor/scalable/apps/local.krisppy.Paint.svg"

cat > "$root/DEBIAN/control" <<END
Package: krisppy-paint
Version: $version
Architecture: all
Maintainer: Itzkrisppy <275197237+Itzkrisppy@users.noreply.github.com>
Section: graphics
Priority: optional
Depends: python3, python3-gi, python3-pil, gir1.2-gtk-4.0 (>= 4.14), gir1.2-adw-1 (>= 1.5), gir1.2-graphene-1.0, gir1.2-pango-1.0, libgtk-3-bin, xdg-desktop-portal, xdg-desktop-portal-gnome, gnome-shell, gnome-settings-daemon
Description: Takes a screenshot and lets you draw on it
 Print Screen takes a picture of the screen and opens it in Paint, with pens,
 a highlighter, arrows, shapes and text. Copy puts the result on the clipboard.
END
chmod -R u=rwX,go=rX "$root"
mkdir -p dist
dpkg-deb --root-owner-group --build "$root" "dist/krisppy-paint_${version}_all.deb"
