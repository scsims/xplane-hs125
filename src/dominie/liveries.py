"""The exterior's paint schemes (the user's sheets, reference/liveries/: Mike Keep's "BAe HS.125 /
Military and Dominie camouflage and markings").  The first is the aircraft's own texture; each of
the rest is written to liveries/<name>/objects/ by the build.  `exterior.paint` draws a scheme
from one of these entries; the fields are described in DEFAULT.

Only the Dominie T.1 schemes: the sheets' CC.1, CC.2, CC.3 and Series 1 aircraft are other
airframes (longer cabins, other windows, no ventral fairing)."""

# BS 381C colours (the sheets' key), as sRGB
COL = {
    "white": (236, 236, 232), "lag": (184, 188, 186), "red": (196, 30, 34), "black": (22, 22, 24),
    "roundel_blue": (32, 48, 110), "arctic_blue": (160, 196, 220), "light_blue": (126, 168, 214),
    "dayglo": (255, 98, 36), "aluminium": (176, 180, 183), "metal": (206, 208, 212), "gold": (214, 172, 58),
    "gloss_black": (20, 20, 22),
    # civil schemes
    "ivory": (238, 235, 222), "slate": (62, 86, 100), "boac_blue": (10, 34, 86), "boac_gold": (204, 164, 66),
    "negus_blue": (18, 42, 102), "flag_blue": (1, 33, 105), "ba_red": (200, 16, 46),
    "pearl": (188, 193, 202), "midnight": (24, 32, 64),
}
# X-Plane NORMAL_METALNESS (F0, gloss) for each finish
MAT = {   # gloss paint near Laminar's (their fuselage's median gloss 240); dayglo is a flatter finish
    "white": (10, 228), "lag": (10, 215), "red": (10, 228), "black": (10, 200), "roundel_blue": (10, 228),
    "arctic_blue": (10, 222), "light_blue": (10, 222), "dayglo": (10, 175), "aluminium": (150, 200),
    "metal": (250, 235), "gold": (10, 228), "gloss_black": (10, 242),
    "ivory": (10, 226), "slate": (10, 228), "boac_blue": (10, 232), "boac_gold": (60, 232),
    "negus_blue": (10, 232), "flag_blue": (10, 232), "ba_red": (10, 232), "pearl": (20, 230), "midnight": (10, 234),
}

DEFAULT = dict(
    name=None,                # livery folder (None: the aircraft's own texture)
    title="XS726 'T' - No. 6 FTS, red/white/grey training scheme",
    scheme="training",        # "training" (white, red band, grey belly), "initial" (1965: aluminium,
                              # dayglo) or "black" (c. 1997 on: gloss black, white roof)
    serial="XS726",
    code_nose="T",            # white letter on the band under the flight deck, or None
    code_fin="T",             # white letter on the fin's red panel, or None
    radome=None,              # colour of the nose cone (z < 2.3), the anti-glare panel then starting aft of it
    grey_stripe=False,        # a light aircraft grey stripe along the top of the red band (Cranwell, 1975)
    fin_top_red=False,        # the fin red above the tailplane too
    fin_base=None,            # (colour, edge colour) of the fin's base, below the serial (Cranwell)
    tail="white",             # the tailplane's colour
    metal_trim=False,         # polished metal leading edges, flying controls and rear of the nacelles
    metal_le=False,           # polished metal leading edges only (the black scheme)
    fin_badge=None,           # emblem kind on the fin above the tailplane (the squadron's disc)
    underwing_serial=False,   # the serial in black under each wing, the roundels outboard of it
    titles=(),                # (text, z, y, height ft): black, both sides
    emblems=(),               # (kind, z, y, size ft, sides): kinds in exterior.EMBLEMS; sides "both" or "port"
    star_panel=None,          # (z0, z1, y0, y1): light blue panel with white stars (1 ANS)
    antiglare=True,           # the matt black panel ahead of the windscreen
    roundels=True,            # the national markings
    wing=None,                # the wings' colour (None: the scheme's)
    # civil schemes (scheme="civil"): the fuselage's colour, the belly (colour, upper edge as (z, y)
    # points, forward to aft), the bands painted over them ((colour, polygon (z, y)), in order),
    # the nacelles (crown, lower), and the fin: dict(colour, art ("speedbird", "negus", "landor"
    # or None), reg (text, y, height, colour), titles ((text, y, height, colour[, font]), ...))
    body="white", belly=None, bands=(), nacelle=("white", "red"), fin=None,
)


def livery(**kw):
    d = dict(DEFAULT)
    d.update(kw)
    return d


# the revised training scheme of the diagrams (1967 on): radome grey, polished metal trim, the
# serial under the wings, and the fin's tip red above the tailplane
_TRAINING = dict(radome="lag", metal_trim=True, underwing_serial=True, fin_top_red=True, tail="lag")

def _strip(lo, hi):
    """A band between two (z, y) edges, both forward to aft."""
    return list(lo) + list(hi)[::-1]


