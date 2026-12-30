"""Flat cartoon characters and locations, drawn with Pillow (no image files needed).

Characters are drawn from a "look" in series.json (skin, hair, outfit, brows, ...), as a body
sprite plus a head sprite per expression (eyes open/half/closed, looking left/centre/right,
five mouth shapes) so the animator can lip-sync and blink by swapping heads.
"""
import math
import random
from functools import lru_cache

from PIL import Image, ImageChops, ImageDraw, ImageFont

SS = 2                    # draw at 2x, then shrink: smooth edges
INK = (32, 26, 24, 255)   # outline colour
LW = 6                    # outline width
CW, CH = 640, 1150        # character canvas
HY0, HY1 = 90, 880        # head sprite covers these canvas rows
EYES = {"L": (255, 445), "R": (385, 445)}
FW, FH = 1080, 1920


def rgb(h, a=255):
    h = h.lstrip("#")
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16), a)


def shade(c, f):
    return tuple(max(0, min(255, int(v * f))) for v in c[:3]) + (255,)


def mix(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3)) + (255,)


@lru_cache(maxsize=None)
def font(size: int):
    for name in ("arialbd.ttf", "DejaVuSans-Bold.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
                 "LiberationSans-Bold.ttf"):
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            continue
    return ImageFont.load_default(size=size)


class Pen:
    """ImageDraw with coordinates in 1x units, an origin offset and fixed outline style."""

    def __init__(self, img, ox=0, oy=0, ss=SS):
        self.img, self.d, self.ox, self.oy, self.ss = img, ImageDraw.Draw(img), ox, oy, ss

    def b(self, box):
        x0, y0, x1, y1 = box
        s = self.ss
        return [(x0 - self.ox) * s, (y0 - self.oy) * s, (x1 - self.ox) * s, (y1 - self.oy) * s]

    def p(self, pts):
        return [((x - self.ox) * self.ss, (y - self.oy) * self.ss) for x, y in pts]

    def _ol(self, line, width):
        return (INK if line else None), (int(width * self.ss) if line else 0)

    def ellipse(self, box, fill=None, line=True, width=LW):
        o, w = self._ol(line, width)
        self.d.ellipse(self.b(box), fill=fill, outline=o, width=w)

    def rrect(self, box, r, fill=None, line=True, width=LW):
        o, w = self._ol(line, width)
        self.d.rounded_rectangle(self.b(box), radius=r * self.ss, fill=fill, outline=o, width=w)

    def rect(self, box, fill=None, line=False, width=LW):
        o, w = self._ol(line, width)
        self.d.rectangle(self.b(box), fill=fill, outline=o, width=w)

    def poly(self, pts, fill=None, line=True, width=LW):
        o, w = self._ol(line, width)
        self.d.polygon(self.p(pts), fill=fill, outline=o, width=w)

    def chord(self, box, a0, a1, fill=None, line=True, width=LW):
        o, w = self._ol(line, width)
        self.d.chord(self.b(box), a0, a1, fill=fill, outline=o, width=w)

    def arc(self, box, a0, a1, width=LW, color=INK):
        self.d.arc(self.b(box), a0, a1, fill=color, width=int(width * self.ss))

    def line(self, pts, width=LW, color=INK, caps=True):
        self.d.line(self.p(pts), fill=color, width=int(width * self.ss), joint="curve")
        if caps:
            r = width / 2
            for x, y in (pts[0], pts[-1]):
                self.d.ellipse(self.b((x - r, y - r, x + r, y + r)), fill=color)

    def text(self, xy, s, size, fill, stroke=0, stroke_fill=INK, anchor="mm"):
        self.d.text(self.p([xy])[0], s, font=font(int(size * self.ss)), fill=fill, anchor=anchor,
                    stroke_width=int(stroke * self.ss), stroke_fill=stroke_fill)


def _canvas(w, h):
    return Image.new("RGBA", (w * SS, h * SS), (0, 0, 0, 0))


def _shrink(img, w, h):
    return img.resize((w, h), Image.LANCZOS)


# --- characters ---------------------------------------------------------------------------

