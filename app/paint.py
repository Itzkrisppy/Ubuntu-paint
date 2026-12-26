#!/usr/bin/python3
"""Paint: takes a picture of the screen, opens it, and lets you draw on it. Copy puts the result on the clipboard.

paint.py             a screenshot first, then the window
paint.py <picture>   opens that picture
"""
import copy, datetime, io, math, os, sys
import gi
gi.require_version("Gtk", "4.0"); gi.require_version("Adw", "1"); gi.require_version("Gsk", "4.0")
from gi.repository import Adw, Gdk, Gio, GLib, Graphene, Gsk, Gtk, Pango

APP_ID = "local.krisppy.Paint"
COLORS = ["#e5383b", "#f3722c", "#f9c74f", "#43aa8b", "#3a86ff", "#8338ec", "#111111", "#ffffff"]
FONT = "Ubuntu Sans"
# tool: (name, key, first size, icon drawn in a box of 24)
TOOLS = {
    "crop": ("Crop: keeps only what is in the box", "c", 1, "M7 2.5 L7 17 L21.5 17 M2.5 7 L17 7 L17 21.5"),
    "pen": ("Pen", "p", 6, "M4 20 L5.2 15.4 L16 4.6 Q17.2 3.4 18.4 4.6 L19.4 5.6 Q20.6 6.8 19.4 8 L8.6 18.8 Z M14 6.6 L17.4 10"),
    "brush": ("Brush", "b", 16, "M20.5 3.5 L11.5 13 M9.5 12.5 Q12.2 13 11.9 15.6 Q11 20 3.8 20 Q6 18.6 6.2 16 Q6.8 12.4 9.5 12.5"),
    "marker": ("Highlighter", "h", 34, "M9 13.5 L15.5 4.5 L20 8 L13.2 16.8 L9.4 17 Z M9.2 15.8 L6.6 18 M4 21 L19 21"),
    "eraser": ("Eraser: removes a whole mark", "e", 14, "M8 19 L4.4 15.4 Q3.2 14.2 4.4 13 L12.6 4.8 Q13.8 3.6 15 4.8 L19.4 9.2 Q20.6 10.4 19.4 11.6 L12 19 Z M8.6 8.8 L15.4 15.6 M12 19 L20 19"),
    "line": ("Line", "l", 6, "M5 19 L19 5"),
    "arrow": ("Arrow", "a", 8, "M5 19 L18.6 5.4 M9.5 5 L19 5 L19 14.5"),
    "rect": ("Rectangle", "r", 6, "M5.5 6 L18.5 6 Q20 6 20 7.5 L20 16.5 Q20 18 18.5 18 L5.5 18 Q4 18 4 16.5 L4 7.5 Q4 6 5.5 6 Z"),
    "ellipse": ("Ellipse", "o", 6, "M3.5 12 C3.5 8 7 5.5 12 5.5 C17 5.5 20.5 8 20.5 12 C20.5 16 17 18.5 12 18.5 C7 18.5 3.5 16 3.5 12 Z"),
    "text": ("Text", "t", 36, "M5 7.5 L5 5 L19 5 L19 7.5 M12 5 L12 19 M9 19 L15 19"),
    "number": ("Number: 1, 2, 3…", "n", 34, "M3.5 12 C3.5 7.3 7.3 3.5 12 3.5 C16.7 3.5 20.5 7.3 20.5 12 C20.5 16.7 16.7 20.5 12 20.5 C7.3 20.5 3.5 16.7 3.5 12 Z M10 9.5 L12.4 7.8 L12.4 16.2"),
    "reader": ("Color reader: writes the exact color", "i", 22, "M4 20 L4.8 16.6 L13 8.4 L15.6 11 L7.4 19.2 Z M11.4 6.8 L17.2 12.6 M14.4 8.2 L17 5.4 Q18.6 4 19.8 5.2 Q21 6.4 19.4 8 L16.2 10.4"),
}
MIN_WIDTH = 1080  # the tray has to fit
FREEHAND = ("pen", "brush", "marker")
CSS = """
window.floating { background: none; box-shadow: 0 0 0 10px transparent; outline: none; }
floating-sheet > dimming, dialog > dimming { background: none; }
floating-sheet > sheet { box-shadow: 0 0 0 1px alpha(currentColor, .15), 0 10px 40px rgba(0,0,0,.6); }
.board { border-radius: 14px; }
.head { background: alpha(@headerbar_bg_color, .97); border-radius: 18px; margin: 4px 16px 0 16px; box-shadow: 0 1px 2px rgba(0,0,0,.25), 0 8px 18px rgba(0,0,0,.3); }
.tray { color: @headerbar_fg_color; background: alpha(@headerbar_bg_color, .97); border-radius: 22px; padding: 7px 14px 7px 9px;
        box-shadow: 0 1px 2px rgba(0,0,0,.25), 0 4px 12px rgba(0,0,0,.35); }
.tool { min-width: 38px; min-height: 38px; padding: 0; border-radius: 14px; background: none; box-shadow: none; transition: 160ms ease-out; }
.tool:hover { background: alpha(currentColor, .08); }
.tool:checked { background: @accent_bg_color; color: @accent_fg_color; }
.color { min-width: 22px; min-height: 22px; padding: 0; border-radius: 99px; margin: 0 3px; border: 2px solid alpha(currentColor, .22);
         box-shadow: none; transition: 160ms ease-out; }
.color:hover { transform: scale(1.12); }
.color:checked { transform: scale(1.08); outline: 2px solid @accent_color; outline-offset: 2px; }
toastoverlay > toast { margin-bottom: 74px; }
.typing { background: none; box-shadow: none; border: none; outline: none; padding: 0; margin: 0; min-height: 0; min-width: 4px; }
""" + "\n".join(f".c{i} {{ background: {c}; }}" for i, c in enumerate(COLORS))


def rgba(text, alpha=1.0):
    c = Gdk.RGBA(); c.parse(text); c.alpha = alpha
    return c


def against(color):
    """Light or dark, whichever shows best on or around this color."""
    c = rgba(color)
    return "#111111" if .299 * c.red + .587 * c.green + .114 * c.blue > .6 else "#ffffff"


def rect(x, y, w, h):
    return Graphene.Rect().init(x, y, w, h)