def _offset(edge, d0, d1=None):
    return [(z, y + d0) for z, y in edge], [(z, y + (d1 if d1 is not None else d0)) for z, y in edge]


# Civil schemes (the user).  The fuselage stations: nose 0, tail 47.4 ft; the flight deck's windows
# y 0.93-2.14 (z 7.4-9.9), the cabin windows centred at y 1.03 (z 16-25.5), the door z 11.1-14.
SERIF = "/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf"
SANS_BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"

# G-ARYA, the first DH.125, as shown at Farnborough in 1962 (the user's photograph): ivory above,
# bare metal below, a slate-blue cheat line through the cabin windows from behind the door to the
# tail cone, a diagonal band from it down behind the door to the belly, and a thin line along the
# nose's metal edge; DE HAVILLAND 125 on the nose, G-ARYA and D.H.125 on the fin, the rudder metal
_ARYA_LINE = [(0.15, -1.92), (2.0, -1.58), (5.0, -1.24), (9.0, -1.08), (15.2, -1.08)]
_ARYA = dict(
    scheme="civil", body="ivory", antiglare=False, roundels=False, code_nose=None, code_fin=None,
    radome=None, tail="ivory", wing="aluminium", nacelle=("aluminium", "aluminium"),
    belly=("aluminium", _ARYA_LINE + [(15.6, 0.35), (26.5, 0.35), (40.0, 0.5), (47.4, 0.55)]),
    bands=(("slate", _strip(*_offset(_ARYA_LINE, -0.07, 0.07))),
           ("slate", _strip([(14.6, 0.35), (26.5, 0.35), (34.0, 0.45), (40.0, 0.6), (46.9, 0.72)],
                            [(13.9, 1.78), (26.5, 1.78), (34.0, 1.45), (40.0, 1.08), (46.9, 0.8)])),
           ("slate", [(13.9, 1.78), (15.4, 1.78), (17.7, -2.95), (16.2, -2.95)])),
    titles=(("DE HAVILLAND 125", 6.4, -0.35, 0.36, "slate", SERIF),
            ("BRISTOL SIDDELEY VIPER ENGINES", 6.4, -0.75, 0.15, "slate", SERIF)),
    fin=dict(colour="ivory", rudder="metal", reg=("G-ARYA", 6.6, 0.55, "black"), reg_font=SANS_BOLD,
             titles=(("D.H.125", 5.4, 0.55, "slate", SERIF),)),
)

# Fictional BOAC training scheme, after the airline's 1960s Speedbird livery: white above, bare
# metal below, a dark blue cheat line from the nose (under the flight deck's windows) to the tail
# with a gold line under it, the fin dark blue with a gold Speedbird
_BOAC_LO = [(0.1, -1.95), (2.5, -1.3), (5.5, -0.5), (8.0, 0.05), (11.5, 0.35), (40.0, 0.4), (46.9, 0.66)]
_BOAC_HI = [(0.1, -1.7), (2.5, -0.85), (5.5, 0.1), (8.0, 0.62), (10.0, 0.85), (12.0, 1.75), (26.0, 1.75),
            (34.0, 1.45), (40.0, 1.05), (46.9, 0.8)]
_BOAC = dict(
    scheme="civil", body="white", antiglare=False, roundels=False, code_nose=None, code_fin=None,
    radome=None, tail="white", wing="aluminium", nacelle=("white", "aluminium"),
    belly=("aluminium", [(z, y - 0.13) for z, y in _BOAC_LO]),
    bands=(("boac_blue", _strip(_BOAC_LO, _BOAC_HI)),
           ("boac_gold", _strip(*_offset(_BOAC_LO, -0.13, -0.05)))),
    titles=(("B.O.A.C", 20.5, 2.25, 0.55, "boac_blue", SANS_BOLD), ("TRAINING", 12.6, 2.2, 0.2, "boac_blue", SANS_BOLD)),
    fin=dict(colour="boac_blue", art="speedbird", reg=("G-AXTB", 2.9, 0.42, "white"), reg_font=SANS_BOLD),
)

# Fictional British Airways training scheme after the Negus livery (1974-84): white above, dark
# blue below the windows, the red speedwing on the nose, the fin dark blue with the Union Flag
# above a diagonal
_NEGUS_EDGE = [(0.0, -1.95), (3.0, -1.5), (7.0, -0.6), (10.0, 0.05), (14.0, 0.3), (40.0, 0.3), (46.9, 0.5)]
_NEGUS = dict(
    scheme="civil", body="white", antiglare=False, roundels=False, code_nose=None, code_fin=None,
    radome=None, tail="white", wing="lag", nacelle=("white", "lag"),
    belly=("negus_blue", _NEGUS_EDGE),
    bands=(("ba_red", [(0.4, -1.9), (3.0, -1.5), (7.0, -0.6), (10.5, 0.12), (7.0, -0.22), (3.0, -1.16), (0.6, -1.62)]),),
    titles=(("British airways", 19.5, 2.25, 0.5, "negus_blue", SANS_BOLD),
            ("FLIGHT TRAINING", 19.5, 1.78, 0.17, "negus_blue", SANS_BOLD)),
    fin=dict(colour="negus_blue", art="negus", reg=("G-BBAT", 3.0, 0.4, "white"), reg_font=SANS_BOLD),
)

