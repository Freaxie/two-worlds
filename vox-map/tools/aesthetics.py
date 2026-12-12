"""Alternative aesthetics, rendered from the same vector geometry in screen space.

usage: python tools/aesthetics.py OUT_DIR
Writes night_close / night_wide / watercolour_close / watercolour_wide (.jpg) for two
Toledo War shots, so styles can be compared on identical content."""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "src"))
sys.path.insert(0, os.path.join(HERE, "..", "story"))
import toledo_scene_map as TM  # noqa: E402  (configures geo)
import cv2  # noqa: E402
import numpy as np  # noqa: E402
from PIL import Image, ImageDraw, ImageFont  # noqa: E402

import figures as F  # noqa: E402
import geo  # noqa: E402
import geodata_lakes as G  # noqa: E402
import ink  # noqa: E402
from toledo_shapes import FULTON, HARRIS, STATE_LINES, STRIP, UP_WEST  # noqa: E402

geo.configure(*TM.EXTENT)
W, H = 1920, 1080
FONTS = os.path.join(HERE, "..", "assets", "fonts")
SH = 3
K = 1 << SH
TOLEDO, DETROIT = (-83.555, 41.654), (-83.046, 42.331)
SHOTS = {"close": geo.Cam(-83.75, 41.75, 1.35), "wide": geo.Cam(-85.5, 44.5, 0.30)}


# ------------------------------------------------------------------ shared helpers
def font(name, size):
    return ImageFont.truetype(os.path.join(FONTS, name), int(size))


def P(cam, pts):
    return np.round(cam.project_pts(pts) * K).astype(np.int32)


def masks(cam):
    land = np.zeros((H, W), np.uint8)
    cv2.fillPoly(land, [P(cam, p["outer"]) for p in G.LAND], 255, cv2.LINE_AA, SH)
    water = [h for p in G.LAND for h in p["holes"]] + [p["outer"] for v in G.LAKES.values() for p in v]
    cv2.fillPoly(land, [P(cam, r) for r in water], 0, cv2.LINE_AA, SH)
    return land.astype(np.float32) / 255


def coast_lines(cam):
    rings = [p["outer"] for p in G.LAND] + [h for p in G.LAND for h in p["holes"]] + \
            [p["outer"] for v in G.LAKES.values() for p in v]
    return [P(cam, r) for r in rings]


def poly_mask(cam, polys, blur=0.0):
    m = np.zeros((H, W), np.uint8)
    cv2.fillPoly(m, [P(cam, p) for p in polys], 255, cv2.LINE_AA, SH)
    m = m.astype(np.float32) / 255
    return cv2.GaussianBlur(m, (0, 0), blur) if blur else m


def noise(scale, seed, octaves=1):
    out = np.zeros((H, W), np.float32)
    amp = 1.0
    for o in range(octaves):
        s = scale / (2 ** o)
        r = np.random.default_rng(seed + o).random((int(H / s) + 3, int(W / s) + 3), dtype=np.float32)
        out += cv2.resize(r, (W, H), interpolation=cv2.INTER_CUBIC)[:H, :W] * amp
        amp *= 0.5
    return out / (2 - 2 ** (1 - octaves))


def blend(img, cov, colour, alpha=1.0):
    a = np.clip(cov * alpha, 0, 1)[..., None]
    img[:] = img * (1 - a) + np.asarray(colour, np.float32) * a


def multiply(img, cov, colour):
    a = np.clip(cov, 0, 1)[..., None]
    img[:] = img * (1 - a * (1 - np.asarray(colour, np.float32) / 255))


def text_mask(s, fname, size, tracking=0.0):
    f = font(fname, size)
    widths = [f.getlength(c) for c in s]
    total = sum(widths) + tracking * size * max(0, len(s) - 1)
    asc, desc = f.getmetrics()
    im = Image.new("L", (int(total + 4), asc + desc + 4), 0)
    d = ImageDraw.Draw(im)
    x = 2.0
    for c, w in zip(s, widths):
        d.text((x, 2), c, font=f, fill=255)
        x += w + tracking * size
    return np.asarray(im, np.float32) / 255


