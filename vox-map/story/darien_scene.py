"""The Colony That Cost Scotland Its Independence (Darien, 1695-1707): timeline."""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import darien_scene_map as M  # noqa: E402  (configures geo)

import cv2  # noqa: E402
import numpy as np  # noqa: E402

import engine as E  # noqa: E402
import figures as F  # noqa: E402
import geo  # noqa: E402
import ink  # noqa: E402
import paper  # noqa: E402
from darien_shapes import DARIEN, DARIEN_BOX  # noqa: E402
from dwi_scene import LeaderEl, yellowed  # noqa: E402
from kalmyk_scene import cutout, last_voice_s, mirror  # noqa: E402
from mapview import BEIGE, INK, YELLOW, MapStore  # noqa: E402

OFFSET, HOLD = 0.40, 1.3
MASTER = os.path.join(ROOT, "build/darien/master")
EDI, LEITH, LONDON, HAMBURG = (-3.19, 55.95), (-3.17, 55.98), (-0.13, 51.51), (9.99, 53.55)
DARIEN_PT = (-77.66, 8.89)               # Caledonia Bay (approximate)
JAMAICA = (-77.3, 18.1)


# ------------------------------------------------------------------ inset: Caledonia Bay
class DarienInset:
    W, H, M = 600, 500, 30

    def __init__(self):
        lo0, la0, lo1, la1 = DARIEN_BOX
        self.k = math.cos(math.radians(9.0))
        self.s = min((self.W - 2 * self.M) / ((lo1 - lo0) * self.k), (self.H - 2 * self.M - 40) / (la1 - la0))
        self.lo0, self.la1 = lo0, la1

    def px(self, lon, lat):
        return self.M + (lon - self.lo0) * self.k * self.s, self.M + 40 + (self.la1 - lat) * self.s

    def build(self):
        W, H = self.W, self.H
        land = np.zeros((H, W), np.uint8)
        rings = [np.array([self.px(lo, la) for lo, la in r]) for r in DARIEN]
        for p in rings:
            cv2.fillPoly(land, [np.round(p * 8).astype(np.int32)], 255, cv2.LINE_AA, 3)
        lf = land.astype(np.float32) / 255
        d = cv2.distanceTransform((lf < 0.5).astype(np.uint8), cv2.DIST_L2, 5)
        ink_ = sum(np.clip(1.3 - np.abs(d - r), 0, 1) for r in (6, 13, 22))
        yy, xx = np.mgrid[:H, :W].astype(np.float32)
        wm = np.mod(yy - 2 * np.sin(xx / 30), 11)
        ink_ = np.maximum(ink_, np.clip(1.1 - np.minimum(wm, 11 - wm), 0, 1) * (d > 28) * 0.8) * (1 - lf)
        hm = np.mod((xx + yy) / 1.414, 9)
        ink_ = np.maximum(ink_, np.clip(1.0 - np.minimum(hm, 9 - hm), 0, 1) * lf * 0.8)
        for p in rings:
            cv2.polylines(ink_, [np.round(p * 8).astype(np.int32)], True, 1.0, 3, cv2.LINE_AA, 3)
        cv2.rectangle(ink_, (8, 8), (W - 9, H - 9), 1.0, 3, cv2.LINE_AA)
        cv2.rectangle(ink_, (16, 16), (W - 17, H - 17), 1.0, 1, cv2.LINE_AA)
        self.marks = {}
        for name, lo, la, dx, dy in (("Fort St Andrew", -77.655, 8.885, 0, 46), ("New Edinburgh", -77.70, 8.935, -10, -40)):
            x, y = self.px(lo, la)
            cv2.circle(ink_, (int(x * 8), int(y * 8)), 7 * 8, 1.0, -1, cv2.LINE_AA, 3)
            m = paper.text_img(name, "caslon_italic", 24)
            x0, y0 = int(x + dx - m.shape[1] / 2), int(y + dy - m.shape[0] / 2)
            sub = ink_[y0:y0 + m.shape[0], x0:x0 + m.shape[1]]
            sub[:] = np.maximum(sub * (1 - cv2.dilate(m, np.ones((7, 7), np.uint8))), m)
            self.marks[name] = (x, y)
        t = paper.text_img("NEW CALEDONIA", "caslon", 24, tracking=0.2)
        x0 = (W - t.shape[1]) // 2
        ink_[28:28 + t.shape[0], x0:x0 + t.shape[1]] = np.maximum(ink_[28:28 + t.shape[0], x0:x0 + t.shape[1]], t)
        base = paper.paper_rgb((H, W), BEIGE, 77)
        self.rgb = base + (INK - base) * np.clip(ink_, 0, 1)[..., None]
        self.alpha = paper.torn_rect(W, H, jag=1.2, seed=77)[4:4 + H, 4:4 + W]
        self.sprite = paper.taped(paper.Sprite(self.rgb, self.alpha), 77)
        return self


