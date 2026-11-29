"""The Fleet That Attacked Britain by Mistake (Dogger Bank, 1904): timeline.
Every element has explicit start/end frames cued from the narration words."""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import dogger_scene_map as M  # noqa: E402  (configures geo)

import engine as E  # noqa: E402
import figures as F  # noqa: E402
import geo  # noqa: E402
import paper  # noqa: E402
from mapview import MapStore  # noqa: E402
from kalmyk_scene import cutout, last_voice_s, mirror  # noqa: E402

OFFSET = 0.40
HOLD = 1.3
MASTER = os.path.join(ROOT, "build/dogger/master")

LIBAU, STP, HULL, LONDON, PARIS = (21.01, 56.51), (30.31, 59.94), (-0.33, 53.74), (-0.13, 51.51), (2.35, 48.86)
PORT_ARTHUR, TOKYO, TSUSHIMA, VLAD = (121.26, 38.81), (139.69, 35.68), (129.3, 34.4), (131.9, 43.12)
DOGGER = (2.0, 54.7)
ROUTE1 = [LIBAU, (18.6, 55.9), (14.8, 55.3), (12.7, 55.5), (11.4, 56.9), (10.9, 57.9), (8.0, 57.7), (5.0, 56.0),
          DOGGER, (1.6, 51.2), (-2.5, 50.0), (-5.8, 48.4), (-9.6, 44.0), (-10.2, 39.5), (-6.2, 35.9),
          (-13.5, 29.5), (-18.2, 21.0), (-18.4, 13.5), (-13.0, 5.5), (-2.0, 2.0), (7.5, -1.0), (10.8, -10.0),
          (12.5, -18.0), (13.8, -26.5), (17.5, -35.3), (25.0, -36.5), (35.0, -33.0), (43.5, -27.6),
          (47.2, -25.9), (50.6, -21.0), (50.6, -15.5), (50.1, -11.9), (48.6, -12.6), (48.27, -13.33)]
ROUTE2 = [(48.27, -13.33), (55.0, -9.0), (68.0, -4.0), (82.0, 1.0), (94.5, 5.5), (98.5, 5.6), (101.8, 2.5),
          (104.3, 1.1), (106.5, 5.5), (109.4, 11.5), (111.5, 15.5), (116.5, 20.5), (121.0, 24.6),
          (124.5, 29.5), (127.5, 32.6), TSUSHIMA]


