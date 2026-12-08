"""Map config for 'The War Michigan Lost and Won' (Toledo War, 1835-37).
Great Lakes engraved map: lon -100..-65, lat 33..55, 400 px/deg (mip 0 = 10,071 x 8,800).
At this regional scale the 25-degree margin rule cannot hold; every shot stays well inside the map."""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import geo  # noqa: E402

EXTENT = (-100.0, -65.0, 33.0, 55.0, 400.0)
geo.configure(*EXTENT)
GEODATA = "geodata_lakes"

from toledo_shapes import STATE_LINES, STRIP  # noqa: E402

FEATURED = STRIP                      # the Toledo Strip
FEATURED_CHAIKIN = 0
EXTRA_RIVERS, DRAW_RIVERS, MAJOR_RIVERS = {}, set(), set()
BORDER_LINES = STATE_LINES
COMPASS = (-86.9, 44.55)              # open water, Lake Michigan
COMPASS_R = 140

LABELS = [
    ("Lake Superior", -87.6, 47.75, 150, "italic", 0.2, 0),
    ("Lake Michigan", -87.15, 42.55, 96, "italic", 0.16, -82),
    ("Lake Huron", -82.3, 44.75, 110, "italic", 0.16, 0),
    ("Lake Erie", -81.6, 42.15, 96, "italic", 0.16, 18),
    ("Lake Ontario", -77.8, 43.62, 90, "italic", 0.16, 0),
    ("MICHIGAN", -84.7, 43.6, 120, "regular", 0.3, 0),
    ("OHIO", -82.7, 40.35, 130, "regular", 0.4, 0),
    ("INDIANA", -86.2, 40.1, 110, "regular", 0.3, 0),
    ("ILLINOIS", -89.3, 40.4, 110, "regular", 0.3, 0),
    ("PENNSYLVANIA", -77.7, 40.9, 100, "regular", 0.3, 0),
    ("UPPER PENINSULA", -87.3, 46.42, 90, "regular", 0.3, 0),
    ("WISCONSIN", -89.6, 44.6, 110, "regular", 0.3, 0),
    ("CANADA", -80.5, 46.3, 140, "regular", 0.4, 0),
    ("Maumee Bay", -83.27, 41.79, 34, "italic", 0.08, 0),
]
CITIES = [
    ("Toledo", -83.555, 41.654, -14, 46, 40),
    ("Detroit", -83.046, 42.331, 14, -6, 46),
    ("Monroe", -83.398, 41.916, 14, 4, 34),
    ("Columbus", -82.999, 39.961, 14, 6, 46),
    ("Ann Arbor", -83.743, 42.281, -14, -4, 38),
    ("Washington", -77.036, 38.907, 14, 8, 50),
    ("Chicago", -87.63, 41.88, -14, 6, 44),
]