def draw_body(look: dict) -> Image.Image:
    img = _canvas(CW, CH)
    pen = Pen(img)
    skin = rgb(look["skin"])
    c = rgb(look.get("outfit_color", "#777777"))
    pen.rrect((262, 600, 378, 830), 20, fill=shade(skin, 0.9))           # neck
    torso = (70, 780, 570, 1320)

    layer = _canvas(CW, CH)
    lp = Pen(layer)
    outfit = look.get("outfit", "tee")
    base = (246, 242, 236, 255) if outfit in ("cardigan", "suit") else c
    if outfit in ("kilt", "collar"):
        base = skin
    lp.rrect(torso, 130, fill=base, line=False)
    white = (246, 242, 236, 255)

    if outfit == "coveralls":
        lp.poly([(262, 780), (378, 780), (320, 860)], fill=(70, 70, 74, 255), line=False)
        lp.poly([(232, 780), (320, 862), (300, 905), (198, 822)], fill=shade(c, 0.85))
        lp.poly([(408, 780), (320, 862), (340, 905), (442, 822)], fill=shade(c, 0.85))
        lp.line([(320, 870), (320, 1320)], width=4, color=shade(c, 0.6), caps=False)
        lp.rrect((372, 925, 482, 1012), 10, fill=shade(c, 0.9), width=4)
        lp.ellipse((168, 905, 292, 955), fill=white, width=4)
        lp.line([(196, 930), (264, 930)], width=7, color=(200, 45, 45, 255))
        lp.line([(160, 880), (178, 1320)], width=4, color=shade(c, 0.7), caps=False)
        lp.line([(480, 880), (462, 1320)], width=4, color=shade(c, 0.7), caps=False)
        if look.get("smudge"):
            for box in ((410, 1060, 470, 1095), (210, 1120, 250, 1140), (300, 1200, 345, 1226)):
                lp.ellipse(box, fill=shade(c, 0.55), line=False)
    elif outfit == "letterman":
        cream = (245, 236, 214, 255)
        lp.poly([(70, 820), (168, 830), (182, 1320), (70, 1320)], fill=cream)
        lp.poly([(570, 820), (472, 830), (458, 1320), (570, 1320)], fill=cream)
        lp.poly([(270, 780), (370, 780), (320, 848)], fill=white, line=False)
        lp.ellipse((228, 742, 412, 868), fill=None, width=16)
        lp.arc((228, 742, 412, 868), 0, 180, width=6, color=cream)
        for y in range(890, 1320, 72):
            lp.ellipse((312, y, 328, y + 16), fill=cream, width=3)
        lp.text((225, 960), look.get("letter", "A"), 150, cream, stroke=6, stroke_fill=shade(c, 0.55))
    elif outfit == "flannel":
        dark, light = shade(c, 0.72), shade(c, 1.25)
        for x in range(40, 620, 92):
            lp.rect((x, 780, x + 30, 1320), fill=dark)
        for y in range(820, 1320, 92):
            lp.rect((60, y, 600, y + 24), fill=shade(c, 0.82))
        for x in range(85, 620, 92):
            lp.line([(x, 780), (x, 1320)], width=3, color=light, caps=False)
        lp.poly([(268, 780), (372, 780), (320, 840)], fill=(232, 232, 232, 255), line=False)
        lp.poly([(255, 776), (320, 842), (250, 868), (212, 800)], fill=shade(c, 0.92))
        lp.poly([(385, 776), (320, 842), (390, 868), (428, 800)], fill=shade(c, 0.92))
        for y in (900, 990, 1080, 1170):
            lp.ellipse((312, y, 328, y + 16), fill=(240, 240, 240, 255), width=3)
    elif outfit == "cardigan":
        lp.poly([(40, 780), (276, 780), (312, 1010), (312, 1320), (40, 1320)], fill=c)
        lp.poly([(600, 780), (364, 780), (328, 1010), (328, 1320), (600, 1320)], fill=c)
        for y in (1050, 1130, 1210):
            lp.ellipse((290, y, 308, y + 18), fill=shade(c, 0.7), width=3)
        gold = (214, 175, 70, 255)
        lp.arc((262, 740, 378, 880), 20, 160, width=4, color=gold)
        lp.ellipse((311, 866, 329, 888), fill=gold, width=3)
    elif outfit == "workshirt":
        lp.poly([(268, 780), (372, 780), (320, 840)], fill=(235, 235, 230, 255), line=False)
        lp.poly([(255, 776), (320, 842), (250, 868), (212, 800)], fill=shade(c, 0.9))
        lp.poly([(385, 776), (320, 842), (390, 868), (428, 800)], fill=shade(c, 0.9))
        lp.line([(320, 845), (320, 1320)], width=4, color=shade(c, 0.7), caps=False)
        for box in ((150, 915, 262, 1005), (378, 915, 490, 1005)):
            lp.rrect(box, 8, fill=shade(c, 0.92), width=4)
            lp.line([(box[0], box[1] + 24), (box[2], box[1] + 24)], width=4, caps=False)
        lp.rect((448, 875, 460, 935), fill=(40, 70, 160, 255), line=True, width=3)
    elif outfit == "suit":
        tie = rgb(look.get("tie", "#8B1E2B"))
        lp.poly([(304, 800), (336, 800), (346, 832), (332, 1070), (320, 1100), (308, 1070), (294, 832)], fill=tie)
        lp.poly([(304, 790), (336, 790), (340, 818), (300, 818)], fill=shade(tie, 0.8))
        lp.poly([(40, 780), (282, 780), (318, 1080), (318, 1320), (40, 1320)], fill=c)
        lp.poly([(600, 780), (358, 780), (322, 1080), (322, 1320), (600, 1320)], fill=c)
        lp.poly([(282, 780), (318, 1000), (246, 905), (226, 800)], fill=shade(c, 0.82))
        lp.poly([(358, 780), (322, 1000), (394, 905), (414, 800)], fill=shade(c, 0.82))
        lp.ellipse((311, 1130, 329, 1148), fill=shade(c, 0.6), width=3)
        lp.rect((420, 900, 500, 912), fill=white)
    elif outfit == "hoodie":
        lp.chord((190, 700, 450, 900), 0, 180, fill=shade(c, 0.8))
        lp.line([(285, 850), (280, 990)], width=6, color=white)
        lp.line([(355, 850), (360, 990)], width=6, color=white)
        lp.rrect((200, 1080, 440, 1230), 40, fill=shade(c, 0.9))
        lp.line([(160, 880), (175, 1320)], width=4, color=shade(c, 0.7), caps=False)
        lp.line([(480, 880), (465, 1320)], width=4, color=shade(c, 0.7), caps=False)
    elif outfit == "kilt":
        sk = shade(skin, 0.86)
        lp.arc((210, 900, 300, 980), 200, 340, width=4, color=sk)
        lp.arc((340, 900, 430, 980), 200, 340, width=4, color=sk)
        lp.line([(320, 1000), (320, 1150)], width=3, color=sk, caps=False)
        lp.arc((262, 760, 378, 900), 20, 160, width=5, color=(150, 110, 70, 255))
        lp.ellipse((308, 888, 332, 914), fill=(60, 140, 200, 255), width=3)
        lp.rect((40, 1230, 600, 1320), fill=(244, 238, 222, 255), line=True)
        lp.line([(40, 1250), (600, 1250)], width=4, color=(200, 190, 160, 255), caps=False)
    elif outfit == "collar":
        sk = shade(skin, 0.86)
        lp.line([(320, 1040), (320, 1150)], width=3, color=sk, caps=False)
        for r, col in ((250, (40, 90, 170)), (210, (214, 175, 70)), (170, (190, 60, 50)), (130, (40, 150, 140)), (95, (214, 175, 70))):
            lp.ellipse((320 - r, 800 - r * 0.62, 320 + r, 800 + r * 0.62), fill=col + (255,), width=4)
        lp.ellipse((262, 762, 378, 838), fill=skin, width=4)
        lp.rect((40, 1240, 600, 1320), fill=(244, 238, 222, 255), line=True)
    else:
        lp.poly([(262, 780), (378, 780), (320, 850)], fill=shade(c, 0.8))

    mask = Image.new("L", layer.size, 0)
    ImageDraw.Draw(mask).rounded_rectangle(Pen(mask).b(torso), radius=130 * SS, fill=255)
    layer.putalpha(ImageChops.multiply(layer.getchannel("A"), mask))
    img.alpha_composite(layer)
    pen.rrect(torso, 130)
    return _shrink(img, CW, CH)


BROWS = {  # (inner y, outer y) for the left brow; the right one mirrors it
    "stern": (402, 372), "worried": (376, 398), "tired": (393, 389), "neutral": (388, 388),
    "kind": (384, 392), "smug": (392, 392),
}


