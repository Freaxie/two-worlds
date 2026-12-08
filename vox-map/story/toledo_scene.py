"""The War Michigan Lost and Won (Toledo War, 1835-37): timeline."""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import toledo_scene_map as M  # noqa: E402  (configures geo)

import numpy as np  # noqa: E402

import engine as E  # noqa: E402
import figures as F  # noqa: E402
import geo  # noqa: E402
import ink  # noqa: E402
import paper  # noqa: E402
from darien_scene import PolyPaintEl  # noqa: E402
from dwi_scene import yellowed  # noqa: E402
from kalmyk_scene import cutout, last_voice_s, mirror  # noqa: E402
from mapview import MapStore  # noqa: E402
from toledo_shapes import FULTON, HARRIS, UP_WEST  # noqa: E402

geo.configure(*M.EXTENT)   # helper imports above load other stories' map configs; restore ours

OFFSET, HOLD = 0.40, 1.3
MASTER = os.path.join(ROOT, "build/toledo/master")
TOLEDO, DETROIT, COLUMBUS = (-83.555, 41.654), (-83.046, 42.331), (-82.999, 39.961)
ANN_ARBOR, WASH, PHILLIPS = (-83.743, 42.281), (-77.036, 38.907), (-84.27, 41.70)
KEWEENAW = (-88.45, 47.2)


class TickEl(E.Pinned):
    """Hand-drawn dimension tick: a short vertical stroke between two latitudes at one longitude."""
    kind = "ink"
    is_ink = True

    def __init__(self, lon, lat0, lat1, start, end, z=8):
        super().__init__(lon, lat0, 0, 0, start, end, z)
        self.lat1 = lat1

    def draw_cov(self, cov, f, cam):
        x0, y0 = (float(v) for v in cam.project(self.lon, self.lat))
        x1, y1 = (float(v) for v in cam.project(self.lon, self.lat1))
        p = geo.smoothstep((f - self.start + 2) / 8)
        ink.marker(cov, [(x0, y0 + 2), (x1, y1 - 2)], 4.0, p, self.id, smooth=False, taper=False)
        if p >= 1:
            for y in (y0 + 2, y1 - 2):
                ink.marker(cov, [(x0 - 12, y), (x0 + 12, y)], 4.0, 1.0, self.id + 3, smooth=False, taper=False)


class SnowEl(E.Pinned):
    """Little ink snowflakes (asterisks) for the 'Frostbitten' convention."""
    kind = "ink"
    is_ink = True

    def __init__(self, lon, lat, start, end, z=44):
        super().__init__(lon, lat, 0, 0, start, end, z)
        rng = np.random.default_rng(5)
        self.flakes = [(rng.uniform(-170, 170), rng.uniform(-110, 60), rng.uniform(10, 18)) for _ in range(7)]

    def draw_cov(self, cov, f, cam):
        x, y = self.pos(cam)
        for k, (dx, dy, r) in enumerate(self.flakes):
            if f - self.start < k * 2:
                continue
            for a in range(3):
                ang = a * math.pi / 3 + 0.3
                c, s = math.cos(ang) * r, math.sin(ang) * r
                ink.marker(cov, [(x + dx - c, y + dy - s), (x + dx + c, y + dy + s)], 3.2, 1.0, k * 7 + a,
                           smooth=False, taper=False)

    def events(self):
        return [(self.start, "scratch", {"dur": 14})]


