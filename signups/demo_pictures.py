"""Simple drawn pictures for the sample sessions: flat shapes, soft colours, no text.

No photos are shipped: none could be licensed, and drawings make clear these are samples.
Each scene is drawn at twice the size and scaled down, which smooths the edges.
"""
import io
import math

from PIL import Image, ImageChops, ImageDraw, ImageFilter

W, H = 1600, 900
S = 2


def _rgb(hex_colour):
    return tuple(int(hex_colour[i:i + 2], 16) for i in (1, 3, 5))


def _xy(*values):
    return [v * S for v in values]


def _points(points):
    return [(x * S, y * S) for x, y in points]


def _canvas(top, bottom, h=H):
    """A vertical gradient from top to bottom colour."""
    image = Image.new("RGB", (W * S, h * S))
    draw = ImageDraw.Draw(image)
    (r1, g1, b1), (r2, g2, b2) = _rgb(top), _rgb(bottom)
    for y in range(0, h * S, 4):
        t = y / (h * S)
        draw.rectangle([0, y, W * S, y + 4], fill=(round(r1 + (r2 - r1) * t),
                                                  round(g1 + (g2 - g1) * t),
                                                  round(b1 + (b2 - b1) * t)))
    return image, draw


def _circle(draw, x, y, r, fill):
    draw.ellipse(_xy(x - r, y - r, x + r, y + r), fill=fill)


def _hill(draw, base, height, period, phase, fill, h=H):
    ridge = [(x, base + height * math.sin(x / period + phase)) for x in range(0, W + 20, 20)]
    draw.polygon(_points(ridge + [(W, h), (0, h)]), fill=fill)


def _string(x, top, sag):
    """Height of a hanging string at x."""
    return top + sag * math.sin(math.pi * x / W)


def _gym():
    image, d = _canvas("#f7efe2", "#f1e4cf")
    for i in range(7):  # wall bars
        d.rounded_rectangle(_xy(150 + i * 42, 120, 162 + i * 42, 640), 6 * S, fill="#d9b98a")
    for j in range(10):
        d.rectangle(_xy(150, 160 + j * 48, 426, 168 + j * 48), fill="#e5c99c")
    d.rectangle(_xy(0, 640, W, H), fill="#e3c597")
    d.rectangle(_xy(0, 640, W, 652), fill="#d2b183")
    d.rounded_rectangle(_xy(520, 560, 1000, 590), 14 * S, fill="#4f8a8b")  # bench
    for x in (560, 940):
        d.rectangle(_xy(x, 590, x + 26, 640), fill="#3f7273")
    for x, r, colour in ((700, 70, "#ef7b5a"), (860, 48, "#f4c95d"), (1080, 95, "#457b9d"),
                         (1230, 40, "#2a9d8f")):
        d.ellipse(_xy(x - r * 1.1, 644, x + r * 1.1, 666), fill="#d2b183")  # shadow
        _circle(d, x, 650 - r, r, colour)
    return image


def _forest():
    image, d = _canvas("#e4f1ea", "#f6f1e3")
    _circle(d, 1080, 220, 100, "#f6c453")
    _hill(d, 520, 40, 210, 0.5, "#a9cfae")
    _hill(d, 610, 35, 160, 2.0, "#7fb08c")
    for x, h in ((180, 260), (290, 200), (1350, 280), (1460, 210)):
        d.rectangle(_xy(x - 10, 660, x + 10, 700), fill="#5b4636")
        d.polygon(_points([(x, 690 - h), (x - 70, 670), (x + 70, 670)]), fill="#2f6b4f")
    _hill(d, 720, 22, 260, 1.0, "#4b8a64")
    x, y = 800, 760  # campfire
    for a in (-0.35, 0.35):
        dx, dy = 90 * math.cos(a), 90 * math.sin(a)
        d.line(_xy(x - dx, y + 30 - dy, x + dx, y + 30 + dy), fill="#6b4a33", width=26 * S)
    d.polygon(_points([(x - 55, y + 15), (x, y - 120), (x + 55, y + 15)]), fill="#f08a3c")
    d.polygon(_points([(x - 28, y + 15), (x + 5, y - 60), (x + 30, y + 15)]), fill="#f6c453")
    return image


