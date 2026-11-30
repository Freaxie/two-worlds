"""Render one sample frame of the Dogger Bank voyage shot in alternative art styles.

usage: python tools/style_samples.py OUT_DIR
Draws directly in screen space from the traced geodata (no mip map needed)."""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "src"))
sys.path.insert(0, os.path.join(HERE, "..", "story"))
import dogger_scene_map as M  # noqa: E402  (configures geo)
import cv2  # noqa: E402
import numpy as np  # noqa: E402
from PIL import Image, ImageDraw, ImageFont  # noqa: E402

import figures as F  # noqa: E402
import geo  # noqa: E402
import geodata_world as G  # noqa: E402
import ink  # noqa: E402
from dogger_scene import ROUTE1, ROUTE2, TSUSHIMA  # noqa: E402

W, H = 1920, 1080
FONTS = os.path.join(HERE, "..", "assets", "fonts")
CAM = geo.Cam(60.0, 14.0, 0.27)
RNG = np.random.default_rng(5)


def font(name, size):
    return ImageFont.truetype(os.path.join(FONTS, name), size)


def rings_px(rings):
    return [np.round(CAM.project_pts(r) * 8).astype(np.int32) for r in rings if len(r) > 2]


def masks():
    land = np.zeros((H, W), np.uint8)
    cv2.fillPoly(land, rings_px([p["outer"] for p in G.LAND]), 255, cv2.LINE_AA, 3)
    holes = [h for p in G.LAND for h in p["holes"]] + [p["outer"] for v in G.LAKES.values() for p in v]
    cv2.fillPoly(land, rings_px(holes), 0, cv2.LINE_AA, 3)
    emp = np.zeros((H, W), np.uint8)
    cv2.fillPoly(emp, rings_px(M.FEATURED), 255, cv2.LINE_AA, 3)
    emp = cv2.min(emp, land)
    return land.astype(np.float32) / 255, emp.astype(np.float32) / 255


def noise(scale, seed):
    r = np.random.default_rng(seed).random((int(H / scale) + 3, int(W / scale) + 3), dtype=np.float32)
    return cv2.resize(r, (W, H), interpolation=cv2.INTER_CUBIC)[:H, :W]


def blend(img, mask, colour, a=1.0):
    m = (mask * a)[..., None]
    img[:] = img * (1 - m) + np.asarray(colour, np.float32) * m


def text(img, s, xy, f, colour, anchor="mm", spacing=0, angle=0):
    layer = Image.new("L", (W, H), 0)
    d = ImageDraw.Draw(layer)
    if spacing:
        x, y = xy
        total = sum(f.getlength(c) for c in s) + spacing * (len(s) - 1)
        x -= total / 2
        for c in s:
            d.text((x, y), c, font=f, fill=255, anchor="lm")
            x += f.getlength(c) + spacing
    else:
        d.text(xy, s, font=f, fill=255, anchor=anchor)
    m = np.asarray(layer, np.float32) / 255
    if angle:
        R = cv2.getRotationMatrix2D(xy, angle, 1)
        m = cv2.warpAffine(m, R, (W, H))
    blend(img, m, colour)


def route_px():
    return [ink.catmull(CAM.project_pts(r)) for r in (ROUTE1, ROUTE2)]


def coast_lines(land, width):
    k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (width * 2 + 1,) * 2)
    b = (land > 0.5).astype(np.uint8)
    return cv2.GaussianBlur((cv2.dilate(b, k) - cv2.erode(b, k)).astype(np.float32), (0, 0), 0.7)