def put_text(img, s, fname, size, colour, x, y, anchor="lt", tracking=0.0, alpha=1.0, halo=None, angle=0):
    m = text_mask(s, fname, size, tracking)
    if angle:
        h, w = m.shape
        M = cv2.getRotationMatrix2D((w / 2, h / 2), angle, 1)
        c, sn = abs(M[0, 0]), abs(M[0, 1])
        nw, nh = int(h * sn + w * c) + 2, int(h * c + w * sn) + 2
        M[0, 2] += nw / 2 - w / 2
        M[1, 2] += nh / 2 - h / 2
        m = cv2.warpAffine(m, M, (nw, nh))
    h, w = m.shape
    if anchor[0] == "m":
        x -= w / 2
    elif anchor[0] == "r":
        x -= w
    if anchor[1] == "m":
        y -= h / 2
    elif anchor[1] == "b":
        y -= h
    x, y = int(round(x)), int(round(y))
    full = np.zeros((H, W), np.float32)
    xa, ya, xb, yb = max(0, x), max(0, y), min(W, x + w), min(H, y + h)
    if xb <= xa or yb <= ya:
        return
    full[ya:yb, xa:xb] = m[ya - y:yb - y, xa - x:xb - x]
    if halo is not None:
        hal = cv2.GaussianBlur(cv2.dilate(full, np.ones((5, 5), np.uint8)), (0, 0), 2.0)
        blend(img, hal, halo, 0.85)
    blend(img, full, colour, alpha)
    return (xa, ya, xb, yb)


def wobble(pts, amp, seed, step=6.0):
    p, s, L = ink.resample(pts, step)
    rng = np.random.default_rng(seed)
    n = len(p)
    d = np.diff(p, axis=0, prepend=p[:1])
    nrm = np.stack([-d[:, 1], d[:, 0]], 1)
    nrm /= np.linalg.norm(nrm, axis=1, keepdims=True) + 1e-9
    k = max(1, min(9, n))
    off = np.convolve(rng.normal(0, 1, n), np.ones(k) / k, mode="same")[:n] * amp
    return p + nrm * off[:, None]


def dashed_lines(canvas, pts, on, off, thick, value=255):
    p, s, L = ink.resample(pts, 1.0)
    period = on + off
    seg = []
    for q, t in zip(p, s):
        if (t % period) < on:
            seg.append(q)
        elif seg:
            if len(seg) > 1:
                cv2.polylines(canvas, [np.round(np.array(seg) * K).astype(np.int32)], False, value, thick, cv2.LINE_AA, SH)
            seg = []
    if len(seg) > 1:
        cv2.polylines(canvas, [np.round(np.array(seg) * K).astype(np.int32)], False, value, thick, cv2.LINE_AA, SH)


def arrow_pts(a, b, bend=0.25):
    a, b = np.asarray(a, float), np.asarray(b, float)
    m = (a + b) / 2
    d = b - a
    n = np.array([-d[1], d[0]])
    c = m + n * bend
    t = np.linspace(0, 1, 60)[:, None]
    return (1 - t) ** 2 * a + 2 * (1 - t) * t * c + t ** 2 * b


# ------------------------------------------------------------------ NIGHT ATLAS
N = dict(ocean_top=(10, 20, 35), ocean_bot=(17, 36, 57), land=(27, 37, 50), land_hi=(40, 54, 71),
         coast=(132, 158, 186), contour=(44, 78, 112), border=(96, 114, 134), amber=(242, 177, 52),
         amber_hi=(255, 216, 132), text=(222, 229, 238), dim=(138, 153, 170), water_txt=(98, 138, 178),
         panel=(10, 19, 33))


def pill(img, text, x, y, colour=N["amber"], size=24, anchor="lm"):
    m = text_mask(text.upper(), "BarlowCondensed-Medium.ttf", size, 0.14)
    h, w = m.shape
    pw, ph = w + 30, h + 14
    if anchor == "lm":
        x0, y0 = x, y - ph / 2
    else:
        x0, y0 = x - pw / 2, y - ph / 2
    box = np.zeros((H, W), np.uint8)
    cv2.rectangle(box, (int(x0 + ph / 2), int(y0)), (int(x0 + pw - ph / 2), int(y0 + ph)), 255, -1, cv2.LINE_AA)
    cv2.circle(box, (int(x0 + ph / 2), int(y0 + ph / 2)), int(ph / 2), 255, -1, cv2.LINE_AA)
    cv2.circle(box, (int(x0 + pw - ph / 2), int(y0 + ph / 2)), int(ph / 2), 255, -1, cv2.LINE_AA)
    bf = box.astype(np.float32) / 255
    sh = cv2.GaussianBlur(np.roll(np.roll(bf, 4, 0), 2, 1), (0, 0), 6)
    blend(img, sh, (0, 0, 0), 0.45)
    blend(img, bf, N["panel"], 0.92)
    edge = cv2.morphologyEx(box, cv2.MORPH_GRADIENT, np.ones((3, 3), np.uint8)).astype(np.float32) / 255
    blend(img, edge, colour, 0.9)
    put_text(img, text.upper(), "BarlowCondensed-Medium.ttf", size, colour, x0 + 15, y0 + ph / 2, "lm", 0.14)


