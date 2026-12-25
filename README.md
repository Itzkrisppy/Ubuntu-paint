# Paint

Press **Print Screen**: Paint takes a picture of the screen and opens it, ready to draw on. **Copy** puts the
result on the clipboard, to paste into a chat or a mail.

Made for Ubuntu 26.04 with its standard desktop (GNOME).

## Install

```bash
git clone https://github.com/Itzkrisppy/Ubuntu-paint.git
cd Ubuntu-paint
./install.sh
```

Print Screen then opens Paint, and Ubuntu's own screenshot tool moves to Super+Print. The first time, Ubuntu
asks whether Paint may take screenshots.

To install on several computers, run `./build.sh` once and copy the `.deb` from `dist/`. On each one:

```bash
sudo apt install ./krisppy-paint_1.0.0_all.deb
```

```bash
krisppy-paint on
```

## Use

| Command | |
|---|---|
| `krisppy-paint` | take a screenshot and open it |
| `krisppy-paint picture.png` | open that picture |
| `krisppy-paint on` | Print Screen opens Paint |
| `krisppy-paint off` | Print Screen opens Ubuntu's own tool again |
| `krisppy-paint status` | is it on? |

| Key | Tool | Key | |
|---|---|---|---|
| P | Pen | Ctrl+C | Copy |
| B | Brush | Ctrl+V | Paste a picture |
| H | Highlighter | Ctrl+S | Save |
| E | Eraser: removes a whole mark | Ctrl+Shift+S | Save as |
| L | Line | Ctrl+Z | Undo |
| A | Arrow | Ctrl+Shift+Z | Redo |
| R | Rectangle | Ctrl+N | New screenshot |
| O | Ellipse | Ctrl+O | Open a picture |
| T | Text | [ and ] | Smaller, larger |

Screenshots are saved in the folder Paint inside your Pictures. A picture you opened is never overwritten by
Save: the drawing goes next to it, as "… edited.png".

## Uninstall

```bash
./uninstall.sh
```

Each person who switched it on should run `krisppy-paint off` first; the script does that for you.

## Working on it

The program is `app/paint.py`, the Print Screen key is `app/keys.py`, the version is in `VERSION`. To try a
change without installing it: `python3 app/paint.py picture.png`.
