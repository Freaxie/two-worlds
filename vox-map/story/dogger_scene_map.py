"""Map config for 'The Fleet That Attacked Britain by Mistake' (Dogger Bank, 1904).
World-scale engraved map: lon -60..180, lat -68..90, 40 px/deg (mip 0 = 9425 x 6320)."""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import geo  # noqa: E402

geo.configure(-60.0, 180.0, -68.0, 90.0, 40.0)
GEODATA = "geodata_world"

from dogger_empire import EMPIRE  # noqa: E402

FEATURED = EMPIRE                 # approximate Russian Empire, 1904
FEATURED_CHAIKIN = 2
EXTRA_RIVERS = {}
DRAW_RIVERS = set()
MAJOR_RIVERS = set()
COMPASS = (95.0, -30.0)
COMPASS_R = 230

# (text, lon, lat, size px @mip0, style, letter-spacing em, angle)
LABELS = [
    ("RUSSIAN EMPIRE", 88.0, 57.0, 150, "regular", 0.34, 0),
    ("AFRICA", 20.0, 5.0, 150, "regular", 0.4, 0),
    ("CHINA", 104.0, 33.0, 110, "regular", 0.4, 0),
    ("JAPAN", 141.5, 39.6, 64, "regular", 0.3, 0),
    ("ATLANTIC", -10.0, 3.6, 120, "italic", 0.25, 0),
    ("OCEAN", -10.0, 0.0, 120, "italic", 0.25, 0),
    ("INDIAN", 74.0, -15.0, 120, "italic", 0.25, 0),
    ("OCEAN", 74.0, -18.6, 120, "italic", 0.25, 0),
    ("PACIFIC", 142.0, 21.0, 120, "italic", 0.25, 0),
    ("OCEAN", 142.0, 17.4, 120, "italic", 0.25, 0),
    ("North Sea", 4.6, 58.7, 46, "italic", 0.18, 0),
    ("Baltic", 18.6, 58.3, 40, "italic", 0.18, 0),
    ("Sea of Japan", 135.0, 41.0, 44, "italic", 0.14, 0),
]
# (name, lon, lat, label dx, dy in map px (dx < 0 = label on the left), size)
CITIES = [
    ("St Petersburg", 30.31, 59.94, 16, -12, 46),
    ("Libau", 21.01, 56.51, -16, -4, 46),
    ("Hull", -0.33, 53.74, -14, -8, 30),
    ("London", -0.13, 51.51, 12, 8, 30),
    ("Paris", 2.35, 48.86, 12, 6, 30),
    ("Tangier", -5.8, 35.77, -16, 4, 40),
    ("Cape of Good Hope", 18.47, -34.36, 16, 14, 40),
    ("Nosy Be", 48.27, -13.33, 16, 6, 40),
    ("Cam Ranh", 109.2, 11.9, -16, 6, 40),
    ("Port Arthur", 121.26, 38.81, -16, 4, 46),
    ("Tokyo", 139.69, 35.68, 14, 22, 46),
    ("Vladivostok", 131.9, 43.12, 16, -6, 40),
]