def point(x, y):
    return Graphene.Point().init(x, y)


def round_stroke(width):
    s = Gsk.Stroke.new(max(width, .1)); s.set_line_cap(Gsk.LineCap.ROUND); s.set_line_join(Gsk.LineJoin.ROUND)
    return s


def smooth_path(pts):
    b = Gsk.PathBuilder.new(); b.move_to(*pts[0])
    if len(pts) == 1:
        b.line_to(pts[0][0] + .01, pts[0][1])
    for i in range(1, len(pts) - 1):
        (x, y), (nx, ny) = pts[i], pts[i + 1]
        b.quad_to(x, y, (x + nx) / 2, (y + ny) / 2)
    if len(pts) > 1:
        b.line_to(*pts[-1])
    return b.to_path()


def brush_path(pts, size, edge=0):
    """Like a real brush: thinner where the hand is fast, thin at both ends."""
    fine = [pts[0]]
    for a, b in zip(pts, pts[1:]):  # close together, so the width changes softly
        n = max(1, int(math.dist(a, b) / max(size / 5, 1.5)))
        fine += [(a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n) for i in range(1, n + 1)]
    for _ in range(3):
        fine = [fine[0]] + [tuple((p[k] + 2 * q[k] + r[k]) / 4 for k in (0, 1)) for p, q, r in zip(fine, fine[1:], fine[2:])] + fine[-1:]
    speed = [math.dist(a, b) for a, b in zip(pts, pts[1:])] or [0]
    n, widths, w = len(fine), [], None
    for i in range(n):
        s = speed[min(int(i / max(n, 1) * len(speed)), len(speed) - 1)]
        want = size * (1 - .55 * min(s / (size * 4), 1))
        w = want if w is None else w + (want - w) * .12
        ends = min(1, .35 + min(i, n - 1 - i) / 9) if n > 6 else 1
        widths.append(w * ends / 2 + edge)
    b = Gsk.PathBuilder.new()
    for i, (x, y) in enumerate(fine):
        b.add_circle(point(x, y), widths[i])
        if i:
            px, py = fine[i - 1]; d = math.dist((x, y), (px, py))
            if d > .01:
                nx, ny = -(y - py) / d, (x - px) / d; r0, r1 = widths[i - 1], widths[i]
                b.move_to(px - nx * r0, py - ny * r0); b.line_to(x - nx * r1, y - ny * r1)
                b.line_to(x + nx * r1, y + ny * r1); b.line_to(px + nx * r0, py + ny * r0); b.close()
    return b.to_path()


class Mark:
    """One thing that was drawn. A thin edge around it keeps it visible on any picture; only the highlighter has none."""

    def __init__(self, tool, color, size, pts, text=None, layout=None):
        self.box = None; self.number = int(text) if tool == "number" else 0
        rim, edge = rgba(against(color)), 1 + size * (.05 if tool in ("text", "number") else .12)
        self.reach = size / 2
        self.trail = list(pts)  # where the line runs, for the eraser
        snap = Gtk.Snapshot.new()
        if tool == "text":
            letters = Gsk.PathBuilder.new(); letters.add_layout(layout)
            snap.save(); snap.translate(point(*pts[0])); snap.append_stroke(letters.to_path(), round_stroke(edge * 2), rim)
            snap.append_layout(layout, rgba(color)); snap.restore()
            w, h = layout.get_pixel_size(); self.box = (pts[0][0], pts[0][1], w, h)
        elif tool == "number":
            (x, y), (ink, box) = pts[0], layout.get_pixel_extents()
            for grow, c in ((edge, rim), (0, rgba(color))):
                b = Gsk.PathBuilder.new(); b.add_circle(point(x, y), size / 2 + grow); snap.append_fill(b.to_path(), Gsk.FillRule.WINDING, c)
            snap.save(); snap.translate(point(x - box.x - box.width / 2, y - ink.y - ink.height / 2)); snap.append_layout(layout, rim); snap.restore()
        elif tool == "reader":  # a ring around the spot, and beside it a label with the color and its name
            (x, y), (lx, ly) = pts; w, h = layout.get_pixel_size(); pad = size * .35; self.box = (lx, ly, w + h + pad * 3, h + pad * 2)
            for width, c in ((size * .22, "#111111"), (size * .1, "#ffffff")):
                b = Gsk.PathBuilder.new(); b.add_circle(point(x, y), size * .32); snap.append_stroke(b.to_path(), Gsk.Stroke.new(width), rgba(c))
            for area, c in ((self.box, "#ffffff"), ((lx + 1, ly + 1, self.box[2] - 2, self.box[3] - 2), "#111111"),
                            ((lx + pad, ly + pad, h, h), "#ffffff"), ((lx + pad + 1, ly + pad + 1, h - 2, h - 2), text)):
                snap.append_color(rgba(c), rect(*area))
            snap.save(); snap.translate(point(lx + pad * 2 + h, ly + pad)); snap.append_layout(layout, rgba("#ffffff")); snap.restore()
        elif tool == "brush":
            snap.append_fill(brush_path(pts, size, edge), Gsk.FillRule.WINDING, rim)
            snap.append_fill(brush_path(pts, size), Gsk.FillRule.WINDING, rgba(color))
        elif tool in ("pen", "marker"):
            if tool == "pen": snap.append_stroke(smooth_path(pts), round_stroke(size + edge * 2), rim)
            snap.append_stroke(smooth_path(pts), round_stroke(size), rgba(color, .42 if tool == "marker" else 1))
        else:
            (x0, y0), (x1, y1) = pts[0], pts[-1]
            b = Gsk.PathBuilder.new(); tip = None
            if tool == "rect":
                self.trail = [(x0, y0), (x1, y0), (x1, y1), (x0, y1), (x0, y0)]
                b.add_rect(rect(min(x0, x1), min(y0, y1), abs(x1 - x0), abs(y1 - y0)))
            elif tool == "ellipse":
                k = .5523; cx, cy, rx, ry = (x0 + x1) / 2, (y0 + y1) / 2, abs(x1 - x0) / 2, abs(y1 - y0) / 2
                self.trail = [(cx + rx * math.cos(i * math.pi / 24), cy + ry * math.sin(i * math.pi / 24)) for i in range(49)]
                b.move_to(cx - rx, cy)
                b.cubic_to(cx - rx, cy - ry * k, cx - rx * k, cy - ry, cx, cy - ry); b.cubic_to(cx + rx * k, cy - ry, cx + rx, cy - ry * k, cx + rx, cy)
                b.cubic_to(cx + rx, cy + ry * k, cx + rx * k, cy + ry, cx, cy + ry); b.cubic_to(cx - rx * k, cy + ry, cx - rx, cy + ry * k, cx - rx, cy); b.close()
            else:
                long = math.dist((x0, y0), (x1, y1)); ex, ey = x1, y1
                if tool == "arrow" and long > 1:
                    ux, uy = (x1 - x0) / long, (y1 - y0) / long; head = min(size * 3.2 + 8, long)
                    ex, ey = x1 - ux * head * .7, y1 - uy * head * .7  # the shaft ends inside the head
                    h = Gsk.PathBuilder.new(); h.move_to(x1, y1)
                    for side in (1, -1):
                        h.line_to(x1 - ux * head - uy * head * .5 * side, y1 - uy * head + ux * head * .5 * side)
                    h.close(); tip = h.to_path()
                b.move_to(x0, y0); b.line_to(ex + .01, ey)
            line = b.to_path()
            for grow, c in ((edge * 2, rim), (0, rgba(color))):  # the whole edge first, so none of it lies on the mark
                snap.append_stroke(line, round_stroke(size + grow), c)
                if tip: snap.append_fill(tip, Gsk.FillRule.WINDING, c); snap.append_stroke(tip, round_stroke(size * .3 + grow), c)
        self.node = snap.to_node()

    def moved(self, dx, dy):
        m = copy.copy(self); m.trail = [(x + dx, y + dy) for x, y in self.trail]
        if self.box: m.box = (self.box[0] + dx, self.box[1] + dy, *self.box[2:])
        snap = Gtk.Snapshot.new(); snap.translate(point(dx, dy)); snap.append_node(self.node); m.node = snap.to_node()
        return m

    def touches(self, x, y, near):
        if self.box:
            bx, by, w, h = self.box
            return bx - near <= x <= bx + w + near and by - near <= y <= by + h + near
        for (ax, ay), (bx, by) in zip(self.trail, self.trail[1:] or self.trail):
            dx, dy = bx - ax, by - ay; t = max(0, min(1, ((x - ax) * dx + (y - ay) * dy) / (dx * dx + dy * dy or 1)))
            if math.hypot(x - ax - t * dx, y - ay - t * dy) <= self.reach + near:
                return True
        return False