def glow_line(img, pts, colour, width=3, glow=10, alpha=1.0, dashed=None):
    c = np.zeros((H, W), np.uint8)
    if dashed:
        dashed_lines(c, pts, dashed[0], dashed[1], width)
    else:
        cv2.polylines(c, [np.round(np.asarray(pts) * K).astype(np.int32)], False, 255, width, cv2.LINE_AA, SH)
    cf = c.astype(np.float32) / 255
    blend(img, cv2.GaussianBlur(cf, (0, 0), glow), colour, 0.55 * alpha)
    blend(img, cv2.GaussianBlur(cf, (0, 0), glow / 3), colour, 0.35 * alpha)
    blend(img, cf, colour, alpha)


def arrowhead(img, pts, colour, size=22):
    tip, back = np.asarray(pts[-1]), np.asarray(pts[-6])
    d = (tip - back) / (np.linalg.norm(tip - back) + 1e-9)
    nrm = np.array([-d[1], d[0]])
    tri = np.array([tip + d * 4, tip - d * size + nrm * size * 0.55, tip - d * size - nrm * size * 0.55])
    m = np.zeros((H, W), np.uint8)
    cv2.fillPoly(m, [np.round(tri * K).astype(np.int32)], 255, cv2.LINE_AA, SH)
    blend(img, m.astype(np.float32) / 255, colour)


def pin(img, x, y, colour=N["amber"], r=9):
    m = np.zeros((H, W), np.uint8)
    for rr, t in ((r * 2.6, 2), (r * 1.7, 2)):
        cv2.circle(m, (int(x * K), int(y * K)), int(rr * K), 255, t, cv2.LINE_AA, SH)
    blend(img, m.astype(np.float32) / 255, colour, 0.5)
    d = np.zeros((H, W), np.uint8)
    cv2.circle(d, (int(x * K), int(y * K)), int(r * K), 255, -1, cv2.LINE_AA, SH)
    blend(img, cv2.GaussianBlur(d.astype(np.float32) / 255, (0, 0), 8), colour, 0.7)
    blend(img, d.astype(np.float32) / 255, colour)
    c = np.zeros((H, W), np.uint8)
    cv2.circle(c, (int(x * K), int(y * K)), int(r * 0.4 * K), 255, -1, cv2.LINE_AA, SH)
    blend(img, c.astype(np.float32) / 255, N["panel"])


def badge(img, fig, x, y, r=78, caption=None):
    """Circular icon badge: dark disc, amber ring, flat light silhouette of a figure."""
    t, a = fig
    disc = np.zeros((H, W), np.uint8)
    cv2.circle(disc, (int(x * K), int(y * K)), int(r * K), 255, -1, cv2.LINE_AA, SH)
    df = disc.astype(np.float32) / 255
    blend(img, cv2.GaussianBlur(np.roll(df, 6, 0), (0, 0), 10), (0, 0, 0), 0.5)
    blend(img, df, N["panel"], 0.95)
    ring = np.zeros((H, W), np.uint8)
    cv2.circle(ring, (int(x * K), int(y * K)), int(r * K), 255, 3, cv2.LINE_AA, SH)
    blend(img, ring.astype(np.float32) / 255, N["amber"])
    s = (r * 1.45) / max(a.shape)
    a2 = cv2.resize(a, None, fx=s, fy=s, interpolation=cv2.INTER_AREA)
    t2 = cv2.resize(t, None, fx=s, fy=s, interpolation=cv2.INTER_AREA)
    h, w = a2.shape
    x0, y0 = int(x - w / 2), int(y - h / 2 + 4)
    sil = np.zeros((H, W), np.float32)
    shade = np.zeros((H, W), np.float32)
    sil[y0:y0 + h, x0:x0 + w] = a2
    shade[y0:y0 + h, x0:x0 + w] = (1 - t2) * a2
    sil *= df
    blend(img, sil, N["text"], 0.95)
    blend(img, shade * 0.35, N["dim"])
    if caption:
        pill(img, caption, x, y + r + 26, anchor="mm", size=22)