def draw_head(look: dict, eyes: str = "open", gaze: str = "C", mouth: int = 0) -> Image.Image:
    hh = HY1 - HY0
    img = _canvas(CW, hh)
    p = Pen(img, 0, HY0)
    skin, hair = rgb(look["skin"]), rgb(look.get("hair", "#3A2A20"))
    style = look.get("hair_style", "short")

    if style == "long":
        p.rrect((116, 185, 524, 770), 140, fill=hair)
    for box in ((116, 392, 182, 502), (458, 392, 524, 502)):
        p.ellipse(box, fill=skin)
    p.arc((132, 412, 172, 482), 100, 260, width=4)
    p.arc((468, 412, 508, 482), 280, 80, width=4)
    p.ellipse((140, 190, 500, 655), fill=skin)
    blush = mix(skin, (235, 120, 120), 0.25)
    p.ellipse((182, 505, 246, 545), fill=blush, line=False)
    p.ellipse((394, 505, 458, 545), fill=blush, line=False)

    if look.get("beard"):
        p.chord((150, 330, 490, 720), 0, 180, fill=rgb(look["beard"]))
        p.rect((141, 410, 172, 530), fill=rgb(look["beard"]))
        p.rect((468, 410, 499, 530), fill=rgb(look["beard"]))

    # hair on top
    if style in ("short", "quiff"):
        p.chord((135, 160, 505, 500), 180, 360, fill=hair)
        p.poly([(150, 330), (190, 368), (230, 336), (275, 372), (320, 338), (365, 372), (410, 336),
                (450, 368), (490, 330)], fill=hair, line=False)
        p.rect((141, 320, 168, 420), fill=hair)
        p.rect((472, 320, 499, 420), fill=hair)
        if style == "quiff":
            p.ellipse((180, 140, 470, 300), fill=hair)
            p.arc((220, 165, 440, 285), 200, 300, width=5, color=shade(hair, 1.3))
    elif style == "balding":
        for box in ((126, 290, 206, 470), (434, 290, 514, 470)):
            p.ellipse(box, fill=hair)
        p.arc((250, 200, 390, 300), 200, 340, width=4, color=shade(hair, 0.85))
        p.arc((240, 290, 400, 330), 200, 340, width=3, color=shade(skin, 0.8))
    elif style == "tufts":
        for cx, cy in ((150, 330), (140, 390), (158, 450), (490, 330), (500, 390), (482, 450), (320, 185), (290, 195), (350, 195)):
            p.ellipse((cx - 34, cy - 30, cx + 34, cy + 30), fill=hair)
    elif style == "slick":
        p.chord((135, 160, 505, 480), 180, 360, fill=hair)
        p.poly([(140, 320), (500, 320), (500, 345), (140, 335)], fill=hair, line=False)
        p.arc((200, 180, 440, 330), 200, 290, width=5, color=shade(hair, 1.8))
        p.line([(230, 200), (220, 320)], width=4, color=shade(hair, 1.6))
    elif style == "bun":
        p.ellipse((250, 95, 390, 215), fill=hair)
        p.chord((135, 160, 505, 470), 180, 360, fill=hair)
        p.poly([(140, 315), (320, 315), (230, 350), (140, 370)], fill=hair, line=False)
        p.poly([(500, 315), (320, 315), (410, 345), (500, 362)], fill=hair, line=False)
    elif style == "shaved":
        p.arc((200, 210, 440, 330), 200, 340, width=3, color=shade(skin, 0.85))
    elif style == "long":
        p.chord((128, 162, 512, 520), 180, 360, fill=hair)
        p.poly([(150, 340), (332, 340), (240, 392), (150, 418)], fill=hair, line=False)

    # brows
    bc = shade(hair, 0.65) if sum(hair[:3]) < 600 else (140, 140, 140, 255)
    inner, outer = BROWS.get(look.get("brows", "neutral"), BROWS["neutral"])
    p.line([(218, outer), (292, inner)], width=15, color=bc)
    r_in, r_out = (inner, outer)
    if look.get("brows") == "smug":
        r_in, r_out = 380, 360
    p.line([(348, r_in), (422, r_out)], width=15, color=bc)

    # eyes
    dx = {"L": -12, "C": 0, "R": 12}[gaze]
    for cx, cy in EYES.values():
        box = (cx - 32, cy - 38, cx + 32, cy + 38)
        if eyes == "closed":
            p.arc((cx - 30, cy - 24, cx + 30, cy + 16), 15, 165, width=6)
            continue
        p.ellipse(box, fill=(255, 255, 255, 255), width=5)
        p.ellipse((cx + dx - 17, cy - 13, cx + dx + 17, cy + 21), fill=(45, 32, 24, 255), line=False)
        p.ellipse((cx + dx - 3, cy - 9, cx + dx + 7, cy + 1), fill=(255, 255, 255, 255), line=False)
        if eyes == "half":
            p.chord(box, 180, 360, fill=skin, width=5)
            p.line([(cx - 32, cy), (cx + 32, cy)], width=5)
    if look.get("glasses"):
        for cx, cy in EYES.values():
            p.rrect((cx - 48, cy - 44, cx + 48, cy + 44), 22, width=5)
        p.line([(255 + 48, 440), (385 - 48, 440)], width=5)

    # nose
    p.ellipse((304, 476, 336, 506), fill=shade(skin, 0.9), line=False)
    p.arc((298, 466, 342, 510), 30, 150, width=5)

    # mouth
    lip = (165, 70, 82, 255) if look.get("lips") else INK
    if mouth <= 0:
        m = look.get("mouth", "flat")
        if m == "smile":
            p.arc((282, 532, 358, 578), 20, 160, width=6, color=lip)
        elif m == "frown":
            p.arc((290, 560, 350, 598), 205, 335, width=6, color=lip)
        elif m == "smirk":
            p.arc((286, 538, 362, 578), 35, 110, width=6, color=lip)
            p.line([(296, 566), (334, 572)], width=6, color=lip)
        elif m == "soft":
            p.arc((292, 542, 348, 574), 20, 160, width=7, color=lip)
        else:
            p.line([(292, 566), (348, 566)], width=6, color=lip)
    else:
        h = [0, 18, 30, 42, 52][min(mouth, 4)]
        w = [0, 50, 58, 64, 68][min(mouth, 4)]
        box = (320 - w / 2, 563 - h * 0.4, 320 + w / 2, 563 + h * 0.6)
        p.ellipse(box, fill=(112, 32, 42, 255), line=False)
        p.chord((box[0] + 5, box[1] + 2, box[2] - 5, box[1] + h * 0.55), 180, 360,
                fill=(255, 255, 255, 255), line=False)
        if h > 25:
            p.chord((box[0] + 12, box[3] - h * 0.5, box[2] - 12, box[3] + h * 0.1), 180, 360,
                    fill=(225, 110, 120, 255), line=False)
        o = Pen(img, 0, HY0)
        o.d.ellipse(o.b(box), outline=lip, width=6 * SS)

    if look.get("mustache"):
        p.poly([(266, 548), (320, 528), (374, 548), (362, 565), (320, 553), (278, 565)],
               fill=rgb(look["mustache"]), width=4)
    return _shrink(img, CW, hh)