class Picture:
    """What is on the board at one moment. Undo goes back to an earlier one."""

    def __init__(self, texture, marks=(), source=None):
        self.texture, self.marks, self.source = texture, tuple(marks), source
        self.w, self.h = texture.get_width(), texture.get_height(); self.read = None

    def pixels(self):
        """The bare picture, without the marks: its bytes, and how many there are in a row."""
        d = Gdk.TextureDownloader.new(self.texture); d.set_format(Gdk.MemoryFormat.R8G8B8A8)
        return d.download_bytes()

    def color_at(self, x, y):
        if not self.read: self.read = self.pixels()
        data, row = self.read; i = min(max(int(y), 0), self.h - 1) * row + min(max(int(x), 0), self.w - 1) * 4
        return "#%02x%02x%02x" % tuple(data.get_data()[i:i + 3])

    def cropped(self, x, y, w, h):
        data, row = self.pixels(); start = y * row + x * 4
        t = Gdk.MemoryTexture.new(w, h, Gdk.MemoryFormat.R8G8B8A8, GLib.Bytes.new(data.get_data()[start:start + (h - 1) * row + w * 4]), row)
        marks = [m.moved(-x, -y) for m in self.marks if m.node and m.node.get_bounds().intersection(rect(x, y, w, h))[0]]
        return Picture(t, marks, self.source)

    def draw(self, snap, scale=1.0):
        smaller = Gsk.ScalingFilter.TRILINEAR if scale < 1 else Gsk.ScalingFilter.NEAREST if scale >= 3 else Gsk.ScalingFilter.LINEAR
        snap.append_scaled_texture(self.texture, smaller, rect(0, 0, self.w, self.h))
        for m in self.marks:
            if m.node:
                snap.append_node(m.node)


def blank(w=1280, h=800):
    return Gdk.MemoryTexture.new(w, h, Gdk.MemoryFormat.R8G8B8, GLib.Bytes.new(b"\xff" * (w * h * 3)), w * 3)


def read_picture(path):
    from PIL import Image, ImageOps
    with Image.open(path) as im:  # also turns photos the way the camera was held
        im = ImageOps.exif_transpose(im).convert("RGBA")
        return Gdk.MemoryTexture.new(im.width, im.height, Gdk.MemoryFormat.R8G8B8A8, GLib.Bytes.new(im.tobytes()), im.width * 4)


class Icon(Gtk.Widget):
    def __init__(self, path):
        super().__init__(width_request=22, height_request=22, halign=Gtk.Align.CENTER, valign=Gtk.Align.CENTER)
        self.path = Gsk.Path.parse(path)

    def do_snapshot(self, snap):
        k = min(self.get_width(), self.get_height()) / 24
        snap.scale(k, k); snap.append_stroke(self.path, round_stroke(1.9), self.get_color())