def night(cam, shot):
    yy = np.linspace(0, 1, H, dtype=np.float32)[:, None, None]
    img = np.asarray(N["ocean_top"], np.float32) * (1 - yy) + np.asarray(N["ocean_bot"], np.float32) * yy
    img = np.repeat(img, W, axis=1)
    land = masks(cam)
    water = (land < 0.5).astype(np.uint8)
    dw = cv2.distanceTransform(water, cv2.DIST_L2, 5)
    for r, a in ((7, 0.26), (15, 0.18), (25, 0.12), (38, 0.07)):
        blend(img, np.clip(1.1 - np.abs(dw - r), 0, 1) * (water > 0), N["contour"], a)
    # faint graticule
    g = np.zeros((H, W), np.uint8)
    step = 1 if shot == "close" else 5
    for lon in range(-100, -64, step):
        x = cam.project(lon, 40)[0]
        cv2.line(g, (int(x * K), 0), (int(x * K), H * K), 255, 1, cv2.LINE_AA, SH)
    for lat in range(33, 56, step):
        y = cam.project(-80, lat)[1]
        cv2.line(g, (0, int(y * K)), (W * K, int(y * K)), 255, 1, cv2.LINE_AA, SH)
    blend(img, g.astype(np.float32) / 255, (40, 62, 88), 0.35)
    # land with soft rim light and gentle relief noise
    dl = cv2.distanceTransform((land > 0.5).astype(np.uint8), cv2.DIST_L2, 5)
    relief = noise(160, 3, 3)
    lc = np.asarray(N["land"], np.float32) + (relief[..., None] - 0.5) * 10
    rim = np.exp(-dl / 9.0)[..., None]
    lc = lc * (1 - rim * 0.6) + np.asarray(N["land_hi"], np.float32) * rim * 0.6
    img = img * (1 - land[..., None]) + lc * land[..., None]
    blend(img, g.astype(np.float32) / 255 * land, (44, 58, 76), 0.25)
    # state lines
    b = np.zeros((H, W), np.uint8)
    for ln in STATE_LINES:
        dashed_lines(b, cam.project_pts(ln), 9, 6, 1)
    blend(img, b.astype(np.float32) / 255, N["border"], 0.85)
    # featured regions: amber fill + glow + bright edge
    feats = [STRIP] + ([UP_WEST[0]] if shot == "wide" else [])
    fm = poly_mask(cam, feats) * land
    blend(img, cv2.GaussianBlur(fm, (0, 0), 14), N["amber"], 0.45)
    blend(img, fm, N["amber"], 0.84)
    edge = cv2.morphologyEx((fm > 0.5).astype(np.uint8), cv2.MORPH_GRADIENT, np.ones((3, 3), np.uint8))
    blend(img, edge.astype(np.float32), N["amber_hi"], 0.9)
    # coastline with glow
    c = np.zeros((H, W), np.uint8)
    cv2.polylines(c, coast_lines(cam), True, 255, 2 if shot == "close" else 1, cv2.LINE_AA, SH)
    cf = c.astype(np.float32) / 255
    blend(img, cv2.GaussianBlur(cf, (0, 0), 3), N["coast"], 0.35)
    blend(img, cf, N["coast"], 0.95)
    # labels
    if shot == "close":
        put_text(img, "LAKE  ERIE", "Barlow-Italic.ttf", 40, N["water_txt"], 1610, 480, "mm", 0.3, angle=18)
        put_text(img, "OHIO", "Barlow-SemiBold.ttf", 44, N["dim"], 960, 905, "mm", 0.6)
        put_text(img, "MICHIGAN TERRITORY", "Barlow-SemiBold.ttf", 30, N["dim"], 610, 330, "mm", 0.45)
        put_text(img, "INDIANA", "Barlow-SemiBold.ttf", 28, N["dim"], 300, 720, "mm", 0.5)
        for name, lo, la, dx, dy in (("Detroit", -83.046, 42.331, -16, -14), ("Monroe", -83.398, 41.916, -16, -4),
                                     ("Ann Arbor", -83.743, 42.281, -14, -4)):
            x, y = (float(v) for v in cam.project(lo, la))
            dot = np.zeros((H, W), np.uint8)
            cv2.circle(dot, (int(x * K), int(y * K)), int(5 * K), 255, -1, cv2.LINE_AA, SH)
            blend(img, dot.astype(np.float32) / 255, N["text"])
            put_text(img, name, "Barlow-Medium.ttf", 26, N["text"], x + dx, y + dy, "lm" if dx > 0 else "rm",
                     halo=N["panel"])
        # survey lines
        hp = cam.project_pts(HARRIS)
        fp = cam.project_pts(FULTON)
        glow_line(img, hp, N["text"], 2, 6, 0.95)
        glow_line(img, fp, N["text"], 2, 6, 0.85, dashed=(14, 9))
        pill(img, "Harris line · 1817 · Ohio's claim", hp[0][0] + 10, hp[0][1] - 40, colour=N["text"], size=22)
        pill(img, "Fulton line · Michigan's claim", fp[0][0] + 10, fp[0][1] + 44, colour=N["text"], size=22)
        tx, ty = (float(v) for v in cam.project(*TOLEDO))
        pin(img, tx, ty)
        put_text(img, "TOLEDO", "BarlowCondensed-Bold.ttf", 34, N["amber_hi"], tx, ty + 34, "mt", 0.2, halo=N["panel"])
        # title block
        put_text(img, "THE TOLEDO WAR", "BarlowCondensed-Medium.ttf", 30, N["amber"], 90, 92, "lt", 0.3)
        put_text(img, "1835", "BarlowCondensed-Bold.ttf", 150, N["text"], 84, 120, "lt", 0.02)
        bar = np.zeros((H, W), np.float32)
        bar[300:304, 92:300] = 1
        blend(img, bar, N["amber"])
        # big number
        put_text(img, "468", "BarlowCondensed-Bold.ttf", 170, N["text"], 1290, 780, "lt", 0.0)
        put_text(img, "SQUARE MILES IN DISPUTE", "BarlowCondensed-Medium.ttf", 28, N["amber"], 1298, 985, "lt", 0.25)
        vb = np.zeros((H, W), np.float32)
        vb[792:1020, 1262:1268] = 1
        blend(img, vb, N["amber"])
        badge(img, F.surveyor(), 430, 470, 74, "Ohio survey party")
    else:
        put_text(img, "Lake Superior", "Barlow-Italic.ttf", 34, N["water_txt"], 830, 175, "mm", 0.25)
        put_text(img, "Lake Michigan", "Barlow-Italic.ttf", 28, N["water_txt"], 832, 690, "mm", 0.2, angle=-82)
        put_text(img, "Lake Huron", "Barlow-Italic.ttf", 30, N["water_txt"], 1220, 420, "mm", 0.2)
        put_text(img, "Lake Erie", "Barlow-Italic.ttf", 26, N["water_txt"], 1345, 815, "mm", 0.2, angle=22)
        put_text(img, "Lake Ontario", "Barlow-Italic.ttf", 26, N["water_txt"], 1630, 640, "mm", 0.2)
        for s_, x, y, sz in (("MICHIGAN", 1010, 520, 36), ("WISCONSIN", 450, 560, 28), ("OHIO", 1270, 990, 32),
                             ("CANADA", 1500, 260, 30), ("INDIANA", 940, 1010, 24)):
            put_text(img, s_, "Barlow-SemiBold.ttf", sz, N["dim"], x, y, "mm", 0.5)
        ux, uy = 760, 300
        put_text(img, "UPPER PENINSULA", "BarlowCondensed-Bold.ttf", 36, N["panel"], ux + 20, uy, "mm", 0.25)
        tx, ty = (float(v) for v in cam.project(*TOLEDO))
        pin(img, tx, ty)
        a = arrow_pts((tx - 6, ty - 18), (ux + 140, uy + 42), 0.32)
        glow_line(img, a, N["amber"], 3, 10, 1.0, dashed=(18, 10))
        arrowhead(img, a, N["amber"], 26)
        pill(img, "Toledo: to Ohio", tx + 30, ty + 6, size=24)
        pill(img, "Upper Peninsula: to Michigan, 1836", 150, 440, size=24)
        put_text(img, "MICHIGAN LOST A WAR,", "BarlowCondensed-Bold.ttf", 64, N["text"], 90, 860, "lt", 0.06)
        put_text(img, "AND WON A PENINSULA.", "BarlowCondensed-Bold.ttf", 64, N["amber"], 90, 930, "lt", 0.06)
        bar = np.zeros((H, W), np.float32)
        bar[862:1004, 66:71] = 1
        blend(img, bar, N["amber"])
    # vignette + fine grain
    yy, xx = np.mgrid[:H, :W].astype(np.float32)
    v = ((xx - W / 2) / (W * 0.62)) ** 2 + ((yy - H / 2) / (H * 0.62)) ** 2
    img *= (1 - 0.35 * np.clip(v - 0.35, 0, 1))[..., None]
    img += (noise(1.0, 77) - 0.5)[..., None] * 5
    return img