# ------------------------------------------------------------------ 1. antique explorer's chart
def antique(land, emp):
    PARCH, SEPIA, RED, WASH = (233, 216, 178), (68, 46, 26), (150, 38, 30), (196, 92, 70)
    img = np.ones((H, W, 3), np.float32) * PARCH
    stains = noise(140, 1) * 0.6 + noise(30, 2) * 0.3 + noise(4, 3) * 0.1
    img *= (0.86 + 0.16 * stains)[..., None]
    for _ in range(9):                                   # foxing spots
        cx, cy, r = RNG.uniform(0, W), RNG.uniform(0, H), RNG.uniform(10, 45)
        yy, xx = np.ogrid[:H, :W]
        d = np.sqrt((xx - cx) ** 2 + (yy - cy) ** 2)
        img *= (1 - 0.1 * np.clip(1 - d / r, 0, 1) ** 2)[..., None]
    # rhumb lines from two compass roses
    rl = np.zeros((H, W), np.uint8)
    for (cx, cy) in [(150, 860), (1160, 960)]:
        for k in range(32):
            a = k * math.pi / 16
            cv2.line(rl, (cx, cy), (int(cx + 2600 * math.cos(a)), int(cy + 2600 * math.sin(a))), 255, 1, cv2.LINE_AA)
    blend(img, rl / 255 * (1 - land), SEPIA, 0.35)
    # water-lining: fine strokes around coasts
    water = (land < 0.5).astype(np.uint8)
    d = cv2.distanceTransform(water, cv2.DIST_L2, 5)
    wl = sum(np.clip(1.0 - np.abs(d - r), 0, 1) * (1 - r / 26) for r in (4, 8, 13, 19, 26))
    blend(img, wl, SEPIA, 0.55)
    # land: faint stipple + watercolour wash for the empire
    st = (noise(1.6, 9) > 0.86).astype(np.float32) * land * 0.25
    blend(img, st, SEPIA)
    wash = cv2.GaussianBlur(emp, (0, 0), 3) * (0.55 + 0.35 * noise(25, 4))
    img *= (1 - wash[..., None] * (1 - np.asarray(WASH, np.float32) / 255))
    blend(img, coast_lines(land, 1), SEPIA, 0.95)
    # compass roses
    rose = np.zeros((H, W), np.uint8)
    for (cx, cy, R) in [(150, 860, 70), (1160, 960, 80)]:
        cv2.circle(rose, (cx, cy), R, 255, 2, cv2.LINE_AA)
        cv2.circle(rose, (cx, cy), int(R * 0.8), 255, 1, cv2.LINE_AA)
        for k in range(16):
            a = -math.pi / 2 + k * math.pi / 8
            L = R * (1.15 if k % 4 == 0 else 0.75 if k % 2 == 0 else 0.5)
            w = R * 0.12
            tip = (cx + L * math.cos(a), cy + L * math.sin(a))
            s1 = (cx + w * math.cos(a + 1.57), cy + w * math.sin(a + 1.57))
            pts = np.round(np.array([(cx, cy), tip, s1]) * 8).astype(np.int32)
            cv2.fillPoly(rose, [pts], 255, cv2.LINE_AA, 3)
            pts2 = np.round(np.array([(cx, cy), tip, (2 * cx - s1[0], 2 * cy - s1[1])]) * 8).astype(np.int32)
            cv2.polylines(rose, [pts2], True, 255, 1, cv2.LINE_AA, 3)
    blend(img, rose / 255, SEPIA)
    # route in red ink, dotted, with a little engraved ship
    lay = ink.Layer()
    for p in route_px():
        ink.marker(lay.cov, p, 3.2, 1.0, 3, dash=(9, 9), taper=False)
    lay.apply(img, np.asarray(RED, np.float32), 0.9)
    t, a = F.battleship()
    shipm = cv2.resize(1 - t, None, fx=0.55, fy=0.55) * cv2.resize(a, None, fx=0.55, fy=0.55)
    x, y = (int(v) for v in CAM.project(124.5, 27.0))
    sh, sw = shipm.shape
    sub = np.zeros((H, W), np.float32)
    sub[y - sh // 2:y - sh // 2 + sh, x - sw // 2:x - sw // 2 + sw] = np.clip(shipm * 1.4, 0, 1)
    blend(img, sub, SEPIA)
    # labels (italic copperplate feel) + cartouche
    it, rg = "LibreCaslonText-Italic.ttf", "LibreCaslonText-Regular.ttf"
    for s, lon, lat, sz in [("Oceanus Atlanticus", -16, 26, 30), ("Mare Indicum", 72, -10, 38), ("Mare Pacificum", 140, 22, 34)]:
        text(img, s, tuple(map(float, CAM.project(lon, lat))), font(it, sz), SEPIA)
    for s, lon, lat, sz in [("IMPERIUM RUSSICUM", 85, 56, 40), ("AFRICA", 21, 6, 44), ("SINA", 104, 32, 34)]:
        text(img, s, tuple(map(float, CAM.project(lon, lat))), font(rg, sz), SEPIA, spacing=10)
    cx0, cy0, cw, ch = 70, 760, 560, 250
    card = np.zeros((H, W), np.uint8)
    cv2.rectangle(card, (cx0, cy0), (cx0 + cw, cy0 + ch), 255, -1)
    blend(img, card / 255, PARCH, 0.92)
    fr = np.zeros((H, W), np.uint8)
    for k, t_ in ((0, 3), (9, 1)):
        cv2.rectangle(fr, (cx0 + k, cy0 + k), (cx0 + cw - k, cy0 + ch - k), 255, t_, cv2.LINE_AA)
    blend(img, fr / 255, SEPIA)
    text(img, "A Chart of the", (cx0 + cw / 2, cy0 + 52), font(it, 30), SEPIA)
    text(img, "LONG VOYAGE", (cx0 + cw / 2, cy0 + 110), font("LibreCaslonText-Bold.ttf", 52), SEPIA, spacing=6)
    text(img, "of the Russian Baltic Fleet", (cx0 + cw / 2, cy0 + 165), font(it, 30), SEPIA)
    text(img, "Libau to Tsushima · 1904–1905", (cx0 + cw / 2, cy0 + 208), font(it, 24), RED)
    # vignette
    yy, xx = np.mgrid[:H, :W]
    v = ((xx - W / 2) / (W / 2)) ** 2 + ((yy - H / 2) / (H / 2)) ** 2
    img *= (1 - 0.28 * np.clip(v - 0.45, 0, 1))[..., None]
    return img


# ------------------------------------------------------------------ 2. mid-century travel poster
def poster(land, emp):
    SEA, LAND, EMP, NAVY, CREAM, SUN = (38, 104, 118), (232, 214, 168), (199, 66, 52), (28, 40, 66), (246, 236, 214), (240, 178, 64)
    img = np.ones((H, W, 3), np.float32) * SEA
    # sea bands
    bands = np.zeros((H, W), np.float32)
    for y0 in range(0, H, 46):
        bands[y0:y0 + 6] = 1
    blend(img, bands * (1 - land), (52, 122, 136))
    # sunburst behind Africa
    sb = np.zeros((H, W), np.uint8)
    cx, cy = CAM.project(25, -5)
    cx, cy = float(cx), float(cy)
    for k in range(0, 36, 2):
        a0, a1 = k * math.pi / 18, (k + 1) * math.pi / 18
        pts = np.array([(cx, cy), (cx + 2000 * math.cos(a0), cy + 2000 * math.sin(a0)),
                        (cx + 2000 * math.cos(a1), cy + 2000 * math.sin(a1))])
        cv2.fillPoly(sb, [np.round(pts).astype(np.int32)], 255)
    blend(img, sb / 255 * (1 - land), SUN, 0.12)
    # misregistered flat fills: land, empire, then dark outline plate shifted by (3, 2)
    blend(img, land, LAND)
    blend(img, emp, EMP)
    M_ = np.float32([[1, 0, 3], [0, 1, 2]])
    outline = cv2.warpAffine(coast_lines(land, 1), M_, (W, H))
    blend(img, outline, NAVY, 0.85)
    # route: bold cream dashes
    lay = ink.Layer()
    for p in route_px():
        pts, s, L = ink.resample(p, 2.0)
        keep = np.mod(s, 34) < 20
        ink.stamps(lay.cov, pts, np.full(len(pts), 7.0), keep, 1, dry=False, grain=False)
    lay.apply(img, np.asarray(CREAM, np.float32), 1.0)
    # flat navy ship silhouette
    t, a = F.battleship()
    a = cv2.resize(a, None, fx=0.6, fy=0.6)
    x, y = (int(v) for v in CAM.project(124.5, 27.0))
    sh, sw = a.shape
    sub = np.zeros((H, W), np.float32)
    sub[y - sh // 2:y - sh // 2 + sh, x - sw // 2:x - sw // 2 + sw] = (a > 0.5).astype(np.float32)
    blend(img, sub, NAVY)
    # bold type
    an = "Anton-Regular.ttf"
    ban = np.zeros((H, W), np.float32)
    ban[48:240, 330:1590] = 1
    blend(img, ban, NAVY, 0.94)
    text(img, "THE LONG WAY ROUND", (W / 2, 120), font(an, 104), CREAM, spacing=8)
    text(img, "LIBAU  ·  TANGIER  ·  CAPE OF GOOD HOPE  ·  MADAGASCAR  ·  TSUSHIMA", (W / 2, 205),
         font("SpecialElite-Regular.ttf", 28), CREAM)
    text(img, "18,000", (1180, 880), font(an, 150), SUN)
    text(img, "NAUTICAL MILES · 1904–05", (1180, 985), font("SpecialElite-Regular.ttf", 26), CREAM)
    for s, lon, lat in [("RUSSIA", 70, 48), ("AFRICA", 21, 6), ("JAPAN", 141, 39)]:
        text(img, s, tuple(map(float, CAM.project(lon, lat))), font(an, 40 if s != "JAPAN" else 26), NAVY, spacing=6)
    # print grain + paper border
    img += ((noise(1.0, 11) - 0.5) * 14)[..., None]
    border = np.zeros((H, W), np.uint8)
    cv2.rectangle(border, (0, 0), (W - 1, H - 1), 255, 28)
    blend(img, border / 255, CREAM)
    return img


def main(out):
    os.makedirs(out, exist_ok=True)
    land, emp = masks()
    for name, fn in [("style_antique_chart", antique), ("style_travel_poster", poster)]:
        img = np.clip(fn(land, emp), 0, 255).astype(np.uint8)
        cv2.imwrite(os.path.join(out, name + ".jpg"), cv2.cvtColor(img, cv2.COLOR_RGB2BGR),
                    [cv2.IMWRITE_JPEG_QUALITY, 92])
        print(name)


if __name__ == "__main__":
    main(sys.argv[1])