def _lanterns():
    image, d = _canvas("#1f2d55", "#2f427a")
    for x, y in ((140, 120), (420, 80), (700, 150), (1010, 90), (1290, 140), (1510, 70),
                 (260, 260), (1180, 250)):
        _circle(d, x, y, 3, "#e9edf7")
    d.line(_points([(x, _string(x, 250, 90)) for x in range(-20, W + 40, 20)]),
           fill="#8c96b8", width=3 * S)
    lanterns = [(260 + i * 270, colour) for i, colour in
                enumerate(("#f4a259", "#f7d06b", "#ee8c9a", "#f4a259", "#f7d06b"))]
    glow = Image.new("RGB", image.size)
    g = ImageDraw.Draw(glow)
    for x, colour in lanterns:
        _circle(g, x, _string(x, 250, 90) + 150, 150, tuple(v // 3 for v in _rgb(colour)))
    image = ImageChops.add(image, glow.filter(ImageFilter.GaussianBlur(60 * S)))
    d = ImageDraw.Draw(image)
    for x, colour in lanterns:
        top = _string(x, 250, 90)
        y = top + 150
        d.line(_xy(x, top, x, y - 70), fill="#8c96b8", width=3 * S)
        d.rounded_rectangle(_xy(x - 22, y - 78, x + 22, y - 66), 4 * S, fill="#3a3a52")
        _circle(d, x, y, 70, colour)
        _circle(d, x, y, 46, tuple(min(255, v + 40) for v in _rgb(colour)))
    _hill(d, 800, 25, 230, 0.3, "#16213f")
    return image


def _playground():
    image, d = _canvas("#d9edf6", "#eef6f1")
    _circle(d, 1130, 200, 90, "#f6c453")
    _hill(d, 620, 30, 240, 1.2, "#9fd0a4")
    _hill(d, 700, 18, 300, 3.0, "#7cbb88")
    left, right, top, foot = 560, 1020, 300, 760  # swing frame
    for x, spread in ((left, -70), (right, 70)):
        d.line(_xy(x, top, x + spread, foot), fill="#c4553d", width=22 * S)
        d.line(_xy(x, top, x - spread, foot), fill="#c4553d", width=22 * S)
    d.line(_xy(left - 10, top, right + 10, top), fill="#a8432f", width=26 * S)
    for x in (700, 880):
        for rope in (x - 30, x + 30):
            d.line(_xy(rope, top, rope, 610), fill="#5d6b78", width=5 * S)
        d.rounded_rectangle(_xy(x - 46, 606, x + 46, 626), 6 * S, fill="#2a6f97")
    d.rounded_rectangle(_xy(1120, 720, 1500, 800), 18 * S, fill="#ecd9a8")  # sandbox
    d.rounded_rectangle(_xy(1120, 720, 1500, 740), 10 * S, fill="#c9a66b")
    return image


def _market():
    image, d = _canvas("#f8efe6", "#f3e5d6")
    colours = ("#ef7b5a", "#f4c95d", "#2a9d8f", "#457b9d", "#ee8c9a")
    for row, (top, sag) in enumerate(((90, 70), (210, 50))):  # bunting
        d.line(_points([(x, _string(x, top, sag)) for x in range(-20, W + 40, 20)]),
               fill="#9b8b7a", width=3 * S)
        for i, x in enumerate(range(40 + row * 60, W, 120)):
            y1, y2 = _string(x, top, sag), _string(x + 80, top, sag)
            d.polygon(_points([(x, y1), (x + 80, y2), (x + 40, (y1 + y2) / 2 + 80)]),
                      fill=colours[(i + row * 2) % len(colours)])
    d.rounded_rectangle(_xy(300, 600, 1300, 640), 10 * S, fill="#b07d56")  # table
    for x in (340, 1230):
        d.rectangle(_xy(x, 640, x + 30, 860), fill="#8f6243")
    for x, w, h, colour in ((380, 150, 90, "#457b9d"), (400, 120, 50, "#f4c95d"),
                            (620, 90, 160, "#2a9d8f"), (760, 200, 70, "#ef7b5a"),
                            (1020, 60, 60, "#ee8c9a")):
        d.rounded_rectangle(_xy(x, 600 - h, x + w, 600), 8 * S, fill=colour)
    _circle(d, 1150, 548, 52, "#f4c95d")
    d.rectangle(_xy(0, 860, W, H), fill="#e6d3bd")
    return image


SCENES = {"gym": _gym, "forest": _forest, "lanterns": _lanterns,
          "playground": _playground, "market": _market}


def draw(kind: str) -> bytes:
    """Return the scene as PNG bytes, 1600 × 900."""
    image = SCENES[kind]().resize((W, H), Image.Resampling.LANCZOS)
    out = io.BytesIO()
    image.save(out, "PNG")
    return out.getvalue()


COVER_H = 600


def draw_cover() -> bytes:
    """The sample club cover: a meadow under a string of bunting, as PNG bytes, 1600 × 600."""
    image, d = _canvas("#dcedf5", "#f4f0e2", COVER_H)
    _circle(d, 1360, 250, 75, "#f6c453")  # below the bunting, setting behind the hills
    _hill(d, 330, 30, 240, 1.1, "#a9cfae", COVER_H)
    _hill(d, 400, 26, 190, 2.4, "#7fb08c", COVER_H)
    _hill(d, 480, 20, 280, 0.4, "#4b8a64", COVER_H)
    colours = ("#ef7b5a", "#f4c95d", "#2a9d8f", "#457b9d", "#ee8c9a")
    d.line(_points([(x, _string(x, 60, 60)) for x in range(-20, W + 40, 20)]),
           fill="#9b8b7a", width=3 * S)
    for i, x in enumerate(range(40, W - 60, 120)):
        y1, y2 = _string(x, 60, 60), _string(x + 80, 60, 60)
        d.polygon(_points([(x, y1), (x + 80, y2), (x + 40, (y1 + y2) / 2 + 80)]),
                  fill=colours[i % len(colours)])
    image = image.resize((W, COVER_H), Image.Resampling.LANCZOS)
    out = io.BytesIO()
    image.save(out, "PNG")
    return out.getvalue()