# Fictional British Airways training scheme after the Landor livery (1984-97): pearl grey above,
# midnight blue below, a red speedwing pinstripe between them flaring under the flight deck, the
# tail midnight blue over the quartered flag's red and pearl sweep, a small crest
_LANDOR_EDGE = [(0.0, -1.95), (3.0, -1.4), (7.0, -0.4), (10.0, 0.1), (14.0, 0.25), (40.0, 0.25), (46.9, 0.45)]
_LANDOR = dict(
    scheme="civil", body="pearl", antiglare=False, roundels=False, code_nose=None, code_fin=None,
    radome=None, tail="pearl", wing="lag", nacelle=("pearl", "pearl"),
    belly=("midnight", _LANDOR_EDGE),
    bands=(("ba_red", _strip([(z, y + 0.03) for z, y in _LANDOR_EDGE if z >= 3.0],
                             [(z, y + (0.32 if 6.0 <= z <= 10.0 else 0.11)) for z, y in _LANDOR_EDGE if z >= 3.0])),),
    titles=(("BRITISH AIRWAYS", 19.5, 2.25, 0.42, "midnight", SANS_BOLD),
            ("FLIGHT TRAINING", 19.5, 1.8, 0.16, "midnight", SANS_BOLD)),
    fin=dict(colour="midnight", art="landor", reg=("G-BLAN", 6.2, 0.38, "pearl"), reg_font=SANS_BOLD),
)

LIVERIES = [
    livery(),
    livery(name="XS710 1965 initial finish", title="XS710, 1965: initial finish of painted aluminium and dayglo orange",
           scheme="initial", serial="XS710", code_nose=None, code_fin=None, radome="white", tail="aluminium",
           metal_trim=True, underwing_serial=True),
    livery(name="XS738 L No 1 ANS 1967", title="XS738 'L', No. 1 Air Navigation School, May 1967",
           serial="XS738", code_nose=None, code_fin="L", emblems=(("ans", 13.3, -0.45, 1.05, "both"),),
           star_panel=(10.2, 12.0, 2.15, 2.55), **_TRAINING),
    livery(name="XS735 College of Air Warfare 1968", title="XS735, RAF College of Air Warfare, 1968",
           serial="XS735", code_nose=None, code_fin=None,
           titles=(("ROYAL AIR FORCE COLLEGE OF AIR WARFARE", 19.6, 2.05, 0.34),),
           emblems=(("caw", 20.6, -0.6, 1.0, "port"),), **_TRAINING),
    livery(name="XS733 RAF College Cranwell 1975", title="XS733, Royal Air Force College, Cranwell, 1975",
           serial="XS733", code_nose=None, code_fin=None, grey_stripe=True,
           fin_base=("arctic_blue", "roundel_blue"), emblems=(("rafc", 19.4, -0.62, 1.0, "both"),), **_TRAINING),
    livery(name="XS709 M No 6 FTS 1982", title="XS709 'M', No. 6 Flying Training School, 1982",
           serial="XS709", code_nose="M", code_fin="M", **_TRAINING),
    # not on the sheets (the user): the last scheme, from the Fanakit walkaround of XS728 "E" of
    # 55(R) Squadron (walkaround_fanakit 16-19, 36-38) and XS709 at Cosford (xs709_15, _16).
    # Gloss black; a white roof from the windscreen to the fin; light grey wings; black nacelles
    # with red intake lips; black fin and tailplane, the flash and white code and serial, the
    # squadron's white disc above the tailplane.  Those aircraft had the long upgraded nose.
    livery(name="XS728 E 55R Sqn black", title="XS728 'E', 55(R) Squadron, black scheme (c. 2004)",
           scheme="black", serial="XS728", code_nose=None, code_fin="E", tail="gloss_black", metal_le=True,
           fin_badge="sq55"),
    # civil schemes (the user): the first DH.125's factory finish, and three fictional training
    # schemes; the registrations of the fictional ones are made up
    livery(name="G-ARYA DH125 factory 1962", title="G-ARYA, the first DH.125, factory finish (Farnborough 1962)",
           serial="G-ARYA", **_ARYA),
    livery(name="G-AXTB BOAC training", title="G-AXTB, BOAC training (fictional), Speedbird scheme",
           serial="G-AXTB", **_BOAC),
    livery(name="G-BBAT British Airways Negus training", title="G-BBAT, British Airways training (fictional), Negus scheme",
           serial="G-BBAT", **_NEGUS),
    livery(name="G-BLAN British Airways Landor training", title="G-BLAN, British Airways training (fictional), Landor scheme",
           serial="G-BLAN", **_LANDOR),
]