def build(root=ROOT):
    cue = E.Cues(os.path.join(MASTER, "words.json"), OFFSET)
    n = int(math.ceil((OFFSET + last_voice_s(os.path.join(MASTER, "narration.wav")) + HOLD) * geo.FPS))
    els = []
    add = els.append

    # ---------------- camera: (lon, lat, zoom); every shot keeps >= 25 deg of map beyond it
    cam = E.Camera(24.0, 50.0, 0.9)
    m1 = cue("s2", "Its") - 4
    m2 = cue("s4", "Six") - 8
    m3 = cue("s8", "paid") - 2
    m4 = cue("s9", "The") - 2
    m5 = cue("s11", "Within") - 8
    m6 = cue("s12", "In") - 6
    cam.move(m1, m1 + 24, 80.0, 25.0, 0.34)
    cam.move(m2, m2 + 24, 3.0, 54.0, 1.35)
    cam.move(m3, m3 + 24, 16.0, 47.0, 0.75)
    cam.move(m4, m4 + 24, 60.0, 10.0, 0.26)
    cam.move(m5, m5 + 24, 126.0, 37.0, 0.9)
    cam.move(m6, m6 + 24, 62.0, 18.0, 0.30)

    # ---------------- Beat 1: home (Russia painted on "Russia")
    add(E.RansomEl("1904", 6.0, 61.6, 0, 0, cue("s1", "1904"), m1, height=120, seed=3))
    paint = E.PaintSweep(M.FEATURED, cue("s1", "Russia"))
    bs = cutout(F.battleship(), 1)
    add(E.SpriteEl(bs, *LIBAU, -150, 40, cue("s1", "Baltic"), m1, z=12))
    add(E.SpriteEl(paper.tag("BALTIC FLEET · LIBAU", 24, 2), *LIBAU, -150, 112, cue("s1", "Fleet"), m1, z=25))
    add(E.InkPathEl([(24.5, 52.8), (36.0, 52.3), (49.5, 50.6)], cue("s1", "far"), 12, m1, arrow=True, z=7))
    add(E.SpriteEl(paper.tag("→ THE FAR SIDE OF THE WORLD", 22, 4), 42.0, 51.0, 0, 34, cue("s1", "world") - 6, m1, angle=-2, z=25))

    # ---------------- Beat 2: the other side
    a0 = m1 + 24
    add(E.InkPathEl([LIBAU, (70.0, 61.0), PORT_ARTHUR], a0, 16, m2, width=5.0, dash=(27, 19), z=6))
    km = round(geo.gc_km(LIBAU[1], LIBAU[0], PORT_ARTHUR[1], PORT_ARTHUR[0]))
    add(E.SpriteEl(paper.tag(f"{km:,} KM", 24, 5), 70.0, 61.0, 0, 30, a0 + 16, m2, angle=-3, z=25))
    jap = cue("s2", "Japan")
    add(E.SpriteEl(cutout(F.officer(), 6), *TOKYO, -70, 140, jap, m2, z=12))
    add(E.SpriteEl(paper.tag("JAPAN", 24, 7), *TOKYO, -70, 250, jap + 4, m2, z=25))
    add(E.InkCircleEl(*TOKYO, -70, 150, 105, 120, jap + 8, 12, m2))

    # ---------------- Beat 3: causes
    c1, c2, c3 = cue("s3", "struck"), cue("s3", "trapped"), cue("s3", "Tsar")
    add(E.InkPathEl([(129.8, 33.0), (126.0, 35.3), (122.6, 38.0)], c1, 12, m2, arrow=True, z=7))
    add(E.SpriteEl(paper.tag("FEB 1904", 24, 8), 127.5, 31.0, 0, 0, c1 + 12, m2, angle=3, z=25))
    ring = [(121.26 + 3.2 * math.cos(t), 38.81 + 2.4 * math.sin(t)) for t in [0.5 + k * 0.42 for k in range(14)]]
    add(E.InkPathEl(ring, c2, 12, m2, arrow=True, z=7))
    add(E.SpriteEl(paper.tag("SIEGE · AUG 1904", 24, 9), 113.0, 41.6, 0, 0, c2 + 12, m2, angle=-3, z=25))
    add(E.InkPathEl([(23.0, 55.0), (33.0, 55.8), (44.0, 54.8)], c3, 10, m2, arrow=True, z=7))
    add(E.SpriteEl(paper.tag("OCT 1904", 24, 10), 33.0, 52.2, 0, 0, c3 + 10, m2, angle=-2, z=25))
    add(E.MoverEl(cutout(F.battleship(), 11), [(23.0, 55.0), (33.0, 55.8), (44.0, 54.8)], c3 + 4, c3 + 30, c3 + 2,
                  m2, scale=0.62, flip_sprite=mirror(cutout(F.battleship(), 11)), z=30))

    # ---------------- Beat 4: Dogger Bank, night of 21/22 October 1904
    b4 = m2 + 24
    add(E.CardEl(["21 October 1904"], "FIG. 04", b4, m3, b4 + 2))
    add(E.SpriteEl(mirror(cutout(F.battleship(), 12)), 7.4, 55.6, 0, 0, b4 + 18, m3, z=13))
    add(E.SpriteEl(paper.tag("RUSSIAN BATTLESHIPS", 22, 13), 7.4, 55.6, 0, 92, b4 + 22, m3, z=25))
    tr1 = cutout(F.trawler(), 14)
    add(E.SpriteEl(tr1, 0.1, 56.2, 0, 0, cue("s4", "dark"), m3, z=12))
    add(E.SpriteEl(cutout(F.trawler(), 15), 2.9, 54.35, 0, 0, cue("s4", "night"), cue("s6", "sank"), z=12))
    add(E.SpriteEl(cutout(F.trawler(sinking=True), 16), 2.9, 54.35, 0, 0, cue("s6", "sank"), m3, z=12))
    add(E.BeamEl(7.4, 55.6, -70, -18, [(0.1, 56.2, 0, -10), (2.9, 54.35, 0, -10)], cue("s4", "spotted"), m3))
    add(E.SpriteEl(paper.tag("\"JAPANESE TORPEDO BOATS\"", 22, 17), 1.5, 57.9, 0, 0, cue("s4", "Japanese") + 4, cue("s5", "They"), angle=-2, z=25))
    nk = round(geo.gc_km(DOGGER[1], DOGGER[0], TOKYO[1], TOKYO[0]), -3)
    add(E.RansomEl(f"{int(nk):,} KM", 11.5, 48.4, 0, 0, cue("s4", "nine"), m3, height=104, seed=30))
    add(E.SpriteEl(paper.tag("FROM JAPAN", 24, 18), 11.5, 48.4, 0, 86, cue("s4", "Japan", 0) + 6, m3, z=25))
    hl = cue("s5", "Hull")
    add(E.SpriteEl(paper.tag("HULL TRAWLERS", 24, 19), 0.1, 56.2, 0, -86, hl, m3, angle=-3, z=25))
    add(E.InkPathEl([(-0.6, 53.9), (-0.9, 55.0), (-0.4, 55.8)], hl + 2, 10, m3, arrow=True, z=8))
    fire = cue("s6", "fire")
    for k, (dx, dy, sz) in enumerate([(-80, -40, 90), (70, 30, 110), (-20, 60, 80)]):
        add(E.SplashEl(2.9, 54.35, dx, dy, sz, fire + 2 + k * 4, m3, seed=40 + k))
    add(E.SpriteEl(paper.tag("2 FISHERMEN KILLED", 22, 20), 2.9, 54.35, 0, 104, cue("s6", "fishermen") + 4, m3, z=25))
    add(E.SplashEl(7.4, 55.6, 110, -50, 90, cue("s6", "cruiser") - 6, m3, seed=50))
    add(E.SpriteEl(paper.tag("CRUISER AURORA HIT", 22, 21), 7.4, 55.6, 120, -110, cue("s6", "cruiser"), m3, angle=3, z=25))

    # ---------------- Beat 5: reaction in Britain
    br = cue("s7", "Britain")
    add(E.SpriteEl(cutout(F.officer(beard=True), 22), *LONDON, -170, 60, br, m3, z=14))
    add(E.SpriteEl(paper.tag("ROYAL NAVY", 22, 23), *LONDON, -170, 168, br + 4, m3, z=25))
    add(E.InkCircleEl(*LONDON, -170, 70, 100, 118, br + 8, 12, m3))
    add(E.NoteEl("nearly war", -13.5, 49.8, 0, 0, cue("s7", "edged"), m3, size=66, angle=-4))
    add(E.SpriteEl(paper.tag("INQUIRY · PARIS 1905", 24, 24), *PARIS, 160, 10, cue("s8", "inquiry"), m3, angle=-2, z=25))

    # ---------------- Beat 6: the bill (document flies St Petersburg -> London, on "paid")
    pd = m3 + 6
    bill = cutout(F.document(3), 25, documents=True)
    add(E.MoverEl(bill, [STP, (20.0, 61.0), (8.0, 57.5), LONDON], pd + 4, pd + 30, pd, m4, scale=0.8, z=30))
    add(E.InkPathEl([STP, (20.0, 61.0), (8.0, 57.5), LONDON], pd, 30, m4, width=5.0, dash=(27, 19), z=6))
    add(E.RansomEl("£65,000", 16.0, 44.0, 0, 0, cue("s8", "sixty-five"), m4, height=104, seed=60))

    # ---------------- Beat 7: the voyage and the consequences
    t1 = m4 + 6
    add(E.InkPathEl(ROUTE1, t1, 70, n, width=5.0, dash=(27, 19), z=5, sfx="trail"))
    ship = cutout(F.battleship(), 26)
    add(E.MoverEl(ship, ROUTE1, t1, t1 + 70, t1 - 2, cue("s10", "Seven"), scale=0.55, flip_sprite=mirror(ship), z=30))
    add(E.SpriteEl(paper.tag("MADAGASCAR · JAN 1905", 22, 27), 48.27, -13.33, -10, 74, cue("s9", "Madagascar"), m5, z=25))
    fall = cue("s9", "fallen")
    add(E.XEl(*PORT_ARTHUR, 0, 0, fall, n, z=12))
    add(E.SpriteEl(paper.tag("PORT ARTHUR 1905", 22, 28), *PORT_ARTHUR, -10, -52, fall + 6, m5, z=25))
    t2 = cue("s10", "Seven")
    add(E.InkPathEl(ROUTE2, t2, 80, n, width=5.0, dash=(27, 19), z=5, sfx="trail"))
    add(E.MoverEl(ship, ROUTE2, t2, t2 + 80, t2, cue("s11", "gone"), scale=0.55, flip_sprite=mirror(ship), z=30))
    add(E.RansomEl("18,000", 2.0, -24.0, 0, 0, cue("s10", "eighteen"), m5, height=100, seed=70))
    add(E.SpriteEl(paper.tag("NAUTICAL MILES", 24, 29), 2.0, -24.0, 0, 82, cue("s10", "nautical"), m5, z=25))
    gone = cue("s11", "gone")
    add(E.XEl(*TSUSHIMA, 0, 0, gone - 4, n, z=12))
    add(E.SpriteEl(paper.tag("TSUSHIMA 1905", 22, 30), *TSUSHIMA, 0, 56, gone + 2, m6, z=25))
    add(E.SpriteEl(cutout(F.battleship(sinking=True), 31), *TSUSHIMA, -150, -40, gone, n, scale=0.75, z=30))
    th = cue("s11", "three")
    add(E.InkPathEl([(130.2, 35.6), (132.0, 39.0), (131.9, 42.6)], th, 12, m6, dash=(27, 19), arrow=True, z=8))
    add(E.SpriteEl(paper.tag("3 SHIPS", 24, 32), *VLAD, 110, 30, th + 10, m6, z=25))

    # ---------------- Beat 8: payoff (Hull)
    p0 = m6 + 24
    add(E.SpriteEl(cutout(F.statue(), 33), *HULL, 90, 175, cue("s12", "stone"), n, z=14))
    add(E.RansomEl("HULL", *HULL, 330, 30, cue("s12", "Hull"), n, height=96, seed=80))
    add(E.NoteEl("in stone since 1906", *HULL, 170, 128, cue("s12", "marks"), n, size=58, angle=-3))
    add(E.SheetEl("Seven months before Tsushima, it fired on fishermen.", "fishermen", cue("s12", "attacked") - 10,
                  cue("s12", "Britain") + 4, n))
    return E.Scene(cam, els, paint, n, MapStore(os.path.join(root, "build/dogger/map")))