class Board(Gtk.Widget):
    """The picture, and everything the mouse does on it."""
    EDGE, HEAD, FOOT = 16, 64, 78  # beside the picture; for the bar above it; for the tray below it

    def __init__(self, win):
        super().__init__(hexpand=True, vexpand=True, focusable=True)
        self.win = win; self.live = None; self.pts = []; self.mouse = None; self.zoom = None; self.pan = (0, 0); self.gone = None
        self.set_overflow(Gtk.Overflow.HIDDEN)
        self.cursor = None
        drag = Gtk.GestureDrag(button=1)
        drag.connect("drag-begin", self.begin); drag.connect("drag-update", self.update); drag.connect("drag-end", self.end); drag.connect("cancel", self.cancel)
        self.add_controller(drag)
        hand = Gtk.GestureDrag(button=2)
        hand.connect("drag-begin", lambda *_: setattr(self, "pan0", self.pan))
        hand.connect("drag-update", lambda g, dx, dy: self.move(self.pan0[0] + dx, self.pan0[1] + dy))
        self.add_controller(hand)
        move = Gtk.EventControllerMotion()
        move.connect("motion", lambda c, x, y: self.point_at((x, y))); move.connect("leave", lambda c: self.point_at(None))
        self.add_controller(move)
        wheel = Gtk.EventControllerScroll(flags=Gtk.EventControllerScrollFlags.BOTH_AXES)
        wheel.connect("scroll", self.wheel); self.add_controller(wheel)

    # where the picture is
    def view(self):
        p = self.win.now; W, H = self.get_width(), self.get_height()
        fit = min((W - 2 * self.EDGE) / p.w, (H - self.HEAD - self.FOOT) / p.h, 1)
        k = max(self.zoom or fit, .02)
        return k, (W - p.w * k) / 2 + self.pan[0], (H - self.FOOT + self.HEAD - p.h * k) / 2 + self.pan[1]

    def to_picture(self, x, y):
        k, ox, oy = self.view()
        return (x - ox) / k, (y - oy) / k

    def move(self, x, y):
        self.pan = (x, y); self.queue_draw()

    def fit(self):
        self.zoom = None; self.move(0, 0)

    def zoom_by(self, f, at=None):
        k, ox, oy = self.view(); x, y = at or (self.get_width() / 2, self.get_height() / 2)
        px, py = (x - ox) / k, (y - oy) / k
        self.zoom = min(max(k * f, .05), 16)
        k, ox, oy = self.view()
        self.move(self.pan[0] + x - (ox + px * k), self.pan[1] + y - (oy + py * k))

    def wheel(self, c, dx, dy):
        self.win.finish_text()
        if c.get_current_event_state() & Gdk.ModifierType.CONTROL_MASK:
            self.zoom_by(1.12 ** -dy, self.mouse)
        elif self.zoom:
            self.move(self.pan[0] - dx * 50, self.pan[1] - dy * 50)
        return True

    def point_at(self, at):
        self.mouse = at; self.queue_draw()
        x, y = self.to_picture(*at) if at else (-1, -1)
        want = ("text" if self.win.tool == "text" else "crosshair") if 0 <= x <= self.win.now.w and 0 <= y <= self.win.now.h else "default"
        if want != self.cursor:
            self.cursor = want; self.set_cursor_from_name(want)

    # drawing
    def begin(self, g, x, y):
        w = self.win
        if w.finish_text():  # a click beside the text only ends it
            g.set_state(Gtk.EventSequenceState.DENIED); return
        self.grab_focus(); self.start = (x, y); self.pts = [self.to_picture(x, y)]
        near = 12 / self.view()[0]
        if not (-near <= self.pts[0][0] <= w.now.w + near and -near <= self.pts[0][1] <= w.now.h + near):  # beside the picture: moves the window
            g.set_state(Gtk.EventSequenceState.DENIED); self.pts = []
            to = self.translate_coordinates(w, x, y) or (x, y); dx, dy = w.get_surface_transform()
            w.get_surface().begin_move(g.get_device(), 1, to[0] + dx, to[1] + dy, g.get_current_event_time()); return
        if w.tool == "text":
            at = self.pts[0]; g.set_state(Gtk.EventSequenceState.DENIED); w.begin_text(x, y, at)  # denying also clears the points
        elif w.tool == "eraser":
            self.gone = list(w.now.marks); self.erase(*self.pts[0])
        else:
            self.sketch()

    def update(self, g, dx, dy):
        if not self.pts:
            return
        x, y = self.to_picture(self.start[0] + dx, self.start[1] + dy); tool = self.win.tool
        self.mouse = (self.start[0] + dx, self.start[1] + dy)
        if g.get_current_event_state() & Gdk.ModifierType.SHIFT_MASK and tool not in ("eraser", "number", "reader"):
            (x0, y0) = self.pts[0]; ax, ay = x - x0, y - y0
            if tool in ("rect", "ellipse", "crop"):
                s = max(abs(ax), abs(ay)); x, y = x0 + math.copysign(s, ax), y0 + math.copysign(s, ay)
            else:  # straight, in steps of 15 degrees
                a = round(math.atan2(ay, ax) / (math.pi / 12)) * math.pi / 12; r = math.hypot(ax, ay)
                x, y = x0 + r * math.cos(a), y0 + r * math.sin(a); self.pts = self.pts[:1]
        if tool == "eraser":
            lx, ly = self.pts[-1]; n = max(1, int(math.dist((x, y), (lx, ly)) / 4))
            for i in range(1, n + 1):
                self.erase(lx + (x - lx) * i / n, ly + (y - ly) * i / n)
            self.pts = [(x, y)]
        elif tool in ("number", "reader"):  # can still be moved until the button is let go
            self.pts = [(x, y)]; self.sketch()
        elif tool in FREEHAND:
            if math.dist((x, y), self.pts[-1]) * self.view()[0] >= 1.5:
                self.pts.append((x, y)); self.sketch()
        else:
            self.pts = [self.pts[0], (x, y)]; self.sketch()
        self.queue_draw()

    def sketch(self):
        w = self.win
        if w.tool in ("number", "reader"):
            self.live = w.next_number(self.pts[0]) if w.tool == "number" else w.read_color(self.pts[0])
        elif w.tool != "crop" and (w.tool in FREEHAND or len(self.pts) > 1):
            self.live = Mark(w.tool, w.color, w.size, self.pts)
        self.queue_draw()

    def crop_box(self):
        """The box being dragged, in whole dots and inside the picture: x, y, width, height."""
        if self.win.tool != "crop" or len(self.pts) < 2:
            return None
        p = self.win.now; (x0, y0), (x1, y1) = self.pts
        x0, x1 = (min(max(v, 0), p.w) for v in sorted((x0, x1))); y0, y1 = (min(max(v, 0), p.h) for v in sorted((y0, y1)))
        x, y = math.floor(x0), math.floor(y0)
        return x, y, math.ceil(x1) - x, math.ceil(y1) - y

    def erase(self, x, y):
        left = [m for m in self.gone if not m.touches(x, y, self.win.size / 2)]
        if len(left) != len(self.gone):
            self.gone = left; self.queue_draw()

    def end(self, *_):
        p = self.win.now; box = self.crop_box()
        if box:
            self.cancel()
            if min(box[2:]) * self.view()[0] >= 8: self.win.crop(box)  # smaller was only a click
            return
        if self.gone is not None:
            if len(self.gone) != len(p.marks):
                self.win.push(Picture(p.texture, self.gone, p.source))
        elif self.live:
            self.win.push(Picture(p.texture, p.marks + (self.live,), p.source))
        self.cancel()

    def cancel(self, *_):
        self.pts = []; self.live = self.gone = None; self.queue_draw()

    def do_snapshot(self, snap):
        if not self.win.now:
            return
        k, ox, oy = self.view(); p = self.win.now
        snap.save(); snap.translate(point(ox, oy))
        edge = Gsk.RoundedRect(); edge.init_from_rect(rect(0, 0, p.w * k, p.h * k), 0 if self.zoom else 12)
        snap.append_outset_shadow(edge, rgba("#000", .4), 0, 4, 0, 16)
        snap.push_rounded_clip(edge); snap.scale(k, k)
        (Picture(p.texture, self.gone, p.source) if self.gone is not None else p).draw(snap, k)
        if self.live and self.live.node:
            snap.append_node(self.live.node)
        box = self.crop_box()
        if box:  # what will go is dark
            b = Gsk.PathBuilder.new(); b.add_rect(rect(0, 0, p.w, p.h)); b.add_rect(rect(*box)); snap.append_fill(b.to_path(), Gsk.FillRule.EVEN_ODD, rgba("#000", .6))
            b = Gsk.PathBuilder.new(); b.add_rect(rect(*box)); snap.append_stroke(b.to_path(), Gsk.Stroke.new(1.5 / k), rgba("#fff"))
        snap.pop(); snap.restore()
        if self.mouse and self.win.tool in FREEHAND + ("eraser",):  # how big the brush is
            r = max(self.win.size * k / 2, 2)
            for grow, color in ((1, rgba("#000", .55)), (0, rgba("#fff", .9))):
                b = Gsk.PathBuilder.new(); b.add_circle(point(*self.mouse), r + grow)
                snap.append_stroke(b.to_path(), Gsk.Stroke.new(1), color)