# ------------------------------------------------------------------ WATERCOLOUR ATLAS
C = dict(paper=(246, 241, 230), sepia=(72, 56, 42), water=(140, 180, 201), land=(232, 214, 174),
         rose=(206, 112, 86), red=(170, 58, 40), ochre=(226, 176, 86))


def wash(img, region, colour, strength, seed, pool=0.32, pool_px=6.0, granule=0.22, bleed=2.5):
    """Watercolour wash over a 0..1 region mask: ragged edge, pigment pooling at the edge,
    blotchy density and granulation; applied as a multiply (transparent pigment)."""
    rag = (noise(14, seed) - 0.5) * bleed * 2
    reg = (region > 0.5).astype(np.uint8)
    dout = cv2.distanceTransform(1 - reg, cv2.DIST_L2, 5)
    din = cv2.distanceTransform(reg, cv2.DIST_L2, 5)
    signed = np.where(reg > 0, din, -dout)
    cov = np.clip((signed + rag + 1.0) / 1.5, 0, 1)
    cov = cv2.GaussianBlur(cov, (0, 0), 0.8)
    inner = np.clip(signed + rag, 0, None)
    density = strength * (0.78 + 0.45 * (noise(90, seed + 1, 3) - 0.5)) + pool * np.exp(-inner / pool_px)
    gran = 1 - granule * np.clip(noise(1.4, seed + 2) - 0.45, 0, 1) * 2
    multiply(img, cov * density * gran, colour)


