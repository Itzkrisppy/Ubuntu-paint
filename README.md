<img src="pictures/banner.png" alt="Paint: show Claude what you mean">

# Paint

![Ubuntu 26.04](https://img.shields.io/badge/Ubuntu%2026.04-E95420?style=flat-square) ![GNOME 50](https://img.shields.io/badge/GNOME%2050-4A86CF?style=flat-square) ![Python and GTK 4](https://img.shields.io/badge/Python%20and%20GTK%204-3776AB?style=flat-square)

**Show Claude what you mean.** Paint was made to give Claude better reference pictures while debugging: instead
of describing where a problem is, you mark it on a screenshot and paste that into the chat.

1. **Print Screen** takes a picture of the screen and opens it in Paint.
2. Crop to the part that matters, outline the issue, number things if there are several.
3. **Enter** copies the picture and closes Paint.
4. **Ctrl+V** in the chat.

It works just as well for showing a person.

<img src="pictures/paint.gif" alt="A bakery website is opened in Paint. A cut-off button gets a red box and a 1, a wrong price gets a circle and a 2, a blue arrow points at a crooked menu item, and the right price is typed in.">

*Three problems, pointed out in a few seconds. The bakery is made up.*

## Made for pointing at things

- **Crop** first: a large screenshot may be made smaller before Claude sees it, and small text gets lost. It also
  keeps the rest of your screen out of the chat.
- **Numbers** let you write "1 is too wide, 2 should be blue".
- **Color reader** writes the exact color of a spot on the picture, like `#24506b`.
- Marks have a thin light or dark edge, so they show on any background.
- The last copied picture is also saved as `Paint/latest.png` in your Pictures, in full size. Claude Code on the
  same computer can open it: "have a look at latest.png in Pictures/Paint". The next copy replaces it.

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
sudo apt install ./krisppy-paint_1.1.0_all.deb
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
| C | Crop: keeps only what is in the box | Enter | Copy and close |
| P | Pen | Ctrl+C | Copy |
| B | Brush | Ctrl+V | Paste a picture |
| H | Highlighter | Ctrl+S | Save |
| E | Eraser: removes a whole mark | Ctrl+Shift+S | Save as |
| L | Line | Ctrl+Z | Undo, also a crop |
| A | Arrow | Ctrl+Shift+Z | Redo |
| R | Rectangle | Ctrl+N | New screenshot |
| O | Ellipse | Ctrl+O | Open a picture |
| T | Text: Enter ends it | [ and ] | Smaller, larger |
| N | Number: 1, 2, 3… | Ctrl+0 | Whole picture |
| I | Color reader | Ctrl and wheel | Zoom |

Saved screenshots go in the folder Paint inside your Pictures. A picture you opened is never overwritten by
Save: the drawing goes next to it, as "… edited.png".

## Uninstall

```bash
./uninstall.sh
```

Each person who switched it on should run `krisppy-paint off` first; the script does that for you.

## Working on it

The program is `app/paint.py`, the Print Screen key is `app/keys.py`, the version is in `VERSION`. To try a
change without installing it: `python3 app/paint.py picture.png`.

## More for your Ubuntu

- [**Liquid Glass**](https://github.com/Itzkrisppy/Ubuntu-liquid-glass): a glass dock and top bar
- [**Services**](https://github.com/Itzkrisppy/Ubuntu-services): see what runs in the background, and fix it