class Window(Adw.ApplicationWindow):
    def __init__(self, app):
        super().__init__(application=app, title="Paint", width_request=MIN_WIDTH, height_request=480)
        self.history, self.at, self.clean = [], -1, None
        self.tool, self.color, self.before = "pen", COLORS[0], "pen"
        self.sizes = {t: v[2] for t, v in TOOLS.items()}
        self.entry = None; self.saved = {}; self.asked = False
        self.board = Board(self)
        self.over = Gtk.Overlay(child=self.board, css_classes=["board"]); self.over.add_overlay(self.tray())
        self.toasts = Adw.ToastOverlay(child=self.over)
        bar = self.header(); bar.add_css_class("head"); bar.set_valign(Gtk.Align.START); self.over.add_overlay(bar)
        self.set_content(self.toasts); self.remove_css_class("background"); self.add_css_class("floating")
        keys = Gtk.EventControllerKey(); keys.connect("key-pressed", self.key); self.add_controller(keys)
        drop = Gtk.DropTarget.new(Gdk.FileList, Gdk.DragAction.COPY)
        drop.connect("drop", lambda t, files, x, y: self.open_path(files.get_files()[0].get_path())); self.add_controller(drop)
        self.connect("close-request", self.closing)

    @property
    def now(self):
        return self.history[self.at] if self.history else None

    @property
    def size(self):
        """In dots of the picture. On a large picture the same setting draws thicker, or it could hardly be seen."""
        return self.sizes[self.tool] * (max(1, max(self.now.w, self.now.h) / 1280) if self.now else 1)

    # what is on the window
    def button(self, icon, tip, do, label=None, **more):
        b = Gtk.Button(tooltip_text=tip, focus_on_click=False, **more)
        b.set_child(Adw.ButtonContent(icon_name=icon, label=label)) if label else b.set_icon_name(icon)
        b.connect("clicked", lambda *_: do()); return b

    def header(self):
        bar = Adw.HeaderBar(); self.name = Adw.WindowTitle(title="Paint"); bar.set_title_widget(self.name)
        for b in (self.button("camera-photo-symbolic", "Take a new screenshot (Ctrl+N)", self.shoot, "Screenshot"),
                  self.button("document-open-symbolic", "Open a picture (Ctrl+O)", self.choose, "Open"),
                  self.button("edit-paste-symbolic", "Paste a copied picture (Ctrl+V)", self.paste, "Paste")):
            bar.pack_start(b)
        bar.pack_end(self.button("edit-copy-symbolic", "Copy the picture (Ctrl+C). Enter copies and closes", self.copy, "Copy", css_classes=["suggested-action"]))
        menu = Gio.Menu(); menu.append("Save as…", "win.save-as"); menu.append("Empty page", "win.empty")
        for name, do in (("save-as", self.save_as), ("empty", lambda: self.show_picture(blank(), None))):
            a = Gio.SimpleAction.new(name, None); a.connect("activate", lambda *_, do=do: do()); self.add_action(a)
        save = Adw.SplitButton(label="Save", menu_model=menu, tooltip_text="Save the picture (Ctrl+S)"); save.connect("clicked", lambda *_: self.save()); bar.pack_end(save)
        self.redo_b = self.button("edit-redo-symbolic", "Again (Ctrl+Shift+Z)", lambda: self.step(1)); bar.pack_end(self.redo_b)
        self.undo_b = self.button("edit-undo-symbolic", "Undo (Ctrl+Z)", lambda: self.step(-1)); bar.pack_end(self.undo_b)
        return bar

    def tray(self):
        box = Gtk.Box(spacing=2, css_classes=["tray"], halign=Gtk.Align.CENTER, valign=Gtk.Align.END, margin_bottom=16)
        self.tool_b, first = {}, None
        for i, (t, (name, key, _, icon)) in enumerate(TOOLS.items()):
            if i in (1, 5, 9):
                box.append(Gtk.Separator(margin_start=6, margin_end=6, margin_top=8, margin_bottom=8))
            b = Gtk.ToggleButton(child=Icon(icon), tooltip_text=f"{name} ({key.upper()})", css_classes=["tool"], group=first, valign=Gtk.Align.CENTER, focus_on_click=False)
            first = first or b; b.connect("toggled", lambda b, t=t: b.get_active() and self.pick(t)); self.tool_b[t] = b; box.append(b)
        box.append(Gtk.Separator(margin_start=6, margin_end=8, margin_top=8, margin_bottom=8))
        self.color_b, first = [], None
        for i, c in enumerate(COLORS):
            b = Gtk.ToggleButton(css_classes=["color", f"c{i}"], group=first, valign=Gtk.Align.CENTER, focus_on_click=False)
            first = first or b; b.connect("toggled", lambda b, c=c: b.get_active() and self.paint_with(c)); self.color_b.append(b); box.append(b)
        self.own = Gtk.ColorDialogButton(dialog=Gtk.ColorDialog(with_alpha=False), tooltip_text="Your own color", valign=Gtk.Align.CENTER, margin_start=6, rgba=rgba(COLORS[0]))
        self.own.connect("notify::rgba", self.own_color); box.append(self.own)
        box.append(Gtk.Separator(margin_start=8, margin_end=4, margin_top=8, margin_bottom=8))
        self.slider = Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL, 1, 120, 1)
        self.slider.set_size_request(120, -1); self.slider.set_draw_value(False); self.slider.set_tooltip_text("Size ([ and ])"); self.slider.set_focus_on_click(False)
        self.number = Gtk.Label(width_chars=3, xalign=1, css_classes=["numeric", "dim-label"])
        self.slider.connect("value-changed", self.resize_tool); box.append(self.slider); box.append(self.number)
        self.color_b[0].set_active(True); self.tool_b["pen"].set_active(True)
        return box

    def pick(self, tool):
        self.finish_text()
        if tool == "crop" and self.tool != "crop": self.before = self.tool
        self.tool = tool; self.slider.set_sensitive(tool != "crop"); self.slider.set_value(self.sizes[tool]); self.number.set_text(str(self.sizes[tool]))
        self.board.queue_draw()

    def paint_with(self, color):
        self.color = color; self.restyle_text()

    def own_color(self, b, _):
        c = b.get_rgba(); self.color = "#%02x%02x%02x" % tuple(round(v * 255) for v in (c.red, c.green, c.blue))
        for x in self.color_b:
            x.set_active(False)
        self.restyle_text()
        if not self.entry: self.board.grab_focus()  # so Enter is not for the button

    def resize_tool(self, s):
        self.sizes[self.tool] = int(s.get_value()); self.number.set_text(str(self.sizes[self.tool])); self.restyle_text(); self.board.queue_draw()

    # marks that need more than the mouse
    def layout(self, text, size):
        lay = self.board.create_pango_layout(text); lay.set_font_description(self.font(size)); return lay

    def next_number(self, at):
        n = str(1 + max((m.number for m in self.now.marks), default=0))
        return Mark("number", self.color, self.size, [at], n, self.layout(n, self.size * (.68 if len(n) == 1 else .54)))

    def read_color(self, at):
        p, size = self.now, self.size; name = p.color_at(*at); lay = self.layout(name, size); w, h = lay.get_pixel_size()
        w, h, away = w + h + size * 1.05, h + size * .7, size * .7  # the label: right below the spot, or on the side with room
        x = at[0] + away if at[0] + away + w <= p.w else at[0] - away - w
        y = at[1] + away if at[1] + away + h <= p.h else at[1] - away - h
        return Mark("reader", self.color, size, [at, (max(x, 0), max(y, 0))], name, lay)

    def crop(self, box):
        self.board.fit(); self.push(self.now.cropped(*box)); self.tool_b[self.before].set_active(True)

    # pictures, undo
    def push(self, picture):
        self.history = self.history[:self.at + 1] + [picture]; self.at += 1; self.changed()

    def step(self, by):
        self.finish_text()
        if 0 <= self.at + by < len(self.history):
            self.at += by; self.board.cancel(); self.changed()

    def changed(self):
        p = self.now; self.undo_b.set_sensitive(self.at > 0); self.redo_b.set_sensitive(self.at < len(self.history) - 1)
        self.name.set_title(os.path.basename(p.source) if p.source else "Paint"); self.name.set_subtitle(f"{p.w} × {p.h}"); self.board.queue_draw()

    def show_picture(self, texture, source):
        self.finish_text(); self.board.fit(); self.push(Picture(texture, (), source)); self.board.grab_focus()
        if self.at == 0:
            self.clean = self.now; b = self.board  # the window as wide as the picture, so the bar and the picture line up
            m = Gdk.Display.get_default().get_monitors().get_item(0).get_geometry(); w, h = self.now.w, self.now.h
            k = min(m.width * .74 / w, (m.height * .84 - b.HEAD - b.FOOT) / h, 1)
            self.set_default_size(max(MIN_WIDTH, int(w * k) + 2 * b.EDGE), max(480, int(h * k) + b.HEAD + b.FOOT))
        return True

    def open_path(self, path):
        try:
            return self.show_picture(read_picture(path), path)
        except Exception:  # whatever is wrong with the file, the program stays open
            self.say(f"Can't open {os.path.basename(path or 'that')}"); return False

    def choose(self):
        only = Gtk.FileFilter(name="Pictures"); only.add_mime_type("image/*"); kinds = Gio.ListStore.new(Gtk.FileFilter); kinds.append(only)
        d = Gtk.FileDialog(title="Open a picture", filters=kinds)
        src = self.now and self.now.source; d.set_initial_folder(Gio.File.new_for_path(os.path.dirname(src) if src else pictures()))
        def done(d, r):
            try: f = d.open_finish(r)
            except GLib.Error: return
            self.open_path(f.get_path())
        d.open(self, None, done)

    def paste(self, quiet=False, otherwise=None):
        def done(clip, r):
            try: t = clip.read_texture_finish(r)
            except GLib.Error: t = None
            if t: self.show_picture(t, None)
            elif otherwise: otherwise()
            elif not quiet: self.say("There is no picture to paste")
        self.get_clipboard().read_texture_async(None, done)

    def shoot(self):
        self.finish_text(); self.set_visible(False)
        def done(path, answer):
            self.present()
            if path: self.take(path)
            else: self.refused(answer)
        GLib.timeout_add(350, lambda: screenshot(self.get_application(), done) and False)  # until the window has faded out

    def refused(self, answer):
        """The question whether Paint may do this only comes up over a window. So the first time it is asked from here."""
        if answer != 2 or self.asked:
            return self.say("No screenshot: Ubuntu did not allow it. Open or paste a picture instead")
        self.asked = True
        def done(path, answer):
            if path: forget(path); self.shoot()  # allowed, now without this window in the picture
            else: self.refused(answer)
        def ask():
            if self.is_active(): screenshot(self.get_application(), done)
            return not self.is_active()  # again until the window is in front
        GLib.timeout_add(400, ask)

    def take(self, path):
        try: self.show_picture(read_picture(path), None)
        finally: forget(path)

    def finished(self):
        """The picture with everything on it, as large as it is."""
        self.finish_text(); snap = Gtk.Snapshot.new(); self.now.draw(snap)
        return self.get_renderer().render_texture(snap.to_node(), rect(0, 0, self.now.w, self.now.h))

    def copy(self):
        png = self.finished().save_to_png_bytes(); self.get_clipboard().set_content(Gdk.ContentProvider.new_for_bytes("image/png", png)); self.clean = self.now
        folder = os.path.join(pictures(), "Paint"); tmp = os.path.join(folder, ".latest.part")
        try:  # the last copied picture is also a file, always under the same name
            os.makedirs(folder, exist_ok=True)
            with open(tmp, "wb") as f: f.write(png.get_data())
            os.replace(tmp, os.path.join(folder, "latest.png"))
        except OSError as e:
            self.say(f"Copied, but latest.png was not saved: {e.strerror}"); return False
        self.say("Copied. Paste it anywhere with Ctrl+V"); return True

    def copy_and_close(self):
        if self.copy(): self.leave()

    def save(self):
        self.finish_text(); self.board.grab_focus(); src = self.now.source
        if src not in self.saved:
            if src:  # never over the original
                base = os.path.splitext(src)[0] + " edited"
            else:
                os.makedirs(os.path.join(pictures(), "Paint"), exist_ok=True)
                base = os.path.join(pictures(), "Paint", datetime.datetime.now().strftime("Paint %Y-%m-%d %H-%M-%S"))
            path, n = base + ".png", 2
            while os.path.exists(path):
                path, n = f"{base} {n}.png", n + 1
        else:
            path = self.saved[src]
        if self.write(path): self.saved[src] = path

    def save_as(self):
        self.finish_text(); src = self.now.source; d = Gtk.FileDialog(title="Save as")
        d.set_initial_folder(Gio.File.new_for_path(os.path.dirname(src) if src else pictures())); d.set_initial_name((os.path.splitext(os.path.basename(src))[0] if src else "Paint") + ".png")
        def done(d, r):
            try: path = d.save_finish(r).get_path()
            except GLib.Error: return
            if not os.path.splitext(path)[1]:
                path += ".png"
                if os.path.exists(path): return self.say("That name is taken")
            if self.write(path): self.saved[src] = path
        d.save(self, None, done)

    def write(self, path):
        from PIL import Image
        tmp = path + ".part"
        try:
            im = Image.open(io.BytesIO(self.finished().save_to_png_bytes().get_data())); kind = Image.registered_extensions().get(os.path.splitext(path)[1].lower(), "PNG")
            with open(tmp, "wb") as f:
                (im.convert("RGB") if kind == "JPEG" else im).save(f, kind, **({"quality": 93} if kind in ("JPEG", "WEBP") else {}))
            os.replace(tmp, path)  # a full disk can't leave half a picture
        except Exception as e:
            if os.path.exists(tmp): os.remove(tmp)
            self.say(f"Not saved: {e}"); return False
        self.clean = self.now; t = Adw.Toast(title=GLib.markup_escape_text("Saved as " + path.replace(os.path.expanduser("~"), "~")), button_label="Show")
        t.connect("button-clicked", lambda *_: Gtk.FileLauncher.new(Gio.File.new_for_path(path)).open_containing_folder(self, None, None)); self.toasts.add_toast(t); return True

    def say(self, text):
        self.toasts.add_toast(Adw.Toast(title=GLib.markup_escape_text(text), timeout=3))

    # text is typed right on the picture
    def begin_text(self, x, y, at):
        self.entry = Gtk.Text(css_classes=["typing"], halign=Gtk.Align.START, valign=Gtk.Align.START, margin_start=max(int(x), 0))
        self.text_at, self.text_y = at, y; self.entry.connect("activate", lambda *_: self.finish_text()); self.entry.connect("changed", lambda *_: self.restyle_text())
        keys = Gtk.EventControllerKey(); keys.connect("key-pressed", lambda c, k, *_: k == Gdk.KEY_Escape and (self.finish_text(False) or True)); self.entry.add_controller(keys)
        self.over.add_overlay(self.entry); self.restyle_text(); self.entry.grab_focus()

    def font(self, size):
        f = Pango.FontDescription(); f.set_family(FONT); f.set_weight(Pango.Weight.BOLD); f.set_absolute_size(size * Pango.SCALE); return f

    def text_top(self):
        """The click is at the middle of the line."""
        return self.size * .62

    def restyle_text(self):
        if not getattr(self, "entry", None):
            return
        k = self.board.view()[0]; c = rgba(self.color); a = Pango.AttrList()
        a.insert(Pango.attr_font_desc_new(self.font(self.size * k))); a.insert(Pango.attr_foreground_new(*(int(v * 65535) for v in (c.red, c.green, c.blue))))
        lay = self.board.create_pango_layout(self.entry.get_text()); lay.set_font_description(self.font(self.size * k)); self.entry.set_size_request(lay.get_pixel_size()[0] + 12, -1)  # grows while typing
        self.entry.set_attributes(a); self.entry.set_margin_top(max(int(self.text_y - self.text_top() * k), 0))

    def finish_text(self, keep=True):
        e, self.entry = getattr(self, "entry", None), None
        if not e:
            return False
        text = e.get_text().strip(); self.over.remove_overlay(e); self.board.grab_focus()
        if keep and text:
            lay = self.board.create_pango_layout(text); lay.set_font_description(self.font(self.size)); p = self.now
            m = Mark("text", self.color, self.size, [(self.text_at[0], self.text_at[1] - self.text_top())], layout=lay)
            self.push(Picture(p.texture, p.marks + (m,), p.source))
        return True

    def key(self, c, key, code, state):
        name = (Gdk.keyval_name(key) or "").lower(); ctrl = state & Gdk.ModifierType.CONTROL_MASK; shift = state & Gdk.ModifierType.SHIFT_MASK
        if ctrl:
            do = {"z": lambda: self.step(1 if shift else -1), "y": lambda: self.step(1), "c": self.copy, "v": self.paste, "s": self.save_as if shift else self.save,
                  "o": self.choose, "n": self.shoot, "0": self.board.fit, "plus": lambda: self.board.zoom_by(1.25), "equal": lambda: self.board.zoom_by(1.25),
                  "minus": lambda: self.board.zoom_by(.8), "w": self.close, "q": self.close}.get(name)
            if do: do()
            return bool(do)
        if self.entry or state & Gdk.ModifierType.ALT_MASK:
            return False
        if name in ("return", "kp_enter"):
            self.copy_and_close(); return True
        for t, v in TOOLS.items():
            if name == v[1]: self.tool_b[t].set_active(True); return True
        if name in ("bracketleft", "bracketright"):
            self.slider.set_value(self.sizes[self.tool] + (1 if name == "bracketright" else -1) * max(1, self.sizes[self.tool] // 10)); return True
        return False

    def leave(self):
        """A copied picture is gone when its program ends. So Paint stays, unseen, until something else is copied."""
        clip, app = self.get_clipboard(), self.get_application()
        if clip.is_local():
            app.hold(); sub = []
            def changed(*_):
                if sub and not clip.is_local(): clip.disconnect(sub.pop()); app.release()
            sub.append(clip.connect("changed", changed))
        self.history = []; self.destroy()

    def closing(self, *_):
        self.finish_text()
        if self.now is self.clean or not self.now or not any(p.marks for p in self.history):
            self.leave(); return True
        ask = Adw.AlertDialog(heading="Keep your drawing?", body="It has not been saved or copied yet.")
        ask.add_response("back", "Go back"); ask.add_response("drop", "Don't save"); ask.add_response("save", "Save")
        ask.set_response_appearance("drop", Adw.ResponseAppearance.DESTRUCTIVE); ask.set_response_appearance("save", Adw.ResponseAppearance.SUGGESTED)
        ask.set_default_response("save"); ask.set_close_response("back")
        def done(_, r):
            if r == "save": self.save()
            if r == "drop" or r == "save" and self.now is self.clean: self.clean = self.now; self.leave()
        ask.connect("response", done); ask.present(self); return True


def pictures():
    return GLib.get_user_special_dir(GLib.UserDirectory.DIRECTORY_PICTURES) or os.path.expanduser("~")


PORTAL = ("org.freedesktop.portal.Desktop", "/org/freedesktop/portal/desktop")
_line = None


def portal():
    """A line of our own to the desktop. On it the first word is who we are: then Ubuntu asks once whether Paint may take screenshots, and remembers it."""
    global _line
    if not _line:
        flags = Gio.DBusConnectionFlags
        _line = Gio.DBusConnection.new_for_address_sync(Gio.dbus_address_get_for_bus_sync(Gio.BusType.SESSION), flags.AUTHENTICATION_CLIENT | flags.MESSAGE_BUS_CONNECTION)
        _line.set_exit_on_close(False)
        try:
            _line.call_sync(*PORTAL, "org.freedesktop.host.portal.Registry", "Register", GLib.Variant("(sa{sv})", (APP_ID, {})), None, 0, 3000, None)
        except GLib.Error as e:
            print("register:", e.message, file=sys.stderr)
    return _line


def screenshot(app, done):
    """Asks the desktop for a picture of the screen. done(path, answer): answer 0 is yes, 1 the user's no, 2 it could not be done."""
    bus = portal(); token = f"paint{os.getpid()}_{GLib.get_monotonic_time()}"
    where = "/org/freedesktop/portal/desktop/request/" + bus.get_unique_name()[1:].replace(".", "_") + "/" + token; sub = []
    app.hold()
    def finish(path, answer):
        if sub:
            bus.signal_unsubscribe(sub.pop()); done(path, answer); app.release()
    def answered(_c, _s, _p, _i, _n, args):
        code, res = args.unpack(); path = Gio.File.new_for_uri(res["uri"]).get_path() if code == 0 and "uri" in res else None
        finish(path, code if path else code or 2)
    sub.append(bus.signal_subscribe(PORTAL[0], "org.freedesktop.portal.Request", "Response", where, None, Gio.DBusSignalFlags.NONE, answered))
    def called(b, r):
        try: b.call_finish(r)
        except GLib.Error as e: print("screenshot:", e.message, file=sys.stderr); finish(None, 2)
    bus.call(*PORTAL, "org.freedesktop.portal.Screenshot", "Screenshot",
             GLib.Variant("(sa{sv})", ("", {"handle_token": GLib.Variant("s", token), "interactive": GLib.Variant("b", False)})), None, 0, -1, None, called)


def forget(path):
    """The desktop leaves its screenshot as a file. It is on the board now, so that one file can go."""
    try: os.remove(path)
    except OSError: pass


class Paint(Adw.Application):
    def __init__(self):
        super().__init__(application_id=APP_ID, flags=Gio.ApplicationFlags.HANDLES_OPEN | Gio.ApplicationFlags.NON_UNIQUE)

    def do_startup(self):
        Adw.Application.do_startup(self)
        css = Gtk.CssProvider(); css.load_from_string(CSS)
        Gtk.StyleContext.add_provider_for_display(Gdk.Display.get_default(), css, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)

    def do_activate(self):
        def done(path, answer):  # only now the window, so it is not in the picture
            w = Window(self)
            if path: w.take(path)
            else: w.show_picture(blank(), None)
            w.present()
            if not path: w.refused(answer)
        screenshot(self, done)

    def do_open(self, files, n, hint):
        for f in files:
            w = Window(self)
            if not w.open_path(f.get_path()): w.show_picture(blank(), None)
            w.present()


if __name__ == "__main__":
    sys.exit(Paint().run(sys.argv))