def ink_line(img, pts, width, colour, seed, amp=0.7, alpha=0.95, closed=False, dashed=None):
    p = np.asarray(pts, float)
    if closed:
        p = np.vstack([p, p[:1]])
    if len(p) < 2:
        return
    q = wobble(p, amp, seed)
    c = np.zeros((H, W), np.uint8)
    if dashed:
        dashed_lines(c, q, dashed[0], dashed[1], width)
    else:
        cv2.polylines(c, [np.round(q * K).astype(np.int32)], False, 255, width, cv2.LINE_AA, SH)
    cf = c.astype(np.float32) / 255 * (0.85 + 0.15 * noise(3, seed + 9))
    blend(img, cf, colour, alpha)


def ink_figure(img, fig, x, y, scale, seed):
    """Figure as pen-and-wash: light wash fill + sepia contour and interior tone lines."""
    t, a = fig
    t = cv2.resize(t, None, fx=scale, fy=scale, interpolation=cv2.INTER_AREA)
    a = cv2.resize(a, None, fx=scale, fy=scale, interpolation=cv2.INTER_AREA)
    h, w = a.shape
    x0, y0 = int(x - w / 2), int(y - h / 2)
    full_a = np.zeros((H, W), np.float32)
    full_t = np.ones((H, W), np.float32)
    full_a[y0:y0 + h, x0:x0 + w] = a
    full_t[y0:y0 + h, x0:x0 + w] = t
    wash(img, full_a, C["ochre"], 0.35, seed, pool=0.25, pool_px=3, bleed=1.2)
    shade = (1 - full_t) * full_a
    multiply(img, np.clip(shade - 0.3, 0, 1) * 0.55, C["sepia"])
    edge = cv2.morphologyEx((full_a > 0.5).astype(np.uint8), cv2.MORPH_GRADIENT, np.ones((3, 3), np.uint8))
    tl = cv2.Canny((full_t * 255).astype(np.uint8), 40, 110).astype(np.float32) / 255 * full_a
    blend(img, np.maximum(edge.astype(np.float32), tl * 0.7), C["sepia"], 0.9)