# --- locations ----------------------------------------------------------------------------

SKY = {
    "day": ((110, 180, 235), (195, 228, 250)), "morning": ((250, 196, 150), (255, 236, 200)),
    "evening": ((70, 70, 130), (240, 150, 100)), "sunset": ((240, 110, 80), (255, 205, 120)),
    "night": ((10, 14, 38), (38, 48, 96)),
}
TINT_IN = {"night": (0.72, 0.66, 0.6), "evening": (0.92, 0.84, 0.78), "morning": (1.0, 0.97, 0.92)}
TINT_OUT = {"night": (0.48, 0.52, 0.78), "evening": (0.85, 0.75, 0.78), "sunset": (1.0, 0.84, 0.74),
            "morning": (1.0, 0.96, 0.9)}


def _sky(p, box, time):
    top, bot = SKY.get(time, SKY["day"])
    x0, y0, x1, y1 = box
    steps = 40
    for i in range(steps):
        t = i / (steps - 1)
        p.rect((x0, y0 + (y1 - y0) * i / steps, x1, y0 + (y1 - y0) * (i + 1) / steps + 1), fill=mix(top, bot, t))
    if time == "night":
        rnd = random.Random(7)
        for _ in range(int((x1 - x0) * (y1 - y0) / 9000)):
            x, y = rnd.uniform(x0, x1), rnd.uniform(y0, y1)
            p.ellipse((x - 2, y - 2, x + 2, y + 2), fill=(255, 255, 230, 255), line=False)


def _window(p, box, time, curtains=None):
    x0, y0, x1, y1 = box
    p.rect((x0 - 18, y0 - 18, x1 + 18, y1 + 18), fill=(250, 250, 245, 255), line=True)
    _sky(p, box, time)
    if time == "night":
        p.ellipse((x1 - 110, y0 + 40, x1 - 40, y0 + 110), fill=(250, 245, 215, 255), line=False)
    p.rect(box, line=True)
    p.line([((x0 + x1) / 2, y0), ((x0 + x1) / 2, y1)], width=12, color=(250, 250, 245, 255), caps=False)
    p.line([(x0, (y0 + y1) / 2), (x1, (y0 + y1) / 2)], width=12, color=(250, 250, 245, 255), caps=False)
    if curtains:
        for cx0, cx1 in ((x0 - 60, x0 + 40), (x1 - 40, x1 + 60)):
            p.rect((cx0, y0 - 40, cx1, y1 + 60), fill=curtains, line=True)
            for fx in range(int(cx0) + 25, int(cx1), 25):
                p.line([(fx, y0 - 30), (fx, y1 + 50)], width=3, color=shade(curtains, 0.8), caps=False)
        p.rect((x0 - 90, y0 - 60, x1 + 90, y0 - 36), fill=(120, 90, 60, 255), line=True)


def _sign(p, box, text, bg=(196, 40, 40, 255), fg=(255, 255, 255, 255), size=None):
    x0, y0, x1, y1 = box
    p.rrect(box, 14, fill=bg)
    p.rrect((x0 + 12, y0 + 12, x1 - 12, y1 - 12), 8, fill=None, width=4)
    size = size or min(int((y1 - y0) * 0.5), int((x1 - x0) * 1.6 / max(len(text), 1)))
    p.text(((x0 + x1) / 2, (y0 + y1) / 2 + 4), text, size, fg, stroke=4)


def bg_kitchen(p, time, sign):
    p.rect((0, 0, FW, FH), fill=(243, 217, 164, 255))
    for x in range(0, FW, 54):
        for y in range(820, 1080, 54):
            p.rect((x, y, x + 54, y + 54), fill=(236, 236, 228, 255), line=True, width=2)
    wood = (168, 116, 79, 255)
    for x0, x1 in ((0, 360), (720, 1080)):
        p.rect((x0, 190, x1, 700), fill=wood, line=True)
        mid = (x0 + x1) / 2
        for a, b in ((x0 + 20, mid - 10), (mid + 10, x1 - 20)):
            p.rrect((a, 215, b, 675), 8, fill=shade(wood, 1.08), width=4)
        p.ellipse((mid - 30, 430, mid - 16, 444), fill=(220, 200, 120, 255), width=3)
        p.ellipse((mid + 16, 430, mid + 30, 444), fill=(220, 200, 120, 255), width=3)
    _window(p, (405, 270, 675, 690), time)
    p.line([(540, 0), (540, 120)], width=5)
    p.poly([(480, 120), (600, 120), (640, 200), (440, 200)], fill=(60, 120, 110, 255))
    p.ellipse((515, 190, 565, 220), fill=(255, 240, 180, 255), width=4)
    p.rect((0, 1075, FW, 1125), fill=(130, 130, 136, 255), line=True)
    p.rect((0, 1125, FW, FH), fill=shade(wood, 1.12), line=True)
    for x in range(0, FW, 270):
        p.rrect((x + 20, 1160, x + 250, 1700), 10, fill=shade(wood, 1.2), width=4)
    p.rrect((850, 300, 1075, 1900), 30, fill=(226, 229, 233, 255))
    p.line([(850, 800), (1075, 800)], width=5, caps=False)
    p.line([(880, 450), (880, 700)], width=10)
    p.line([(880, 860), (880, 1100)], width=10)
    for i, col in enumerate(((220, 70, 70), (70, 150, 220), (240, 200, 60))):
        p.ellipse((950 + i * 30, 500 + i * 60, 980 + i * 30, 530 + i * 60), fill=col + (255,), width=3)
    p.rrect((120, 980, 230, 1075), 20, fill=(200, 60, 60, 255))
    p.arc((140, 940, 210, 1010), 180, 360, width=8)
    p.chord((620, 1010, 800, 1110), 180, 360, fill=(240, 240, 235, 255))
    for i, col in enumerate(((230, 70, 60), (250, 180, 40), (120, 180, 60))):
        p.ellipse((650 + i * 40, 1000, 700 + i * 40, 1050), fill=col + (255,), width=4)


