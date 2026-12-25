#!/usr/bin/python3
"""Gives Print Screen to Paint (on), or back to Ubuntu's own screenshot tool (off). Ubuntu's tool is on Super+Print meanwhile."""
import json, os, sys
from gi.repository import Gio, GLib

MEDIA, SHELL = "org.gnome.settings-daemon.plugins.media-keys", "org.gnome.shell.keybindings"
OURS = "/org/gnome/settings-daemon/plugins/media-keys/custom-keybindings/paint/"
COMMAND = "gtk-launch local.krisppy.Paint"  # so the new window comes to the front
KEY, MOVED = "Print", "<Super>Print"
BEFORE = os.path.join(GLib.get_user_data_dir(), "krisppy-paint", "keys-before.json")


def custom(path):
    return Gio.Settings.new_with_path(MEDIA + ".custom-keybinding", path)


def is_on(media):
    return OURS in media.get_strv("custom-keybindings") and custom(OURS).get_string("binding") == KEY


def on(media, shell):
    paths = media.get_strv("custom-keybindings")
    for p in paths:
        if p != OURS and custom(p).get_string("binding") == KEY:
            sys.exit(f"Print Screen already opens “{custom(p).get_string('name')}”. Change that in Settings > Keyboard, then run: krisppy-paint on")
    old = shell.get_strv("show-screenshot-ui")
    if KEY in old:
        new = list(dict.fromkeys(MOVED if k == KEY else k for k in old))
        os.makedirs(os.path.dirname(BEFORE), exist_ok=True)
        with open(BEFORE, "w") as f:
            json.dump({"before": old, "set": new}, f)
        shell.set_strv("show-screenshot-ui", new)
    ours = custom(OURS)
    ours.set_string("name", "Paint"); ours.set_string("command", COMMAND); ours.set_string("binding", KEY)
    if OURS not in paths:
        media.set_strv("custom-keybindings", paths + [OURS])
    print("Print Screen opens Paint. Ubuntu's own screenshot tool is on Super+Print.")


def off(media, shell):
    paths = media.get_strv("custom-keybindings")
    if OURS in paths:
        media.set_strv("custom-keybindings", [p for p in paths if p != OURS])
    ours = custom(OURS)
    for k in ("name", "command", "binding"):
        ours.reset(k)
    try:
        with open(BEFORE) as f:
            saved = json.load(f)
        os.remove(BEFORE)
    except (OSError, ValueError):
        saved = {"before": None, "set": [MOVED]}  # moved by hand, before there was a package
    # Keys changed by the user since then are theirs, and stay.
    if shell.get_strv("show-screenshot-ui") == saved["set"]:
        if saved["before"] is None: shell.reset("show-screenshot-ui")
        else: shell.set_strv("show-screenshot-ui", saved["before"])
    print("Print Screen no longer opens Paint.")


def main():
    known = Gio.SettingsSchemaSource.get_default()
    if not all(known and known.lookup(s, True) for s in (MEDIA, SHELL)):
        sys.exit("This needs Ubuntu Desktop (GNOME).")
    media, shell = Gio.Settings.new(MEDIA), Gio.Settings.new(SHELL)
    what = sys.argv[1] if len(sys.argv) == 2 else ""
    if what == "on": on(media, shell)
    elif what == "off": off(media, shell)
    elif what == "status": print("on" if is_on(media) else "off")
    else: sys.exit("Usage: krisppy-paint on|off|status")
    Gio.Settings.sync()


main()
