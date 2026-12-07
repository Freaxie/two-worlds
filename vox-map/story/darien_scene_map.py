"""Map config for 'The Colony That Cost Scotland Its Independence' (Darien, 1698-1707).
North Atlantic engraved map: lon -150..90, lat -10..90, 80 px/deg."""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import geo  # noqa: E402

geo.configure(-150.0, 90.0, -10.0, 90.0, 80.0)
GEODATA = "geodata_atlantic"

from darien_shapes import SCOTLAND  # noqa: E402

FEATURED = SCOTLAND
FEATURED_CHAIKIN = 2
EXTRA_RIVERS, DRAW_RIVERS, MAJOR_RIVERS = {}, set(), set()
COMPASS = (-42.0, 22.0)
COMPASS_R = 300

LABELS = [
    ("ATLANTIC", -38.0, 34.2, 170, "italic", 0.25, 0),
    ("OCEAN", -38.0, 31.8, 170, "italic", 0.25, 0),
    ("Caribbean Sea", -75.5, 13.6, 76, "italic", 0.14, 0),
    ("SCOTLAND", -4.6, 57.55, 70, "regular", 0.3, 0),
    ("ENGLAND", -1.7, 52.6, 66, "regular", 0.3, 0),
    ("IRELAND", -8.1, 53.2, 56, "regular", 0.3, 0),
    ("North Sea", 3.2, 56.4, 54, "italic", 0.16, 0),
    ("Jamaica", -77.3, 18.75, 46, "italic", 0.1, 0),
    ("Gulf of Darién", -76.95, 8.25, 40, "italic", 0.1, -60),
]
CITIES = [
    ("Edinburgh", -3.19, 55.95, 16, 14, 44),
    ("London", -0.13, 51.51, 16, 8, 44),
    ("Hamburg", 9.99, 53.55, 16, 6, 44),
    ("Cartagena", -75.51, 10.39, 16, 10, 40),
    ("Panama", -79.52, 8.98, -16, 14, 40),
    ("Porto Bello", -79.66, 9.55, -16, -4, 40),
]