def watercolour(cam, shot):
    img = np.ones((H, W, 3), np.float32) * np.asarray(C["paper"], np.float32)
    fib = noise(2.2, 1) * 0.6 + noise(40, 2) * 0.4
    img -= ((fib - 0.5) * 9)[..., None]
    land = masks(cam)
    water = 1 - land
    wash(img, land, C["land"], 0.55, 10, pool=0.22, pool_px=5)
    wash(img, water, C["water"], 0.62, 20, pool=0.42, pool_px=7)
    feats = [STRIP] + ([UP_WEST[0]] if shot == "wide" else [])
    wash(img, poly_mask(cam, feats) * (land > 0.5), C["rose"], 0.7, 30, pool=0.45, pool_px=4)
    # state lines: fine sepia dots
    for k, ln in enumerate(STATE_LINES):
        p = cam.project_pts(ln)
        if not ((p[:, 0] > -50) & (p[:, 0] < W + 50) & (p[:, 1] > -50) & (p[:, 1] < H + 50)).any():
            continue
        q, s, L = ink.resample(p, 7.0)
        d = np.zeros((H, W), np.uint8)
        for (x, y) in q:
            cv2.circle(d, (int(x * K), int(y * K)), int(1.3 * K), 255, -1, cv2.LINE_AA, SH)
        blend(img, d.astype(np.float32) / 255, C["sepia"], 0.6)
    # coastlines in fine wobbly ink
    for k, r in enumerate(coast_lines(cam)):
        pts = r.astype(np.float64) / K
        if not ((pts[:, 0] > -100) & (pts[:, 0] < W + 100) & (pts[:, 1] > -100) & (pts[:, 1] < H + 100)).any():
            continue
        ink_line(img, pts, 2 if shot == "close" else 1, C["sepia"], 100 + k, amp=0.6 if shot == "close" else 0.35)
    if shot == "close":
        put_text(img, "Lake Erie", "LibreCaslonText-Italic.ttf", 46, C["sepia"], 1610, 480, "mm", 0.18, alpha=0.85, angle=18)
        put_text(img, "O H I O", "LibreCaslonText-Regular.ttf", 40, C["sepia"], 960, 905, "mm", 0.3, alpha=0.8)
        put_text(img, "MICHIGAN TERRITORY", "LibreCaslonText-Regular.ttf", 28, C["sepia"], 610, 330, "mm", 0.32, alpha=0.8)
        put_text(img, "INDIANA", "LibreCaslonText-Regular.ttf", 26, C["sepia"], 300, 720, "mm", 0.32, alpha=0.8)
        for name, lo, la, dx, dy in (("Detroit", -83.046, 42.331, -16, -14), ("Monroe", -83.398, 41.916, -16, -4),
                                     ("Ann Arbor", -83.743, 42.281, -14, -4)):
            x, y = (float(v) for v in cam.project(lo, la))
            dot = np.zeros((H, W), np.uint8)
            cv2.circle(dot, (int(x * K), int(y * K)), int(4.5 * K), 255, -1, cv2.LINE_AA, SH)
            blend(img, dot.astype(np.float32) / 255, C["sepia"])
            put_text(img, name, "LibreCaslonText-Regular.ttf", 26, C["sepia"], x + dx, y + dy, "lm" if dx > 0 else "rm")
        hp, fp = cam.project_pts(HARRIS), cam.project_pts(FULTON)
        ink_line(img, hp, 3, C["red"], 5, amp=0.8)
        ink_line(img, fp, 3, C["red"], 6, amp=0.8, dashed=(16, 10))
        put_text(img, "Harris line, 1817 (Ohio's claim)", "LibreCaslonText-Italic.ttf", 26, C["red"], hp[0][0] + 6,
                 hp[0][1] - 24, "lb")
        put_text(img, "Fulton line (Michigan's claim)", "LibreCaslonText-Italic.ttf", 26, C["red"], fp[0][0] + 6,
                 fp[0][1] + 18, "lt")
        tx, ty = (float(v) for v in cam.project(*TOLEDO))
        circ = ink.ellipse_ctrl(tx, ty, 46, 34, 3, turns=1.12, start=2.4)
        ink_line(img, circ, 3, C["red"], 7, amp=0.6)
        put_text(img, "Toledo", "LibreCaslonText-Bold.ttf", 30, C["sepia"], tx, ty + 46, "mt")
        # title with a brush swatch
        sw = np.zeros((H, W), np.float32)
        cv2.ellipse(sw, (250, 205), (205, 46), -2, 0, 360, 1.0, -1, cv2.LINE_AA)
        wash(img, sw, C["ochre"], 0.6, 40, pool=0.4, pool_px=4, bleed=6)
        put_text(img, "The Toledo War", "LibreCaslonText-Italic.ttf", 40, C["sepia"], 92, 92, "lt")
        put_text(img, "1835", "LibreCaslonText-Regular.ttf", 120, C["sepia"], 88, 140, "lt")
        sw2 = np.zeros((H, W), np.float32)
        cv2.ellipse(sw2, (1440, 900), (230, 70), 3, 0, 360, 1.0, -1, cv2.LINE_AA)
        wash(img, sw2, C["ochre"], 0.55, 41, pool=0.4, pool_px=4, bleed=6)
        put_text(img, "468", "LibreCaslonText-Bold.ttf", 120, C["sepia"], 1300, 900, "lm")
        put_text(img, "square miles", "LibreCaslonText-Italic.ttf", 34, C["sepia"], 1530, 880, "lm")
        put_text(img, "in dispute", "LibreCaslonText-Italic.ttf", 34, C["sepia"], 1530, 924, "lm")
        ink_figure(img, F.surveyor(), 380, 420, 1.0, 50)
        put_text(img, "an Ohio survey party", "LibreCaslonText-Italic.ttf", 26, C["sepia"], 380, 535, "mt")
    else:
        for s_, x, y, sz, it in (("Lake Superior", 830, 175, 38, True), ("Lake Huron", 1220, 420, 32, True),
                                 ("Lake Erie", 1345, 815, 28, True), ("Lake Ontario", 1630, 640, 28, True),
                                 ("MICHIGAN", 1010, 520, 32, False), ("WISCONSIN", 450, 560, 26, False),
                                 ("OHIO", 1270, 990, 30, False), ("CANADA", 1500, 260, 28, False)):
            put_text(img, s_, "LibreCaslonText-Italic.ttf" if it else "LibreCaslonText-Regular.ttf", sz, C["sepia"],
                     x, y, "mm", 0.12 if it else 0.35, alpha=0.82)
        put_text(img, "Lake Michigan", "LibreCaslonText-Italic.ttf", 28, C["sepia"], 832, 690, "mm", 0.12, alpha=0.8,
                 angle=-82)
        ux, uy = 760, 300
        put_text(img, "Upper Peninsula", "LibreCaslonText-BoldItalic.ttf" if os.path.exists(
            os.path.join(FONTS, "LibreCaslonText-BoldItalic.ttf")) else "LibreCaslonText-Bold.ttf", 34, C["sepia"],
            ux + 20, uy, "mm")
        tx, ty = (float(v) for v in cam.project(*TOLEDO))
        ink_line(img, ink.ellipse_ctrl(tx, ty, 26, 20, 4, turns=1.12), 3, C["red"], 8)
        a = arrow_pts((tx - 6, ty - 22), (ux + 140, uy + 44), 0.32)
        ink_line(img, a, 3, C["red"], 9, amp=0.9, dashed=(16, 9))
        tip, back = a[-1], a[-8]
        d = (tip - back) / np.linalg.norm(tip - back)
        nrm = np.array([-d[1], d[0]])
        for sg in (-1, 1):
            ink_line(img, [tip, tip - d * 26 + nrm * 13 * sg], 3, C["red"], 10 + sg, amp=0.3)
        put_text(img, "Toledo went to Ohio", "LibreCaslonText-Italic.ttf", 28, C["red"], tx + 34, ty + 4, "lm")
        put_text(img, "...and the peninsula to Michigan, 1836", "LibreCaslonText-Italic.ttf", 28, C["red"], 150,
                 440, "lm")
        sw = np.zeros((H, W), np.float32)
        cv2.ellipse(sw, (430, 955), (330, 40), -1, 0, 360, 1.0, -1, cv2.LINE_AA)
        wash(img, sw, C["ochre"], 0.55, 60, pool=0.4, pool_px=4, bleed=6)
        put_text(img, "Michigan lost a war,", "LibreCaslonText-Italic.ttf", 50, C["sepia"], 90, 860, "lt")
        put_text(img, "and won a peninsula.", "LibreCaslonText-Italic.ttf", 50, C["sepia"], 90, 926, "lt")
        ink_figure(img, F.young_man(), 1690, 820, 1.0, 61)
        put_text(img, "the 'Boy Governor'", "LibreCaslonText-Italic.ttf", 24, C["sepia"], 1690, 935, "mt")
    yy, xx = np.mgrid[:H, :W].astype(np.float32)
    v = ((xx - W / 2) / (W * 0.6)) ** 2 + ((yy - H / 2) / (H * 0.6)) ** 2
    img *= (1 - 0.12 * np.clip(v - 0.5, 0, 1))[..., None]
    return img


def main(out):
    os.makedirs(out, exist_ok=True)
    for style, fn in (("night", night), ("watercolour", watercolour)):
        for shot, cam in SHOTS.items():
            img = np.clip(fn(cam, shot), 0, 255).astype(np.uint8)
            p = os.path.join(out, f"{style}_{shot}.jpg")
            cv2.imwrite(p, cv2.cvtColor(img, cv2.COLOR_RGB2BGR), [cv2.IMWRITE_JPEG_QUALITY, 93])
            print(p)


if __name__ == "__main__":
    main(sys.argv[1])