class PolyPaintEl(E.El):
    """Yellow multiply paint over lon/lat polygons, swept south-to-north over 16 frames."""
    kind = "paint"

    def __init__(self, polys, start, end, z=1):
        super().__init__(start, end, z)
        self.polys = polys

    def draw(self, frame, f, cam):
        m = np.zeros(frame.shape[:2], np.uint8)
        pts = [np.round(cam.project_pts(p) * 8).astype(np.int32) for p in self.polys]
        cv2.fillPoly(m, pts, 255, cv2.LINE_AA, 3)
        cov = cv2.GaussianBlur(m.astype(np.float32) / 255, (0, 0), 1.5)
        allp = np.vstack([cam.project_pts(p) for p in self.polys])
        top, bot = allp[:, 1].min() - 10, allp[:, 1].max() + 10
        p = geo.smoothstep((f - self.start + 2) / 16)
        yy = np.arange(frame.shape[0], dtype=np.float32)[:, None]
        cov *= np.clip((yy - (bot - p * (bot - top))) / 14 + 0.5, 0, 1)
        a = (0.9 * cov)[..., None]
        frame[:] = frame * (1 - a * (1 - YELLOW / 255))

    def events(self):
        return [(self.start, "paint", {"dur": 16})]


def build(root=ROOT):
    cue = E.Cues(os.path.join(MASTER, "words.json"), OFFSET)
    n = int(math.ceil((OFFSET + last_voice_s(os.path.join(MASTER, "narration.wav")) + HOLD) * geo.FPS))
    els = []
    add = els.append

    WIDE = (-42.0, 33.0, 0.25)
    cam = E.Camera(-3.5, 56.3, 1.0)
    m1 = cue("s2", "Next") - 8
    m2 = cue("s6", "In") - 4
    m3 = cue("s6", "bound") - 4
    m4 = cue("s6", "Isthmus") + 2
    m5 = cue("s11", "In") - 4
    m6 = cue("s12", "Seven") - 6
    cam.move(m1, m1 + 24, -12.0, 52.0, 0.55)
    cam.move(m2, m2 + 24, -3.0, 56.0, 1.35)
    cam.move(m3, m3 + 24, *WIDE)
    cam.move(m4, m4 + 24, -77.0, 10.5, 1.35)
    cam.move(m5, m5 + 24, *WIDE)
    cam.move(m6, m6 + 24, -5.0, 54.0, 0.75)

    # ---------------- Beat 1: a small, poor kingdom (Scotland painted on "Scotland")
    add(E.RansomEl("1698", -13.2, 61.4, 0, 0, cue("s1", "1698"), m1, height=118, seed=1))
    add(E.SpriteEl(cutout(F.thistle(), 2), 1.6, 58.5, 0, 0, cue("s1", "kingdom"), m1, z=12))
    add(E.SpriteEl(paper.tag("KINGDOM OF SCOTLAND", 24, 3), 1.6, 58.5, 0, 118, cue("s1", "kingdom") + 6, m1, angle=-3, z=25))
    add(E.InkPathEl([(-6.6, 56.6), (-11.0, 57.4), (-16.0, 56.9)], cue("s1", "empire"), 12, m1, arrow=True, z=7))
    add(E.SpriteEl(paper.tag("AN EMPIRE?", 24, 4), -14.0, 56.2, 0, 0, cue("s1", "empire") + 10, m1, angle=4, z=25))
    paint = E.PaintSweep(M.FEATURED, cue("s1", "Scotland"))

    # ---------------- Beat 2: England next door (colonies, the East India Company)
    b2 = m1 + 24
    add(E.InkPathEl([EDI, (-0.4, 54.2), LONDON], b2, 12, m3, width=5.0, dash=(27, 19), z=6))
    km = round(geo.gc_km(EDI[1], EDI[0], LONDON[1], LONDON[0]), -1)
    add(E.SpriteEl(paper.tag(f"{int(km)} KM", 24, 5), 0.9, 54.4, 0, 0, b2 + 12, m2, angle=-4, z=25))
    eng = cue("s2", "England")
    add(E.SpriteEl(cutout(F.merchant(), 6), *LONDON, 150, 110, eng, m2, z=12))
    col = cue("s2", "colonies")
    add(E.InkPathEl([(-1.5, 50.9), (-15.0, 47.5), (-38.0, 44.0)], col, 12, m2, arrow=True, z=7))
    add(E.SpriteEl(paper.tag("COLONIES IN THE AMERICAS", 22, 7), -27.0, 46.6, 0, -34, col + 10, m2, angle=-3, z=25))
    eic = cue("s2", "East")
    add(E.SpriteEl(paper.tag("EAST INDIA COMPANY", 24, 8), *LONDON, 150, 222, eic, m2, z=25))
    add(E.InkCircleEl(*LONDON, 150, 116, 100, 120, cue("s2", "Company"), 12, m2))
    add(E.NoteEl("no rivals", *LONDON, 260, 0, cue("s2", "rivals"), m2, size=60, angle=-5))

    # ---------------- Beat 3: the Company of Scotland, investors scared off, £400,000
    yr = cue("s3", "1695")
    add(E.SpriteEl(paper.taped(paper.certificate("COMPANY OF SCOTLAND", "Trading to Africa and the Indies", seed=9), 9),
                   *EDI, -330, -60, yr + 2, m2, angle=-4, z=14))
    add(E.SpriteEl(paper.tag("1695", 26, 10), *EDI, -470, -150, yr + 8, m2, angle=-6, z=26))
    add(E.InkPathEl([(1.0, 50.7), (5.0, 51.6), (9.0, 53.0)], cue("s4", "pressure"), 12, m2, arrow=True, z=7))
    add(E.XEl(*LONDON, 0, -30, cue("s4", "London"), m2, z=40))
    add(E.SpriteEl(paper.tag("LONDON INVESTORS", 22, 11), *LONDON, -40, -88, cue("s4", "London") + 6, m2, z=25))
    add(E.XEl(*HAMBURG, 0, 0, cue("s4", "Hamburg"), m2, z=40))
    add(E.SpriteEl(paper.tag("HAMBURG INVESTORS", 22, 12), *HAMBURG, -20, -58, cue("s4", "Hamburg") + 6, m2, z=25))
    add(E.SpriteEl(yellowed(cutout(F.coins(), 13)), *EDI, -150, 120, cue("s5", "raised"), m2, z=15))
    add(E.RansomEl("£400,000", -22.0, 61.6, 0, 0, cue("s5", "four"), m2, height=110, interval=3, seed=14))
    add(E.NoteEl("about 1/4 of liquid wealth", -32.5, 54.6, 0, 0, cue("s5", "quarter"), m2, size=56, angle=-3))

    # ---------------- Beat 4: July 1698, five ships leave Leith -> Darien
    b4 = m2 + 24
    add(E.CardEl(["July 1698"], "FIG. 04", b4, m3, b4 + 2))
    ship = cutout(F.tall_ship(), 15)
    five = cue("s6", "five")
    for k, (lo, la) in enumerate([(0.8, 57.8), (3.2, 57.6), (1.6, 56.6), (4.0, 56.3), (2.4, 55.3)]):
        add(E.SpriteEl(ship, lo, la, 0, 0, five + 2 + k * 4, m3, scale=0.62, z=12 + k))
    add(E.SpriteEl(paper.tag("LEITH", 24, 16), *LEITH, 70, 34, cue("s6", "Leith"), m3, z=25))
    add(E.RansomEl("1,200", 5.6, 53.3, 0, 0, cue("s6", "twelve"), m3, height=110, seed=17))
    add(E.SpriteEl(paper.tag("SETTLERS", 24, 18), 5.6, 53.3, 0, 86, cue("s6", "settlers") + 4, m3, z=25))
    t0 = m3 + 20
    voyage = [LEITH, (-12.0, 50.0), (-35.0, 30.0), (-60.0, 15.0), DARIEN_PT]
    add(E.InkPathEl(voyage, t0, 34, m5 + 24, width=5.0, dash=(27, 19), z=5, sfx="trail"))
    add(E.MoverEl(ship, voyage, t0, t0 + 34, t0, m4, scale=0.5, flip_sprite=mirror(ship), z=30))
    add(E.SpriteEl(paper.tag("JUL–NOV 1698", 24, 19), -35.0, 30.0, 0, -50, t0 + 10, m4, angle=-3, z=25))

    # ---------------- Beat 4b: New Caledonia (inset map of Caledonia Bay)
    b4b = m4 + 24
    inset = DarienInset().build()
    ox, oy = 330, -250
    ins_st = cue("s7", "it")
    add(E.SpriteEl(inset.sprite, *DARIEN_PT, ox, oy, ins_st, m5, angle=1.5, z=40))
    add(LeaderEl(DARIEN_PT, [(ox - inset.W / 2 + 8, oy + inset.H / 2 - 8), (ox - inset.W / 2 + 8, oy - inset.H / 2 + 8)],
                 ins_st + 2, m5))
    add(E.SpriteEl(paper.tag("NOV 1698", 24, 20), *DARIEN_PT, 60, 70, ins_st + 6, cue("s9", "abandoned"), z=45))
    for word, name in (("Andrew", "Fort St Andrew"), ("Edinburgh", "New Edinburgh")):
        mx, my = inset.marks[name]
        add(E.InkCircleEl(*DARIEN_PT, ox - inset.W / 2 + mx, oy - inset.H / 2 + my, 26, 26, cue("s7", word), 8, m5,
                          z=46, width=4.5))
    add(E.SpriteEl(ship, *DARIEN_PT, -70, 40, b4b, cue("s9", "abandoned"), scale=0.55, z=31))

    # ---------------- Beat 5: fever, hunger, no help; abandoned, ~300 survive
    fv = cue("s8", "fever")
    add(E.SpriteEl(cutout(F.graves(), 21), *DARIEN_PT, -260, 120, fv, m5, z=14))
    add(E.NoteEl("fever & hunger", *DARIEN_PT, -470, 210, fv + 6, m5, size=58, angle=-4))
    hp = cue("s8", "ordered")
    add(E.InkPathEl([(-77.4, 16.2), (-77.6, 13.4), (-77.7, 10.4)], hp - 4, 12, m5, arrow=True, z=7))
    add(E.XEl(-77.55, 13.3, 0, 0, cue("s8", "not"), m5, z=40))
    add(E.SpriteEl(paper.tag("FROM ENGLAND'S COLONIES: NO HELP", 22, 22), -77.5, 14.9, 0, 0, hp + 6, m5, angle=-2, z=25))
    ab = cue("s9", "abandoned")
    add(E.MoverEl(ship, [DARIEN_PT, (-74.5, 11.0), (-70.0, 13.5)], ab, ab + 24, ab, cue("s10", "A"), scale=0.55, z=31))
    add(E.SpriteEl(paper.tag("JULY 1699", 24, 23), *DARIEN_PT, 60, 70, ab + 4, cue("s10", "arrived"), z=25))
    add(E.RansomEl("~300", -83.0, 12.6, 0, 0, cue("s9", "three"), m5, height=104, seed=24))
    add(E.SpriteEl(paper.tag("SURVIVED", 24, 25), -83.0, 12.6, 0, 82, cue("s9", "survived"), m5, z=25))

    # ---------------- Beat 6: second fleet, ruins, Spanish siege, April 1700
    sf_ = cue("s10", "second")
    add(E.MoverEl(ship, [(-70.0, 13.5), (-74.5, 11.0), DARIEN_PT], sf_, sf_ + 22, sf_, cue("s10", "left"), scale=0.55,
                  flip_sprite=mirror(ship), z=31))
    add(E.SpriteEl(paper.tag("30 NOV 1699", 24, 26), *DARIEN_PT, 60, 70, cue("s10", "arrived"), m5, z=26))
    sp = cue("s10", "Spanish")
    add(E.SpriteEl(cutout(F.soldier(), 27), -79.4, 8.6, -60, -40, sp, m5, z=14))
    add(E.SpriteEl(cutout(F.soldier(), 28), -75.5, 10.4, 40, -70, sp + 6, m5, z=14))
    ring = [(DARIEN_PT[0] + 1.3 * math.cos(t), DARIEN_PT[1] + 1.0 * math.sin(t)) for t in [0.3 + k * 0.42 for k in range(14)]]
    add(E.InkPathEl(ring, cue("s10", "siege"), 12, m5, arrow=True, z=8))
    add(E.SpriteEl(paper.tag("SPANISH SIEGE", 24, 29), -79.4, 8.6, -60, 74, sp + 10, m5, z=25))
    add(E.SpriteEl(paper.tag("APRIL 1700", 24, 30), *DARIEN_PT, 60, 120, cue("s10", "April"), m5, z=26))
    left = cue("s10", "left")
    add(E.SpriteEl(cutout(F.tall_ship(tilt=-24), 31), *DARIEN_PT, -70, 40, left, m5, scale=0.55, z=32))

    # ---------------- Beat 7: the cost
    two = cue("s11", "two")
    add(E.XEl(*DARIEN_PT, 0, 0, two - 8, n, z=40))
    add(E.SpriteEl(paper.tag("DARIEN 1700", 22, 32), *DARIEN_PT, 70, -46, two - 2, m6, z=25))
    add(E.RansomEl("2,000+", -50.0, 21.0, 0, 0, two, m6, height=104, seed=33))
    add(E.SpriteEl(paper.tag("DEAD", 24, 34), -50.0, 21.0, 0, 82, cue("s11", "died"), m6, z=25))
    gone = cue("s11", "gone")
    add(E.XEl(*EDI, 0, 0, gone - 4, m6 + 24, z=40))
    add(E.SpriteEl(paper.tag("THE MONEY: GONE", 22, 35), *EDI, 0, -54, gone, m6, z=25))

    # ---------------- Beat 8: union, the Equivalent, Great Britain
    b8 = m6 + 24
    vt = cue("s12", "voted")
    act = paper.taped(paper.certificate("ARTICLES OF UNION", "Scotland and England · 1707", seed=36), 36)
    add(E.SpriteEl(paper.tag("1707", 26, 37), *EDI, 120, -40, cue("s12", "Scotland's"), n, angle=-5, z=26))
    add(E.InkPathEl([EDI, (-1.0, 53.7), LONDON], vt, 26, n, width=5.0, dash=(27, 19), z=6))
    add(E.MoverEl(act, [EDI, (-1.0, 53.7), LONDON], vt + 2, vt + 28, cue("s12", "Scotland's"), n, dx=210, dy=-60,
                  scale=0.62, z=31))
    eq = cue("s13", "Equivalent")
    add(E.RansomEl("£398,085 10s", -13.5, 49.0, 0, 0, eq, n, height=84, interval=3, seed=38))
    add(E.SpriteEl(paper.tag("THE EQUIVALENT", 24, 39), -13.5, 49.0, 0, 70, eq + 20, n, z=25))
    wag = cutout(F.wagon_fig(), 40)
    rp = cue("s13", "repaid")
    add(E.InkPathEl([LONDON, (-3.6, 53.4), EDI], rp - 8, 24, n, width=4.5, dash=(18, 14), z=6))
    add(E.MoverEl(wag, [LONDON, (-3.6, 53.4), EDI], rp - 6, rp + 20, rp - 8, n, dx=-150, dy=40, scale=0.55,
                  flip_sprite=mirror(wag), z=30))
    add(E.NoteEl("darien investors repaid", -22.0, 57.6, 0, 0, cue("s13", "investors"), n, size=54, angle=-3))
    nc = cue("s14", "new")
    gb = [p for p in M_EW]
    add(PolyPaintEl(gb, nc - 6, n))
    add(E.RansomEl("GREAT BRITAIN", -3.5, 61.6, 0, 0, cue("s14", "Great") - 6, n, height=86, interval=3, seed=41))
    add(E.SheetEl("Scotland's empire ended in a jungle. Its losses were settled by Great Britain.", "Great Britain",
                  cue("s14", "Scotland's") + 6, cue("s14", "Britain") + 2, n, size=40))
    sc = E.Scene(cam, els, paint, n, MapStore(os.path.join(root, "build/darien/map")))
    sc.music_cuts = lambda mv, fr: {"b2": fr(mv[0][0]), "b4": fr(mv[1][0]), "b5": fr(mv[3][0]) + 3.0,
                                    "b6": fr(cue("s10", "second")), "b7": fr(mv[4][0]), "b8": fr(mv[5][0])}
    sc.music_style = "lament"
    return sc


from darien_shapes import ENGLAND_WALES as M_EW  # noqa: E402