def build(root=ROOT):
    cue = E.Cues(os.path.join(MASTER, "words.json"), OFFSET)
    n = int(math.ceil((OFFSET + last_voice_s(os.path.join(MASTER, "narration.wav")) + HOLD) * geo.FPS))
    els = []
    add = els.append

    cam = E.Camera(-83.75, 41.75, 1.35)
    m1 = cue("s4", "Both") - 6
    m2 = cue("s6", "On") - 4
    m3 = cue("s8", "President") - 6
    m4 = cue("s10", "Michigan") - 8
    m5 = cue("s13", "Michigan") - 8
    cam.move(m1, m1 + 24, -83.5, 41.3, 0.71)
    cam.move(m2, m2 + 24, -84.1, 41.72, 1.35)
    cam.move(m3, m3 + 24, -82.5, 43.2, 0.22)
    cam.move(m4, m4 + 24, -84.5, 44.0, 0.34)
    cam.move(m5, m5 + 24, -85.5, 44.5, 0.30)

    # ---------------- Beat 1: a strip of land (painted on "strip")
    add(E.RansomEl("1835", -85.6, 42.55, 0, 0, cue("s1", "1835"), m1, height=118, seed=1))
    add(E.SpriteEl(paper.tag("STATE OF OHIO", 24, 2), -84.3, 41.25, 0, 0, cue("s1", "Ohio"), m1, angle=-2, z=25))
    add(E.SpriteEl(paper.tag("MICHIGAN TERRITORY", 24, 3), -84.3, 42.2, 0, 0, cue("s1", "Michigan"), m1, angle=2, z=25))
    paint = E.PaintSweep(M.FEATURED, cue("s1", "strip"))
    add(TickEl(-84.74, 41.62, 41.697, cue("s2", "five"), m1))
    add(E.SpriteEl(paper.tag("5 MI", 22, 4), -84.74, 41.66, -66, 0, cue("s2", "five") + 4, m1, z=25))
    add(TickEl(-83.49, 41.62, 41.731, cue("s2", "eight"), m1))
    add(E.SpriteEl(paper.tag("8 MI", 22, 5), -83.49, 41.676, 56, 30, cue("s2", "eight") + 4, m1, z=25))
    add(E.SpriteEl(cutout(F.tall_ship(), 6), -83.18, 41.83, 0, 0, cue("s2", "port"), cue("s3", "Two"), scale=0.42, z=13))
    add(E.SpriteEl(paper.tag("PORT OF TOLEDO", 22, 7), -83.18, 41.83, 0, 62, cue("s2", "Toledo"), cue("s3", "Two"), z=25))
    add(E.RansomEl("468 SQ MI", -84.25, 41.13, 0, 0, cue("s2", "four"), m1, height=96, interval=3, seed=8))

    # ---------------- Beat 2: two surveys, two borders
    add(E.SpriteEl(cutout(F.surveyor(), 9), -85.3, 41.98, 0, 0, cue("s3", "surveys"), m1, z=12))
    hr = cue("s3", "drawn")
    add(E.InkPathEl(HARRIS, hr, 14, m2 + 24 + 300, width=5.5, z=9, seed=31))
    add(E.SpriteEl(paper.tag("HARRIS LINE 1817 · OHIO'S CLAIM", 22, 10), -84.75, 41.83, 0, -6, hr + 10, m1, angle=-1, z=25))
    add(E.InkCircleEl(*TOLEDO, 0, 0, 52, 40, cue("s3", "Toledo"), 10, m1, z=44))
    fu = cue("s3", "other")
    add(E.InkPathEl(FULTON, fu, 14, m2 + 24 + 300, width=5.5, dash=(27, 19), z=9, seed=32))
    add(E.SpriteEl(paper.tag("FULTON LINE · MICHIGAN'S CLAIM", 22, 11), -84.75, 41.52, 0, 0, fu + 10, m1, angle=1, z=25))

    # ---------------- Beat 3: laws, a new county, the Boy Governor's militia
    b3 = m1 + 24
    add(E.SpriteEl(paper.taped(paper.certificate("AN ACT · OHIO", "1835", width=250, seed=12), 12), *COLUMBUS, -330, -130,
                   cue("s4", "laws"), m2, angle=-3, z=14))
    add(E.SpriteEl(paper.taped(paper.certificate("AN ACT · MICHIGAN", "1835", width=250, seed=13), 13), *DETROIT, -380, -80,
                   cue("s4", "laws") + 6, m2, angle=3, z=14))
    cr = cue("s4", "crime")
    add(E.InkPathEl([(-84.25, 40.25), (-84.05, 40.95), (-83.9, 41.55)], cr, 10, m2, arrow=True, z=8))
    add(E.InkPathEl([(-84.6, 42.2), (-84.3, 41.95), (-84.05, 41.78)], cr + 4, 10, m2, arrow=True, z=8))
    oh = cue("s5", "Ohio")
    add(E.SpriteEl(cutout(F.diplomat(), 14), *COLUMBUS, 190, -70, oh, m2, z=12))
    add(E.SpriteEl(paper.tag("LUCAS COUNTY, OHIO · 1835", 22, 15), *TOLEDO, 40, 52, cue("s5", "county"), m2, z=25))
    yg = cue("s5", "young")
    add(E.SpriteEl(cutout(F.young_man(), 16), *DETROIT, 210, -10, yg, m2, z=12))
    add(E.NoteEl("the 'boy governor'", *DETROIT, 120, -160, cue("s5", "Boy"), m2, size=56, angle=-3))
    mil = cue("s5", "militia")
    mm = cutout(F.militiaman(), 17)
    add(E.SpriteEl(mm, -84.05, 42.05, 0, 0, mil - 4, m2, scale=0.8, z=13))
    add(E.SpriteEl(mm, -83.55, 42.1, 0, 0, mil, m2, scale=0.8, z=13))
    add(E.InkPathEl([(-83.15, 42.25), (-83.45, 42.0), (-83.6, 41.8)], mil + 2, 10, m2, arrow=True, z=8))

    # ---------------- Beat 4: Phillips Corners, 26 April 1835
    b4 = m2 + 24
    add(E.CardEl(["26 April 1835"], "FIG. 04", b4, m3, b4 + 2))
    pc = cue("s6", "Phillips")
    sv = cutout(F.surveyor(), 18)
    add(E.SpriteEl(sv, -84.47, 41.6, 0, 0, pc, cue("s6", "arrested"), scale=0.85, z=12))
    add(E.SpriteEl(sv, -84.07, 41.59, 0, 0, pc + 4, cue("s6", "arrested"), scale=0.85, z=12))
    add(E.SpriteEl(paper.tag("PHILLIPS CORNERS (APPROX.)", 22, 19), *PHILLIPS, 0, 140, pc + 6, m3, z=25))
    mi = cue("s6", "militiamen")
    for k, lo in enumerate((-84.62, -84.32, -84.02)):
        add(E.SpriteEl(mm, lo, 41.98, 0, 0, mi + k * 4, m3, scale=0.85, z=13 + k))
    sh = cue("s6", "shots")
    for k, (lo, la) in enumerate([(-84.55, 41.86), (-84.22, 41.88), (-83.95, 41.86)]):
        add(E.SplashEl(lo, la, 0, 0, 70, sh - 8 + k * 4, cue("s7", "That"), seed=40 + k))
    add(E.RansomEl("9 ARRESTED", -83.25, 41.3, 0, 0, cue("s6", "nine"), cue("s7", "That"), height=96, interval=3, seed=44))
    add(E.SpriteEl(cutout(F.surveyor(), 45), -84.3, 41.95, 120, 30, cue("s6", "arrested"), cue("s7", "That"), scale=0.7,
                   angle=-12, z=16))

    # ---------------- Beat 5: the war's only injury (July 1835, Toledo)
    jl = cue("s7", "July")
    add(E.SpriteEl(paper.tag("TOLEDO · JULY 1835", 24, 46), *TOLEDO, 0, -64, jl, m3, z=25))
    add(E.NoteEl("the only injury", -83.4, 41.32, 0, 0, cue("s7", "only"), m3, size=60, angle=-3))
    add(E.InkCircleEl(*TOLEDO, 30, 40, 120, 90, cue("s7", "stabbed"), 12, m3))
    add(E.SpriteEl(cutout(F.penknife(), 47), *TOLEDO, 60, 60, cue("s7", "penknife"), m3, z=30))

    # ---------------- Beat 6: Jackson removes the Boy Governor; Congress makes an offer
    b6 = m3 + 24
    add(E.SpriteEl(paper.tag("PRESIDENT ANDREW JACKSON", 22, 48), *WASH, 0, -60, cue("s8", "Andrew"), m4, z=25))
    yg2 = cutout(F.young_man(), 49)
    add(E.SpriteEl(yg2, *DETROIT, -190, -70, b6 - 2, m4, scale=0.85, z=14))
    rm = cue("s8", "removed")
    order = cutout(F.document(3), 50, documents=True)
    add(E.InkPathEl([WASH, (-80.5, 41.5), DETROIT], rm, 22, m4, width=4.5, dash=(27, 19), z=6))
    add(E.MoverEl(order, [WASH, (-80.5, 41.5), DETROIT], rm + 2, rm + 24, rm, cue("s8", "office"), scale=0.55, z=31))
    add(E.XEl(*DETROIT, -190, -70, cue("s8", "office"), m4, z=45))
    add(E.SpriteEl(paper.tag("REMOVED · 1835", 22, 51), *DETROIT, -190, 28, cue("s8", "office") + 6, m4, z=46))
    jn = cue("s9", "June")
    add(E.SpriteEl(paper.tag("JUNE 1836", 24, 52), *WASH, 0, 60, jn, m4, z=25))
    add(E.SpriteEl(paper.taped(paper.certificate("ACT OF CONGRESS", "15 June 1836", width=260, seed=53), 53), *WASH,
                   -260, -60, cue("s9", "Congress"), m4, angle=-3, z=14))
    add(E.XEl(*TOLEDO, 0, 0, cue("s9", "up"), m5 + 24, z=40))
    add(E.InkPathEl([(-83.8, 42.0), (-85.6, 44.6), (-86.6, 45.9)], cue("s9", "take"), 14, m4, width=4.5,
                    dash=(27, 19), arrow=True, z=8))
    add(E.InkPathEl(UP_WEST[0][::2], cue("s9", "western"), 18, n, width=4.0, dash=(27, 19), z=8, closed=True))

    # ---------------- Beat 7: no, then the Frostbitten Convention says yes; statehood
    add(E.SpriteEl(paper.tag("ANN ARBOR · SEPT 1836", 22, 54), *ANN_ARBOR, -150, 40, cue("s10", "said"), cue("s11", "Ohio"), z=25))
    add(E.RansomEl("NO", -81.8, 42.95, 0, 0, cue("s10", "no"), cue("s10", "it"), height=104, seed=55))
    fb = cue("s10", "Frostbitten")
    add(SnowEl(*ANN_ARBOR, fb - 6, cue("s11", "Ohio")))
    add(E.SpriteEl(paper.tag("THE 'FROSTBITTEN CONVENTION' · DEC 1836", 22, 56), *ANN_ARBOR, -150, 84, fb, cue("s11", "Ohio"), z=25))
    add(E.RansomEl("YES", -81.8, 42.95, 0, 0, cue("s10", "yes"), cue("s11", "January"), height=104, seed=57))
    add(E.SpriteEl(paper.tag("TOLEDO → OHIO", 24, 58), *TOLEDO, 110, 40, cue("s11", "Toledo"), m5, z=25))
    add(E.CardEl(["26 January 1837"], "FIG. 07", cue("s11", "January") - 6, cue("s12", "But"), cue("s11", "January") - 4))
    add(E.RansomEl("STATE No. 26", -88.6, 42.6, 0, 0, cue("s11", "state"), m5, height=88, interval=3, seed=59))

    # ---------------- Beat 8: copper under the Upper Peninsula; payoff
    add(PolyPaintEl(UP_WEST, cue("s12", "Upper"), n))
    add(E.SpriteEl(yellowed(cutout(F.copper(), 60), 0.45), *KEWEENAW, 40, 110, cue("s12", "copper"), n, scale=0.8, z=14))
    add(E.SpriteEl(paper.tag("COPPER RUSH · 1840s", 24, 61), *KEWEENAW, 150, 30, cue("s12", "rush"), m5, z=25))
    gr = cue("s12", "California's")
    add(E.InkPathEl([(-90.5, 45.4), (-92.6, 45.2), (-94.4, 45.4)], gr - 6, 10, m5 + 24, arrow=True, z=8))
    add(E.SpriteEl(paper.tag("← CALIFORNIA GOLD RUSH: 1849", 22, 62), -91.3, 44.75, 0, 0, gr, m5, z=25))
    add(E.RansomEl("WON A PENINSULA", -88.3, 43.2, 0, 0, cue("s13", "won"), n, height=80, interval=3, seed=63))
    add(E.SheetEl("Michigan lost a war, and won a peninsula.", "peninsula", cue("s13", "lost"), cue("s13", "peninsula"), n))

    sc = E.Scene(cam, els, paint, n, MapStore(os.path.join(root, "build/toledo/map")))
    sc.music_cuts = lambda mv, fr: {"b2": fr(cue("s2", "It")), "b4": fr(mv[1][0]), "b5": fr(mv[1][0]),
                                    "b6": fr(mv[2][0]), "b7": fr(mv[3][0]), "b8": fr(cue("s11", "January"))}
    sc.music_style = "folk"
    return sc
