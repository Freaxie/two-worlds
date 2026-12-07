"""Map config for 'The Island Sale That Settled Greenland' (Danish West Indies, 1917).
North Atlantic engraved map: lon -150..90, lat -10..90, 80 px/deg (mip 0 = 14,708 x 8,000)."""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import geo  # noqa: E402

geo.configure(-150.0, 90.0, -10.0, 90.0, 80.0)
GEODATA = "geodata_atlantic"

from dwi_shapes import GREENLAND  # noqa: E402

FEATURED = GREENLAND
FEATURED_CHAIKIN = 2
EXTRA_RIVERS, DRAW_RIVERS, MAJOR_RIVERS = {}, set(), set()
COMPASS = (-45.0, 23.0)
COMPASS_R = 300

LABELS = [
    ("ATLANTIC", -40.0, 33.0, 170, "italic", 0.25, 0),
    ("OCEAN", -40.0, 30.6, 170, "italic", 0.25, 0),
    ("Caribbean Sea", -73.5, 15.2, 76, "italic", 0.14, 0),
    ("GREENLAND", -41.0, 72.5, 190, "regular", 0.32, 0),
    ("UNITED STATES", -100.0, 41.0, 120, "regular", 0.32, 0),
    ("CANADA", -100.0, 57.0, 170, "regular", 0.4, 0),
    ("DENMARK", 7.2, 57.9, 64, "regular", 0.3, 0),
    ("GERMAN EMPIRE", 9.0, 51.25, 66, "regular", 0.3, 0),
    ("North Sea", 3.2, 55.3, 54, "italic", 0.16, 0),
    ("Puerto Rico", -66.4, 17.75, 46, "italic", 0.1, 0),
]
CITIES = [
    ("Copenhagen", 12.57, 55.68, 18, -16, 50),
    ("Berlin", 13.4, 52.52, 16, 6, 46),
    ("The Hague", 4.3, 52.08, -16, 4, 44),
    ("New York", -74.0, 40.71, 18, 10, 54),
    ("Washington", -77.04, 38.91, -18, 8, 54),
    ("Charlotte Amalie", -64.93, 18.34, 14, 30, 34),
]
