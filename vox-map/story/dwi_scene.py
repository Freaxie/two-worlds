"""The Island Sale That Settled Greenland (Danish West Indies, 1867-1933): timeline."""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import dwi_scene_map as M  # noqa: E402  (configures geo)

import cv2  # noqa: E402
import numpy as np  # noqa: E402

import engine as E  # noqa: E402
import figures as F  # noqa: E402
import geo  # noqa: E402
import ink  # noqa: E402
import paper  # noqa: E402
from dwi_shapes import ISLANDS, ISLANDS_BOX  # noqa: E402
from kalmyk_scene import cutout, last_voice_s  # noqa: E402
from mapview import INK, YELLOW, BEIGE, MapStore  # noqa: E402

OFFSET, HOLD = 0.40, 1.3
MASTER = os.path.join(ROOT, "build/dwi/master")
CPH, BERLIN, HAGUE = (12.57, 55.68), (13.4, 52.52), (4.3, 52.08)
NYC, WASH, STT = (-74.0, 40.71), (-77.04, 38.91), (-64.93, 18.34)
VI = (-64.8, 18.1)
GREEN_C = (-41.0, 70.0)


# ------------------------------------------------------------------ inset map of the three islands
class Inset:
    W, H, M = 430, 560, 34

    def __init__(self):
        lo0, la0, lo1, la1 = ISLANDS_BOX
        k = math.cos(math.radians(18.0))
        sx = (self.W - 2 * self.M) / ((lo1 - lo0) * k)
        sy = (self.H - 2 * self.M - 40) / (la1 - la0)
        self.s = min(sx, sy)
        self.lo0, self.la1, self.k = lo0, la1, k

    def px(self, lon, lat):
        return (self.M + (lon - self.lo0) * self.k * self.s, self.M + 40 + (self.la1 - lat) * self.s)

    def build(self):
        W, H = self.W, self.H
        land = np.zeros((H, W), np.uint8)
        dwi = np.zeros((H, W), np.uint8)
        rings = []
        for r in ISLANDS:
            p = np.array([self.px(lo, la) for lo, la in r])
            rings.append(p)
            pts = np.round(p * 8).astype(np.int32)
            cv2.fillPoly(land, [pts], 255, cv2.LINE_AA, 3)
            c = np.mean(r, axis=0)
            if c[1] < 18.38:                       # Danish islands (the BVI lie further north)
                cv2.fillPoly(dwi, [pts], 255, cv2.LINE_AA, 3)
        lf = land.astype(np.float32) / 255
        water = (lf < 0.5).astype(np.uint8)
        d = cv2.distanceTransform(water, cv2.DIST_L2, 5)
        ink_ = sum(np.clip(1.3 - np.abs(d - r), 0, 1) for r in (6, 13, 22))
        yy, xx = np.mgrid[:H, :W].astype(np.float32)
        wm = np.mod(yy - 2 * np.sin(xx / 30), 11)
        wave = np.clip(1.1 - np.minimum(wm, 11 - wm), 0, 1) * (d > 28)
        ink_ = np.maximum(ink_, wave * 0.8) * (1 - lf)
        hm = np.mod((xx + yy) / 1.414, 7)
        hatch = np.clip(1.0 - np.minimum(hm, 7 - hm), 0, 1) * lf
        ink_ = np.maximum(ink_, hatch * 0.85)
        for p in rings:
            cv2.polylines(ink_, [np.round(p * 8).astype(np.int32)], True, 1.0, 3, cv2.LINE_AA, 3)
        cv2.rectangle(ink_, (8, 8), (W - 9, H - 9), 1.0, 3, cv2.LINE_AA)
        cv2.rectangle(ink_, (16, 16), (W - 17, H - 17), 1.0, 1, cv2.LINE_AA)
        labels = [("St Thomas", -64.93, 18.43), ("St John", -64.74, 18.25), ("St Croix", -64.78, 17.62)]
        self.label_px = {}
        for name, lo, la in labels:
            m = paper.text_img(name, "caslon_italic", 26)
            x, y = self.px(lo, la)
            x0, y0 = int(x - m.shape[1] / 2), int(y - m.shape[0] / 2)
            sub = ink_[y0:y0 + m.shape[0], x0:x0 + m.shape[1]]
            halo = cv2.dilate(m, np.ones((7, 7), np.uint8))
            sub[:] = np.maximum(sub * (1 - halo), m)
            self.label_px[name] = (x, y)
        t = paper.text_img("THE DANISH WEST INDIES", "caslon", 22, tracking=0.18)
        ink_[30:30 + t.shape[0], (W - t.shape[1]) // 2:(W - t.shape[1]) // 2 + t.shape[1]] = np.maximum(
            ink_[30:30 + t.shape[0], (W - t.shape[1]) // 2:(W - t.shape[1]) // 2 + t.shape[1]], t)
        self.ink = np.clip(ink_, 0, 1)
        self.paint = cv2.GaussianBlur(dwi.astype(np.float32) / 255, (0, 0), 1.2)
        al = paper.torn_rect(W, H, jag=1.2, seed=91)[4:4 + H, 4:4 + W]
        self.alpha = al
        base = paper.paper_rgb((H, W), BEIGE, 91)
        self.base = base + (INK - base) * self.ink[..., None]
        return self

    def sprite(self, p):
        rgb = self.base.copy()
        if p > 0:
            ys = np.arange(self.H, dtype=np.float32)[:, None]
            reveal = np.clip((ys - (self.H - p * self.H)) / 18 + 0.5, 0, 1)
            a = 0.9 * self.paint * reveal
            rgb *= 1 - a[..., None] * (1 - YELLOW / 255)
        return paper.Sprite(rgb, self.alpha)


class InsetEl(E.Pinned):
    kind = "paper"

    def __init__(self, inset, lon, lat, dx, dy, start, end, paint_start, z=40):
        super().__init__(lon, lat, dx, dy, start, end, z)
        self.inset, self.paint_start, self.cache = inset, paint_start, {}

    def draw(self, frame, f, cam):
        p = 0.0 if f < self.paint_start else min(1.0, (f - self.paint_start + 2) / 16)
        key = round(p, 3)
        if key not in self.cache:
            self.cache[key] = self.inset.sprite(p)
        x, y = self.pos(cam)
        bx, by, br = E.boil(self.id, f)
        paper.composite(frame, self.cache[key], x + bx, y + by, E.slap_scale(f, self.start), 1.5 + br)

    def events(self):
        return [(self.start, "slap", {}), (self.paint_start, "paint", {"dur": 16})]


class LeaderEl(E.El):
    """Thin ink leader lines from a map point to the inset's corners."""
    kind = "ink"
    is_ink = True

    def __init__(self, lonlat, corners, start, end, dur=10, z=39):
        super().__init__(start, end, z)
        self.ll, self.corners, self.dur = lonlat, corners, dur

    def draw_cov(self, cov, f, cam):
        x, y = (float(v) for v in cam.project(*self.ll))
        rev = geo.smoothstep((f - self.start + 2) / self.dur)
        for k, (cx, cy) in enumerate(self.corners):
            ink.marker(cov, [(x, y), (x + cx, y + cy)], 3.0, rev, self.id + k, smooth=False)

    def events(self):
        return [(self.start, "scratch", {"dur": self.dur})]


def yellowed(spr, amt=0.75):
    spr.rgb = spr.rgb * (1 - amt * spr.alpha[..., None] * (1 - YELLOW / 255))
    return spr


def build(root=ROOT):
    cue = E.Cues(os.path.join(MASTER, "words.json"), OFFSET)
    n = int(math.ceil((OFFSET + last_voice_s(os.path.join(MASTER, "narration.wav")) + HOLD) * geo.FPS))
    els = []
    add = els.append

    cam = E.Camera(-64.5, 19.5, 1.35)
    m1 = cue("s3", "They") - 4
    m2 = cue("s7", "On") - 4
    m3 = cue("s8", "That") - 4
    m4 = cue("s9", "changed") - 6
    m5 = cue("s10", "footnote") - 4
    m6 = cue("s12", "Three") - 8
    cam.move(m1, m1 + 24, -26.0, 38.0, 0.25)
    cam.move(m2, m2 + 24, -74.0, 40.7, 1.35)
    cam.move(m3, m3 + 24, 10.0, 55.5, 1.35)
    cam.move(m4, m4 + 24, -26.0, 38.0, 0.25)
    cam.move(m5, m5 + 24, -48.0, 62.0, 0.28)
    cam.move(m6, m6 + 24, -35.0, 50.0, 0.196)

    # ---------------- Beat 1: $25,000,000 in gold for three islands
    add(E.SpriteEl(paper.tag("1917", 26, 1), -73.6, 23.9, 0, 0, cue("s1", "1917"), m1, angle=-3, z=25))
    add(E.RansomEl("$25,000,000", -69.6, 22.9, 0, 0, cue("s1", "twenty-five"), m1, height=104, interval=3, seed=2))
    add(E.SpriteEl(yellowed(cutout(F.coins(), 3)), -71.0, 21.3, 0, 0, cue("s1", "gold"), m1, z=14))
    inset = Inset().build()
    ox, oy = 465, -225
    isl = cue("s1", "islands")
    add(InsetEl(inset, *VI, ox, oy, isl - 6, m1, cue("s2", "Danish")))
    add(LeaderEl(VI, [(ox - Inset.W / 2 + 6, oy - Inset.H / 2 + 8), (ox - Inset.W / 2 + 6, oy + Inset.H / 2 - 8)],
                 isl, m1))
    for word, name in (("Thomas", "St Thomas"), ("John", "St John"), ("Croix", "St Croix")):
        lx, ly = inset.label_px[name]
        add(E.InkCircleEl(*VI, ox - Inset.W / 2 + lx, oy - Inset.H / 2 + ly, 78, 26,
                          cue("s2", word), 8, m1, z=45, width=4.5))

    # ---------------- Beat 2: Denmark, 7,554 km away
    a0 = m1 + 24
    add(E.InkPathEl([STT, (-30.0, 48.0), CPH], a0, 16, m2, width=5.0, dash=(27, 19), z=6))
    km = round(geo.gc_km(STT[1], STT[0], CPH[1], CPH[0]))
    add(E.SpriteEl(paper.tag(f"{km:,} KM", 24, 4), -30.0, 48.0, 0, -36, a0 + 16, m2, angle=-4, z=25))
    dk = cue("s3", "Denmark")
    add(E.SpriteEl(cutout(F.king(), 5), *CPH, 70, 120, dk, m2, z=12))
    add(E.SpriteEl(paper.tag("DENMARK", 24, 6), *CPH, 70, 228, dk + 4, m2, z=25))
    add(E.InkCircleEl(*CPH, 70, 128, 100, 118, dk + 10, 12, m2))
    add(E.SpriteEl(cutout(F.ship_vignette(), 7), *STT, 0, 60, a0 + 6, m2, scale=0.8, z=12))

    # ---------------- Beat 3: earlier attempts, the 32-32 tie, the German fear
    tr = cue("s4", "America")
    add(E.SpriteEl(cutout(F.diplomat(), 8), *WASH, -40, -170, tr, m2, z=12))
    add(E.InkPathEl([(-75.5, 37.5), (-71.0, 27.0), (-65.6, 19.4)], cue("s4", "buy"), 12, m2, arrow=True, z=7))
    add(E.SpriteEl(paper.tag("1867", 24, 9), -71.0, 27.0, 70, 0, cue("s4", "before") - 4, m2, angle=3, z=25))
    y02 = cue("s5", "1902")
    add(E.SpriteEl(paper.taped(paper.clipping("DANISH SALE FAILS", "Upper house deadlocked, 32 to 32", seed=10), 10),
                   *CPH, -200, 340, y02 + 2, m2, angle=-4, z=30))
    add(E.SpriteEl(paper.tag("1902", 24, 11), *CPH, -440, 230, y02 + 8, m2, z=35))
    add(E.RansomEl("32–32", -50.0, 52.0, 0, 0, cue("s5", "thirty-two", 0), m2, height=112, seed=12))
    ww = cue("s6", "World")
    add(E.SpriteEl(paper.tag("1914–1918", 24, 13), *BERLIN, 70, 70, ww, m2, angle=-2, z=25))
    gm = cue("s6", "Germany")
    gpath = [(4.0, 50.0), (-20.0, 36.0), (-45.0, 26.0), (-63.6, 19.2)]
    add(E.InkPathEl(gpath, gm, 14, m2, arrow=True, z=7))
    ub = cutout(F.uboat(), 14)
    add(E.MoverEl(ub, gpath, gm + 4, gm + 44, gm + 2, m2, scale=0.62, flip_sprite=_mirror(ub), z=31))
    add(E.SpriteEl(paper.tag("GERMAN NAVAL BASE?", 22, 15), -20.0, 36.0, 0, 50, gm + 18, m2, angle=3, z=25))

    # ---------------- Beat 4: 4 August 1916, New York
    b4 = m2 + 24
    add(E.CardEl(["4 August 1916"], "FIG. 04", b4, m3, b4 + 2))
    add(E.SpriteEl(paper.taped(cutout(F.document(5), 16, documents=True), 16), *NYC, 260, -150, b4 + 10, m3, angle=-3, z=14))
    add(E.SpriteEl(paper.tag("TREATY OF CESSION", 24, 17), *NYC, 260, -52, b4 + 16, m3, z=25))
    add(E.SpriteEl(yellowed(cutout(F.coins(), 18)), *NYC, 470, 30, b4 + 22, m3, z=15))
    add(E.SpriteEl(paper.stamp("DANSK VESTINDIEN", "1916", seed=19), *NYC, 90, 170, b4 + 28, m3, angle=6, z=16))
    tt = cue("s7", "treaty")
    add(E.SplashEl(*NYC, 330, -100, 70, tt, m3, seed=20))
    add(E.RansomEl("$25M IN GOLD", -66.5, 36.6, 0, 0, tt + 4, m3, height=90, interval=3, seed=21))
    add(E.InkPathEl([(-73.6, 40.2), (-71.3, 39.1), (-69.0, 39.6)], cue("s7", "New"), 8, m3, arrow=True, z=7))

    # ---------------- Beat 5: December 1916 referendum in Denmark
    b5 = m3 + 24
    add(E.SpriteEl(paper.tag("14 DEC 1916", 24, 22), *CPH, 40, -70, b5 + 2, m4, angle=-3, z=25))
    add(E.SpriteEl(paper.taped(paper.ballot(seed=23), 23), *CPH, -360, -40, cue("s8", "voters"), m4, angle=-5, z=14))
    add(E.InkCircleEl(*CPH, -400, -64, 64, 50, cue("s8", "approved"), 10, m4, z=45))
    add(E.RansomEl("64%", 3.2, 58.2, 0, 0, cue("s8", "sixty-four"), m4, height=120, seed=24))
    add(E.NoteEl("a clear yes", *CPH, -600, 130, cue("s8", "thirty-six"), m4, size=58, angle=-4))

    # ---------------- Beat 6: 31 March 1917, the islands change hands (deed flies Copenhagen -> St Thomas)
    add(E.SpriteEl(paper.tag("31 MAR 1917", 24, 25), *CPH, 40, -70, cue("s9", "thirty-first"), m4, angle=-3, z=26))
    deed = paper.taped(cutout(F.document(3), 26, documents=True), 26)
    route = [CPH, (-5.0, 52.0), (-30.0, 40.0), (-55.0, 25.0), STT]
    d0 = m4 + 22
    add(E.InkPathEl(route, d0, 34, m5, width=5.0, dash=(27, 19), z=6))
    add(E.MoverEl(deed, route, d0 + 2, d0 + 36, d0, m5, scale=0.62, z=31))
    add(E.SpriteEl(paper.tag("ST THOMAS · 31 MAR 1917", 22, 27), *STT, 0, 74, d0 + 36, m5, z=25))
    add(E.SpriteEl(cutout(F.diplomat(), 28), *WASH, -40, -170, d0 + 30, m5, z=12))
    w6 = cue("s9", "entered")
    add(E.XEl(*WASH, 0, 0, w6, m5, z=40))
    add(E.SpriteEl(paper.tag("WASHINGTON 1917 · WAR", 22, 29), *WASH, 0, 56, w6 + 6, m5, z=25))

    # ---------------- Beat 7: the footnote (declaration flies New York -> Greenland)
    b7 = m5 + 24
    decl = paper.taped(cutout(F.document(4, seal=False), 30, documents=True), 30)
    gpath2 = [NYC, (-66.0, 52.0), (-52.0, 63.0), GREEN_C]
    add(E.SpriteEl(paper.tag("4 AUG 1916", 24, 31), *NYC, 90, -50, cue("s10", "same"), m6, angle=-3, z=25))
    dd = cue("s10", "declared")
    add(E.InkPathEl(gpath2, dd, 30, n, width=5.0, dash=(27, 19), z=6))
    add(E.MoverEl(decl, gpath2, dd + 2, dd + 32, cue("s10", "same"), m6, scale=0.7, z=31))
    paint = E.PaintSweep(M.FEATURED, cue("s10", "Greenland"))
    add(E.NoteEl("\"will not object\"", -74.0, 49.5, 0, 0, cue("s10", "object"), m6, size=60, angle=-5))

    # ---------------- Beat 8: 1933 ruling, payoff
    yc = cue("s11", "1933")
    add(E.InkPathEl([HAGUE, (-14.0, 62.0), (-30.0, 70.0)], yc, 14, n, arrow=True, z=7))
    add(E.SpriteEl(paper.tag("THE HAGUE 1933", 24, 32), *HAGUE, -150, 50, yc + 6, m6, angle=-2, z=25))
    add(E.InkCircleEl(*GREEN_C, 0, -10, 330, 260, cue("s11", "whole"), 14, n, width=5.5))
    add(E.RansomEl("GREENLAND", -41.0, 58.0, 0, 0, cue("s12", "biggest"), n, height=84, interval=3, seed=40))
    add(E.SpriteEl(yellowed(cutout(F.coins(), 41)), *STT, -40, -90, cue("s12", "gold"), n, scale=0.7, z=14))
    add(E.SheetEl("Three islands, sold for gold. In the fine print: Greenland.", "Greenland",
                  cue("s12", "fine") - 6, cue("s12", "Earth") - 2, n))
    sc = E.Scene(cam, els, paint, n, MapStore(os.path.join(root, "build/dwi/map")))
    sc.music_cuts = lambda mv, fr: {"b2": fr(mv[0][0]), "b4": fr(mv[1][0]), "b5": fr(mv[2][0]),
                                    "b6": fr(mv[3][0]), "b7": fr(mv[4][0]), "b8": fr(mv[5][0])}
    return sc


def _mirror(spr):
    from kalmyk_scene import mirror
    return mirror(spr)