def bg_living(p, time, sign):
    wall = (178, 198, 172, 255)
    p.rect((0, 0, FW, FH), fill=wall)
    for x in range(0, FW, 70):
        p.rect((x, 0, x + 30, 1350), fill=shade(wall, 0.96))
    _window(p, (390, 280, 690, 760), time, curtains=(150, 62, 62, 255))
    p.rect((90, 330, 270, 530), fill=(250, 250, 245, 255), line=True, width=8)
    _sky(p, (110, 350, 250, 510), "day")
    p.poly([(110, 510), (165, 410), (205, 470), (225, 440), (250, 510)], fill=(90, 140, 90, 255), line=False)
    p.rect((110, 350, 250, 510), line=True, width=4)
    p.rect((810, 340, 1000, 560), fill=(250, 250, 245, 255), line=True, width=8)
    p.rect((830, 360, 980, 540), fill=(230, 214, 180, 255), line=True, width=4)
    for i, (hx, hc) in enumerate(((860, "#5A3A22"), (905, "#8C8C8C"), (950, "#4A2C2A"))):
        p.ellipse((hx - 18, 420, hx + 18, 460), fill=rgb(hc), width=3)
        p.rrect((hx - 24, 462, hx + 24, 540), 12, fill=rgb(["#2F6FB0", "#B23A3A", "#8E5BA8"][i]), width=3)
    p.rect((0, 1340, FW, 1370), fill=(240, 240, 235, 255), line=True)
    p.rect((0, 1370, FW, FH), fill=(150, 104, 70, 255))
    for y in range(1370, FH, 70):
        p.line([(0, y), (FW, y)], width=3, color=(120, 82, 55, 255), caps=False)
    p.line([(1010, 520), (1010, 1300)], width=10)
    p.poly([(950, 420), (1070, 420), (1100, 540), (920, 540)], fill=(240, 220, 160, 255))
    couch = (120, 50, 60, 255)
    p.rrect((40, 1060, 1040, 1520), 70, fill=couch)
    for x in (60, 380, 700):
        p.rrect((x, 1090, x + 320, 1360), 40, fill=shade(couch, 1.12), width=4)
    if sign == "boxes":
        for x, y, w, h in ((60, 1200, 260, 220), (100, 1020, 200, 180), (820, 1180, 230, 240), (840, 1010, 180, 170)):
            p.rect((x, y, x + w, y + h), fill=(200, 160, 110, 255), line=True)
            p.rect((x + w / 2 - 20, y, x + w / 2 + 20, y + h), fill=(220, 190, 140, 255), line=True, width=3)
            p.text((x + w / 2, y + h * 0.65), "MOVING", 24, INK)


def bg_garage(p, time, sign, narrow=False):
    wall = (152, 162, 172, 255)
    p.rect((0, 0, FW, FH), fill=wall)
    for y in range(0, 1300, 60):
        p.line([(0, y), (FW, y)], width=3, color=shade(wall, 0.85), caps=False)
        off = 0 if (y // 60) % 2 else 60
        for x in range(off, FW, 120):
            p.line([(x, y), (x, y + 60)], width=3, color=shade(wall, 0.85), caps=False)
    _sign(p, (300, 160, 780, 300) if narrow else (110, 150, 970, 320), sign or "AUTO REPAIR")
    p.rect((50, 420, 560, 1300), fill=(70, 74, 80, 255), line=True)
    p.rect((60, 780, 550, 1300), fill=(30, 30, 34, 255))
    _sky(p, (60, 780, 550, 1120), time)
    p.rect((60, 1120, 550, 1300), fill=(90, 90, 96, 255))
    for y in range(430, 780, 38):
        p.rect((60, y, 550, y + 38), fill=(184, 189, 194, 255), line=True, width=3)
    p.rect((610, 430, 1030, 870), fill=(176, 132, 88, 255), line=True)
    for x in range(630, 1020, 30):
        for y in range(450, 860, 30):
            p.ellipse((x - 3, y - 3, x + 3, y + 3), fill=(110, 80, 50, 255), line=False)
    steel = (200, 205, 212, 255)
    for i, x in enumerate((660, 730, 800)):
        p.rrect((x, 480, x + 26, 680 + i * 30), 10, fill=steel, width=4)
        p.ellipse((x - 14, 460, x + 40, 510), fill=steel, width=4)
    p.rrect((880, 500, 905, 760), 8, fill=(150, 100, 60, 255), width=4)
    p.rrect((845, 470, 945, 530), 10, fill=steel, width=4)
    p.rrect((960, 520, 985, 760), 8, fill=(220, 60, 50, 255), width=4)
    p.rect((640, 950, 1010, 1310), fill=(205, 45, 45, 255), line=True)
    for y in range(980, 1300, 80):
        p.rect((660, y, 990, y + 62), fill=(220, 60, 60, 255), line=True, width=4)
        p.line([(780, y + 31), (870, y + 31)], width=8, color=steel, caps=True)
    p.rect((0, 1300, FW, FH), fill=(120, 122, 126, 255), line=True)
    p.ellipse((300, 1500, 640, 1600), fill=(95, 97, 100, 255), line=False)
    if time == "night":
        p.rrect((300, 370, 780, 395), 10, fill=(255, 255, 240, 255))


def bg_bedroom(p, time, sign):
    p.rect((0, 0, FW, FH), fill=(74, 86, 128, 255))
    _window(p, (390, 250, 690, 640), time)
    p.rect((730, 300, 980, 620), fill=(245, 245, 240, 255), line=True)
    p.rrect((760, 460, 950, 560), 30, fill=(200, 40, 40, 255))
    p.rrect((800, 410, 900, 480), 20, fill=(200, 40, 40, 255))
    for x in (790, 920):
        p.ellipse((x - 30, 530, x + 30, 590), fill=(40, 40, 40, 255))
    p.rect((90, 760, 520, 785), fill=(150, 104, 70, 255), line=True)
    p.rect((200, 610, 310, 760), fill=(205, 60, 45, 255), line=True)
    p.ellipse((200, 590, 310, 630), fill=(180, 180, 185, 255))
    p.rect((200, 660, 310, 710), fill=(240, 230, 200, 255), line=True, width=3)
    p.text((255, 686), "COFFEE", 20, INK)
    for i, col in enumerate(((60, 110, 170), (200, 160, 60), (90, 150, 90))):
        p.rect((360 + i * 40, 640, 395 + i * 40, 760), fill=col + (255,), line=True, width=4)
    p.rect((0, 1350, FW, FH), fill=(110, 84, 64, 255))
    p.rrect((520, 980, 1060, 1500), 40, fill=(130, 90, 60, 255))


def bg_field(p, time, sign):
    _sky(p, (0, 0, FW, 1060), time)
    for x in (110, 970):
        p.rect((x - 12, 160, x + 12, 900), fill=(120, 120, 126, 255), line=True, width=4)
        if time == "night":
            p.ellipse((x - 160, 40, x + 160, 300), fill=(255, 250, 210, 255), line=False)
        p.rect((x - 80, 120, x + 80, 200), fill=(240, 240, 230, 255), line=True)
    p.rect((0, 690, FW, 1060), fill=(150, 154, 162, 255), line=True)
    for y in range(720, 1060, 55):
        p.line([(0, y), (FW, y)], width=4, color=(110, 114, 122, 255), caps=False)
    p.rect((0, 1060, FW, FH), fill=(70, 150, 70, 255))
    for i, y in enumerate(range(1060, FH, 130)):
        p.rect((0, y, FW, y + 65), fill=(84, 166, 82, 255))
        p.line([(0, y), (FW, y)], width=6, color=(245, 245, 245, 255), caps=False)
    yel = (240, 200, 40, 255)
    p.rect((534, 840, 546, 1070), fill=yel, line=True, width=3)
    p.rect((430, 830, 650, 846), fill=yel, line=True, width=3)
    p.rect((430, 600, 444, 846), fill=yel, line=True, width=3)
    p.rect((636, 600, 650, 846), fill=yel, line=True, width=3)


def bg_bank(p, time, sign):
    p.rect((0, 0, FW, FH), fill=(226, 216, 196, 255))
    p.rect((80, 250, 470, 780), fill=(200, 220, 235, 255), line=True)
    for y in range(262, 780, 26):
        p.rect((86, y, 464, y + 16), fill=(240, 240, 236, 255))
    p.rect((80, 250, 470, 780), line=True)
    p.rect((590, 280, 940, 520), fill=(250, 248, 240, 255), line=True, width=10)
    p.text((765, 340), "CERTIFIED", 34, INK)
    for y in (400, 440, 480):
        p.line([(640, y), (890, y)], width=4, color=(150, 150, 150, 255), caps=False)
    _sign(p, (560, 600, 980, 710), "CITY SAVINGS BANK", bg=(40, 70, 60, 255), fg=(230, 200, 110, 255))
    p.rect((0, 1080, FW, FH), fill=(110, 74, 52, 255), line=True)
    for x in range(0, FW, 180):
        p.rect((x + 20, 1110, x + 160, 1500), fill=(124, 86, 60, 255), line=True, width=4)
    p.rect((930, 920, 1040, 1080), fill=(180, 100, 60, 255), line=True)
    for dx, dy in ((-40, -60), (30, -90), (60, -30), (-10, -130)):
        p.ellipse((985 + dx - 40, 920 + dy - 40, 985 + dx + 40, 920 + dy + 40), fill=(80, 150, 80, 255))


def bg_house(p, time, sign):
    _sky(p, (0, 0, FW, 1400), time)
    if time in ("sunset", "evening"):
        p.ellipse((760, 120, 960, 320), fill=(255, 230, 150, 255), line=False)
    p.rect((0, 1340, FW, FH), fill=(96, 160, 80, 255))
    p.poly([(470, 1340), (610, 1340), (760, FH), (320, FH)], fill=(190, 186, 176, 255))
    siding = (150, 190, 212, 255)
    p.rect((100, 540, 980, 1345), fill=siding, line=True)
    for y in range(580, 1340, 40):
        p.line([(100, y), (980, y)], width=3, color=shade(siding, 0.85), caps=False)
    p.rect((780, 220, 870, 420), fill=(150, 80, 70, 255), line=True)
    p.poly([(50, 580), (540, 190), (1030, 580)], fill=(90, 68, 70, 255))
    lit = time in ("night", "evening")
    pane = (255, 220, 120, 255) if lit else (200, 225, 240, 255)
    for x0 in (170, 720):
        p.rect((x0 - 15, 685, x0 + 205, 915), fill=(250, 250, 245, 255), line=True)
        p.rect((x0, 700, x0 + 190, 900), fill=pane, line=True)
        p.line([(x0 + 95, 700), (x0 + 95, 900)], width=8, color=(250, 250, 245, 255), caps=False)
    p.rect((450, 960, 630, 1345), fill=(170, 50, 50, 255), line=True)
    p.ellipse((595, 1150, 615, 1170), fill=(230, 200, 90, 255), width=3)
    p.rrect((490, 880, 590, 940), 10, fill=(250, 250, 245, 255))
    p.text((540, 912), "14", 40, INK)
    p.ellipse((660, 1000, 690, 1040), fill=(255, 240, 170, 255) if lit else (230, 230, 220, 255))
    for x in (60, 230, 850):
        p.ellipse((x, 1240, x + 200, 1400), fill=(60, 130, 60, 255))
    if sign:
        p.rect((900, 1180, 916, 1500), fill=(240, 240, 240, 255), line=True, width=4)
        _sign(p, (760, 1080, 1060, 1210), sign, bg=(250, 250, 245, 255), fg=(200, 40, 40, 255))


def bg_street(p, time, sign):
    _sky(p, (0, 0, FW, 1350), time)
    rnd = random.Random(3)
    x = -20
    lit = time in ("night", "evening")
    while x < FW:
        w, h = rnd.randint(150, 260), rnd.randint(500, 1050)
        col = (40, 44, 64, 255) if lit else rnd.choice([(170, 150, 140, 255), (140, 150, 170, 255), (190, 170, 130, 255)])
        p.rect((x, 1350 - h, x + w, 1350), fill=col, line=True)
        for wy in range(1350 - h + 40, 1310, 70):
            for wx in range(x + 25, x + w - 40, 55):
                on = rnd.random() < (0.55 if lit else 0.0)
                p.rect((wx, wy, wx + 30, wy + 40), fill=(255, 220, 120, 255) if on else shade(col, 1.25))
        x += w - 10
    p.rect((0, 1350, FW, FH), fill=(60, 62, 68, 255))
    for x in range(-40, FW, 220):
        p.rect((x, 1600, x + 120, 1630), fill=(240, 220, 80, 255))
    for x in (180, 900):
        p.rect((x - 8, 800, x + 8, 1360), fill=(80, 80, 86, 255), line=True, width=3)
        p.rrect((x - 50, 780, x + 50, 815), 10, fill=(90, 90, 96, 255))
        if lit:
            p.ellipse((x - 40, 800, x + 40, 840), fill=(255, 240, 170, 255), line=False)


SAND = (226, 196, 140, 255)


def _dunes(p, y, col=SAND):
    p.rect((0, y, FW, FH), fill=col)
    for i, (x, w) in enumerate(((-200, 900), (400, 1000), (-100, 700))):
        yy = y + 60 + i * 140
        p.chord((x, yy, x + w, yy + 260), 180, 360, fill=shade(col, 0.94 - i * 0.03), line=False)


def _pyramid(p, cx, base_y, half, h, done=1.0, stepped=False):
    top = base_y - h
    core = (196, 170, 120, 255)
    p.poly([(cx - half, base_y), (cx, top), (cx + half, base_y)], fill=core)
    if stepped:
        for i in range(1, 9):
            y = base_y - h * i / 9
            w = half * (1 - i / 9)
            p.line([(cx - w, y), (cx + w, y)], width=3, color=shade(core, 0.8), caps=False)
    if done > 0:
        cut = base_y - h * done
        w = half * (1 - done)
        p.poly([(cx - half, base_y), (cx - w, cut), (cx + w, cut), (cx + half, base_y)],
               fill=(244, 236, 214, 255))
    p.poly([(cx - half, base_y), (cx, top), (cx + half, base_y)])


def bg_giza(p, time, sign):
    _sky(p, (0, 0, FW, 1200), time)
    p.ellipse((820, 120, 960, 260), fill=(255, 236, 150, 255), line=False)
    _pyramid(p, 180, 1060, 170, 200, done=1.0)
    _pyramid(p, 930, 1080, 120, 140, done=1.0)
    _pyramid(p, 540, 1150, 420, 620, done=0.35, stepped=True)
    p.poly([(160, 1150), (300, 1150), (470, 760), (430, 760)], fill=(170, 130, 90, 255))
    for i in range(6):
        y = 1150 - i * 66
        x = 300 - i * 30 + 120
        p.rect((x, y - 30, x + 50, y), fill=(230, 214, 170, 255), line=True, width=3)
    _dunes(p, 1140)


def bg_quarry(p, time, sign):
    _sky(p, (0, 0, FW, 600), time)
    rock = (222, 204, 160, 255)
    p.poly([(0, 300), (240, 260), (520, 330), (780, 250), (1080, 310), (1080, 1300), (0, 1300)], fill=rock)
    for y in range(380, 1300, 110):
        off = 0 if (y // 110) % 2 else 90
        p.line([(0, y), (FW, y)], width=4, color=shade(rock, 0.82), caps=False)
        for x in range(off, FW, 180):
            p.line([(x, y), (x, y + 110)], width=4, color=shade(rock, 0.82), caps=False)
    for x, y in ((80, 1120), (300, 1160), (760, 1110), (900, 1180)):
        p.rect((x, y, x + 180, y + 110), fill=shade(rock, 1.06), line=True)
        for k in range(4):
            p.line([(x + 20 + k * 40, y + 15), (x + 30 + k * 40, y + 40)], width=3, color=shade(rock, 0.75), caps=False)
    _dunes(p, 1290, (210, 184, 130, 255))


def bg_nile(p, time, sign):
    _sky(p, (0, 0, FW, 1000), time)
    p.rect((0, 900, FW, 1000), fill=(214, 190, 140, 255))
    for x in (60, 980):
        p.rect((x - 10, 520, x + 10, 960), fill=(140, 100, 60, 255), line=True, width=3)
        for a in range(0, 360, 45):
            dx, dy = 110 * math.cos(math.radians(a)), 50 * math.sin(math.radians(a)) - 10
            p.line([(x, 520), (x + dx, 520 + dy + 30)], width=14, color=(70, 140, 70, 255))
    p.rect((0, 1000, FW, FH), fill=(64, 130, 170, 255))
    for y in range(1040, FH, 70):
        p.line([(40 + (y % 140), y), (300 + (y % 140), y)], width=4, color=(120, 180, 210, 255), caps=False)
        p.line([(560 - (y % 140), y + 30), (860 - (y % 140), y + 30)], width=4, color=(120, 180, 210, 255), caps=False)
    hull = (150, 100, 60, 255)
    p.chord((220, 900, 860, 1120), 0, 180, fill=hull)
    p.rect((480, 620, 496, 1010), fill=hull, line=True, width=3)
    p.poly([(496, 640), (700, 760), (496, 880)], fill=(244, 238, 222, 255))
    p.rect((300, 940, 460, 1010), fill=(244, 236, 214, 255), line=True)
    for x in range(0, FW, 26):
        p.line([(x, 1000), (x + 8, 930 - (x * 37) % 50)], width=5, color=(90, 150, 70, 255), caps=False)


def bg_desert(p, time, sign):
    _sky(p, (0, 0, FW, 1150), time)
    p.ellipse((140, 140, 300, 300), fill=(255, 236, 150, 255), line=False)
    _pyramid(p, 820, 1080, 200, 260, done=0.2, stepped=True)
    _dunes(p, 960)
    p.rect((260, 990, 520, 1110), fill=(240, 228, 196, 255), line=True)
    p.poly([(230, 1110), (560, 1110), (590, 1150), (200, 1150)], fill=(150, 100, 60, 255))
    for x in range(560, 1000, 70):
        p.ellipse((x, 1100, x + 40, 1120), fill=(160, 140, 110, 255), line=False)
    for k in range(5):
        p.line([(600 + k * 30, 1060), (585 + k * 30, 1095)], width=5, color=(80, 140, 200, 255))


def _tree(p, x, y, r, col):
    p.rect((x - r * 0.12, y, x + r * 0.12, y + r * 2.6), fill=(96, 70, 50, 255), line=True, width=4)
    for dx, dy, k in ((0, -r * 0.3, 1.0), (-r * 0.6, 0, 0.75), (r * 0.6, 0, 0.75)):
        p.ellipse((x + dx - r * k, y + dy - r * k * 0.8, x + dx + r * k, y + dy + r * k * 0.8), fill=col)


def bg_jungle(p, time, sign):
    p.rect((0, 0, FW, FH), fill=(150, 200, 150, 255))
    rnd = random.Random(11)
    for layer, col in enumerate(((120, 170, 110), (80, 140, 80), (50, 110, 60))):
        for _ in range(7):
            _tree(p, rnd.uniform(-50, FW + 50), rnd.uniform(150 + layer * 120, 600 + layer * 150),
                  rnd.uniform(140, 220), col + (255,))
    for _ in range(9):
        x = rnd.uniform(0, FW)
        p.arc((x - 60, -200, x + 60, rnd.uniform(500, 1000)), 270, 90, width=6, color=(60, 110, 50, 255))
    p.rect((0, 1300, FW, FH), fill=(70, 100, 50, 255))
    for x in range(-40, FW, 90):
        p.chord((x, 1220, x + 220, 1420), 180, 360, fill=(60, 130, 60, 255))
    for x, y in ((120, 600), (900, 520)):
        p.ellipse((x, y, x + 40, y + 40), fill=(230, 60, 60, 255), width=3)


def bg_river(p, time, sign):
    _sky(p, (0, 0, FW, 700), time)
    for side, x0 in ((0, -100), (1, 640)):
        for i in range(6):
            _tree(p, x0 + i * 100 + (40 if side else 0), 560 + (i % 2) * 60, 120, (50 + i * 8, 120, 60, 255))
    p.rect((0, 950, FW, FH), fill=(150, 112, 70, 255))
    for y in range(990, FH, 80):
        p.line([(100 + (y % 160), y), (420 + (y % 160), y)], width=4, color=(180, 145, 100, 255), caps=False)
    p.chord((640, 950, 900, 1130), 180, 360, fill=(110, 100, 60, 255))
    for k in range(5):
        p.line([(680 + k * 45, 985), (690 + k * 45, 1035)], width=4, color=(80, 70, 40, 255), caps=False)
    p.ellipse((880, 1005, 950, 1055), fill=(110, 100, 60, 255))


def bg_wetland(p, time, sign):
    _sky(p, (0, 0, FW, 900), time)
    for x in range(-60, FW, 160):
        _tree(p, x, 760, 90, (70, 130, 70, 255))
    p.rect((0, 880, FW, FH), fill=(90, 130, 110, 255))
    for y in range(920, FH, 90):
        p.line([(60 + (y % 180), y), (360 + (y % 180), y)], width=4, color=(130, 170, 150, 255), caps=False)
    g = (70, 96, 60, 255)
    p.rrect((280, 930, 940, 1000), 35, fill=g)
    p.ellipse((300, 900, 380, 960), fill=g)
    p.ellipse((395, 900, 475, 960), fill=g)
    for cx in (340, 435):
        p.ellipse((cx - 18, 910, cx + 18, 946), fill=(240, 200, 60, 255), width=3)
        p.ellipse((cx - 5, 916, cx + 5, 940), fill=INK, line=False)
    for x in range(560, 920, 60):
        p.poly([(x, 935), (x + 30, 900), (x + 60, 935)], fill=shade(g, 0.85), width=3)
    for x in range(0, FW, 30):
        p.line([(x, 900), (x + 6, 840 - (x * 23) % 40)], width=4, color=(80, 140, 70, 255), caps=False)


def bg_clearing(p, time, sign):
    _sky(p, (0, 0, FW, 900), time)
    for x in range(-80, FW, 150):
        _tree(p, x, 520, 130, (60, 120, 60, 255))
    p.rect((0, 880, FW, FH), fill=(130, 170, 80, 255))
    fur = (130, 96, 64, 255)
    p.ellipse((560, 520, 900, 1000), fill=fur)
    p.ellipse((640, 380, 800, 560), fill=fur)
    p.ellipse((690, 440, 712, 462), fill=INK, line=False)
    p.ellipse((745, 440, 767, 462), fill=INK, line=False)
    p.ellipse((700, 500, 760, 540), fill=shade(fur, 0.8), width=4)
    for x in (560, 880):
        p.rrect((x - 40, 640, x + 40, 900), 30, fill=fur)
        for k in range(3):
            p.line([(x - 25 + k * 25, 900), (x - 30 + k * 25, 950)], width=8, color=(230, 220, 200, 255))
    p.rrect((610, 960, 680, 1080), 25, fill=fur)
    p.rrect((780, 960, 850, 1080), 25, fill=fur)
    shell = (150, 120, 80, 255)
    p.chord((60, 670, 420, 970), 180, 360, fill=shell)
    for x in range(90, 400, 50):
        for y in range(950, 1050, 45):
            p.ellipse((x, y + -230, x + 40, y + 36 + -230), fill=shade(shell, 0.85), width=3)
    p.ellipse((380, 770, 470, 830), fill=shade(shell, 0.9))
    for x in (110, 330):
        p.rrect((x, 810, x + 50, 870), 15, fill=shade(shell, 0.8))


LOCATIONS = {"giza": bg_giza, "quarry": bg_quarry, "nile": bg_nile, "desert": bg_desert, "jungle": bg_jungle,
             "river": bg_river, "wetland": bg_wetland, "clearing": bg_clearing,
             "kitchen": bg_kitchen, "living": bg_living, "garage": bg_garage, "bedroom": bg_bedroom,
             "field": bg_field, "bank": bg_bank, "house": bg_house, "street": bg_street}
OUTDOOR = {"field", "house", "street", "giza", "quarry", "nile", "desert", "jungle", "river", "wetland", "clearing"}


def _tint(img, mul):
    r, g, b = img.split()[:3]
    return Image.merge("RGB", [ch.point(lambda v, k=k: int(v * k)) for ch, k in zip((r, g, b), mul)])


ZOOM = 1.06


def draw_location(location: str, time: str = "day", sign: str | None = None, zoom: float = ZOOM) -> Image.Image:
    """Background, drawn a little larger than the frame so the camera can pan across it."""
    if location == "phone":
        left = draw_location("kitchen", time, None, 1.0).crop((270, 0, 810, FH))
        img = Image.new("RGBA", (FW * SS, FH * SS), (255, 255, 255, 255))
        bg_garage(Pen(img), time, sign, narrow=True)
        right = _tint(_shrink(img, FW, FH).convert("RGB"), TINT_IN.get(time, (1, 1, 1))).crop((270, 0, 810, FH))
        img = Image.new("RGB", (FW, FH))
        img.paste(left, (0, 0))
        img.paste(right, (540, 0))
        ImageDraw.Draw(img).rectangle((532, 0, 548, FH), fill=(250, 250, 250))
        return img
    img = Image.new("RGBA", (FW * SS, FH * SS), (255, 255, 255, 255))
    LOCATIONS.get(location, bg_living)(Pen(img), time, sign)
    w, h = int(FW * zoom), int(FH * zoom)
    out = _shrink(img, w, h).convert("RGB")
    tint = (TINT_OUT if location in OUTDOOR else TINT_IN).get(time)
    if tint:
        out = _tint(out, tint)
    # Soft darkening at the top, so the white captions read on any background.
    shadow = Image.new("L", (1, h), 0)
    for y in range(h):
        a = max(0.0, 1 - abs(y / zoom - 560) / 420)
        shadow.putpixel((0, y), int(75 * a))
    out.paste((0, 0, 0), (0, 0), shadow.resize((w, h)))
    return out
