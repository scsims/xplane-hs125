"""Prototype flight deck: panels with painted dial faces, animated needles, working levers
and switches.  Layout follows PN Part V figs B-H in arrangement, not yet in exact position.

Every instrument, lamp and control is declared once in the tables below; the same
tables drive the texture art, the 3D geometry, and the callout diagrams in the manual.
"""
import bisect
import math
import os

from PIL import Image, ImageDraw, ImageFont

from . import spec as S
from .obj8 import Mesh, Node, Obj, add, sub, mul, norm, cross, dot, FT

# The atlas (the user: sharper panels): laid out in 4096-px units, painted ATLAS_K times finer.
# Every atlas position below is in those units and scaled by ATLAS_K where it is defined; line and
# outline widths are scaled by ScaledDraw, noise and filter sizes where they are used.
ATLAS_K = 2
TEX = 4096 * ATLAS_K
PPF = 760.0 * ATLAS_K
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSansCondensed-Bold.ttf"      # instrument faces only
HERSHEY = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "fonts", "hershey_futural.json")
LEGEND = (226, 224, 212)           # engraved legends' off-white (design guide 2b)
# switch and lamp legends are mixed case on the aircraft ("Battery", "Bus Not Tied"); these stay
# capitals
ACRONYMS = {"ASI", "ADF", "VOR", "UHF", "VHF", "HF", "ILS", "HP", "LP", "AC", "DC", "ZR", "DG", "IFF", "RMS",
            "CAGS", "ESS", "LH", "RH", "OAT", "DME", "IAS", "UV", "R/T", "I/C", "W/S", "O/HT", "ADF/VOR",
            "VOR/ADF", "T", "S", "L", "R", "I", "II", "UC", "PE", "PS", "ECS"}


def mixed_case(s):
    def word(w):
        if not w.isalpha() and not any(c.isalpha() for c in w):
            return w
        if w in ACRONYMS or (len(w) <= 2 and any(c.isdigit() for c in w)):
            return w
        return w[0] + w[1:].lower() if w[0].isalpha() else w[:2] + w[2:].lower()
    return "\n".join(" ".join(word(w) for w in line.split(" ")) for line in s.split("\n"))

PANEL_Z = 7.0
# The instrument panel, glareshield, pedestal and controls sit this far below where they were
# first placed: the three-view puts the flight-deck glazing between about 0.85 and 2.15 ft (from
# the fuselage axis), and the photographs show the glareshield at the side windows' sill
PANEL_DY = -0.75
IND = "sim/cockpit2/gauges/indicators/"
# Nothing on the panels glows (the user; PN Pt I Ch 8: no backlighting, no UV): everything that
# once glowed with the instrument lighting is dark (hs125/lt/dark, always 0).  Only the lamps glow,
# each with its own dataref, with a halo on the panel round it (lamps(), paint_halos).
LIGHTS = "hs125/lt/dark"

# Dominie colours from photographs of XS709 and others: light grey panels with black instruments,
# pale blue-grey structure and walls, black padded glareshield and controls
COL = {"panel": (116, 120, 124), "face": (14, 14, 15), "white": (235, 235, 228), "wall": (152, 163, 172),
       "floor": (72, 74, 78), "seat": (70, 84, 70), "lever": (190, 190, 185), "knob_red": (180, 40, 30),
       "knob_blk": (25, 25, 25), "amber": (150, 95, 20), "green": (30, 110, 40), "red": (140, 25, 20),
       "coaming": (24, 24, 26), "yoke": (30, 30, 32), "hub": (40, 40, 42), "blue": (30, 50, 120),
       "lamp_white": (150, 150, 140), "yellow": (222, 178, 32), "ap_face": (52, 54, 57), "glass": (205, 215, 225),
       "cream": (226, 220, 196), "rubber": (232, 230, 222), "glassfibre": (151, 158, 163),
       "seatmetal": (112, 116, 120), "shroud": (178, 181, 184), "alu": (150, 154, 158)}
GLASS_ALPHA = 34                   # the glass swatch's alpha (used only by the glass object)
LAMP_LIT = {"amber": (255, 170, 40), "green": (60, 255, 90), "red": (255, 50, 30), "blue": (90, 150, 255),
            "lamp_white": (255, 255, 235)}
SW_ORDER = list(COL)
# Physically based material per swatch (X-Plane 12, NORMAL_METALNESS): (F0, gloss), 0..255.
# F0 is the normal map's blue channel: about 10 (0.04) for paint, plastic, rubber and glass, up to
# 255 for bare metal; gloss is its alpha, 255 the glossiest, 0 the roughest.
F0_DIELECTRIC = 10
PBR = {"panel": (10, 58), "face": (10, 45), "white": (10, 70), "wall": (10, 50), "floor": (10, 30),
       "seat": (10, 25), "lever": (235, 175), "knob_red": (10, 120), "knob_blk": (10, 115),
       "amber": (12, 205), "green": (12, 205), "red": (12, 205), "coaming": (10, 55), "yoke": (10, 95),
       "hub": (10, 85), "blue": (12, 205), "lamp_white": (12, 205), "yellow": (10, 75),
       "ap_face": (10, 65), "glass": (10, 235), "cream": (10, 55), "rubber": (10, 38),
       "glassfibre": (10, 52), "seatmetal": (170, 95), "shroud": (225, 150), "alu": (200, 105)}


# Worn controls (the user: years of oily hands make grips glossy and grubby): each of these
# swatches has a column above it in the atlas, a gradient from the clean colour (wear 0, the
# swatch's centre) to the worn one (wear 1, 85 px up): darker or yellowed, glossy.
WORN = {"knob_blk": ((38, 34, 29), 10, 205), "knob_red": ((146, 40, 30), 10, 195),
        "lever": ((160, 155, 144), 215, 220), "white": ((198, 190, 166), 10, 150),
        "rubber": ((188, 181, 160), 10, 100), "yoke": ((44, 39, 33), 10, 195)}
WORN_Y = (4040 * ATLAS_K, 3955 * ATLAS_K)   # atlas rows of wear 0 and wear 1


def sw(name, wear=0.0):
    k = SW_ORDER.index(name)
    y = WORN_Y[0]
    if wear > 0 and name in WORN:
        y = WORN_Y[0] + (WORN_Y[1] - WORN_Y[0]) * min(1.0, wear)
    return ((40 + k * 80) * ATLAS_K / TEX, 1.0 - y / TEX)


def _ss(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2 * t)


def wear_mesh(m, fn, scale=1.0):
    """Wear a control's mesh where hands hold it: every vertex on a WORN swatch moves up its
    gradient by fn(local position) (0..1, times scale)."""
    v0 = 1.0 - WORN_Y[0] / TEX
    for i, (p, n, uv) in enumerate(m.v):
        if abs(uv[1] - v0) > 1e-6:
            continue
        k = round((uv[0] * TEX / ATLAS_K - 40) / 80)
        if 0 <= k < len(SW_ORDER) and abs(uv[0] * TEX / ATLAS_K - 40 - 80 * k) < 1e-3 and SW_ORDER[k] in WORN:
            m.v[i] = (p, n, sw(SW_ORDER[k], scale * _ss(fn(p))))
    return m


# ------------------------------------------------------------------ panel frames
class Frame:
    """A flat panel: local (a, b) in feet along right/up, mapped to a rectangle of the atlas."""

    def __init__(self, name, origin, right, up, a0, a1, b0, b1, tex_x, tex_y):
        self.name, self.origin, self.right, self.up = name, origin, norm(right), norm(up)
        self.normal = norm(cross(self.right, self.up))
        self.a0, self.a1, self.b0, self.b1 = a0, a1, b0, b1
        self.tex_x, self.tex_y = tex_x * ATLAS_K, tex_y * ATLAS_K          # given in 4096-px units

    def vec(self, a, b, d=0.0):
        return add(add(mul(self.right, a), mul(self.up, b)), mul(self.normal, d))

    def p(self, a, b, d=0.0):
        return add(self.origin, self.vec(a, b, d))

    def px(self, a, b):
        return (self.tex_x + (a - self.a0) * PPF, self.tex_y + (self.b1 - b) * PPF)

    def uv(self, a, b):
        x, y = self.px(a, b)
        return (x / TEX, 1.0 - y / TEX)

    def box(self):
        return [self.tex_x, self.tex_y, self.tex_x + (self.a1 - self.a0) * PPF, self.tex_y + (self.b1 - self.b0) * PPF]


MAIN = Frame("main", (0.0, PANEL_DY, PANEL_Z), (1, 0, 0), (0, 1, 0), -2.6, 2.6, 0.1, 1.95, 40, 40)
_B = math.radians(15)
# The roof panel hangs just aft of the windscreen header, its face tilted 35 degrees down towards
# the pilots.  Its forward edge (and the dimmer box under it) is level with the top of the
# windscreen, so the whole windscreen shows below it (dominie_cockpit_bare_metalwork; the user:
# at 40 deg and 0.25 ft lower it hung down into the glazing).  Its top corners clear the roof.
_BR = math.radians(35)
ROOF = Frame("roof", (0.0, 2.41, 8.0), (1, 0, 0), (0, math.sin(_BR), math.cos(_BR)), -0.95, 0.95, -0.37, 0.37, 40, 1480)
# the roof panel's forward lip, facing the floor: the rotary lighting dimmers (photograph)
# The dimmer switch panel (PN Pt I Ch 8; overhead photograph; the user): a shallow box hanging
# under the roof panel's lower edge, from CHART to CHART: an upright face towards the pilots with
# the legends (DIMF), the knobs on its underside (ROOFE)
DIM_A = (-0.577, 0.526)                  # its ends (roof_ab of photograph x 606 and 1526)
DIM_H = 0.055                            # the upright face's height
ROOFE = Frame("roofedge", add(ROOF.p(0.0, -0.37), (0.0, -DIM_H, -0.045)), (1, 0, 0), (0, 0, 1),
              -0.95, 0.95, -0.045, 0.045, 40, 2080)
DIMF = Frame("dimface", add(ROOF.p(0.0, -0.37), (0.0, -DIM_H / 2, 0.0)), (1, 0, 0), (0, 1, 0),
             DIM_A[0], DIM_A[1], -DIM_H / 2, DIM_H / 2, 870, 2290)
# Radio console and control pedestal (PN Pt V Fig G, photographs): one surface, textured as one
# strip of the atlas, b running from the top of the upright radio-controller face (b = 1) down
# that face, aft along a short shelf and round the throttle quadrant's curved top to its aft face.
# The quadrant's levers pivot at the centre of that curve, so their knobs follow the slots.
# The radio console (PN Pt V Fig G): a panel at 75 deg from the horizontal, as wide as the centre
# instrument panel, from just under the centre panel's lamp row (y RC_TOP_Y) down to the pedestal;
# the pedestal's upright face continues below its foot
RC_TOP_Y, RC_ANGLE = 0.40, math.radians(75)
RC_H = (RC_TOP_Y - (-1.05 + 0.47)) / math.sin(RC_ANGLE)          # its height along the face
RC_W = 0.62                                                      # half its width (the centre panel's)
# The centre pedestal (the user's drawing docs/shape-brief/hs125_pedestal.svg and answers, PN Pt V
# Fig G, the photographs between the seats; design guide "Centre pedestal"): its top flat at the
# radio console's foot, which rests on it, from the front for PED_SHELF; a tight curve down into
# the aft face; the aft face upright to the floor.  On the top a throttle plate, a flat sheet very
# slightly arched, screwed over a cutout, carries the throttle, airbrake and handbrake slots.
PED_Z0, PED_TOP = 7.035 + RC_H * math.cos(RC_ANGLE), -1.05 + 0.47    # the front (z) and the top (y)
PED_UPRIGHT, PED_SHELF = 0.0, 1.05       # lengths along the surface, ft (no upright face: the console sits on the top)
PED_R, PED_PHI = 0.60, 90.0              # the aft curve's radius (the user: about 150-200 mm), ft, and its sweep
# (the user's screenshot against the photographs from behind the seats: a short top, then a long
# curved slope nearly to the floor, carrying the flap lever, the HP cocks and the trim column,
# a short upright face at its foot; about 500 mm long, ending just aft of the seat cushions' front)
PED_W = RC_W                              # half the pedestal's width at the front: as wide as the radio console
PED_CZ, PED_CY = PED_Z0 + PED_SHELF, PED_TOP - PED_R        # centre of the aft curve
PED_AFT = PED_CZ + PED_R                  # the aft face (z)
LP_HOUSING = (-0.30, 0.19, 0.30)     # the LP cocks' housing at the aft face's foot, a quarter cylinder: x from, to; radius
PED_S_OFF = 0.05                          # the painted strip (PED's b 1 to -1) starts this far back along the top
_S1 = PED_UPRIGHT + PED_SHELF
_S2 = _S1 + PED_R * math.radians(PED_PHI)
# the throttle plate: along the top from the front (ft), its half-width across, its arch and radius
PLATE_Z = (0.10, 0.70)
PLATE_X = (-0.12, 0.22)
PLATE_RISE = 0.033
PLATE_CZ = PED_Z0 + (PLATE_Z[0] + PLATE_Z[1]) / 2
PLATE_R = ((PLATE_Z[1] - PLATE_Z[0]) / 2) ** 2 / (2 * PLATE_RISE) + PLATE_RISE / 2
PLATE_CY = PED_TOP + PLATE_RISE - PLATE_R              # the plate's (and its levers') centre of curvature


def ped_x(z, side):
    """The pedestal's side (x, ft) at station z, side -1 port, +1 starboard (the user's drawing):
    as wide as the radio console at the front; the starboard side narrowing towards the aft end;
    the port side set in behind a flare at the front (clear of the inset elevator trim wheel),
    bulging convexly round the rudder trim column, then in to the aft face."""
    L = PED_AFT - PED_Z0
    u = (z - PED_Z0) / L
    if side > 0:
        x = 189.0 if u <= 0.6466 else 189.0 + (63.0 - 189.0) * (u - 0.6466) / (1 - 0.6466)
        return x / 304.8
    side_x = -133.0
    if u <= 0.1379:
        t = max(0.0, u / 0.1379)
        x = -189.0 + (side_x + 189.0) * (1 - (1 - t) ** 2)
    elif u <= 0.6304:
        x = side_x
    elif u <= 0.8888:
        x = side_x - 19.0 * math.sin(math.pi * (u - 0.6304) / 0.2584)
    else:
        x = side_x + (-99.0 - side_x) * (u - 0.8888) / 0.1112
    return x / 304.8


def top_b(along):
    """PED b of a point on the top's flat, along ft from the front."""
    return 1.0 - (along - PED_S_OFF)


def plate_y(z):
    """The throttle plate's top at station z (its arch)."""
    return PLATE_CY + math.sqrt(max(0.0, PLATE_R ** 2 - (z - PLATE_CZ) ** 2))


def plate_deg(u):
    """A plate lever's angle (deg, + aft) for its knob u ft aft of the plate's middle."""
    return math.degrees(math.asin(u / PLATE_R))


def ped_point(s):
    """Point (x = 0) and unit tangent (towards increasing s, i.e. aft and down) at arc length s."""
    if s <= PED_UPRIGHT:
        return (0.0, PED_TOP + PED_UPRIGHT - s, PED_Z0), (0.0, -1.0, 0.0)
    if s <= _S1:
        return (0.0, PED_TOP, PED_Z0 + s - PED_UPRIGHT), (0.0, 0.0, 1.0)
    f = min(s, _S2)
    ph = (f - _S1) / PED_R
    p, t = (0.0, PED_CY + PED_R * math.cos(ph), PED_CZ + PED_R * math.sin(ph)), (0.0, -math.sin(ph), math.cos(ph))
    return add(p, mul(t, s - f)), t


def ped_b(phi):
    """b where a lever on the aft curve at phi degrees (0 upright, + aft) leaves the surface."""
    r = math.radians(phi)
    return 1.0 - ((_S1 + PED_R * r if phi >= 0 else _S1 - PED_R * math.tan(-r)) - PED_S_OFF)


class Bent(Frame):
    """The pedestal's surface: p() follows the profile; at(b) is the flat frame touching it at b
    (same atlas mapping), for building anything placed there."""

    def __init__(self, *args):
        Frame.__init__(self, *args)
        self._at = {}

    def at(self, b):
        key = round(b, 4)
        if key not in self._at:
            pt, t = ped_point(self.b1 - b + PED_S_OFF)
            up = mul(t, -1.0)
            f = Frame(self.name, sub(pt, mul(up, b)), self.right, up, self.a0, self.a1, self.b0, self.b1,
                      self.tex_x / ATLAS_K, self.tex_y / ATLAS_K)     # (Frame scales it again)
            f.parent = self
            self._at[key] = f
        return self._at[key]

    def p(self, a, b, d=0.0):
        return self.at(b).p(a, b, d)

    def vec(self, a, b, d=0.0):
        raise TypeError("pedestal: use PED.at(b).vec")


PED = Bent("pedestal", (0.0, 0.0, 0.0), (1, 0, 0), (0, 1, 0), -0.42, 0.42, -1.0, 1.0, 40, 2420)


def loc(fr, b):
    """The flat frame to build at b on fr (the pedestal's tangent frame, or fr itself)."""
    return fr.at(b) if isinstance(fr, Bent) else fr


# the sloping face between the main panel and the pedestal (the pilots' radio console), where the
# SEP 2C control panel and the flight control selector sit
_CU = norm((0.0, 0.4, -0.59))
# the auto-pilot control panel and its neighbours: in the Dominie photographs the radio stack
# runs down the centre panel below the engine instruments, upright in the panel's plane
_RC_UP = (0.0, math.sin(RC_ANGLE), -math.cos(RC_ANGLE))
RCON = Frame("rcon", add((0.0, RC_TOP_Y, 7.035), mul(_RC_UP, -RC_H / 2)), (1, 0, 0), _RC_UP,
             -RC_W, RC_W, -RC_H / 2, RC_H / 2, 0, 0)          # (geometry only: its parts have the textures)
# the SEP 2C auto-pilot panel: the top left quarter (Fig G item 5)
CONSOLE = Frame("console", RCON.p(-RC_W / 2, RC_H / 2 - 0.2), (1, 0, 0), _RC_UP, -0.31, 0.31, -0.36, 0.2, 800, 2420)
# below it the VHF (item 4) and VOR (item 3) controllers, then the ADF controllers
_RL_H = RC_H - 0.56
RLEFT = Frame("rleft", RCON.p(-RC_W / 2, -RC_H / 2 + _RL_H / 2), (1, 0, 0), _RC_UP, -0.31, 0.31, -_RL_H / 2, _RL_H / 2,
              720, 3540)
# the right column: Decca flight log controller (item 6), UHF controller (item 7), Mk 7 compass
# controller (item 8) with the flight control selector and MARKER switch
RRIGHT = Frame("rright", RCON.p(0.28, 0.0), (1, 0, 0), _RC_UP, -0.28, 0.28, -RC_H / 2, RC_H / 2, 3662, 2910)
# co-pilot's side console: a shelf beside the right seat, read looking outboard (up = outboard,
# right = aft); the IFF controller and coder are here (PN Pt I Ch 14 para 7)
CONSOLE_Y = -0.75                        # side consoles' shelf (Figs E and F: about seat-cushion height)
SIDE = Frame("side", (2.3, CONSOLE_Y, 9.3), (0, 0, 1), (1, 0, 0), -0.7, 0.7, -0.28, 0.28, 1500, 2500)
# the starboard console has the port console's shape (the user); PN Pt V Fig F: the small sloping
# panel at its front carries the FAN ON switch, the INLET DUCT gauge and the AIRFRAME DE-ICE time
# switch (items 1-3); the co-pilot's station box (4) on the down-slope; the IFF controller
# mountings (5, 6) aft of it; the cup holder (7) where the top flattens; the chart stowage (8) aft
SIDEF = Frame("sidef", (2.32, -0.555, 7.14), (1, 0, 0), norm((0.0, 0.21, -0.22)), -0.28, 0.28, -0.14, 0.14, 8, 2165)
# the pedestal's aft face, upright from the floor to the foot of the aft curve, read from the seats
# (right = starboard): the aileron trim handwheel and its indicator, the HP cocks, and lower the LP
# cocks, X-FEED/TRANSFER and PRESSN O'RIDE levers (Fig G items 15-21).  (Its atlas area was the
# old pedestal's port side.)
PAFT = Frame("paft", (0.0, -1.5, PED_AFT + 0.002), (1, 0, 0), (0, 1, 0), -0.35, 0.35, -0.5, 0.5, 2600, 2620)


class LPCyl(Bent):
    """The LP cocks' housing's curved face (a quarter cylinder about the aft face's foot, its axis
    across): at(b) is the flat frame touching it b ft up its arc from the middle (45 deg)."""

    def at(self, b):
        key = round(b, 4)
        if key not in self._at:
            R = LP_HOUSING[2]
            th = math.pi / 4 + b / R
            pt = (0.0, -2.0 + R * math.sin(th), PED_AFT + R * math.cos(th))
            up = (0.0, math.cos(th), -math.sin(th))
            f = Frame(self.name, sub(pt, mul(up, b)), self.right, up, self.a0, self.a1, self.b0, self.b1,
                      self.tex_x / ATLAS_K, self.tex_y / ATLAS_K)
            f.parent = self
            self._at[key] = f
        return self._at[key]


# its art beside the aft face's in the same atlas area (the LP, X-FEED and PRESSN O'RIDE levers on
# it: the user)
PLP = LPCyl("plp", (0.0, 0.0, 0.0), (1, 0, 0), (0, 1, 0), -0.30, 0.20, -0.2, 0.2, 2600 + int(0.70 * 760), 2620)
# the elevator trim handwheel (Fig G item 25; the user): 90% of the pedestal's height across, its
# rim a little above the top, inset beside the port side under the flare (geometry only)
EWHEEL_R = 0.9 * (PED_TOP + 2.0) / 4               # (the user: half the first, 90% of the height across)
EWHEEL = Frame("ewheel", (-0.54, PED_TOP + 0.066 - EWHEEL_R, PED_Z0 + 0.45), (0, 0, 1), (0, 1, 0),
               -0.7, 0.7, -0.7, 0.7, 0, 0)
# 1st pilot's port console: a shelf by the left seat, read looking outboard (up = outboard,
# right = forward): battery selector lever and INT START AVAILABLE light (PN Pt I Ch 1 para 4)
PORT = Frame("port", (-2.3, CONSOLE_Y, 9.3), (0, 0, -1), (-1, 0, 0), -0.7, 0.7, -0.28, 0.28, 1500, 2950)
# The port console's top (PN Pt V Fig E; the user): flat for its aft half (the switch plate PORT
# and the chart recess), sloping down going forward for about a third (the nosewheel steering
# handwheel on its raised housing), then up again (the oxygen gauges, PORTG) to the small
# sloping panel at the front.  (z, y), forward to aft; the starboard console is the same shape.
CONSOLE_PROFILE_PORT = [(7.03, -0.45), (7.25, -0.66), (7.62, -0.9), (8.6, -0.75), (10.4, -0.75)]
_GU = norm((0.0, -0.66 + 0.9, 7.25 - 7.62))            # up the gauges' slope (forward and up)
PORTG = Frame("portg", (-2.32, -0.78, 7.435), (1, 0, 0), _GU, -0.2, 0.2, -0.16, 0.16, 2260, 2070)
NWS_HOUSING = (-2.3, 8.38, 0.3, 0.24, 60.0)            # x, z on the slope; width, face length; face tilt (deg)
CHART_RECESS = (2.1, 2.5, 10.03, 10.36)
NWS_K = 2.5                                            # the handwheel's diameter over the first (the user)                # port: |x| span and z span in the flat top
# CAGS and FIRE panel: the face of the glareshield's centre section, on top of the centre
# instrument panel, its ends over the side panels' inboard corners (PN Pt V Fig C, photographs)
class ScaledFrame(Frame):
    """A frame whose positions (p, px, uv) are scaled by (ka, kb), so a panel laid out in its
    original coordinates can be made smaller; offsets (vec), and so the parts' own sizes, are not."""

    def __init__(self, ka, kb, *args):
        super().__init__(*args)
        self.ka, self.kb = ka, kb

    def p(self, a, b, d=0.0):
        return super().p(a * self.ka, b * self.kb, d)

    def px(self, a, b):
        return super().px(a * self.ka, b * self.kb)

    def uv(self, a, b):
        return super().uv(a * self.ka, b * self.kb)


# The CAGS and FIRE panel (photographs reference/dominie_cockpit_4.jpg, dominie_cockpit_5.jpg): a
# thin strip on the glareshield's crown, tilted back towards the pilots, housed in a pod that runs
# down into the glareshield.  Laid out in the original 1.8 x 0.22 ft coordinates, scaled to the
# photographs' 1.4 x 0.16 ft.
_FT = 0.0                          # the face upright, square to the floor (the user)
# recessed about 30 mm into the glareshield's vinyl cover (the user): the pod's front, a vinyl
# rim FIRE_RIM wide, stands FIRE_RECESS proud of the face (a face set further in is hidden by
# the glareshield's crown)
FIRE_RECESS, FIRE_RIM = 0.098, 0.035      # (no longer used: the panel has no surround)
FIRE_THICK, FIRE_CORNER_R = 0.1, 0.025    # the plate's depth back to the glareshield metal; corner radius
FIRE_TAPER = 0.2                          # the vinyl roll tapers into the panel's sides over this (ft)
# Size and place checked against reference/dominie_cockpit_4.jpg, scaled from the engine gauges
# under it (186 px/ft at the panel, about 5 % more at the plate): 1.37 x 0.23 ft; the fire controls centred on the centreline, the plate running further left (for
# CANCEL) than right, where the CAGS light is close to the edge.  Both colour photographs put the
# fire controls' centre about 0.08 ft right of the windscreen post and the engine gauges.
FIRE_X = 0.08
# Its top level with the top of the glareshield's vinyl roll beside it (the user): the lip is
# level at y 1.42 across the panel's width and the roll's crown 0.06 above it, so the top is at
# 1.48 (the photograph's scaling had put it 0.21 ft higher)
FIRE_TOP = 1.48
FIRE_Z = 7.24 - 0.05                    # moved towards the nose by half its depth (the user)
FIREP = Frame("fire", (FIRE_X, FIRE_TOP - 0.115, FIRE_Z), (1, 0, 0),
              (0, math.cos(_FT), -math.sin(_FT)),
              -0.73, 0.64, -0.115, 0.115, 2600, 2420)
# its layout (PN Pt V Fig C items 1-12, photographs), left to right: a of each item; legends are
# painted by paint_fire, under (and for the selectors over) each item
FIRE_A = {"cags_cancel": -0.69, "lt_cags1": -0.565, "lt_fire1": -0.425, "sw_bell1": -0.305, "sw_shot1": -0.18,
          "lt_ext1": -0.06, "lt_ext2": 0.06, "sw_shot2": 0.18, "sw_bell2": 0.305, "lt_fire2": 0.425, "lt_cags2": 0.565}
FIRE_B = -0.005
# E2B standby compass (photographs; the user): hung on a bracket under the dimmer box, between
# the WHITE and ROOF knobs, at the top of the windscreen.  A liquid-filled bowl: a black ball
# (the card) floats in it, its heading band read against a lubber line through the bowl's aft
# window.  STBYF is the band's strip in the atlas: a = the ball's longitude, b = its latitude.
STBY_C = (0.0, ROOFE.origin[1] - 0.2, ROOFE.origin[2])     # the bowl's centre, under the dimmer box
STBY_R = 0.06                       # the ball's radius
STBYF = Frame("stby", (0.0, 0.0, 0.0), (1, 0, 0), (0, 1, 0), -0.19, 0.19, -0.05, 0.05, 3700, 2620)
# aft roof panel, behind the main roof panel: air conditioning, cockpit lighting, ammeter selector
# (on the real aircraft these are spread over the roof, the co-pilot's panel and the dimmer panel)
ROOF2 = Frame("roof2", (0.0, 2.32 + 0.92 * math.sin(_B), 8.7 + 0.92 * math.cos(_B)), (1, 0, 0),
              (0, math.sin(_B), math.cos(_B)), -0.65, 0.65, -0.3, 0.3, 3050, 1480)
# 1st pilot's intercom station box (PN Pt I Ch 13 para 3), on the port wall just above the port
# console, read from the seat: right = forward, up = up, facing inboard
# the 1st pilot's station box (Fig E item 7; the user): on the port console's down-slope, forward
# of the nosewheel steering handwheel, read from aft (its 'up' forward and down the slope);
# shrunk by STN_K to fit across the console
STN_K = 0.85
_STN_Z = 7.86
_SU = norm((0.0, -0.15, -0.98))                         # down the slope, forward
STN = Frame("stnbox", (-2.32, -0.9 + 0.15 * (_STN_Z - 7.62) / 0.98, _STN_Z), (1, 0, 0), _SU,
            -0.3 * STN_K, 0.3 * STN_K, -0.15 * STN_K, 0.15 * STN_K, 3050, 1960)
# the co-pilot's station box (Fig F item 4): the same, on the starboard console's down-slope
STN2 = Frame("stnbox2", (2.32, -0.9 + 0.15 * (_STN_Z - 7.62) / 0.98, _STN_Z), (1, 0, 0), _SU,
             -0.3 * STN_K, 0.3 * STN_K, -0.15 * STN_K, 0.15 * STN_K, 470, 2165)
# the IFF Mk 10 controller and coder (Fig F items 5 and 6): on the starboard down-slope aft of the
# station box, the controller forward, the coder aft; their art reuses the part of SIDE's atlas
# area that the switch plate no longer covers (SIDE_PLATE_A)
_IFF_Z = 8.31
SIDEI = Frame("sidei", (2.32, -0.9 + 0.15 * (_IFF_Z - 7.62) / 0.98, _IFF_Z), (1, 0, 0), _SU,
              -0.28, 0.28, -0.26, 0.26, 1505, 2505)
SIDE_PLATE_A = (-0.05, 0.7)            # the starboard switch plate's extent (SIDE a): its aft part
# the small sloping panel at the console's front (Fig E items 10-13; PN Pt I Ch 1 para 4)
_FU = norm((0.0, 0.21, -0.22))                          # up the panel: forward and up
PORTF = Frame("portf", (-2.32, -0.555, 7.14), (1, 0, 0), _FU, -0.28, 0.28, -0.14, 0.14, 2580, 2115)
# portable oxygen set (Mk 4) on the cockpit rear bulkhead, port side (PN Pt I Ch 9 para 8; on the
# real aircraft on the rear face of that bulkhead, just inside the entrance door), read facing aft
PORTO2 = Frame("porto2", (-1.9, 0.25, 10.97), (-1, 0, 0), (0, 1, 0), -0.2, 0.2, -0.2, 0.2, 3550, 1960)
# the instrument panel outline from the Pilot's Notes photographs (Pt V Figs B, C, D): each side
# panel's top runs gently up from its outboard edge (b 1.39) to about mid-panel (1.55), then
# steeply up to the centre panel's top (1.95), on which the CAGS and FIRE panel sits
PANEL_TOP = [(-2.55, 1.39), (-1.24, 1.55), (-0.62, 1.95), (0.62, 1.95), (1.24, 1.55), (2.55, 1.39)]
MAIN_OUTLINE = [(-2.55, 0.1), (2.55, 0.1)] + PANEL_TOP[::-1]

CARD_PPF = 1500.0 * ATLAS_K
HORIZON_TEX = (1900 * ATLAS_K, 1880 * ATLAS_K)      # centre of the horizon card art in the atlas
COMPASS_TEX = (2620 * ATLAS_K, 1780 * ATLAS_K)


# ------------------------------------------------------------------ instrument tables
def lin(v0, a0, v1, a1):
    return [(v0, a0), (v1, a1)]


def frange(a, b, step):
    out, v = [], a
    while v <= b + 1e-9:
        out.append(round(v, 6))
        v += step
    return out


# triple brake gauge scales, x1000 psi -> pointer angle (deg clockwise from the top)
BRAKE_SUPPLY_KEYS = [(0, 120.0), (4, 240.0)]          # along the foot, 0 lower right to 4 lower left
BRAKE_P_KEYS = [(0, -105.0), (2, -25.0)]              # port brake: left of the centre, 2 at the top
BRAKE_S_KEYS = [(0, 105.0), (2, 25.0)]                # starboard: the mirror
ASI_FINE_KEYS = [(0, 0.0), (600, 2160.0)]                       # once round each 100 kt
ASI_COARSE_KEYS = [(0, 15.0), (100, 30.0), (200, 75.0), (300, 115.0), (400, 150.0), (500, 180.0), (600, 205.0)]
ASI_KEYS = [(0, 0), (60, 28), (100, 72), (150, 138), (200, 200), (250, 250), (300, 294), (350, 334)]
VSI_KEYS = [(-4000, -260), (-2000, -180), (-1000, -135), (0, -90), (1000, -45), (2000, 0), (4000, 80)]
KG = 0.45359237

ZR_AB, ZR_R = (-2.02, 0.717), 0.135
ILS_AB = (-2.318, 0.713)
ACCEL_AB, CLOCK_AB, SYNC_AB = (-2.111, 0.353), (-0.895, 1.619), (-0.15, -0.13)       # zero reader indicator (PN Pt I Ch 6 para 17)

# id, frame, a, b, r, title, keys (value -> degrees clockwise from 12), majors, minors, label fn, needles
# needle: (dataref, keys in dataref units, length ratio, half width ft)
def _dials():
    D = []

    def dial(id, fr, a, b, r, title, keys, majors, minors, label, needles, redline=None, sub=""):
        D.append(dict(id=id, fr=fr, a=a, b=b, r=r, title=title, keys=keys, majors=majors, minors=minors,
                      label=label, needles=needles, redline=redline, sub=sub))

    for side, sx, who in (("p", -1, "pilot"), ("c", 1, "copilot")):
        # the period's two-pointer ASI (photograph): a long pointer goes round once each 100 kt
        # against the 0-9 outer ring (tens of knots), a short one reads the hundreds on the inner
        # 100-500 scale
        dial(side + "_asi", MAIN, sx * 1.93, 1.08, 0.135, "KNOTS", ASI_FINE_KEYS, [], [], lambda v: "",
             [(IND + "airspeed_kts_" + who, ASI_COARSE_KEYS, 0.5, 0.011),
              (IND + "airspeed_kts_" + who, ASI_FINE_KEYS, 0.9, 0.005)], redline=None)
        dial(side + "_alt", MAIN, sx * 1.07, 1.18, 0.135, "ALT", lin(0, 0, 10, 360), list(range(10)),
             frange(0, 9.8, 0.2), lambda v: "%d" % v,
             [(IND + "altitude_ft_" + who, lin(0, 0, 100000, 360), 0.35, 0.012),
              (IND + "altitude_ft_" + who, lin(0, 0, 10000, 360), 0.6, 0.009),
              (IND + "altitude_ft_" + who, lin(0, 0, 1000, 360), 0.92, 0.005)], sub="FEET")
        dial(side + "_vsi", MAIN, sx * 1.07, 0.78, 0.135, "CLIMB", VSI_KEYS, [-4000, -2000, -1000, 0, 1000, 2000, 4000],
             frange(-4000, 4000, 500), lambda v: "%d" % (abs(v) // 1000),
             [(IND + "vvi_fpm_" + who, VSI_KEYS, 0.9, 0.006)], sub="1000 FT/MIN")
    dial("p_mach", MAIN, -2.28, 1.0, 0.135, "MACH", lin(0.3, -150, 0.9, 150), frange(0.3, 0.9, 0.1),
         frange(0.3, 0.9, 0.02), lambda v: (".%d" % round(v * 10)),
         [("sim/flightmodel/misc/machno", lin(0.3, -150, 0.9, 150), 0.9, 0.006)], redline=S.MMO)
    dial("p_turn", MAIN, -0.78, 0.78, 0.125, "TURN", lin(-40, -40, 40, 40), [-25, 0, 25], [], lambda v: "",
         [("hs125/ind/ts_turn", lin(-40, -40, 40, 40), 0.85, 0.008)], sub="& SLIP")
    dial("c_mach", MAIN, 1.322, 0.762, 0.16, "MACH", lin(0.3, -150, 0.9, 150), frange(0.3, 0.9, 0.1),
         frange(0.3, 0.9, 0.02), lambda v: (".%d" % round(v * 10)),
         [(IND + "mach_copilot", lin(0.3, -150, 0.9, 150), 0.9, 0.006)], redline=S.MMO)
    dial("c_turn", MAIN, 2.356, 0.999, 0.135, "TURN", lin(-40, -40, 40, 40), [-25, 0, 25], [], lambda v: "",
         [(IND + "turn_rate_heading_deg_copilot", lin(-40, -40, 40, 40), 0.85, 0.008)], sub="& SLIP")
    dial("p_ils", MAIN, ILS_AB[0], ILS_AB[1], 0.125, "ILS", lin(-2.5, -1, 2.5, 1), [], [], lambda v: "", [])
    dial("p_zr", MAIN, ZR_AB[0], ZR_AB[1], ZR_R, "ZERO", lin(-1, -1, 1, 1), [], [], lambda v: "", [], sub="READER")
    # centre panel: engine instruments
    for e, a in ((0, -0.31), (1, 0.31)):
        n = e + 1
        dial("rpm%d" % n, MAIN, a, 1.2, 0.135, "% RPM", lin(0, -150, 110, 150), frange(0, 100, 20),
             frange(0, 110, 5), lambda v: "%d" % v,
             [("sim/cockpit2/engine/indicators/N1_percent[%d]" % e, lin(0, -150, 110, 150), 0.9, 0.006)],
             redline=100, sub="No %d" % n)
        dial("jpt%d" % n, MAIN, a, 0.86, 0.125, "JPT", lin(0, -150, 900, 150), frange(0, 900, 100),
             frange(0, 900, 50), lambda v: "%d" % (v // 100),
             [("hs125/ind/jpt[%d]" % e, lin(0, -150, 900, 150), 0.9, 0.006)],
             redline=S.JPT_MAX, sub="°C x100")
    # POWER LOSS indicators (PN Pt I Ch 4, Pt V Fig C item 33): the third row of the engine group;
    # each its own engine's jet-pipe pressure (instruments script), 0-10, compared side by side
    for e, a in ((0, -0.31), (1, 0.31)):
        plk = lin(0, -120, 10, 120)
        dial("pl%d" % (e + 1), MAIN, a, 0.6, 0.1, "POWER LOSS", plk, frange(0, 10, 2), frange(0, 10, 0.5),
             lambda v: "", [("hs125/ind/power_loss[%d]" % e, plk, 0.85, 0.006)])
    dial("flap", MAIN, 0.0, 0.5, 0.1, "FLAP", [(0, -120), (15, -60), (25, -20), (50, 60), (75, 120)],
         [0, 15, 25, 50], [75], lambda v: "%d" % v,
         [("hs125/ind/flap_deg", [(0, -120), (15, -60), (25, -20), (50, 60), (75, 120)], 0.85, 0.006)])
    # pilot's lower row: oil temperature / pressure
    for k, (e, kind) in enumerate(((0, "t"), (0, "p"), (1, "p"), (1, "t"))):
        a = -1.92 + k * 0.215
        if kind == "p":
            dial("oilp%d" % (e + 1), MAIN, a, 0.36, 0.09, "OIL", lin(0, -130, 50, 130), frange(0, 50, 10),
                 frange(0, 50, 5), lambda v: "%d" % v,
                 [("sim/cockpit2/engine/indicators/oil_pressure_psi[%d]" % e, lin(0, -130, 50, 130), 0.85, 0.005)],
                 sub="PSI %d" % (e + 1))
        else:
            dial("oilt%d" % (e + 1), MAIN, a, 0.36, 0.09, "OIL", lin(-50, -130, 150, 130), frange(-50, 150, 50),
                 frange(-50, 150, 10), lambda v: "%d" % v,
                 [("sim/cockpit2/engine/indicators/oil_temperature_deg_C[%d]" % e, lin(-50, -130, 150, 130), 0.85, 0.005)],
                 redline=S.OIL_T_MAX, sub="°C %d" % (e + 1))
    # co-pilot's lower row: fuel contents (X-Plane reports kg; scale is lb x1000)
    for e, a in ((0, 1.2), (1, 1.6)):
        k = [(0, -130), (4200 * KG, 130)]
        dial("fuel%d" % (e + 1), MAIN, a, 0.38, 0.115, "FUEL", lin(0, -130, 4.2, 130), frange(0, 4, 1),
             frange(0, 4.2, 0.2), lambda v: "%d" % v,
             [("sim/cockpit2/fuel/fuel_quantity[%d]" % e, k, 0.88, 0.006)], sub=("PORT", "STBD")[e] + " LB x1000")
    # hydraulics: SUPPLY and BRAKES triple indicator (PN Pt I Ch 3), x1000 psi
    # (the face: the photographed instrument; the supply pointer sweeps the foot, 4 on the left,
    # the brake pointers the sectors either side of the centre)
    hk = lin(0, -135, 4000, 135)
    sk_ = [(v * 1000, a) for v, a in BRAKE_SUPPLY_KEYS][::-1]
    pk_ = [(v * 1000, a) for v, a in BRAKE_P_KEYS]
    qk_ = [(v * 1000, a) for v, a in BRAKE_S_KEYS]
    dial("hyd", MAIN, -2.4, 0.27, 0.09, "BRAKES", hk, [0, 1000, 2000, 3000, 4000], frange(0, 4000, 500),
         lambda v: "%d" % (v // 1000), [("hs125/ind/hyd_psi[0]", sk_, 0.9, 0.006),
                                         ("hs125/ind/hyd_psi[1]", pk_, 0.62, 0.005),
                                         ("hs125/ind/hyd_psi[2]", qk_, 0.62, 0.005)], sub="SUPPLY")
    # fuel flow, co-pilot's panel (PN Pt I Ch 2 para 9): 0-4 x 1,000 LB/HR
    for e, b in ((0, 0.77), (1, 0.51)):
        fk = lin(0, -135, 4000, 135)
        dial("ffl%d" % (e + 1), MAIN, 2.3, b, 0.1, "FUEL FLOW", fk, frange(0, 4000, 1000), frange(0, 4000, 200),
             lambda v: "%d" % (v // 1000), [("hs125/ind/fuel_flow[%d]" % e, fk, 0.88, 0.006)],
             sub="LB/HR x1000 No %d" % (e + 1))
    # trim indicators (Fig G): elevator on the port side of the pedestal, rudder and aileron on the quadrant
    tk = lin(-1, -120, 1, 120)
    # (the elevator trim shows on a strip indicator by its handwheel: ELEV_STRIP)
    # (the aileron and rudder trims show on strip indicators: AIL_STRIP, RUD_STRIP)
    # pressurisation, co-pilot's panel (PN Pt I Ch 10 para 8)
    ck = lin(0, -135, 30000, 135)
    dial("cab_alt", MAIN, 2.22, 1.02, 0.1, "CABIN", ck, frange(0, 30000, 5000), frange(0, 30000, 1000),
         lambda v: "%d" % (v // 1000), [("hs125/ind/cabin[0]", ck, 0.88, 0.006)], sub="HEIGHT x1000 FT")
    pk = lin(0, -135, 10, 135)
    dial("cab_diff", MAIN, 1.4, 0.19, 0.06, "CABIN", pk, [0, 5, 10], frange(0, 10, 1), lambda v: "%d" % v,
         [("hs125/ind/cabin[1]", pk, 0.85, 0.005)], redline=8.25, sub="PRES PSI")
    rk = lin(-3000, -135, 3000, 135)
    dial("cab_rate", MAIN, 2.05, 0.21, 0.06, "CABIN", rk, [-3000, 0, 3000], frange(-3000, 3000, 500),
         lambda v: "%d" % (v // 1000), [("hs125/ind/cabin[2]", rk, 0.85, 0.005)], sub="RATE x1000")
    sk = lin(-1000, -135, 10000, 135)
    dial("cab_set", MAIN, 0.85, 0.2, 0.06, "CONTROLLER", sk, [0, 5000, 10000], frange(-1000, 10000, 1000),
         lambda v: "%d" % (v // 1000), [("hs125/sw/cabin_set", sk, 0.85, 0.005)], sub="CABIN x1000")
    # oxygen regulator pressure gauges on the side consoles, de-icing fluid on the roof
    ok_ = lin(0, -135, 500, 135)
    for fr_, a_, b_, i_ in ((PORTG, -0.11, 0.0, 0), (SIDE, 0.6, -0.17, 1)):     # port: Fig E item 8
        dial("oxy%d" % (i_ + 1), fr_, a_, b_, 0.065, "OXYGEN", ok_, [0, 250, 500], frange(0, 500, 50),
             lambda v: "%d" % (v // 100), [("hs125/ind/oxy_press[%d]" % i_, ok_, 0.85, 0.005)], sub="PSI x100")
    # LOX contents (remote gauge, port console) and the portable set's CYL PRESS
    lk_ = lin(0, -120, 1, 120)
    dial("lox", PORTG, 0.11, 0.0, 0.05, "O2", lk_, [0, 0.5, 1], frange(0, 1, 0.25),    # Fig E item 9
         lambda v: {0: "0", 0.5: "1/2", 1: "F"}[v], [("hs125/ind/lox", lk_, 0.85, 0.005)], sub="CONTENTS")
    pk_ = lin(0, -135, 500, 135)
    dial("port_o2", PORTO2, 0.0, 0.06, 0.065, "CYL PRESS", pk_, [0, 250, 500], frange(0, 500, 50),
         lambda v: "%d" % v, [("hs125/ind/port_o2_psi", pk_, 0.85, 0.005)], sub="PSI")
    fk_ = lin(0, -120, 2.75, 120)
    dial("deice_qty", ROOF, 0.87, -0.42, 0.06, "DE-ICE", fk_, [0, 2.75], frange(0, 2.75, 0.25),
         lambda v: "E" if v == 0 else "F", [("hs125/ind/deice_fluid", fk_, 0.85, 0.005)], sub="FLUID")
    # flight instruments batch (PN Pt I Ch 6): accelerometer, clock, OAT, compass sync pointer
    gk = lin(-2, -135, 5, 135)
    dial("accel", MAIN, ACCEL_AB[0], ACCEL_AB[1], 0.07, "G", gk, list(range(-2, 6)), frange(-2, 5, 0.5),
         lambda v: "%d" % v, [("hs125/ind/accel[1]", gk, 0.8, 0.003), ("hs125/ind/accel[2]", gk, 0.8, 0.003),
                              ("hs125/ind/accel[0]", gk, 0.9, 0.005)])
    hk = lin(0, 0, 360, 360)
    dial("clock", MAIN, CLOCK_AB[0], CLOCK_AB[1], 0.07, "", lin(0, 0, 12, 360), list(range(1, 13)), frange(0, 12, 0.2),
         lambda v: "%d" % v, [("hs125/ind/clock[0]", hk, 0.55, 0.005), ("hs125/ind/clock[1]", hk, 0.85, 0.004),
                              ("hs125/ind/clock[2]", hk, 0.9, 0.0025)])
    tk = lin(-60, -135, 60, 135)
    dial("oat", MAIN, 1.75, 0.18, 0.06, "AIR", tk, [-60, -30, 0, 30, 60], frange(-60, 60, 10), lambda v: "%d" % v,
         [("sim/cockpit2/temperature/outside_air_temp_degc", tk, 0.85, 0.005)], sub="TEMP C")
    # FUEL TEMP (PN Pt I Ch 2 para 12, Fig D item 13): the port feed line, -60 to +60 C
    dial("fuel_temp", MAIN, 1.30, 1.40, 0.06, "FUEL", tk, [-60, -30, 0, 30, 60], frange(-60, 60, 10), lambda v: "%d" % v,
         [("hs125/ind/fuel_temp", tk, 0.85, 0.005)], sub="TEMP C")
    sk = lin(-1, -50, 1, 50)
    dial("comp_sync", RRIGHT, SYNC_AB[0], SYNC_AB[1], 0.04, "", sk, [-1, 0, 1], [], lambda v: {-1: "O", 0: "", 1: "X"}[v],
         [("hs125/ind/comp_sync", sk, 0.85, 0.003)])
    # air conditioning (PN Pt I Ch 10 para 2)
    ck_ = lin(0, -135, 40, 135)
    dial("cabin_temp", ROOF2, -0.08, 0.08, 0.065, "CABIN", ck_, [10.0, 100.0 / 1.8 - 160.0 / 9.0], frange(0, 40, 2),
         lambda v: "%d" % round(v * 1.8 + 32),          # the scale reads deg F (photograph): 50 and 100
         [("hs125/ind/cabin_temp", ck_, 0.85, 0.005)], sub="TEMP")
    dk_ = lin(0, -135, 120, 135)
    dial("duct_temp", ROOF2, 0.08, 0.08, 0.065, "INLET AIR", dk_, [0, 40, 80, 120], frange(0, 120, 10),
         lambda v: "%d" % v, [("hs125/ind/duct_temp", dk_, 0.85, 0.005)], redline=95, sub="C")
    # auto-pilot remote trim indicator (PN Pt I Ch 7 para 7)
    dial("ap_trim", MAIN, -0.86, 0.26, 0.075, "A/P TRIM", lin(-1, -60, 1, 60), [-1, 0, 1], [-0.5, 0.5],
         lambda v: "", [("hs125/ap/trim_ind", lin(-1, -60, 1, 60), 0.85, 0.005)], sub="NOSE   TAIL")
    # roof panel electrical
    dial("volts", ROOF, -0.5, 0.36, 0.11, "VOLTS", lin(0, -130, 40, 130), frange(0, 40, 10), frange(0, 40, 2),
         lambda v: "%d" % v, [("sim/cockpit2/electrical/bus_volts[0]", lin(0, -130, 40, 130), 0.88, 0.006)])
    for e, a in ((0, -0.64), (1, -0.36)):
        dial("amps%d" % (e + 1), ROOF, a, 0.1, 0.11, "AMPS", lin(0, -130, 300, 130), frange(0, 300, 100),
             frange(0, 300, 20), lambda v: "%d" % v,
             [("hs125/ind/amps%d" % (e + 1), lin(0, -130, 300, 130), 0.88, 0.006)],
             sub="GEN %d" % (e + 1))
    return D


DIALS = _dials()
# The 1st pilot's altimeter is the counter-pointer type (photograph reference/dominie_cockpit_5.jpg):
# one pointer once round each 1,000 ft against the 0-9 (hundreds) scale, and a window of drums
# reading tens of thousands, thousands and hundreds (instruments script)
for _d in DIALS:
    if _d["id"] == "p_alt":
        _d["needles"] = [(IND + "altitude_ft_pilot", lin(0, 0, 1000, 360), 0.9, 0.008)]
        _d["sub"] = ""
ALT_DRUMS = ("p_alt", 0.042, 0.025, 0.021, 0.03)    # dial, window height above the centre, pitch, w, h: inside
                                                    # the numerals' ring (the user: it hid the top numerals)
# the pressure-setting (millibar) windows and knobs on both altimeters (the user: QFE could not be
# set): the window below the centre, 4 digits, sizes in face radii (offset down, w, h, pitch); the
# knurled knob at the case's lower left
BARO_WIN = (0.27, 0.09, 0.14, 0.11)
BARO = {"p_alt": (0, "hs125/alt/baro_up_p", "hs125/alt/baro_dn_p",
                  "sim/cockpit2/gauges/actuators/barometer_setting_in_hg_pilot"),
        "c_alt": (4, "hs125/alt/baro_up_c", "hs125/alt/baro_dn_c",
                  "sim/cockpit2/gauges/actuators/barometer_setting_in_hg_copilot")}

# rotating-card instruments: id, a, b, hole radius
HORIZONS = [("p_horizon", -1.5, 1.11, 0.165, "pilot"), ("c_horizon", 1.5, 1.11, 0.165, "copilot")]
COMPASSES = [("p_compass", -1.5, 0.72, 0.185, "hs125/ind/comp_hdg"),
             ("c_compass", 1.5, 0.72, 0.185, IND + "heading_electric_deg_mag_copilot"),
             ("p_rmi", -0.78, 1.18, 0.13, "hs125/ind/comp_hdg"),
             ("ap_hdgsel", -0.32, 0.4, 0.11, "hs125/ap/card_hdg")]

# lamps: id, frame, a, b, colour, dataref, label
LAMPS = [
    ("lt_start_sel", ROOF, 0.2, 0.44, "green", "hs125/lt/starter_selected", "STARTER\nSELECTED"),
    ("lt_start_op", ROOF, 0.5, 0.44, "amber", "hs125/lt/starter_operating", "STARTER\nOPERATING"),
    ("lt_gen1", ROOF, -0.84, 0.08, "amber", "hs125/lt/gen1_fail", "GEN 1\nFAIL"),
    ("lt_gen2", ROOF, -0.14, 0.08, "amber", "hs125/lt/gen2_fail", "GEN 2\nFAIL"),
    ("lt_volts", ROOF, -0.14, 0.44, "amber", "hs125/lt/bus_low_volts", "BUS LOW\nVOLTS"),
    ("lt_fuelp1", MAIN, 0.85, 0.6, "amber", "hs125/lt/fuel_lp1", "FUEL 1\nLOW PRESS"),
    ("lt_fuelp2", MAIN, 1.95, 0.6, "amber", "hs125/lt/fuel_lp2", "FUEL 2\nLOW PRESS"),
    ("lt_cags1", MAIN, -0.1, 1.44, "red", "hs125/lt/cags", "FAIL"),
    ("lt_cags2", MAIN, 0.1, 1.44, "red", "hs125/lt/cags", "FAIL"),
    ("lt_oilp1", MAIN, -0.52, 0.62, "red", "hs125/lt/oil_lp1", "OIL 1\nLOW PRESS"),
    ("lt_oilp2", MAIN, 0.52, 0.62, "red", "hs125/lt/oil_lp2", "OIL 2\nLOW PRESS"),
]
# marker beacon lights, 1st pilot's panel: AIRWAYS (white), MIDDLE (amber), OUTER (blue); press to test
MARKER_LAMPS = [("lt_mkr_airways", -2.42, "lamp_white", 0, "AIRWAYS"), ("lt_mkr_middle", -2.28, "amber", 1, "MIDDLE"),
                ("lt_mkr_outer", -2.14, "blue", 2, "OUTER")]
for _id, _a, _c, _i, _l in MARKER_LAMPS:
    LAMPS.append((_id, MAIN, _a, 0.53, _c, "hs125/lt/marker[%d]" % _i, _l))
LAMPS.append(("lt_ice_warn", ROOF, 0.86, -0.105, "amber", "hs125/lt/ice_warn", "ICE WARN"))
# sixth batch: windscreen heating as fitted, GEN HOT, TURB HOT, R/BAY HOT, crash services
LAMPS.append(("lt_altr", ROOF, 0.37, -0.105, "amber", "hs125/lt/altr_fail", "PWR FAIL"))
LAMPS.append(("lt_scr_l", ROOF, 0.48, -0.105, "amber", "hs125/lt/screen_overheat[0]", "O'HEAT"))
LAMPS.append(("lt_scr_r", ROOF, 0.59, -0.105, "amber", "hs125/lt/screen_overheat[1]", "O'HEAT"))
LAMPS.append(("lt_gen_hot1", ROOF, 0.02, 0.3, "amber", "hs125/lt/gen_hot[0]", "GEN 1\nHOT"))
LAMPS.append(("lt_gen_hot2", ROOF, 0.02, 0.12, "amber", "hs125/lt/gen_hot[1]", "GEN 2\nHOT"))
LAMPS.append(("lt_turb_hot1", MAIN, -0.05, 1.2, "red", "hs125/lt/turb_hot[0]", "TURB 1\nHOT"))
LAMPS.append(("lt_turb_hot2", MAIN, 0.09, 1.2, "red", "hs125/lt/turb_hot[1]", "TURB 2\nHOT"))
LAMPS.append(("lt_rbay_hot", MAIN, 0.02, 0.93, "red", "hs125/lt/rbay_hot", "R/BAY\nHOT"))
# pressure DOOR OPEN warning light (PN Pt V Fig C item 23), between TURB 2 HOT and CABIN ALT; amber
# (EST: the PN gives no colour)
LAMPS.append(("lt_door_open", MAIN, 0.328, 1.212, "amber", "hs125/lt/door_open", "DOOR\nOPEN"))
# INV 1, ESS and INV 2 failure lights (PN Pt I Ch 1 para 21, Fig H item 51; amber), over the INV switches
# (their legends are small, beside each lamp as photographed: paint_roof)
for _id, _t in (("lt_inv1", "1"), ("lt_ess", "Ess"), ("lt_inv2", "2")):
    LAMPS.append((_id, ROOF, 0.0, 0.0, "amber", "hs125/lt/" + _id[3:], ""))
INV_LAMP_TEXT = {"lt_inv1": "1", "lt_ess": "Ess", "lt_inv2": "2"}
# FILTER ICE (PN Pt I Ch 2 para 13, Fig D item 4): press to test, between the FUEL LP lights;
# amber (EST: the Pilot's Notes give no colour)
for _e, _a in ((1, 0.83), (2, 0.945)):
    LAMPS.append(("lt_filter_ice%d" % _e, MAIN, _a, 0.755, "amber", "hs125/lt/filter_ice%d" % _e, "ICE %d" % _e))
LAMPS.append(("lt_crash", PORT, -0.6, -0.12, "amber", "hs125/lt/crash", "CRASH\nSERVICES"))
# press-to-test lamps: id -> command held while pressed
LAMP_TESTS = {"lt_gen_hot1": "hs125/test/gen_hot1", "lt_gen_hot2": "hs125/test/gen_hot2",
              "lt_turb_hot1": "hs125/test/turb1", "lt_turb_hot2": "hs125/test/turb2", "lt_rbay_hot": "hs125/test/rbay",
              "lt_filter_ice1": "hs125/test/filter_ice1", "lt_filter_ice2": "hs125/test/filter_ice2"}
LAMPS.append(("lt_duct_hot", ROOF2, -0.16, -0.15, "red", "hs125/lt/duct_hot", "IN DUCT\nHOT"))
LAMPS.append(("lt_bus_tie", ROOF, -0.27, 0.46, "amber", "hs125/lt/bus_not_tied", "BUS NOT\nTIED"))
LAMPS.append(("lt_cabin_alt", MAIN, -0.15, 0.68, "red", "hs125/lt/cabin_alt", "CABIN\nALT"))
LAMPS.append(("lt_valve", ROOF, 0.26, -0.26, "green", "hs125/lt/valve_closed", "VALVE\nCLOSED"))
LAMPS.append(("lt_int_start", PORT, 0.55, 0.14, "amber", "hs125/lt/int_start", "INT START\nAVAILABLE"))
LAMPS.append(("lt_stby_hyd", MAIN, 0.2, 0.68, "amber", "hs125/lt/stby_hyd_lp", "STBY HYD\nLOW PRESS"))
for _e, _a in ((0, -0.34), (1, 0.34)):
    LAMPS.append(("lt_fire%d" % (_e + 1), FIREP, _a, 0.02, "red", "hs125/lt/fire[%d]" % _e, "ENG %d FIRE" % (_e + 1)))
for _k, _a in ((0, -0.04), (1, 0.04)):
    LAMPS.append(("lt_ext%d" % (_k + 1), FIREP, _a, 0.02, "amber", "hs125/ind/ext_fired[%d]" % _k, "%d" % (_k + 1)))
for _g, _a in ((1, -0.12), (0, 0.0), (2, 0.12)):
    LAMPS.append(("lt_gear_red%d" % _g, MAIN, 0.36 + _a, 0.42, "red", "hs125/lt/gear_red[%d]" % _g, ""))
    LAMPS.append(("lt_gear_grn%d" % _g, MAIN, 0.36 + _a, 0.33, "green", "hs125/lt/gear_green[%d]" % _g, ""))

# two-position switches: id, frame, a, b, dataref, label, (off text, on text)
SWITCHES = [
    ("sw_battery", ROOF, -0.84, 0.44, "hs125/sw/battery", "BATTERY", ("OFF", "ON")),
    ("sw_gen1", ROOF, -0.84, 0.24, "hs125/sw/gen1", "GEN 1", ("TRIP", "CLOSE")),
    ("sw_gen2", ROOF, -0.14, 0.24, "hs125/sw/gen2", "GEN 2", ("TRIP", "CLOSE")),
    ("sw_relight1", ROOF, 0.2, 0.0, "hs125/sw/relight1", "RELIGHT 1", ("OFF", "ON")),
    ("sw_relight2", ROOF, 0.4, 0.0, "hs125/sw/relight2", "RELIGHT 2", ("OFF", "ON")),
    ("sw_inv1", ROOF, -0.76, -0.46, "hs125/sw/inv1", "INV 1", ("OFF", "ON")),
    ("sw_inv2", ROOF, -0.56, -0.46, "hs125/sw/inv2", "INV 2", ("OFF", "ON")),
    ("sw_pitot", ROOF, 0.6, 0.0, "sim/cockpit2/ice/ice_pitot_heat_on_pilot", "L", ("OFF", "ON")),
    ("sw_pitot2", ROOF, 0.6, 0.0, "sim/cockpit2/ice/ice_pitot_heat_on_copilot", "R", ("OFF", "ON")),
    ("sw_pitot_masts", ROOF, 0.6, 0.0, "hs125/sw/pitot_masts", "PITOT MASTS", ("OFF", "ON")),
    ("sw_antiice1", ROOF, 0.74, 0.0, "sim/cockpit2/ice/ice_inlet_heat_on_per_engine[0]", "ENG 1", ("OFF", "ON")),
    ("sw_antiice2", ROOF, 0.87, 0.0, "sim/cockpit2/ice/ice_inlet_heat_on_per_engine[1]", "ENG 2", ("OFF", "ON")),
    ("sw_landing", ROOF, -0.84, -0.22, "hs125/sw/landing[0]", "L LANDING", ("OFF", "ON")),
    ("sw_landing_r", ROOF, -0.84, -0.22, "hs125/sw/landing[1]", "LANDING R", ("OFF", "ON")),
    ("sw_taxi", ROOF, -0.68, -0.22, "hs125/sw/taxi[0]", "L TAXI", ("OFF", "ON")),
    ("sw_taxi_r", ROOF, -0.68, -0.22, "hs125/sw/taxi[1]", "TAXI R", ("OFF", "ON")),
    ("sw_cabin_stby", ROOF, -0.68, -0.22, "hs125/sw/cabin_stby", "CABIN ST'BY", ("OFF", "ON")),
    ("sw_wing_lt", ROOF, -0.68, -0.22, "hs125/sw/wing_light", "WING", ("OFF", "ON")),
    ("sw_nav", ROOF, -0.52, -0.22, "sim/cockpit2/switches/navigation_lights_on", "NAV", ("OFF", "ON")),
    ("sw_panel_lts", ROOF, -0.2, -0.22, "hs125/sw/panel_lights", "PANEL", ("OFF", "ON")),
    ("sw_ap_m1", ROOF, 0.34, -0.46, "hs125/ap/master", "", ("OFF", "ON")),
    ("sw_ap_m2", ROOF, 0.46, -0.46, "hs125/ap/master", "", ("OFF", "ON")),
    ("sw_ap_m3", ROOF, 0.58, -0.46, "hs125/ap/master", "", ("OFF", "ON")),
    ("sw_ap_m4", ROOF, 0.72, -0.46, "hs125/ap/master4", "", ("OFF", "ON")),
    ("sw_ac26", ROOF, -0.36, -0.46, "hs125/ap/ac26", "26 VOLT", ("OFF", "ADF/VOR ON")),
    ("sw_rms1", MAIN, -0.94, 1.4, "hs125/rad/rms_single", "VOR/ADF 1", ("VOR", "ADF 1")),
    ("sw_rms2", MAIN, -0.62 - 0.035, 1.4, "hs125/rad/rms_double", "ADF 2", ("OFF", "ADF 2")),
    ("sw_bell1", FIREP, -0.12, 0.0, "hs125/sw/bell_isolate[0]", "BELL", ("NORM", "ISOLATE")),
    ("sw_bell2", FIREP, 0.12, 0.0, "hs125/sw/bell_isolate[1]", "BELL", ("NORM", "ISOLATE")),
    ("sw_ws_l", ROOF, 0.48, -0.24, "hs125/sw/ws_side[0]", "W/S L", ("OFF", "ON")),
    ("sw_ws_r", ROOF, 0.59, -0.24, "hs125/sw/ws_side[1]", "W/S R", ("OFF", "ON")),
    ("sw_wing_tail", ROOF, 0.71, -0.24, "hs125/sw/wing_tail", "WING & TAIL", ("OFF", "ON")),
    ("sw_ice_det", ROOF, 0.86, -0.24, "hs125/sw/ice_det", "ICE DET", ("OFF", "ON")),
    ("sw_crash_iso", PORT, -0.42, -0.17, "hs125/sw/crash_isolate", "CRASH SERV", ("NORMAL", "ISOLATE")),
    ("sw_demist", PORT, -0.6, 0.15, "hs125/sw/demist", "W/S DEMIST", ("DEMIST", "FOOT WARM")),
    ("sw_port_use", PORTO2, 0.11, -0.11, "hs125/sw/port_o2_use", "MASK", ("REGULATOR", "ON SET")),
    ("sw_emerg_air", ROOF2, 0.58, -0.17, "hs125/sw/emerg_air", "EMERG AIR", ("IN", "PULLED")),
    ("sw_comp", PORT, 0.12, 0.16, "hs125/sw/comp", "COMP", ("OFF", "ON")),
    ("sw_horizon", PORT, 0.12, -0.14, "hs125/sw/horizon", "HORIZON", ("OFF", "ON")),
    ("sw_horizon2", PORT, 0.12, -0.14, "hs125/sw/horizon", "", ("OFF", "ON")),
    ("sw_ts", PORT, 0.62, -0.16, "hs125/sw/ts", "T & S", ("OFF", "ON")),
    ("sw_ts2", PORT, 0.62, -0.16, "hs125/sw/ts", "", ("OFF", "ON")),
    ("sw_emerg_uc", MAIN, 0.18, 0.2, "hs125/sw/emerg_uc", "EMERG UC", ("IN", "PULLED")),
    ("sw_rud_bias", ROOF, 0.02, -0.46, "hs125/sw/rudder_bias", "RUD BIAS", ("OFF", "ON")),
    ("sw_zr", ROOF, -0.16, -0.46, "hs125/zr/on", "ZR", ("OFF", "ON")),
    ("sw_zr_alt", MAIN, -0.57, 0.3, "hs125/zr/alt", "ALT", ("OFF", "ON")),
    ("sw_air_l", ROOF2, -0.58, 0.14, "hs125/sw/air_valve[0]", "VALVE L", ("CLOSE", "OPEN")),
    ("sw_air_r", ROOF2, -0.47, 0.14, "hs125/sw/air_valve[1]", "VALVE R", ("CLOSE", "OPEN")),
    ("sw_temp_auto", ROOF2, -0.35, 0.14, "hs125/sw/temp_auto", "TEMP", ("MANUAL", "AUTO")),
    ("sw_fan_l", ROOF2, -0.02, -0.16, "hs125/sw/fan[0]", "FAN L", ("OFF", "ON")),
    ("sw_fan_r", ROOF2, 0.1, -0.16, "hs125/sw/fan[1]", "FAN R", ("OFF", "ON")),
    ("sw_storm", ROOF2, 0.34, 0.14, "hs125/sw/storm", "STORM", ("OFF", "ON")),
    ("sw_emerg_lts", ROOF2, 0.46, 0.14, "hs125/sw/emerg_lights", "EMERG LTS", ("OFF", "ON")),
    ("sw_gen_batt", ROOF2, 0.34, -0.14, "hs125/sw/gen_batt", "AMMETERS", ("GEN", "BATT")),
    ("sw_cab_auto", ROOF, 0.02, -0.26, "hs125/sw/cabin_auto", "CABIN ALT", ("MANUAL", "AUTO")),
    ("sw_lp_pump1", MAIN, 0.85, 0.42, "hs125/sw/lp_pump1", "LP PUMP 1", ("OFF", "ON")),
    # PRESSN O'RIDE lever (PN Pt I Ch 10 para 9(b), Pt V Fig G item 19): bottom left of the pedestal;
    # down shuts the discharge valve mechanically (normally wire-locked up)
    ("sw_pressn_oride", PLP, -0.22, 0.0, "hs125/sw/pressn_oride", "PRESSN O'RIDE", ("", "")),
    ("sw_lp_pump2", MAIN, 1.95, 0.42, "hs125/sw/lp_pump2", "LP PUMP 2", ("OFF", "ON")),
]
# three-position starter selector and the momentary START switch
START_SEL = ("sw_eng_sel", ROOF, 0.2, 0.24, "hs125/sw/eng_start_sel", "ENG START", ("1", "OFF", "2"))
START_BTN = ("sw_start", ROOF, 0.5, 0.24, "hs125/start/press", "START", "hs125/sw/start_held")

# pedestal levers (PN Pt V Fig G): id, a (lateral, + starboard), angle at v0 and at v1 (degrees from
# upright about the lever's pivot, + aft), dataref, v0, v1, label, knob, manip.  The airbrake,
# throttles and handbrake pivot under the throttle plate (its centre of curvature: plate_deg turns
# the knob's place along the plate into an angle), the flap lever at the aft curve's centre.
# Across, from the photographs between the seats: the throttles just starboard of centre, the
# airbrake immediately port of throttle 1, the handbrake to starboard, the flap lever in line with
# the flaps indicator between throttle 2's and the handbrake's slots.  Fore and aft (the user): all
# three plate levers stop at the same forward limit; the handbrake travels 2/3 of the throttles'
# travel, the airbrake 15% more than the throttles'.
LEVERS = [
    ("lv_airbrake", -0.03, plate_deg(-0.20), plate_deg(0.283), "sim/cockpit2/controls/speedbrake_ratio", 0, 1, "AIRBRAKE",
     "airbrake", "drag"),
    ("lv_throttle1", 0.062, plate_deg(0.22), plate_deg(-0.20), "sim/cockpit2/engine/actuators/throttle_ratio[0]", 0, 1,
     "THROTTLE 1", "throttle", "drag"),
    ("lv_throttle2", 0.161, plate_deg(0.22), plate_deg(-0.20), "sim/cockpit2/engine/actuators/throttle_ratio[1]", 0, 1,
     "THROTTLE 2", "throttle", "drag"),
    ("lv_flap", 0.26, 8, 35, "sim/cockpit2/controls/flap_ratio", 0, 1, "FLAPS", "flap", "flap"),
    ("lv_park", 0.36, plate_deg(-0.20), plate_deg(0.08), "hs125/sw/handbrake", 0, 2, "HANDBRAKE", "handbrake", "handbrake"),
]
ARC_LEVERS = {"lv_flap"}


def lever_pivot(lid, a):
    return (a, PED_CY, PED_CZ) if lid in ARC_LEVERS else (a, PLATE_CY, PLATE_CZ)


def lever_b(lid, ph):
    """PED b where lever lid's stalk leaves the surface at ph degrees."""
    if lid in ARC_LEVERS:
        return ped_b(ph)
    return top_b(PLATE_CZ - PED_Z0 + PLATE_R * math.sin(math.radians(ph)))


def plate_b(u):
    """PED b of the point u ft aft of the throttle plate's middle."""
    return top_b(PLATE_CZ - PED_Z0 + u)
# HP and LP cock levers on the pedestal's aft face (Fig G items 15-17; PAFT a, b): the HP cocks
# upper starboard, beside the aileron trim (the user); the LP cocks low, over their housing
COCKS = [("lv_hp1", 0.02, None, "hs125/sw/hp_cock1", "HP COCK 1"), ("lv_hp2", 0.13, None, "hs125/sw/hp_cock2", "HP COCK 2"),
         ("lv_lp1", 0.04, 0.0, "hs125/sw/lp_cock1", "LP COCK 1"), ("lv_lp2", 0.14, 0.0, "hs125/sw/lp_cock2", "LP COCK 2")]
LP_DEG = (20.0, 70.0)        # the LP cocks on their housing's curve, pivoting at its axis: OPEN up at 70 deg (from
                             # level), SHUT down at 20 (the user: more travel); PLP b 0 is the curve's middle
HP_DEG = (30.0, 80.0)        # the HP cocks: long levers pivoting at the slope's centre, OPEN up the slot, SHUT down
                             # it (the photographs; the user: the short ones had too little travel)


# hover text for instruments that have no control of their own
TIPS = {
    "p_asi": "Airspeed indicator (knots), red mark at 297", "c_asi": "Airspeed indicator (knots)",
    "p_alt": "Altimeter: pointers for 10,000, 1,000 and 100 ft", "c_alt": "Altimeter",
    "p_vsi": "Climb and descent indicator (1000 ft/min)", "c_vsi": "Climb and descent indicator (1000 ft/min)",
    "p_mach": "Machmeter, red mark at 0.735", "p_turn": "Turn-and-slip indicator",
    "c_mach": "Machmeter (co-pilot)", "c_turn": "Turn-and-slip indicator (co-pilot)",
    "p_ils": "ILS indicator: vertical pointer localiser or VOR course, horizontal pointer glide path",
    "rpm1": "No 1 engine RPM (%): idle 40-41, maximum 100", "rpm2": "No 2 engine RPM (%): idle 40-41, maximum 100",
    "pl1": "No 1 POWER LOSS indicator: jet-pipe pressure; compare with No 2 at the same power",
    "pl2": "No 2 POWER LOSS indicator: jet-pipe pressure; compare with No 1 at the same power",
    "jpt1": "No 1 jet pipe temperature (x100 C): 690 max, 630 continuous",
    "jpt2": "No 2 jet pipe temperature (x100 C): 690 max, 630 continuous",
    "flap": "Flap position (degrees): 15 take-off, 25 approach, 50 landing, 73 with airbrake DUMP",
    "oilt1": "No 1 oil temperature (C), maximum 125", "oilt2": "No 2 oil temperature (C), maximum 125",
    "oilp1": "No 1 oil pressure (psi), normal 27-38", "oilp2": "No 2 oil pressure (psi), normal 27-38",
    "fuel1": "Port tank fuel contents (lb x1000)", "fuel2": "Starboard tank fuel contents (lb x1000)",
    "volts": "Busbar voltmeter: 27-29 V with a generator on line",
    "amps1": "No 1 generator ammeter", "amps2": "No 2 generator ammeter",
    "p_horizon": "Horizon gyro unit: OFF flag without power; FAST ERECT knob at lower left", "c_horizon": "Artificial horizon",
    "p_compass": "Heading repeater, Mk 7A compass system: DG flag in DG mode", "c_compass": "Compass heading repeater (magnetic)",
    "p_rmi": "Radio magnetic selector (RMS): single pointer VOR or ADF 1, double pointer ADF 2; course window above",
    "lt_gear_red": "Undercarriage unlocked or in transit", "lt_gear_grn": "Undercarriage locked down",
    "sw_ap_m1": "AUTO-PILOT master switch (one of three gang-linked)", "sw_ap_m2": "AUTO-PILOT master switch (one of three gang-linked)",
    "sw_ap_m3": "AUTO-PILOT master switch (one of three gang-linked)", "sw_ap_m4": "AUTO-PILOT master switch, the independent fourth: the safety relay's earth. ON as well as the three before POWER will stay pulled; the gang bar takes it off with them",
    "sw_ac26": "26 VOLT ADF/VOR-ON switch: AC for the RMI bearing pointers and the auto-pilot roll monitor",
    "sw_rms1": "RMS facility switch: single pointer shows VOR or ADF 1",
    "sw_rms2": "RMS facility switch: double pointer shows ADF 2",
    "lt_mkr_airways": "AIRWAYS marker light (white): click to test", "lt_mkr_middle": "MIDDLE marker light (amber): click to test",
    "lt_mkr_outer": "OUTER marker light (blue): click to test",
    "hyd": "Hydraulic SUPPLY (long pointer) and BRAKES (short pointers) pressure, x1000 psi",
    "ffl1": "No 1 engine fuel flow, x1000 lb/h", "ffl2": "No 2 engine fuel flow, x1000 lb/h",
    "trim_elev": "Elevator trim indicator", "trim_ail": "Aileron trim indicator", "trim_rud": "Rudder trim indicator",
    "lt_stby_hyd": "STBY HYD accumulator low pressure light",
    "lt_fire1": "ENG 1 FIRE warning light", "lt_fire2": "ENG 2 FIRE warning light",
    "lt_ext1": "Extinguisher bottle 1 FIRED indicator", "lt_ext2": "Extinguisher bottle 2 FIRED indicator",
    "sw_bell1": "Engine 1 fire BELL ISOLATE switch", "sw_bell2": "Engine 2 fire BELL ISOLATE switch",
    "cab_alt": "CABIN HEIGHT altimeter (x1000 ft)", "cab_diff": "CABIN PRES differential gauge (psi), maximum 8.25",
    "cab_rate": "CABIN RATE OF CLIMB indicator (x1000 ft/min)", "cab_set": "CABIN PRES CONTROLLER: selected cabin height",
    "lt_cabin_alt": "CABIN ALT warning light: cabin above 10,000 ft", "lt_valve": "Discharge VALVE CLOSED light",
    "lt_int_start": "INT START AVAILABLE light", "sw_cab_auto": "CABIN ALT AUTO / MANUAL switch",
    "sw_dump": "DUMP VALVE lever (normally wire-locked SHUT)",
    "sw_pressn_oride": "PRESSN O'RIDE lever: down shuts the cabin discharge valve mechanically (normally wire-locked up)",
    "lt_door_open": "Pressure DOOR OPEN warning light: the entry door is not shut",
    "lt_inv1": "INV 1 failure light: No 1 inverter not running", "lt_inv2": "INV 2 failure light: No 2 inverter not running",
    "lt_ess": "ESS: essential AC services failed (No 1 inverter); set INV 1 off and No 2 takes them over",
    "oxy1": "1st pilot's oxygen regulator pressure (150-210 psi when on)",
    "oxy2": "Co-pilot's oxygen regulator pressure (150-210 psi when on)",
    "deice_qty": "Airframe de-icing fluid contents (2.75 gal, about an hour)",
    "lt_ice_warn": "ICE WARN light: ice detected", "lt_altr": "W/SCREEN HEAT POWER FAIL: no output from the alternator",
    "sw_ws_l": "W/SCREEN HEAT L: left panel", "sw_ws_r": "W/SCREEN HEAT R: right panel",
    "lt_scr_l": "SCREEN OVERHEAT L: panel heating isolated", "lt_scr_r": "SCREEN OVERHEAT R: panel heating isolated",
    "lt_gen_hot": "Generator overheat (200 C): click and hold to test",
    "lt_turb_hot": "TURB HOT: turbine rear bearing overheat; click and hold to test",
    "lt_rbay_hot": "R/BAY HOT: rear equipment bay overheat; click and hold to test",
    "lt_crash": "CRASH SERVICES: inertia switches have tripped the generators",
    "sw_crash_iso": "Crash services ISOLATE: lets the generators be closed again",
    "sw_demist": "W/S DEMIST / FOOT WARM: where the warm air goes",
    "lox": "OXYGEN CONTENTS: the LOX pack, 0 to FULL (10 litres of liquid)",
    "port_o2": "Portable oxygen set CYL PRESS: 450 psi full, 150 litres, 20-35 minutes",
    "sw_port_use": "1st pilot's mask: on the portable oxygen set, or back on the regulator",
    "sw_emerg_air": "EMERG AIR PULL: ram air into an unpressurised cabin; relock only on the ground",
    "sw_wing_tail": "WING and TAIL fluid de-icing pump",
    "sw_ice_det": "ICE DET switch (the detector also works automatically once airborne)",
    "sw_oxy_cockpit": "OXYGEN COCKPIT valve", "sw_oxy_reg1": "1st pilot's oxygen regulator ON / OFF",
    "sw_oxy_1001": "1st pilot's regulator NORMAL / 100% OXYGEN", "sw_oxy_reg2": "Co-pilot's oxygen regulator ON / OFF",
    "sw_oxy_1002": "Co-pilot's regulator NORMAL / 100% OXYGEN",
    "sw_emerg_uc": "EMERG UC handle: pull, then use the auxiliary handpump",
    "p_zr": "Zero reader: fly to keep both pointers central",
    "sw_zr": "Zero reader ZR ON / OFF",
    "sw_rud_bias": "RUDDER BIAS ON / OFF (normally guarded ON)", "sw_zr_alt": "Zero reader ALT: hold the present height",
    "accel": "Accelerometer, -2 to +5 g, with maximum and minimum pointers", "clock": "Mk 5A elapsed-time clock",
    "oat": "Outside air temperature (C)", "fuel_temp": "FUEL TEMP: fuel in the port feed line (C)",
    "lt_filter_ice": "FILTER ICE: the engine's LP fuel filter icing (press to test; on AUTO, runs the methanol pump)", "comp_sync": "Compass synchronisation pointer: press L or R to centre it",
    "sw_comp": "COMP ON / OFF: Mk 7A compass system", "sw_horizon": "HORIZON ON / OFF: 1st pilot's horizon gyro",
    "sw_slaved": "Compass SLAVED / DG", "sw_ts": "T & S ON / OFF: turn-and-slip indicators",
    "stby_compass": "E2B standby compass",
    "cabin_temp": "CABIN TEMP indicator", "duct_temp": "INLET AIR duct temperature (IN DUCT HOT above 95 C)",
    "lt_duct_hot": "IN DUCT HOT warning light", "lt_bus_tie": "BUS NOT TIED light: no generator linking the busbars",
    "sw_air_l": "AIR VALVES L: engine bleed to the cabin", "sw_air_r": "AIR VALVES R: engine bleed to the cabin",
    "sw_temp_auto": "CABIN TEMP AUTO / MANUAL", "sw_fan_l": "Punkah louvre FAN", "sw_fan_r": "Punkah louvre FAN",
    "sw_storm": "STORM: instrument lighting full bright", "sw_emerg_lts": "EMERGENCY LIGHTS (No 2 battery)",
    "sw_gen_batt": "Ammeters read the generators or the batteries",
    "ap_trim": "Auto-pilot remote trim indicator: load on the elevator servo, centre before ENGAGE",
    "ap_hdgsel": "Heading selector: set the heading pointer with the knob, hold ALTER HEADING 2 s to turn onto it",
    "sw_eng_sel": "Engine start selector: ENG 1 / off / ENG 2", "sw_start": "START: press once to begin the 25 second starting cycle",
}
NO_ACTION = "hs125/none"       # dummy dataref so that display-only items can carry hover text


def tip_manip(text):
    return "ATTR_manip_push hand 0 0 %s %s" % (NO_ACTION, text)


# radio controller on the forward pedestal: id, label, b (row), first digit index, digit count,
# decimal point after digit n (or None), (coarse up, coarse down), (fine up, fine down)
RADIOS = [
    ("rad_com1", "VHF", 0.18, 0, 5, 3, ("sim/radios/actv_com1_coarse_up", "sim/radios/actv_com1_coarse_down"),
     ("sim/radios/actv_com1_fine_up", "sim/radios/actv_com1_fine_down")),
    ("rad_nav1", "VOR", 0.09, 5, 5, 3, ("sim/radios/actv_nav1_coarse_up", "sim/radios/actv_nav1_coarse_down"),
     ("sim/radios/actv_nav1_fine_up", "sim/radios/actv_nav1_fine_down")),
    ("rad_adf1", "ADF 1", 0.0, 10, 4, None, ("sim/radios/actv_adf1_hundreds_up", "sim/radios/actv_adf1_hundreds_down"),
     ("sim/radios/actv_adf1_ones_tens_up", "sim/radios/actv_adf1_ones_tens_down")),
    ("rad_adf2", "ADF 2", -0.09, 100, 4, None, ("sim/radios/actv_adf2_hundreds_up", "sim/radios/actv_adf2_hundreds_down"),
     ("sim/radios/actv_adf2_ones_tens_up", "sim/radios/actv_adf2_ones_tens_down")),
]
RADIO_DIGITS2 = "hs125/radio/digits2"     # digit index 100 + n is element n of this array
# power switches mounted concentrically on the fine knobs (the NAV controller's VOL-OFF)
RADIO_PWR = {"rad_nav1": ("hs125/rad/nav_pwr", "VOR/ILS VOL-OFF: click to switch on or off"),
             "rad_adf1": ("hs125/rad/adf1_pwr", "ADF 1 power: click to switch on or off"),
             "rad_adf2": ("hs125/rad/adf2_pwr", "ADF 2 power: click to switch on or off")}
# VOR course window above the RMS, and its knob
CRS_DIGIT = (0.022, 0.03, 0.027)        # the course window's digits: w, h, pitch (smaller than the radios')
COURSE_WIN = (-0.83 - 0.027, 1.28 + 0.08)   # inside the top of the RMS dial (PN Pt V Fig B item 12), in the
                                            # card's blank middle (the user: it hid the card's numbers)
COURSE_KNOB = (-0.648, 1.15)
RADIO_DIGITS = "hs125/radio/digits"
DIGIT_A0, DIGIT_PITCH, DIGIT_W, DIGIT_H = -0.17, 0.046, 0.036, 0.052
# The radio console's two columns (reference/dominie_cockpit_5.jpg): on the left, under the auto-pilot,
# the NAV and COMM controllers (frequency window, concentric coarse and fine tuning knob on the left,
# VOL on the right), then the ADF controllers; on the right the UHF controller (MANUAL frequency
# knobs, CHAN selector ring, T/R mode switch, VOL) and its channel card
RADIO_PLATE = (-0.3, 0.3)             # RLEFT a: the controller plates
RADIO_PLATE_H = 0.043                 # their half height (0.09 ft apart, room below for the switch panel)
# the radio switch panel at the foot of the left column (PN Pt I Ch 13 figure, Pt V Fig G item 1):
# I/C master, MKR HI/OFF/LO and IFF toggles; beside it the VERT GYRO light / PUSH FAST ERECTION
# button (Fig G item 2).  RLEFT a, b
RSP_B = -0.18
RSP_PLATE = (-0.3, 0.08)
RADIO_SW = [("sw_ic", -0.23, "hs125/rad/ic", "I/C", ("OFF", "ON")),
            ("sw_marker", -0.11, "hs125/rad/marker", "MKR", ("LO", "OFF", "HI")),
            ("sw_iff_master", 0.01, "hs125/iff/master", "IFF", ("OFF", "ON"))]
VERT_GYRO = (0.19, RSP_B)
HORN_ISO_AB = (0.53, 1.212)           # MAIN: cabin altitude HORN ISOLATE pushbutton (Fig C item 21)
FIRE_LAMP_AB = (0.0, 0.03)            # FIREP: the panel's own lamp between the EXT FIRED lights (Fig C item 7)
RADIO_TUNE_A, RADIO_VOL_A = -0.25, 0.25
UHF_PLATE = (-0.26, 0.26, -0.02, 0.28)  # RRIGHT a0, a1, b0, b1
UHF_MANUAL = [(-0.15 + 0.09 * k, 0.212) for k in range(4)]
UHF_WIN_B = 0.257                       # the MANUAL frequency windows, over the knobs
UHF_CHAN_DEG = [-135 + 270 * k / 19 for k in range(20)]        # 1-18, G, M (clockwise from up)
UHF_MODE_DEG = [-60, 0, 50, 100]                                # OFF, T/R, T/R+G, ADF
RADIO_DIGITS3 = "hs125/radio/digits3"
# the HF controller (618T-3, PN Pt I Ch 13 para 10; Fig G item 10): at the foot of the right
# column, below the compass controller and left of the flight control selector; drawn, not worked
HF_PLATE = (-0.27, -0.03, -0.495, -0.305)   # RRIGHT a0, a1, b0, b1
HF_FREQ = [(-0.225 + 0.058 * k, -0.395) for k in range(4)]   # the four frequency knobs
HF_FUNC = (-0.205, -0.455)
HF_SENS = (-0.08, -0.455)
UHF_CHAN = (-0.13, 0.08, 0.075)
UHF_MODE = (0.16, 0.09)
UHF_VOL = (0.08, 0.02)
DECCA = (-0.08, 0.4, 0.085)             # RRIGHT: the Decca flight log controller's dial
GLYPH = tuple(v * ATLAS_K for v in (700, 3450, 60, 84))      # atlas x, y of glyph 0 and the cell size


# ------------------------------------------------------------------ material tiles
# tileable textures baked from Blender procedural nodes (tools/bake_textures.py), copied into the
# atlas: name -> (atlas x, y, feet the tile repeats over, normal-map alpha = specular level)
TEXTURES = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "textures")
TILE_PX = 512
TILES = {"sheepskin": (2600, 3440, 1.6, 12), "lining": (3130, 3440, 1.0, 70), "fibreglass": (1950, 3430, 0.75, 30),
         "vinyl": (704, 2848, 0.5, 110)}         # the glareshield's black vinyl: slightly shiny
TILE_SIZE = {"vinyl": 448}                       # px, where not TILE_PX (tools/make_vinyl.py)
# tiles pasted with a wrapped margin, for surfaces whose cells may run a little past a tile's edge
TILE_PAD = {"fibreglass": 48, "vinyl": 64}


def _padded(img, pad):
    if not pad:
        return img
    w, h = img.size
    big = Image.new(img.mode, (w * 2, h * 2))
    for x in (0, w):
        for y in (0, h):
            big.paste(img, (x, y))
    return big.crop((0, 0, w + pad, h + pad))


TILES = {k: (tx * ATLAS_K, ty * ATLAS_K, f, a) for k, (tx, ty, f, a) in TILES.items()}


def tile_uv(name, du, dv):
    """UV of a point du, dv ft from a tile's corner (up to the margin past its edge)."""
    tx, ty, ft, _a = TILES[name]
    px = TILE_SIZE.get(name, TILE_PX)
    return ((tx + 1 + du / ft * (px - 2)) / TEX, 1.0 - (ty + 1 + dv / ft * (px - 2)) / TEX)


def inside_skin(p, k=0.95):
    """Positive inside the flight deck's skin (its round section scaled by k), negative outside:
    structure clipped to it never shows through the exterior (the user)."""
    yt, yb, hw = section_at(p[2])
    yc, hh = (yt + yb) / 2, (yt - yb) / 2
    return 1.0 - math.hypot(p[0] / (k * hw), (p[1] - yc) / (k * hh))


def clip_poly(pts, uvs, f):
    """Sutherland-Hodgman: the part of a flat convex polygon where f(p) >= 0, edges interpolated."""
    vals = [f(q) for q in pts]
    if all(v >= 0 for v in vals):
        return pts, uvs
    op, ou = [], []
    n = len(pts)
    for i in range(n):
        j = (i + 1) % n
        if vals[i] >= 0:
            op.append(pts[i]); ou.append(uvs[i])
        if (vals[i] >= 0) != (vals[j] >= 0):
            t = vals[i] / (vals[i] - vals[j])
            op.append(add(pts[i], mul(sub(pts[j], pts[i]), t)))
            ou.append(tuple(a + (b - a) * t for a, b in zip(uvs[i], uvs[j])))
    return op, ou


def clipped_quad(m, p00, p10, p11, p01, uv, n, step=0.15, f=inside_skin):
    """A flat quad in one swatch, cut into small cells and clipped to the inside of the skin."""
    lu, lv = math.dist(p00, p10), math.dist(p00, p01)
    nu, nv = max(1, int(math.ceil(lu / step))), max(1, int(math.ceil(lv / step)))

    def at(fu, fv):
        a = add(mul(p00, (1 - fu) * (1 - fv)), mul(p10, fu * (1 - fv)))
        return add(a, add(mul(p11, fu * fv), mul(p01, (1 - fu) * fv)))
    for i in range(nu):
        for j in range(nv):
            pts = [at(i / nu, j / nv), at((i + 1) / nu, j / nv), at((i + 1) / nu, (j + 1) / nv), at(i / nu, (j + 1) / nv)]
            pts, uvs = clip_poly(pts, [uv] * 4, f)
            if len(pts) < 3:
                continue
            if dot(cross(sub(pts[1], pts[0]), sub(pts[2], pts[0])), n) < 0:
                pts = pts[::-1]
            m.poly(pts, [uv] * len(pts), n)


def tiled_quad(m, p00, p10, p11, p01, n, tile, clip=None):
    """A flat quad textured with a repeating tile: cut into cells a tile long along each edge, each
    cell mapped onto the tile from its own corner (the tiles repeat seamlessly).  clip(p) >= 0
    keeps a part (cells are then smaller, so the cut follows a curve closely)."""
    tx, ty, ft, _a = TILES[tile]
    lu, lv = math.dist(p00, p10), math.dist(p00, p01)
    if lu < 1e-6 or lv < 1e-6:
        return
    step = min(ft, 0.15) if clip else ft
    cu, cv = [0.0], [0.0]
    while cu[-1] < lu - 1e-6:
        cu.append(min(lu, cu[-1] + step))
    while cv[-1] < lv - 1e-6:
        cv.append(min(lv, cv[-1] + step))

    def at(u, v):
        fu, fv = u / lu, v / lv
        a = add(mul(p00, (1 - fu) * (1 - fv)), mul(p10, fu * (1 - fv)))
        return add(a, add(mul(p11, fu * fv), mul(p01, (1 - fu) * fv)))

    def uv(du, dv):
        return tile_uv(tile, du, dv)

    for u0, u1 in zip(cu, cu[1:]):
        for v0, v1 in zip(cv, cv[1:]):
            pts = [at(u0, v0), at(u1, v0), at(u1, v1), at(u0, v1)]
            # each cell is mapped from its tile corner: cells smaller than a tile keep their offset
            # within the tile so the pattern stays continuous
            ou, ov = u0 % ft, v0 % ft
            if ou + (u1 - u0) > ft + 1e-6:
                ou = 0.0
            if ov + (v1 - v0) > ft + 1e-6:
                ov = 0.0
            uvs = [uv(ou, ov), uv(ou + u1 - u0, ov), uv(ou + u1 - u0, ov + v1 - v0), uv(ou, ov + v1 - v0)]
            if clip:
                pts, uvs = clip_poly(pts, uvs, clip)
                if len(pts) < 3:
                    continue
            if dot(cross(sub(pts[1], pts[0]), sub(pts[2], pts[0])), n) < 0:
                pts, uvs = pts[::-1], uvs[::-1]
            m.poly(pts, uvs, n)


def tiled_grid(m, rows, tile, out_hint, closed_j=False):
    """Smooth-shaded quad grid (as Mesh.grid) textured with a repeating tile: u is the distance
    from row to row, v the arc length along each row; each quad is mapped from its own tile cell's
    corner, so quads must be shorter than the tile's padding."""
    ft = TILES[tile][2]
    ni, nj = len(rows), len(rows[0])
    U = [[0.0] * nj for _ in range(ni)]
    for i in range(1, ni):
        for j in range(nj):
            U[i][j] = U[i - 1][j] + math.dist(rows[i][j], rows[i - 1][j])
    V = []
    for row in rows:
        acc = [0.0]
        for j in range(1, nj + 1):
            acc.append(acc[-1] + math.dist(row[j - 1], row[j % nj]))
        V.append(acc)
    jmax = nj if closed_j else nj - 1
    acc_n = [[(0.0, 0.0, 0.0)] * nj for _ in range(ni)]
    quads, score = [], 0.0
    for i in range(ni - 1):
        for j in range(jmax):
            j2 = (j + 1) % nj
            p00, p10, p11, p01 = rows[i][j], rows[i + 1][j], rows[i + 1][j2], rows[i][j2]
            n = cross(sub(p11, p00), sub(p01, p10))
            if dot(n, n) < 1e-24:
                continue
            quads.append((i, j, j2))
            score += dot(n, out_hint(mul(add(add(p00, p10), add(p11, p01)), 0.25)))
            for a, b in ((i, j), (i + 1, j), (i + 1, j2), (i, j2)):
                acc_n[a][b] = add(acc_n[a][b], n)
    sgn = -1.0 if score < 0 else 1.0
    vid = {}

    def v(i, j, jj, cell):
        key = (i, j, jj, cell)
        if key not in vid:
            vid[key] = m.vert(rows[i][j], norm(mul(acc_n[i][j], sgn)),
                              tile_uv(tile, U[i][j] - cell[0] * ft, V[i][jj] - cell[1] * ft))
        return vid[key]

    for i, j, j2 in quads:
        jj2 = j + 1                                       # the closing quad's far edge: v = row length
        cell = (math.floor(min(U[i][j], U[i][j2], U[i + 1][j], U[i + 1][j2]) / ft + 1e-9),
                math.floor(min(V[i][j], V[i + 1][j]) / ft + 1e-9))
        a, b, c, d = v(i, j, j, cell), v(i + 1, j, j, cell), v(i + 1, j2, jj2, cell), v(i, j2, jj2, cell)
        if sgn < 0:
            m.tri(a, c, b); m.tri(a, d, c)
        else:
            m.tri(a, b, c); m.tri(a, c, d)


def tiled_box(m, lo, hi, tile, skip=()):
    """Axis-aligned box with a repeating tile on every face (skip: normals of faces to leave out)."""
    x0, y0, z0 = lo
    x1, y1, z1 = hi
    faces = [((x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1), (0, 0, 1)),
             ((x1, y0, z0), (x0, y0, z0), (x0, y1, z0), (x1, y1, z0), (0, 0, -1)),
             ((x1, y0, z1), (x1, y0, z0), (x1, y1, z0), (x1, y1, z1), (1, 0, 0)),
             ((x0, y0, z0), (x0, y0, z1), (x0, y1, z1), (x0, y1, z0), (-1, 0, 0)),
             ((x0, y1, z1), (x1, y1, z1), (x1, y1, z0), (x0, y1, z0), (0, 1, 0)),
             ((x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1), (0, -1, 0))]
    for a, b, c, d, n in faces:
        if n not in skip:
            tiled_quad(m, a, b, c, d, n, tile)


def _noise(rng, w, h, cell):
    """Smooth value noise (L) of feature size `cell` px, seeded, so every build paints the same."""
    cell = cell * ATLAS_K                      # feature sizes are in 4096-atlas px
    gw, gh = max(2, int(w / cell) + 2), max(2, int(h / cell) + 2)
    g = Image.frombytes("L", (gw, gh), rng.randbytes(gw * gh))
    return g.resize((int(gw * cell), int(gh * cell)), Image.BICUBIC).crop((0, 0, w, h))


def _fbm(rng, w, h, cells):
    """Octaves of value noise, weights halving, stretched to the full 0..255 range."""
    from PIL import ImageChops, ImageOps
    out, wt = None, 1.0
    for c in cells:
        n = _noise(rng, w, h, c)
        out = n if out is None else ImageChops.add(ImageChops.multiply(out, Image.new("L", (w, h), int(255 / (1 + wt)))),
                                                  ImageChops.multiply(n, Image.new("L", (w, h), int(255 * wt / (1 + wt)))), 1.0, 0)
        out = ImageOps.autocontrast(out)
        wt *= 0.55
    return out


def _cover(img, frac):
    """A crisp mask of the brightest `frac` of img (the threshold from its histogram)."""
    hist, n, acc = img.histogram(), img.size[0] * img.size[1], 0
    t = 255
    while t > 0 and acc + hist[t] < frac * n:
        acc += hist[t]
        t -= 1
    return img.point(lambda v: 255 if v > t else 0)


PAINT_SEED = 1953


def spray_paint(P, box, seed=0):
    """Old, often-repainted matt paint on sheet metal (design guide 2; the user): a crisp fine
    spray grain; touch-up patches of the latest coat, a shade off the rest and standing a hair
    proud; chips in the top coat with sharp edges showing the older coat beneath, a few going
    through to the zinc-chromate primer and, rarely, bare metal.  It is painted under the legends
    and dials, and its height (each coat a step) goes into P.height for the normal map."""
    import random
    from PIL import ImageChops, ImageFilter
    x0, y0, x1, y1 = [int(v) for v in box]
    w, h = x1 - x0, y1 - y0
    if w <= 0 or h <= 0:
        return
    rng = random.Random(PAINT_SEED * 1000 + seed)
    base = P.im.crop((x0, y0, x1, y1)).convert("RGB")
    pr, pg, pb = base.getpixel((0, 0))

    def solid(c):
        return Image.new("RGB", (w, h), tuple(int(v) for v in c))

    # broad, faint unevenness of the top coat (sprayed by hand, rubbed by hands)
    cloud = _noise(rng, w, h, 220).point(lambda v: 127 + v * 3 // 255)   # even (the user): +-1.5 levels
    # touch-up patches: a newer coat over parts, its own edges sharp
    patch = _cover(_fbm(rng, w, h, (300, 90, 24)), 0.22)
    # chips: small ragged flakes, clustered where hands and boots wore it
    wear = _fbm(rng, w, h, (420, 140))
    flake = ImageChops.multiply(_fbm(rng, w, h, (40, 14, 5)), wear.point(lambda v: min(255, 60 + v)))
    chip = _cover(flake, 0.021)                                   # half as many (the user), then a little more
    deep = ImageChops.multiply(chip, _cover(ImageChops.multiply(_fbm(rng, w, h, (30, 9)), flake), 0.0035))
    metal = ImageChops.multiply(deep, _cover(_noise(rng, w, h, 6), 0.25))
    old = (pr * 0.93, pg * 0.95, pb * 0.97)                       # the previous coat, a bluer grey
    half = lambda c: tuple((v + t) / 2 for v, t in zip(c, (pr, pg, pb)))   # chips toned down by half
    out = ImageChops.multiply(base, Image.merge("RGB", (cloud,) * 3)).point(lambda v: min(255, v * 2))
    out = Image.composite(solid((pr * 1.015 + 1, pg * 1.012 + 1, pb * 1.01)), out, patch)
    out = Image.composite(solid(half(old)), out, chip)
    out = Image.composite(solid(half((112, 118, 82))), out, deep)        # zinc-chromate primer
    out = Image.composite(solid(half((168, 170, 172))), out, metal)      # bare alloy
    # fine spray grain: single texels, not blurred (0.4 mm at 760 px/ft)
    grain = Image.effect_noise((w, h), 22).point(lambda v: max(0, min(255, 128 + (v - 128) // 10)))   # a fine, even matt grain
    out = ImageChops.add(ImageChops.multiply(out, Image.merge("RGB", (grain,) * 3)), solid((0, 0, 0)), 1.0, 0)
    out = out.point(lambda v: min(255, v * 2))
    P.im.paste(out.convert("RGBA"), (x0, y0))
    # height: top coat 100, a touch-up +3, a chip -7, through to primer -12, metal -15, plus grain
    hgt = Image.new("L", (w, h), 100)
    hgt.paste(103, mask=patch)
    hgt.paste(93, mask=chip)
    hgt.paste(88, mask=deep)
    hgt.paste(85, mask=metal)
    hgt = ImageChops.add(hgt, grain.point(lambda v: (v - 128) // 3 + 128), 1.0, -128)
    hgt = ImageChops.add(hgt, cloud.point(lambda v: (v - 128) + 128), 1.0, -128)
    P.height.paste(hgt.filter(ImageFilter.GaussianBlur(0.4)), (x0, y0))
    # gloss (design guide 2): matt paint, a touch-up's newer coat a little less dull, the older coat
    # in the chips duller, primer chalky, bare alloy metallic; rubbed by hands where they wear it
    # (the chips' own wear field), slightly polished; a faint mottle from the uneven top coat
    g0 = PBR["panel"][1]
    gl = Image.new("L", (w, h), g0)
    gl.paste(g0 + 10, mask=patch)
    gl.paste(g0 - 6, mask=chip)
    gl.paste(40, mask=deep)
    gl.paste(125, mask=metal)
    rub = wear.point(lambda v: max(0, v - 130) * 34 // 125)          # up to +34 where hands go most
    gl = ImageChops.add(gl, rub, 1.0, 0)
    gl = ImageChops.add(gl, _noise(rng, w, h, 60).point(lambda v: v * 8 // 255), 1.0, -4)
    P.gloss.paste(gl, (x0, y0))
    fz = Image.new("L", (w, h), F0_DIELECTRIC)
    fz.paste(PBR["alu"][0], mask=metal)
    P.f0.paste(fz, (x0, y0))


def paint_tiles(P):
    for name, (tx, ty, _ft, _a) in TILES.items():
        P.im.paste(_padded(Image.open(os.path.join(TEXTURES, name + "_col.png")).convert("RGBA"), TILE_PAD.get(name)), (tx, ty))


def fingerprints(P):
    """Oily smudges on the matt paint below and beside the switches the crew use (the user: wear
    and fingerprints), a little glossier than the paint round them: a few soft ovals each, at
    random, more on the switches nearer the pilots' hands."""
    import random
    from PIL import ImageFilter
    rng = random.Random(PAINT_SEED + 7)
    layer = Image.new("L", (TEX, TEX), 0)
    d = ImageDraw.Draw(layer)
    for t in SWITCHES:
        if len(t) < 4 or not isinstance(t[1], Frame):
            continue
        fr, a, b = t[1], t[2], t[3]
        for _ in range(rng.randint(1, 4)):
            cx, cy = fr.px(a + rng.uniform(-0.05, 0.05), b - rng.uniform(0.02, 0.07))
            rx, ry = rng.uniform(5, 10) * ATLAS_K, rng.uniform(6, 12) * ATLAS_K
            d.ellipse([cx - rx, cy - ry, cx + rx, cy + ry], fill=rng.randint(14, 26))
    layer = layer.filter(ImageFilter.GaussianBlur(2.5 * ATLAS_K))
    from PIL import ImageChops
    P.gloss = ImageChops.add(P.gloss, layer, 1.0, 0)
    # and a shade grubbier: the oil darkens the matt grey a few per cent
    dark = layer.point(lambda v: 255 - v * 3 // 2)
    rgb = ImageChops.multiply(P.im.convert("RGB"), Image.merge("RGB", (dark,) * 3))
    P.im = Image.merge("RGBA", rgb.split() + (P.im.split()[3],))
    P.d = ScaledDraw(P.im)


BEVEL_PX, BEVEL_DEPTH = 6 * ATLAS_K, 34      # the plates' rounded edges: width (px, about 2 mm) and fall


def normal_map(P, path):
    """Normal map for the atlas, from a height image of the physical surface only (printed
    legends and dial markings stay flat): a fine orange-peel ripple in the panel paint, raised
    bezel rings round the instruments with their glass faces smooth, raised frames round the
    magnetic-indicator windows; then the baked tiles' own normals.  Blue is the reflectance F0 and
    alpha the gloss (X-Plane 12's NORMAL_METALNESS; PBR, spray_paint, fingerprints).  Saved at
    the atlas size."""
    from PIL import ImageChops, ImageFilter
    h = P.height.copy()                            # the paint's coats, chips and grain (spray_paint)
    spec = P.gloss.copy()                          # gloss (alpha), from the paint and the swatches
    d, ds = ImageDraw.Draw(h), ImageDraw.Draw(spec)

    def ring(c, r_face, r_bezel):
        d.ellipse([c[0] - r_bezel, c[1] - r_bezel, c[0] + r_bezel, c[1] + r_bezel], fill=150)
        d.ellipse([c[0] - r_face, c[1] - r_face, c[0] + r_face, c[1] + r_face], fill=95)
        # the bezel satin black paint, the face matt (its glass is the glass object's)
        ds.ellipse([c[0] - r_bezel, c[1] - r_bezel, c[0] + r_bezel, c[1] + r_bezel], fill=80)
        ds.ellipse([c[0] - r_face, c[1] - r_face, c[0] + r_face, c[1] + r_face], fill=PBR["face"][1])

    for dl in DIALS:
        ring(dl["fr"].px(dl["a"], dl["b"]), dl["r"] * PPF, dl["r"] * PPF * 1.1)
    for _id, a, b, r, _w in HORIZONS:
        ring(MAIN.px(a, b), r * PPF, r * PPF * 1.1)
    for _id, a, b, r, _d in COMPASSES:
        ring(MAIN.px(a, b), r * PPF, r * PPF * 1.12)
    for mi in AP_MIS:
        _id, a, b, _d, label, _st = mi[:6]
        if label is None:
            continue
        fr = mi[6] if len(mi) > 6 else MAIN
        x0, y0 = fr.px(a - MI_W * 0.6, b + MI_H * 0.6)
        x1, y1 = fr.px(a + MI_W * 0.6, b - MI_H * 0.6)
        d.rectangle([x0 - 6, y0 - 6, x1 + 6, y1 + 6], fill=140)
        d.rectangle([x0, y0, x1, y1], fill=95)
    # the plates' edges rounded over (the user: no knife edges): a fall of BEVEL_PX px inside each
    # panel face's footprint (from the AO bake), and the seams between the three main panels grooved
    fp_p = os.path.join(BAKED, "edge_panels.png")
    if os.path.exists(fp_p):
        from PIL import ImageFilter
        fp = _atlas_size(Image.open(fp_p).convert("L")).point(lambda v: 255 if v > 127 else 0)
        for fr in paint_frames():
            bx = [int(v) for v in fr.box()]
            bx[2], bx[3] = min(bx[2], TEX), min(bx[3], TEX)
            f = fp.crop(bx)
            drop = Image.new("L", f.size, 0)
            prev = f
            for i in range(1, BEVEL_PX + 1):
                er = prev.filter(ImageFilter.MinFilter(3))      # one px further in each time
                ring = ImageChops.subtract(prev, er)          # the pixels i px in from the edge
                drop.paste(int(BEVEL_DEPTH * (1 - (i - 1) / BEVEL_PX) ** 2), mask=ring)
                prev = er
            h.paste(ImageChops.subtract(h.crop(bx), drop), bx[:2])
    for a1 in (-0.62, 0.62):
        d.line([MAIN.px(a1, 0.1), MAIN.px(a1, 1.95)], fill=82, width=5 * ATLAS_K)
        d.line([MAIN.px(a1, 0.1), MAIN.px(a1, 1.95)], fill=70, width=2 * ATLAS_K)
    k = 3.0                                        # strength: the kernel sum is divided by 8 / k
    gx = h.filter(ImageFilter.Kernel((3, 3), [1, 0, -1, 2, 0, -2, 1, 0, -1], 8.0 / k, 128))
    gy = h.filter(ImageFilter.Kernel((3, 3), [-1, -2, -1, 0, 0, 0, 1, 2, 1], 8.0 / k, 128))
    # X-Plane 12 (NORMAL_METALNESS): red and green the normal, blue the reflectance F0, alpha gloss
    nm = Image.merge("RGBA", (gx, gy, P.f0, spec))
    for name, (tx, ty, _ft, alpha) in TILES.items():
        t = _padded(Image.open(os.path.join(TEXTURES, name + "_nrm.png")).convert("RGB"), TILE_PAD.get(name))
        r, g, _b = t.split()
        nm.paste(Image.merge("RGBA", (r, g, Image.new("L", t.size, F0_DIELECTRIC), Image.new("L", t.size, alpha))), (tx, ty))
    nm.save(path)                                  # full size: the chips' edges stay sharp


# ------------------------------------------------------------------ texture art
class ScaledDraw:
    """ImageDraw with line and outline widths given in 4096-atlas px (scaled by ATLAS_K)."""

    def __init__(self, im):
        self.raw = ImageDraw.Draw(im)

    def __getattr__(self, name):
        f = getattr(self.raw, name)
        if name not in ("line", "ellipse", "rectangle", "arc", "polygon", "rounded_rectangle", "chord", "pieslice"):
            return f

        def g(*a, **kw):
            if kw.get("width"):
                kw["width"] = max(1, int(round(kw["width"] * ATLAS_K)))
            return f(*a, **kw)
        return g


class Painter:
    def __init__(self):
        self.im = Image.new("RGBA", (TEX, TEX), COL["panel"] + (255,))
        self.lit = Image.new("RGB", (TEX, TEX), (0, 0, 0))
        self.d, self.dl = ScaledDraw(self.im), ScaledDraw(self.lit)
        self.height = Image.new("L", (TEX, TEX), 100)    # surface height for the normal map
        self.f0 = Image.new("L", (TEX, TEX), F0_DIELECTRIC)   # reflectance (normal map blue)
        self.gloss = Image.new("L", (TEX, TEX), PBR["panel"][1])   # gloss (normal map alpha)
        self._fonts = {}

    def font(self, px):
        px = max(8, int(px))
        if px not in self._fonts:
            self._fonts[px] = ImageFont.truetype(FONT, px)
        return self._fonts[px]

    @staticmethod
    def glow(col):
        return (int(col[0] * 0.85), int(col[1] * 0.68), int(col[2] * 0.42))

    def line(self, pts, col, w, lit=True):
        self.d.line(pts, fill=col + (255,), width=w)
        if lit:
            self.dl.line(pts, fill=self.glow(col), width=w)

    INK = (24, 24, 26)          # text on white placards and tiles; panel legends are white (design guide 2)

    _hershey = None

    @classmethod
    def hershey(cls):
        if cls._hershey is None:
            import json
            with open(HERSHEY) as f:
                cls._hershey = json.load(f)
        return cls._hershey

    def engrave(self, xy, s, px, col, lit):
        """Engraved legend (design guide 2b): Hershey Simplex strokes with round ends, centred on xy.
        px is the size a TrueType font would have had; the cap height is 0.72 of it."""
        H = self.hershey()
        ch = 0.72 * px
        k = ch / 21.0
        w = max(1, int(round(ch / 8.5)))
        lines = s.split("\n")
        lh = ch * 1.5
        y0 = xy[1] - lh * (len(lines) - 1) / 2
        glow = self.glow(COL["white"])
        for li, line in enumerate(lines):
            width = sum(H.get(c, H[" "])["w"] for c in line) * k
            pen, cy = xy[0] - width / 2, y0 + li * lh
            for c in line:
                g = H.get(c, H[" "])
                ox = pen - g["l"] * k
                for st in g["s"]:
                    pts = [(ox + x * k, cy + (y + 1.5) * k) for x, y in st]
                    for d, colour in ((self.d.raw, col + (255,)), (self.dl.raw, glow if lit else None)):
                        if colour is None:
                            continue
                        if len(pts) > 1:
                            d.line(pts, fill=colour, width=w, joint="curve")
                        if w >= 3:                     # round stroke ends
                            for x, y in (pts[0], pts[-1]):
                                d.ellipse([x - w / 2 + 0.5, y - w / 2 + 0.5, x + w / 2 - 0.5, y + w / 2 - 0.5], fill=colour)
                pen += g["w"] * k

    def num(self, xy, s, px):
        """A scale numeral on an instrument face: large and heavy, as in the photographs (the
        user); the font's bold, thickened by a stroke only on large numerals."""
        f = self.font(px)
        st = int(round(px * 0.01))            # (the user: three quarters of the first, 4 %, thickness)
        self.d.text(xy, s, font=f, fill=COL["white"] + (255,), anchor="mm", stroke_width=st,
                    stroke_fill=COL["white"] + (255,))

    def text(self, xy, s, px, col=None, lit=True, mixed=False):
        """Legend text.  With no colour given it is white, as engraved on the grey panels and
        the instrument faces; only on white placards and tiles is it black.  At night (the lit
        texture) every legend glows like an edge-lit panel."""
        f = self.font(px)
        x, y = int(min(max(xy[0], 0), TEX - 1)), int(min(max(xy[1], 0), TEX - 1))
        r, g, b, _a = self.im.getpixel((x, y))
        lum = 0.3 * r + 0.59 * g + 0.11 * b
        if col is None:
            col = self.INK if lum > 190 else LEGEND
        if lum > 25:                     # engraved on a panel or placard (on instrument faces: printed)
            self.engrave(xy, mixed_case(s) if mixed else s, px, col, lit)
            return
        if col == LEGEND:
            col = COL["white"]
        self.d.multiline_text(xy, s, font=f, fill=col + (255,), anchor="mm", align="center", spacing=1)
        if lit:
            self.dl.multiline_text(xy, s, font=f, fill=self.glow(COL["white"]), anchor="mm", align="center", spacing=1)

    def disc(self, c, r, col, lit=None, outline=None, width=1):
        box = [c[0] - r, c[1] - r, c[0] + r, c[1] + r]
        self.d.ellipse(box, fill=None if col is None else col + (255,), outline=outline, width=width)
        if lit is not None:
            self.dl.ellipse(box, fill=lit)


def interp(keys, v):
    if v <= keys[0][0]:
        return keys[0][1]
    for (v0, a0), (v1, a1) in zip(keys, keys[1:]):
        if v <= v1:
            return a0 + (a1 - a0) * (v - v0) / (v1 - v0)
    return keys[-1][1]


def polar(c, r, cw_deg):
    t = math.radians(cw_deg)
    return (c[0] + r * math.sin(t), c[1] - r * math.cos(t))


RED_SECTORS = {"volts": (29, 40), "amps1": (250, 300), "amps2": (250, 300)}
# The roof panel's gauges are recessed behind its face (overhead photograph): a hole in the panel
# (cut in the atlas's alpha), a bright metal rim, a dark well, the face RECESS behind the panel.
# Their art is copied to RECESS_TEX, where the panel used to be the invented aft roof panel's.
RECESSED = ["volts", "amps1", "amps2", "deice_qty"]
RECESS = 0.04
RECESS_TEX = (3060 * ATLAS_K, 1490 * ATLAS_K)


def recess_box(dl):
    """(source box in the atlas, destination origin) for a recessed dial's art."""
    k = RECESSED.index(dl["id"])
    fr, r = dl["fr"], dl["r"] * PPF * 1.15
    cx, cy = fr.px(dl["a"], dl["b"])
    size = int(2 * r) + 2
    return (int(cx - r), int(cy - r), int(cx - r) + size, int(cy - r) + size), (RECESS_TEX[0] + k * 240, RECESS_TEX[1])


def recess_uv(dl, x, y):
    """UV of the recessed dial's copied art for a point (x, y) ft from its centre."""
    (x0, y0, x1, y1), (dx, dy) = recess_box(dl)
    fr = dl["fr"]
    cx, cy = fr.px(dl["a"], dl["b"])
    return ((dx + (cx - x0) + x * PPF) / TEX, 1.0 - (dy + (cy - y0) - y * PPF) / TEX)


def cut_recesses(P):
    for dl in DIALS:
        if dl["id"] not in RECESSED:
            continue
        box, dest = recess_box(dl)
        P.im.paste(P.im.crop(box), dest)
        P.lit.paste(P.lit.crop(box), dest)
        fr = dl["fr"]
        cx, cy = fr.px(dl["a"], dl["b"])
        r = dl["r"] * PPF * 1.0
        mask = Image.new("L", P.im.size, 0)
        ImageDraw.Draw(mask).ellipse([cx - r, cy - r, cx + r, cy + r], fill=255)
        alpha = P.im.getchannel("A")
        alpha.paste(0, mask=mask)
        P.im.putalpha(alpha)


def recess_mesh(fr, r):
    """The well: a bright rim flush with the panel, the dark wall down to the face."""
    m, segs = Mesh(), 32
    ring = lambda rad, d: [fr.vec(rad * math.cos(2 * math.pi * k / segs), rad * math.sin(2 * math.pi * k / segs), d)
                           for k in range(segs)]
    m.grid([ring(r * 1.1, 0.0), ring(r * 1.07, 0.003), ring(r * 1.02, 0.003), ring(r, -0.004)],
           lambda i, j, p: sw("lever"), out_hint=lambda c: fr.normal, closed_j=True)
    m.grid([ring(r, -0.004), ring(r, -RECESS - 0.002)], lambda i, j, p: sw("face"),
           out_hint=lambda c: mul(c, -1), closed_j=True)
    return m


# Instrument faces as in the photograph of an early Dominie panel (reference/dominie_cockpit_5.jpg)
# and the triple brake gauge (reference/dominie_triple_brake_pressure_gauge.jpg).  Per dial: the
# title and sub-title texts, where they sit (dy in face radii, + down) and their sizes, a title
# set vertically (vtitle: text, dx), extra texts (text, dx, dy, size), and which majors are
# numbered (numbered).  Dials in FACE_PAINTERS have faces of their own.
FACE = {
    # the altimeters: the drum (1st pilot) and millibar windows leave no room for larger numerals;
    # FEET and MB either side of the hub
    "p_alt": dict(num=0.24, title=None, sub=None, text=[("FEET", -0.3, 0.0, 0.09), ("MB", 0.3, 0.0, 0.09)]),
    "c_alt": dict(num=0.24, title=("ALT", -0.3, 0.12), sub=None,
                  text=[("FEET", -0.3, 0.0, 0.09), ("MB", 0.3, 0.0, 0.09)]),
    "p_mach": dict(title=("MACH", 0.0, 0.3), sub=None, numbered=(0.4, 0.5, 0.6, 0.7, 0.8)),
    "c_mach": dict(title=("MACH", 0.0, 0.3), sub=None, numbered=(0.4, 0.5, 0.6, 0.7, 0.8)),
    "p_asi": dict(title=None, vtitle=("KNOTS", -0.4), sub=None),
    "c_asi": dict(title=None, vtitle=("KNOTS", -0.4), sub=None),
    "p_vsi": dict(title=("RATE OF\nCLIMB", -0.3, 0.13), sub=("1000 FT/MIN", -0.1, 0.08),
                  text=[("UP", -0.6, -0.22, 0.11), ("DOWN", -0.6, 0.22, 0.11)]),
    "c_vsi": dict(title=("RATE OF\nCLIMB", -0.3, 0.13), sub=("1000 FT/MIN", -0.1, 0.08),
                  text=[("UP", -0.6, -0.22, 0.11), ("DOWN", -0.6, 0.22, 0.11)]),
    "accel": dict(title=("ACCELERATION\nG UNITS", -0.22, 0.11), sub=None),
    "rpm1": dict(title=("PER CENT\nRPM", 0.25, 0.13), sub=None, sub_dial=True),
    "rpm2": dict(title=("PER CENT\nRPM", 0.25, 0.13), sub=None, sub_dial=True),
    "jpt1": dict(title=("°C x 100", 0.3, 0.15), sub=None, numbered=(200, 300, 400, 500, 600, 700, 800)),
    "jpt2": dict(title=("°C x 100", 0.3, 0.15), sub=None, numbered=(200, 300, 400, 500, 600, 700, 800)),
    "oilt1": dict(title=("°C", 0.3, 0.2), sub=None), "oilt2": dict(title=("°C", 0.3, 0.2), sub=None),
    "oilp1": dict(title=("LB/SQ IN", 0.3, 0.13), sub=None), "oilp2": dict(title=("LB/SQ IN", 0.3, 0.13), sub=None),
    "ffl1": dict(title=("LB/HR", 0.22, 0.15), sub=("x 1000", 0.42, 0.12)),
    "ffl2": dict(title=("LB/HR", 0.22, 0.15), sub=("x 1000", 0.42, 0.12)),
    "fuel1": dict(title=("Fuel", 0.18, 0.2), sub=("LB x 1000", 0.42, 0.11)),
    "fuel2": dict(title=("Fuel", 0.18, 0.2), sub=("LB x 1000", 0.42, 0.11)),
    "oat": dict(title=("°C", 0.3, 0.2), sub=None),
    "fuel_temp": dict(title=("FUEL °C", 0.3, 0.17), sub=None),
    "cab_set": dict(title=("CABIN PRES\nCONTROLLER", -0.3, 0.11), sub=("CABIN", 0.35, 0.1)),
    "cab_rate": dict(title=("RATE OF\nCLIMB", -0.3, 0.12), sub=("CABIN", 0.35, 0.1),
                     text=[("UP", -0.6, -0.22, 0.1), ("DOWN", -0.6, 0.22, 0.1)]),
    "cab_alt": dict(title=("CABIN\nHEIGHT", -0.05, 0.15), sub=("FT x 1000", 0.4, 0.1)),
    "cabin_temp": dict(title=("°F", 0.3, 0.2), sub=None),
    "flap": dict(title=("FLAP", 0.32, 0.17), sub=None,
                 text=[("UP", -0.5, -0.45, 0.13), ("T.O.", 0.12, -0.62, 0.13), ("APP", 0.58, 0.14, 0.13),
                       ("LAND", 0.5, 0.42, 0.13)]),
    "pl1": dict(title=("Power\nLoss", -0.2, 0.17), sub=None), "pl2": dict(title=("Power\nLoss", -0.2, 0.17), sub=None),
}


def paint_brakes(P, dl, c, r):
    """SUPPLY and BRAKES triple gauge: BRAKES P.S.I. x 1000 at the top; port and starboard brake
    scales, 0-2, as two sectors either side of the centre; SUPPLY 0-4 along the foot, 4 on the
    left (the photographed instrument, No. AP60946)."""
    P.text((c[0], c[1] - r * 0.7), "BRAKES", r * 0.2)
    P.text((c[0], c[1] - r * 0.52), "P.S.I. x 1000", r * 0.12)
    for side, keys in ((-1, BRAKE_P_KEYS), (1, BRAKE_S_KEYS)):
        a0, a1 = interp(keys, 0), interp(keys, 2)
        for v in (0, 0.5, 1, 1.5, 2):
            a = interp(keys, v)
            P.line([polar(c, r * 0.55, a), polar(c, r * 0.74, a)], COL["white"], 3 if v % 1 == 0 else 2)
            if v % 1 == 0:
                P.text(polar(c, r * 0.42, a), "%d" % v, r * 0.16)
        P.d.arc([c[0] - r * 0.74, c[1] - r * 0.74, c[0] + r * 0.74, c[1] + r * 0.74],
                min(a0, a1) - 90, max(a0, a1) - 90, fill=COL["white"] + (255,), width=2)
        P.text(polar(c, r * 0.3, (a0 + a1) / 2), "P" if side < 0 else "S", r * 0.18)
    for v in (0, 1, 2, 3, 4):
        a = interp(BRAKE_SUPPLY_KEYS, v)
        P.line([polar(c, r * 0.8, a), polar(c, r * 0.95, a)], COL["white"], 4)
        P.text(polar(c, r * 0.66, a), "%d" % v, r * 0.16)
    a0, a1 = interp(BRAKE_SUPPLY_KEYS, 4), interp(BRAKE_SUPPLY_KEYS, 0)
    P.d.arc([c[0] - r * 0.8, c[1] - r * 0.8, c[0] + r * 0.8, c[1] + r * 0.8], min(a0, a1) - 90, max(a0, a1) - 90,
            fill=COL["white"] + (255,), width=2)
    P.text((c[0], c[1] + r * 0.5), "SUPPLY", r * 0.13)


def paint_servo(P, dl, c, r):
    """Auto-pilot elevator servo load indicator (pilot's panel): the legend at the top, an
    aircraft in side view on the centre line, the trim reminder below; the pointer swings from
    the top, NOSE to the left, TAIL to the right."""
    P.text((c[0], c[1] - r * 0.62), "AUTO PILOT\nELEVATOR\nSERVO LOAD", r * 0.12)
    for v in (-1, -0.5, 0, 0.5, 1):
        a = interp(dl["keys"], v)
        P.line([polar(c, r * 0.85, a), polar(c, r * 0.97, a)], COL["white"], 3)
    # the aircraft, side view
    k = r * 0.012
    body = [(-28, 0), (-20, -3), (18, -3), (26, -1), (28, 1), (18, 3), (-20, 3)]
    fin = [(-26, -1), (-30, -12), (-22, -12), (-16, -2)]
    for poly in (body, fin):
        P.d.polygon([(c[0] + x * k, c[1] + r * 0.05 + y * k) for x, y in poly], fill=COL["white"] + (255,))
    P.d.rectangle([c[0] - r * 0.52, c[1] + r * 0.3, c[0] + r * 0.52, c[1] + r * 0.66], fill=(220, 220, 212, 255))
    P.text((c[0], c[1] + r * 0.48), "CORRECT A/C TRIM\nBEFORE ENGAGING", r * 0.08, col=(15, 15, 15))
    P.text((c[0] - r * 0.6, c[1] - r * 0.05), "NOSE", r * 0.1)
    P.text((c[0] + r * 0.6, c[1] - r * 0.05), "TAIL", r * 0.1)


def paint_asi(P, dl, c, r):
    """Two-pointer ASI: KNOTS set vertically on the left; the outer ring 0-9 (tens of knots, one
    revolution a hundred), every 2 kt marked; the inner scale 100-500 for the short pointer, with
    the VMO mark."""
    for k in range(50):
        a = k * 7.2
        P.line([polar(c, r * (0.82 if k % 5 else 0.74), a), polar(c, r * 0.97, a)], COL["white"], 4 if k % 5 == 0 else 2)
    for k in range(10):
        P.num(polar(c, r * 0.58, k * 36), "%d" % k, r * 0.27)
    for v in (100, 200, 300, 400, 500):
        a = interp(ASI_COARSE_KEYS, v)
        P.line([polar(c, r * 0.3, a), polar(c, r * 0.4, a)], COL["white"], 3)
        P.num(polar(c, r * 0.27 if v != 400 else r * 0.24, a), "%d" % v, r * 0.115)
    a = interp(ASI_COARSE_KEYS, S.VMO)
    P.line([polar(c, r * 0.28, a), polar(c, r * 0.42, a)], (225, 40, 30), 5)
    for k, ch in enumerate("KNOTS"):
        P.text((c[0] - r * 0.42, c[1] + r * 0.16 * (k - 2)), ch, r * 0.15)


FACE_PAINTERS = {"hyd": paint_brakes, "ap_trim": paint_servo, "p_asi": paint_asi, "c_asi": paint_asi}


NUM_MAX = 0.31                    # a face numeral's largest height, in face radii (was 0.24)


def num_px(dl, st, r, nchar):
    """A scale numeral's size: as large as NUM_MAX, but no wider than the gap to the next
    numbered mark round the scale at the numerals' radius."""
    vals = [v for v in dl["majors"] if dl["label"](v) and
            ("numbered" not in st or any(abs(v - n) < 1e-6 for n in st["numbered"]))]
    angs = sorted(interp(dl["keys"], v) for v in vals)
    gaps = [b - a for a, b in zip(angs, angs[1:])]
    if len(angs) > 2 and angs[-1] - angs[0] > 300:
        gaps.append(360 - (angs[-1] - angs[0]))
    step = min(gaps) if gaps else 90
    chord = 2 * 0.56 * r * math.sin(math.radians(min(step, 120) / 2))
    return min(st.get("num", NUM_MAX) * r, chord * 0.7 / (0.58 * max(1, nchar)))


def paint_dial(P, dl):
    fr, r = dl["fr"], dl["r"] * PPF
    c = fr.px(dl["a"], dl["b"])
    P.disc(c, r * 1.1, (30, 30, 31), outline=(95, 95, 95, 255), width=3)
    P.disc(c, r, COL["face"], lit=(5, 4, 3))
    st = FACE.get(dl["id"], {})
    if dl["id"] in FACE_PAINTERS:
        FACE_PAINTERS[dl["id"]](P, dl, c, r)
        return
    if st.get("sub_dial"):              # the RPM indicators' small vernier dial, upper left
        sc, sr = (c[0] - r * 0.42, c[1] - r * 0.42), r * 0.3
        P.disc(sc, sr, COL["face"], outline=(200, 200, 195, 255), width=2)
        for k in range(10):
            P.line([polar(sc, sr * 0.7, k * 36), polar(sc, sr * 0.95, k * 36)], COL["white"], 2)
        P.line([sc, polar(sc, sr * 0.85, 0)], COL["white"], 3)
    for v in dl["minors"]:
        a = interp(dl["keys"], v)
        P.line([polar(c, r * 0.88, a), polar(c, r * 0.97, a)], COL["white"], 2)
    for v in dl["majors"]:
        a = interp(dl["keys"], v)
        P.line([polar(c, r * 0.78, a), polar(c, r * 0.97, a)], COL["white"], 4)
        s = dl["label"](v)
        if s and ("numbered" not in st or any(abs(v - n) < 1e-6 for n in st["numbered"])):
            P.num(polar(c, r * 0.56, a), s, num_px(dl, st, r, len(s)))
    if dl["id"] in RED_SECTORS:          # solid red warning sector (overhead photograph)
        v0, v1 = RED_SECTORS[dl["id"]]
        a0, a1 = interp(dl["keys"], v0) - 90, interp(dl["keys"], v1) - 90
        box = [c[0] - r * 0.93, c[1] - r * 0.93, c[0] + r * 0.93, c[1] + r * 0.93]
        P.d.pieslice(box, a0, a1, fill=(205, 30, 22, 255))
        box = [c[0] - r * 0.4, c[1] - r * 0.4, c[0] + r * 0.4, c[1] + r * 0.4]
        P.d.pieslice(box, a0 - 1, a1 + 1, fill=COL["face"] + (255,))
    if dl["redline"] is not None:
        a = interp(dl["keys"], dl["redline"])
        P.line([polar(c, r * 0.72, a), polar(c, r * 0.99, a)], (225, 40, 30), 6)
    title = st.get("title", (dl["title"], -0.26, 0.17))
    if title:
        P.text((c[0], c[1] + r * title[1]), title[0], r * title[2])
    sub = st.get("sub", (dl["sub"], 0.3, 0.13) if dl["sub"] else None)
    if sub:
        P.text((c[0], c[1] + r * sub[1]), sub[0], r * sub[2])
    if "vtitle" in st:                  # set vertically, a letter under the other
        txt, dx = st["vtitle"]
        n = len(txt)
        for k, ch in enumerate(txt):
            P.text((c[0] + r * dx, c[1] + r * 0.17 * (k - (n - 1) / 2)), ch, r * 0.17)
    for txt, dx, dy, size in st.get("text", []):
        P.text((c[0] + r * dx, c[1] + r * dy), txt, r * size)


def paint_card(P, centre, r_px, kind):
    """Art for the rotating cards (drawn at their own, finer, scale)."""
    cx, cy = centre
    if kind == "horizon":
        # the Mk 3 horizon (photograph): an all-black card, a thin white horizon bar, short pitch
        # marks, and the bank scale round its top (0, 10, 20, 30 and 60 deg each way)
        P.d.ellipse([cx - r_px, cy - r_px, cx + r_px, cy + r_px], fill=(16, 16, 17, 255))
        P.dl.ellipse([cx - r_px, cy - r_px, cx + r_px, cy + r_px], fill=(4, 4, 3))
        P.line([(cx - r_px * 0.62, cy), (cx + r_px * 0.62, cy)], COL["white"], 4)
        for deg in (-20, -10, 10, 20):
            y = cy - deg * HORIZON_K * CARD_PPF
            w = 34 if deg % 20 == 0 else 20
            P.line([(cx - w, y), (cx + w, y)], COL["white"], 3)
        rv = 0.165 * CARD_PPF
        for deg in (0, -10, 10, -20, 20, -30, 30, -60, 60):
            inner = 0.74 if deg in (0, -30, 30, -60, 60) else 0.82
            P.line([polar(centre, rv * inner, deg), polar(centre, rv * 0.93, deg)], COL["white"], 6 if deg == 0 else 4)
    else:
        P.disc(centre, r_px, COL["face"], lit=(5, 4, 3))
        for deg in range(0, 360, 5):
            inner = 0.8 if deg % 30 == 0 else (0.86 if deg % 10 == 0 else 0.91)
            P.line([polar(centre, r_px * inner, deg), polar(centre, r_px * 0.98, deg)], COL["white"], 3)
        for deg in range(0, 360, 30):
            s = {0: "N", 90: "E", 180: "S", 270: "W"}.get(deg, "%d" % (deg // 10))
            f = P.font(r_px * 0.2)
            for im in (P.im, P.lit):
                tmp = Image.new("RGBA", (120 * ATLAS_K, 120 * ATLAS_K), (0, 0, 0, 0))
                ImageDraw.Draw(tmp).text((60 * ATLAS_K, 60 * ATLAS_K), s, font=f, fill=COL["white"] + (255,), anchor="mm")
                tmp = tmp.rotate(-deg, resample=Image.BICUBIC)
                x, y = polar(centre, r_px * 0.64, deg)
                if im is P.lit:
                    tmp = Image.merge("RGBA", [ch.point(lambda v, k=k: int(v * k)) for ch, k in
                                               zip(tmp.split(), (0.85, 0.68, 0.42, 1))])
                im.paste(tmp, (int(x - 60 * ATLAS_K), int(y - 60 * ATLAS_K)), tmp)   # (tmp is 120 * ATLAS_K square)


HORIZON_K = 0.6 * 0.165 / 40.0      # card travel in ft per degree of pitch (0.6 r at 40 deg)


SW_LABEL_AT = {"sw_zr_alt": (-0.06, 0.0), "sw_pressn_oride": (0.0, 0.11), "sw_rud_bias": (-0.10, 0.0),   # (RUD BIAS: beside its guard)
               "sw_emerg_uc": (0.09, 0.0)}    # (EMERG UC: inboard of it, clear of the handpump's socket)   # a switch's legend beside it (under it is the heading selector's bezel)
LABEL_ABOVE = {"lt_altr"}        # lamps whose legend is over them (another lamp is close under)


def lamp_label_off(lid, label, px_ft, least):
    """How far a lamp's legend sits from its centre (ft): clear of its bezel (or sleeve), by the
    legend's own height (the user: legends half under the bezels), and never less than least."""
    k = LAMP_SCALE.get(lid, 1.0)
    rim = (SHROUD[0] * 1.22 if lid in SHROUDED else 0.029) * k
    n = label.count("\n") + 1
    half = 0.72 * px_ft * (1.5 * (n - 1) + 1) / 2
    return max(least, rim + 0.005 + half)


def paint_frames():
    """The painted panel frames: each has its own area of the atlas (the AO bake's panel faces)."""
    return (MAIN, ROOF, PED, CONSOLE, RLEFT, RRIGHT, SIDE, PAFT, PLP, FIREP, PORT, STBYF, ROOF2, STN, PORTO2, ROOFE,
            BATD, BATL, PORTG, PORTF, SIDEF, STN2, SIDEI, DIMF)


def paint(out_dir, tex, tex_lit):
    P = Painter()
    for k, fr in enumerate(paint_frames()):
        fill = (38, 38, 40) if fr is FIREP else COL["panel"]
        P.d.rectangle(fr.box(), fill=fill + (255,))
        if fr is not FIREP:
            spray_paint(P, fr.box(), k)
    # panel group borders and legends
    for a0, a1, name in ((-2.5, -0.62, "1ST PILOT"), (-0.62, 0.62, "CENTRE"), (0.62, 2.5, "CO-PILOT")):
        P.line([MAIN.px(a1, 0.1), MAIN.px(a1, 1.95)], (38, 40, 43), 7, lit=False)   # seam between the three panels
    paint_centre_back(P)
    for dl in DIALS:
        paint_dial(P, dl)
    paint_gear(P, 0.03 * PPF)
    paint_alt_drums(P)
    paint_t_outlines(P)
    paint_acoll(P, 0.03 * PPF)
    # ILS crossed-pointer face
    c = MAIN.px(*ILS_AB)
    for k in (-2, -1, 1, 2):
        for dx, dy in ((k, 0), (0, k)):
            P.disc((c[0] + dx * 0.125 * PPF * 0.3, c[1] + dy * 0.125 * PPF * 0.3), 4, COL["white"], lit=(200, 160, 100))
    # holes for the rotating cards (alpha 0), bezels, lubber marks
    for _id, a, b, r, _w in HORIZONS:
        c = MAIN.px(a, b)
        P.disc(c, r * PPF * 1.1, (30, 30, 31), outline=(95, 95, 95, 255), width=3)
        P.d.ellipse([c[0] - r * PPF, c[1] - r * PPF, c[0] + r * PPF, c[1] + r * PPF], fill=(0, 0, 0, 0))
    for _id, a, b, r, _d in COMPASSES:
        c = MAIN.px(a, b)
        P.disc(c, r * PPF * 1.12, (30, 30, 31), outline=(95, 95, 95, 255), width=3)
        P.d.ellipse([c[0] - r * PPF, c[1] - r * PPF, c[0] + r * PPF, c[1] + r * PPF], fill=(0, 0, 0, 0))
        P.d.polygon([(c[0] - 9, c[1] - r * PPF * 1.1), (c[0] + 9, c[1] - r * PPF * 1.1), (c[0], c[1] - r * PPF * 0.98)],
                    fill=COL["white"] + (255,))
    # legends
    small = 0.03 * PPF
    # the roof panel is closely packed (as photographed): smaller legends, closer in
    def kk(fr):
        return (0.5, 0.6) if fr is ROOF else (1.0, 1.0)
    for _id, fr, a, b, colour, _d, label in LAMPS:
        if label:
            f, o = kk(fr)
            off = lamp_label_off(_id, label, small * 0.8 * f / PPF, 0.055 * o)
            P.text(fr.px(a, b + off if _id in LABEL_ABOVE else b - off), label, small * 0.8 * f, mixed=True)
    for _id, fr, a, b, _d, label, (off, on) in SWITCHES:
        f, o = kk(fr)
        da, db = SW_LABEL_AT.get(_id, (0.0, -0.062 * o))
        P.text(fr.px(a + da, b + db), label, small * 0.8 * f, mixed=True)
        P.text(fr.px(a, b + 0.052 * o), on, small * 0.7 * f, mixed=True)
    _id, fr, a, b, _d, label, pos = START_SEL
    f, o = kk(fr)
    P.text(fr.px(a, b - 0.062 * o), label, small * 0.8 * f)
    P.text(fr.px(a - 0.045, b), pos[0], small * 0.8 * f, mixed=True)
    P.text(fr.px(a + 0.045, b), pos[2], small * 0.8 * f, mixed=True)
    _id, fr, a, b, _c, label, _h = START_BTN
    P.text(fr.px(a, b - 0.062 * o), label, small * 0.8 * f)
    paint_roof(P, small)
    paint_ap(P, small)
    paint_radio(P, small)
    paint_detail(P, small)
    paint_batch2(P, small)
    paint_batch3(P, small)
    paint_batch6(P, small)
    paint_batch7(P, small)
    paint_batch8(P, small)
    paint_batch9(P, small)
    paint_instr(P, small)
    paint_roof2(P, small)
    paint_centre(P, small)
    paint_zr(P, small)                  # (over the centre panel's selector face)
    paint_pedestal(P, small)
    # radio controller: legends, counter windows, glyph strip for the counters
    for _id, label, b, _first, n, dp, coarse, _fine in RADIOS:
        R = RLEFT
        x0, y0 = R.px(RADIO_PLATE[0], b + RADIO_PLATE_H)
        x1, y1 = R.px(RADIO_PLATE[1], b - RADIO_PLATE_H)
        P.d.rectangle([x0, y0, x1, y1], fill=(44, 46, 48, 255), outline=(110, 110, 110, 255), width=3)
        P.text(R.px(RADIO_PLATE[0] + 0.05, b + RADIO_PLATE_H - 0.009), label, small * 0.38)
        P.text(R.px(RADIO_VOL_A, b - RADIO_PLATE_H + 0.009), "VOL", small * 0.32)
        x0, y0 = R.px(DIGIT_A0 - DIGIT_W * 0.7, b + DIGIT_H * 0.62)
        x1, y1 = R.px(DIGIT_A0 + (n - 1) * DIGIT_PITCH + DIGIT_W * 0.7, b - DIGIT_H * 0.62)
        P.d.rectangle([x0, y0, x1, y1], fill=COL["face"] + (255,), outline=(95, 95, 95, 255), width=2)
        if dp:
            P.disc(R.px(DIGIT_A0 + (dp - 0.5) * DIGIT_PITCH, b - DIGIT_H * 0.38), 3, COL["white"], lit=(200, 160, 100))
    paint_radio_switches(P, small)
    paint_uhf(P, small)
    gx, gy, gw, gh = GLYPH
    for dgt in range(10):
        P.d.rectangle([gx + dgt * gw, gy, gx + (dgt + 1) * gw - 1, gy + gh - 1], fill=COL["face"] + (255,))
        P.text((gx + dgt * gw + gw / 2, gy + gh / 2), str(dgt), gh * 0.82)
    # rotating card art
    paint_card(P, HORIZON_TEX, 1.6 * 0.165 * CARD_PPF, "horizon")
    paint_card(P, COMPASS_TEX, 0.185 * CARD_PPF, "compass")
    paint_jewels(P)
    fingerprints(P)
    # swatches
    for k, name in enumerate(SW_ORDER):
        box = [v * ATLAS_K for v in (k * 80, 4000, k * 80 + 80, 4080)]
        box[2], box[3] = box[2] - 1, box[3] - 1
        P.d.rectangle(box, fill=COL[name] + (GLASS_ALPHA if name == "glass" else 255,))
        ImageDraw.Draw(P.f0).rectangle(box, fill=PBR[name][0])
        ImageDraw.Draw(P.gloss).rectangle(box, fill=PBR[name][1])
        if name in WORN:                       # the wear gradient above it (WORN)
            wc, wf, wg = WORN[name]
            (f0c, glc), c0 = PBR[name], COL[name]
            for y in range(WORN_Y[1] - 4, WORN_Y[0] + 1):
                t = max(0.0, min(1.0, (WORN_Y[0] - y) / (WORN_Y[0] - WORN_Y[1])))
                lerp = lambda a_, b_: int(round(a_ + (b_ - a_) * t))
                row = [k * 80 * ATLAS_K, y, (k * 80 + 80) * ATLAS_K - 1, y]
                P.d.rectangle(row, fill=tuple(lerp(a_, b_) for a_, b_ in zip(c0, wc)) + (255,))
                ImageDraw.Draw(P.f0).rectangle(row, fill=lerp(f0c, wf))
                ImageDraw.Draw(P.gloss).rectangle(row, fill=lerp(glc, wg))
        if name in LAMP_LIT:
            P.dl.rectangle(box, fill=LAMP_LIT[name])
        elif name == "white":
            P.dl.rectangle(box, fill=Painter.glow(COL["white"]))
    paint_tiles(P)
    cut_recesses(P)
    ao_panels(P)
    P.im.save(os.path.join(out_dir, tex))
    # the LIT texture: only the lamps' jewels and the lit swatches, then the lamps' halos
    keep = Image.new("RGB", (TEX, TEX), (0, 0, 0))
    tx, ty, ts = JEWEL
    boxes = [(tx, ty, tx + ts * len(JEWEL_COLS), ty + ts)]
    boxes += [tuple(v * ATLAS_K for v in (SW_ORDER.index(n) * 80, 4000, SW_ORDER.index(n) * 80 + 80, 4080)) for n in LAMP_LIT]
    for bx in boxes:
        keep.paste(P.lit.crop(bx), bx[:2])
    P.lit = keep
    P.dl = ScaledDraw(P.lit)
    paint_halos(P)
    P.lit.save(os.path.join(out_dir, tex_lit))
    normal_map(P, os.path.join(out_dir, tex.replace(".png", "_NML.png")))
    return P


# ------------------------------------------------------------------ geometry
def disc_mesh(fr, r, uv_fn, d=0.0, segs=28):
    """Disc centred on the frame-local origin (no translation applied)."""
    m = Mesh()
    pts = [fr.vec(r * math.cos(2 * math.pi * k / segs), r * math.sin(2 * math.pi * k / segs), d) for k in range(segs)]
    uvs = [uv_fn(r * math.cos(2 * math.pi * k / segs), r * math.sin(2 * math.pi * k / segs)) for k in range(segs)]
    m.poly(pts, uvs, fr.normal)
    return m


# Instrument depth (the user: deeper bezels, needles proud of the faces).  The faces are painted
# on the panel, so the depth is built forward of it: the case front stands BEZEL_H proud, the
# glass sits just inside its lip, and the needles ride between face and glass.
BEZEL_H = 0.03                    # 9 mm: the case front's lip above the panel (was 0.012)
GLASS_D = BEZEL_H - 0.005         # the glass, just inside the lip
NEEDLE_D = 0.010                  # the first needle's top above the face; each further one NEEDLE_STEP higher
NEEDLE_STEP = 0.003
CARD_WELL = 0.024                 # how far behind the panel a rotating card's well goes


def face_poly(m, pts, uvs, n):
    """m.poly with the winding turned, if need be, to face n."""
    w = cross(sub(pts[1], pts[0]), sub(pts[2], pts[0]))
    if dot(w, n) < 0:
        pts, uvs = pts[::-1], uvs[::-1]
    m.poly(pts, uvs, n)


def bezel_mesh(fr, r, lip=None, screws=True, well=0.0):
    """The black bezel of an instrument (design guide 5): the case front standing BEZEL_H proud of
    the panel round the face (radius r), its rounded lip, a crisp inner edge and the inner wall
    dropping to the face (or, for a rotating card, well ft behind the panel into its hole); four
    mounting screws on the lip at the diagonals.  Centred on the frame-local origin."""
    lip = BEZEL_H if lip is None else lip
    m, segs = Mesh(), 40
    w = max(0.012, 0.11 * r)                       # lip width
    ring = lambda rad, d: [fr.vec(rad * math.cos(2 * math.pi * k / segs), rad * math.sin(2 * math.pi * k / segs), d)
                           for k in range(segs)]
    radial = lambda c: sub(c, mul(fr.normal, dot(c, fr.normal)))
    # outside: the case wall and the rounded lip (smooth); the inner edge a hard break
    out = [(r + w, 0.0), (r + w, lip * 0.6), (r + w * 0.95, lip * 0.82), (r + w * 0.8, lip * 0.95),
           (r + w * 0.55, lip), (r + w * 0.3, lip * 0.985), (r + w * 0.1, lip * 0.93)]
    m.grid([ring(rad, d) for rad, d in out], lambda i, j, p: sw("face"),
           out_hint=lambda c: add(radial(c), fr.normal), closed_j=True)
    # inside: a short chamfer, then the wall down to the face (or into the card's well)
    ins = [(r + w * 0.1, lip * 0.93), (r, lip * 0.82), (r, 0.0008 - well)]
    m.grid([ring(rad, d) for rad, d in ins], lambda i, j, p: sw("face"),
           out_hint=lambda c: mul(radial(c), -1), closed_j=True)
    if screws and r >= 0.09:
        rs, sr = r + w * 0.55, min(0.006, w * 0.3)
        for k in range(4):
            t = math.radians(45 + 90 * k)
            c = (rs * math.cos(t), rs * math.sin(t))
            pts = [fr.vec(c[0] + sr * math.cos(2 * math.pi * q / 8), c[1] + sr * math.sin(2 * math.pi * q / 8),
                          lip + 0.0008) for q in range(8)]
            m.poly(pts, [sw("hub")] * 8, fr.normal)
            face_poly(m, [fr.vec(c[0] + sr * 0.9 * math.cos(t + math.pi / 2) * s + sr * 0.12 * math.cos(t) * u,
                           c[1] + sr * 0.9 * math.sin(t + math.pi / 2) * s + sr * 0.12 * math.sin(t) * u, lip + 0.0011)
                    for s, u in ((-1, -1), (1, -1), (1, 1), (-1, 1))], [sw("face")] * 4, fr.normal)   # the slot
    return m


def hub_mesh(fr, r, h):
    """A needle's boss: a short black post from the face with a domed white-rimmed cap."""
    m = Mesh()
    ring = lambda rad, d: [fr.vec(rad * math.cos(2 * math.pi * k / 12), rad * math.sin(2 * math.pi * k / 12), d)
                           for k in range(12)]
    m.grid([ring(r, 0.0), ring(r, h * 0.8), ring(r * 0.8, h * 0.96), ring(r * 0.4, h), ring(1e-4, h)],
           lambda i, j, p: sw("hub"), out_hint=lambda c: sub(c, fr.vec(0, 0, h * 0.3)), closed_j=True)
    return m


def bezels(root):
    """Bezels on every round instrument: the dials, the horizons and the compass cards."""
    rows = [(dl["id"], loc(dl["fr"], dl["b"]), dl["a"], dl["b"], dl["r"]) for dl in DIALS]
    rows += [(hid, MAIN, a, b, r) for hid, a, b, r, _w in HORIZONS]
    rows += [(cid, MAIN, a, b, r) for cid, a, b, r, _d in COMPASSES]
    rows += [("gear_ind", MAIN, GEAR_IND[0], GEAR_IND[1], GEAR_IND[2])]
    cards = {h[0] for h in HORIZONS} | {c[0] for c in COMPASSES}
    for name, fr, a, b, r in rows:
        n = Node(name + "_bezel", recess_mesh(fr, r) if name in RECESSED else
                 bezel_mesh(fr, r, well=CARD_WELL if name in cards else 0.0))
        n.at(fr.p(a, b))
        root.add(n)


def needle_mesh(fr, length, w, d, tail=0.18):
    """A pointer standing off the face: its top at d, a ridge along its middle (so the light picks
    out two facets), and side walls down towards the face so it has thickness, not a decal."""
    m = Mesh()
    t = min(0.0025, d * 0.5)                         # thickness
    rise = min(0.0012, w * 0.35)                     # the ridge's height over the edges
    edge = [(-w, -tail * length), (-w, length * 0.86), (0, length), (w, length * 0.86), (w, -tail * length)]
    tip_b, tail_b = length * 0.995, -tail * length
    top = lambda a, b, h=0.0: fr.vec(a, b, d + h)
    # two facets either side of the ridge (tail to tip)
    for s in (-1, 1):
        q = [top(0, tail_b, rise), top(s * w, tail_b), top(s * w, length * 0.86), top(0, tip_b, rise)]
        nrm = norm(add(fr.normal, mul(fr.right, s * rise / w)))
        face_poly(m, q, [sw("white")] * 4, nrm)
    # the side walls and the tail's end, dark below the white top
    loop = edge + [edge[0]]
    for (a0, b0), (a1, b1) in zip(loop, loop[1:]):
        n_out = norm(add(mul(fr.right, -(b1 - b0)), mul(fr.up, a1 - a0)))   # the outline runs clockwise
        face_poly(m, [fr.vec(a0, b0, d - t), fr.vec(a1, b1, d - t), fr.vec(a1, b1, d), fr.vec(a0, b0, d)],
                  [sw("hub")] * 4, n_out)
    return m


def cw_keys(keys):
    """value -> clockwise degrees  becomes  value -> right-hand rotation about the panel normal."""
    return [(v, -a) for v, a in keys]


HORIZON_DEPTH = 0.022             # the horizon card's rim behind the panel
HORIZON_DOME = 0.018              # its crown's rise (< HORIZON_DEPTH: clear of the panel's hole at any pitch)
SYMBOL_D = 0.012                  # the horizon's fixed aircraft, proud of the face


def dome_card_mesh(fr, r, uv, rise, rings=8, segs=36):
    """A card domed towards the viewer (a spherical cap of the given rise), UV as the flat card."""
    m = Mesh()
    pts = []
    for i in range(rings + 1):
        rad = max(r * (1 - i / rings), 1e-4)
        d = rise * (1 - (rad / r) ** 2)
        pts.append([fr.vec(rad * math.cos(2 * math.pi * k / segs), rad * math.sin(2 * math.pi * k / segs), d)
                    for k in range(segs)])
    m.grid(pts, lambda i, j, p: uv(dot(p, fr.right), dot(p, fr.up)), out_hint=lambda c: fr.normal, closed_j=True)
    return m


def dish_card_mesh(fr, r, uv, segs=48):
    """A compass card: the centre set back, the outer scale ring bevelled up to its rim."""
    m = Mesh()
    prof = [(r, 0.0), (r * 0.97, 0.0), (r * 0.74, -0.008), (r * 0.7, -0.009), (1e-4, -0.009)]
    pts = [[fr.vec(rad * math.cos(2 * math.pi * k / segs), rad * math.sin(2 * math.pi * k / segs), d)
            for k in range(segs)] for rad, d in prof]
    m.grid(pts, lambda i, j, p: uv(dot(p, fr.right), dot(p, fr.up)), out_hint=lambda c: fr.normal, closed_j=True)
    return m


def bar_mesh(fr, p0, p1, hw, d, t):
    """A raised flat bar from p0 to p1 (frame a, b), half-width hw, its top at d, t thick."""
    m = Mesh()
    (x0, y0), (x1, y1) = p0, p1
    L = math.hypot(x1 - x0, y1 - y0)
    nx, ny = -(y1 - y0) / L * hw, (x1 - x0) / L * hw
    c = [(x0 - nx, y0 - ny), (x1 - nx, y1 - ny), (x1 + nx, y1 + ny), (x0 + nx, y0 + ny)]
    face_poly(m, [fr.vec(x, y, d) for x, y in c], [sw("white")] * 4, fr.normal)
    for (xa, ya), (xb, yb) in zip(c, c[1:] + c[:1]):
        mx, my = (xa + xb) / 2 - (x0 + x1) / 2, (ya + yb) / 2 - (y0 + y1) / 2
        face_poly(m, [fr.vec(xa, ya, d - t), fr.vec(xb, yb, d - t), fr.vec(xb, yb, d), fr.vec(xa, ya, d)],
                  [sw("white")] * 4, norm(add(mul(fr.right, mx), mul(fr.up, my))))
    return m


def lubber_mesh(fr, r):
    """A compass's fixed lubber index at the top of its window: a white wedge on a black stalk."""
    m = Mesh()
    tip, top, hw, d = r * 0.9, r * 1.0, 0.009, 0.006
    pts = [fr.vec(-hw, top, d), fr.vec(0, tip, d), fr.vec(hw, top, d)]
    face_poly(m, pts, [sw("white")] * 3, fr.normal)
    cen = mul(add(add(pts[0], pts[1]), pts[2]), 1 / 3)
    for p, q in ((pts[0], pts[1]), (pts[1], pts[2])):
        out = sub(mul(add(p, q), 0.5), cen)
        out = norm(sub(out, mul(fr.normal, dot(out, fr.normal))))
        face_poly(m, [sub(p, fr.vec(0, 0, 0.003)), sub(q, fr.vec(0, 0, 0.003)), q, p], [sw("white")] * 4, out)
    return m


def instruments(root):
    for dl in DIALS:
        fr = loc(dl["fr"], dl["b"])
        rec = dl["id"] in RECESSED
        centre = fr.p(dl["a"], dl["b"], -RECESS if rec else 0.0)
        # the dial face is painted on the panel; this copy of it only carries the hover text (a
        # recessed dial's is its face, behind the hole in the panel)
        if rec:
            zone = Node(dl["id"] + "_zone", disc_mesh(fr, dl["r"] * 1.01, lambda x, y, dl=dl: recess_uv(dl, x, y), 0.0, 32))
        else:
            zone = Node(dl["id"] + "_zone", disc_mesh(fr, dl["r"], lambda x, y, fr=fr, dl=dl: fr.uv(dl["a"] + x, dl["b"] + y), 0.0008))
        zone.at(centre)
        zone.light = (0, 1, LIGHTS)
        zone.manip = tip_manip(TIPS[dl["id"]])
        root.add(zone)
        for k, (dref, keys, ln, w) in enumerate(dl["needles"]):
            n = Node(dl["id"] + "_needle%d" % k, needle_mesh(fr, ln * dl["r"], w, NEEDLE_D + NEEDLE_STEP * k))
            if not dl["id"].endswith("_alt"):
                # X-Plane extrapolates beyond the last key; pin the pointer at the ends of its scale
                keys = [(keys[0][0] - 1e6, keys[0][1])] + list(keys) + [(keys[-1][0] + 1e6, keys[-1][1])]
            n.at(centre).rot_keys(fr.normal, cw_keys(keys), dref)
            n.light = (0, 1, LIGHTS)
            root.add(n)
        if dl["needles"]:
            hub = Node(dl["id"] + "_hub", hub_mesh(fr, max(0.008, dl["r"] * 0.09),
                                                   NEEDLE_D + NEEDLE_STEP * len(dl["needles"]) + 0.001))
            hub.at(centre)
            root.add(hub)
    fr = MAIN
    # slip ball and ILS pointers
    for did, dref in (("p_turn", IND + "slip_deg"), ("c_turn", IND + "slip_deg_copilot")):
        d = DIAL_BY_ID[did]
        ball = Node(did + "_slip", disc_mesh(fr, 0.014, lambda a, b: sw("white"), 0.004, 10))
        ball.at(fr.p(d["a"], d["b"] - 0.6 * d["r"])).trans(fr.vec(0.05, 0, 0), fr.vec(-0.05, 0, 0), -10, 10, dref)
        ball.light = (0, 1, LIGHTS)
        root.add(ball)
    for name, dref, vertical in (("p_loc", "sim/cockpit2/radios/indicators/nav1_hdef_dots_pilot", True),
                                 ("p_gs", "sim/cockpit2/radios/indicators/nav1_vdef_dots_pilot", False)):
        m = Mesh()
        shape = [(-0.004, -0.1), (0.004, -0.1), (0.004, 0.1), (-0.004, 0.1)] if vertical else \
            [(-0.1, -0.004), (0.1, -0.004), (0.1, 0.004), (-0.1, 0.004)]
        m.poly([fr.vec(a, b, 0.004 if vertical else 0.006) for a, b in shape], [sw("white")] * 4, fr.normal)
        n = Node(name, m)
        k = 0.125 * 0.3
        travel = fr.vec(2.5 * k, 0, 0) if vertical else fr.vec(0, -2.5 * k, 0)
        n.at(fr.p(*ILS_AB)).trans(mul(travel, -1), travel, -2.5, 2.5, dref)
        n.light = (0, 1, LIGHTS)
        root.add(n)
    # artificial horizons: roll about the panel normal, then slide with (clamped) pitch
    card_r = 1.6 * 0.165
    for hid, a, b, r, who in HORIZONS:
        def uv(x, y):
            return ((HORIZON_TEX[0] + x * CARD_PPF) / TEX, 1.0 - (HORIZON_TEX[1] - y * CARD_PPF) / TEX)
        roll = Node(hid + "_roll")
        # the 1st pilot's horizon is the horizon gyro unit (instruments script); the co-pilot's is X-Plane's
        rdref = "hs125/ind/hgu_roll" if who == "pilot" else IND + "roll_electric_deg_" + who
        pdref = "hs125/ind/hgu_pitch" if who == "pilot" else "hs125/ind/pitch_" + who
        # the card sits back in its well, domed towards the pilot like the gyro's sphere (the
        # user: relief on moving cards); its crown stays behind the panel at full pitch travel
        roll.at(fr.p(a, b, -HORIZON_DEPTH)).rot(fr.normal, -180, 180, -180, 180, rdref)
        card = Node(hid + "_card", dome_card_mesh(fr, card_r, uv, HORIZON_DOME))
        card.trans(fr.vec(0, 40 * HORIZON_K, 0), fr.vec(0, -40 * HORIZON_K, 0), -40, 40, pdref)
        card.light = (0, 1, LIGHTS)
        card.manip = tip_manip(TIPS[hid])
        roll.add(card)
        root.add(roll)
        # the fixed aircraft: a white W with a centre dot (photograph)
        sym = Mesh()
        wline = [(-0.1, 0.0), (-0.035, 0.0), (-0.018, -0.022), (0.0, 0.0), (0.018, -0.022), (0.035, 0.0), (0.1, 0.0)]
        for (x0, y0), (x1, y1) in zip(wline, wline[1:]):
            L = math.hypot(x1 - x0, y1 - y0)
            nx, ny = -(y1 - y0) / L * 0.0035, (x1 - x0) / L * 0.0035
            sym.merge(bar_mesh(fr, (x0, y0), (x1, y1), 0.0035, SYMBOL_D, 0.003))
        sym.merge(hub_mesh(fr, 0.009, SYMBOL_D + 0.001))
        s = Node(hid + "_symbol", sym)
        s.at(fr.p(a, b))
        root.add(s)
    for cid, a, b, r, dref in COMPASSES:
        def uv(x, y, r=r):
            k = 0.185 / r
            return ((COMPASS_TEX[0] + x * k * CARD_PPF) / TEX, 1.0 - (COMPASS_TEX[1] - y * k * CARD_PPF) / TEX)
        # the card is a shallow dish: its scale ring bevelled up towards the pilot, set back in its well
        card = Node(cid + "_card", dish_card_mesh(fr, r * 0.985, uv))
        card.at(fr.p(a, b, -0.004)).rot(fr.normal, 0, 360, 0, 360, dref)
        card.light = (0, 1, LIGHTS)
        card.manip = tip_manip(TIPS[cid])
        root.add(card)
        lub = Node(cid + "_lubber", lubber_mesh(fr, r))
        lub.at(fr.p(a, b))
        root.add(lub)
    # RMI pointers: single = VOR or ADF 1, double = ADF 2 (the RMS facility switches)
    a, b, r = COMPASSES[2][1], COMPASSES[2][2], COMPASSES[2][3]
    for k, (name, dref, w) in enumerate((("rmi_single", "hs125/rad/rmi_single", 0.005),
                                         ("rmi_double", "hs125/rad/rmi_double", 0.011))):
        n = Node(name, needle_mesh(fr, r * 0.9, w, NEEDLE_D + NEEDLE_STEP * k, tail=0.9))
        n.at(fr.p(a, b)).rot(fr.normal, 0, -360, 0, 360, dref)
        n.light = (0, 1, LIGHTS)
        root.add(n)


# domed indicator lenses (photographs): a jewel-cut glass dome in a black bezel.  The lens art
# for each colour is painted in the atlas at JEWEL (unlit: dark coloured glass with a highlight;
# lit: the glowing filament seen through the facets)
JEWEL = tuple(v * ATLAS_K for v in (3550, 2800, 100))   # atlas x, y of the first tile and its size (free of the frames)
JEWEL_COLS = ["amber", "red", "green", "blue", "lamp_white"]


def jewel_uv(colour, x, y, r):
    k = JEWEL_COLS.index(colour)
    tx, ty, ts = JEWEL
    cx, cy = tx + k * ts + ts / 2, ty + ts / 2
    return ((cx + x / r * ts * 0.47) / TEX, 1.0 - (cy - y / r * ts * 0.47) / TEX)


def dome_mesh(fr, r, h, colour, rings=4, segs=14):
    """A domed lens on the frame, base at the panel, cap h out from it."""
    m = Mesh()
    pts = []
    for i in range(rings + 1):
        t = i / rings
        rr = r * math.cos(t * math.pi / 2)
        hh = h * math.sin(t * math.pi / 2)
        pts.append([fr.vec(max(rr, 1e-4) * math.cos(2 * math.pi * q / segs), max(rr, 1e-4) * math.sin(2 * math.pi * q / segs),
                           0.004 + hh) for q in range(segs)])
    m.grid(pts, lambda i, j, p: jewel_uv(colour, dot(p, fr.right), dot(p, fr.up), r),
           out_hint=lambda c: fr.normal, closed_j=True)
    return m


def paint_jewels(P):
    tx, ty, ts = JEWEL
    base = {"amber": (150, 80, 10), "red": (130, 18, 12), "green": (20, 95, 30), "blue": (25, 45, 120),
            "lamp_white": (140, 140, 130)}
    for k, name in enumerate(JEWEL_COLS):
        cx, cy = tx + k * ts + ts / 2, ty + ts / 2
        col, lit = base[name], LAMP_LIT[name]
        for i in range(24, 0, -1):                      # dark rim to a deeper centre, faceted rings
            f = i / 24
            shade = 0.45 + 0.55 * (1 - f) if i % 3 else 0.35 + 0.4 * (1 - f)
            c = tuple(int(v * shade) for v in col)
            rr = ts / 2 * f
            P.d.ellipse([cx - rr, cy - rr, cx + rr, cy + rr], fill=c + (255,))
            g = 0.25 + 0.75 * (1 - f) ** 0.7
            P.dl.ellipse([cx - rr, cy - rr, cx + rr, cy + rr], fill=tuple(int(v * g) for v in lit))
        for dx, dy, rr, a in ((-0.16, -0.18, 0.11, 230), (0.14, 0.2, 0.05, 140)):   # highlights
            x, y = cx + dx * ts, cy + dy * ts
            P.d.ellipse([x - rr * ts, y - rr * ts, x + rr * ts, y + rr * ts], fill=(255, 250, 235, a))


LAMP_SCALE = {"lt_cags1": 2.1, "lt_cags2": 2.1,     # lamps not the usual size: the CAGS attention
              # lights about 0.12 ft across in dominie_cockpit_4.jpg (the user asked 1.75 first);
              # the FIRE panel's sleeved lamps, measured in dominie_cockpit_4.jpg: ENG FIRE about
              # 0.107 ft across the ring, EXT FIRED about 0.071 ft
              "lt_fire1": 1.75, "lt_fire2": 1.75, "lt_ext1": 1.15, "lt_ext2": 1.15}
                                                    # (the undercarriage's lamps, smaller, are added by _gear_ring)


# Lamps whose lens sits down a silvery metal sleeve (the user's photograph; photographs reviewed): the
# marker lights (and the co-pilot's set in the later photographs), the windscreen O'HEAT pair and
# ICE WARN on the roof, the ENG FIRE and EXT FIRED lights on the FIRE panel.  The CAGS warning
# row, the roof's electrical lamps and the CAGS lights are plain domes in black bezels.
SHROUDED = {"lt_mkr_airways", "lt_mkr_middle", "lt_mkr_outer", "lt_scr_l", "lt_scr_r", "lt_ice_warn",
            "lt_fire1", "lt_fire2", "lt_ext1", "lt_ext2"}
SHROUD = (0.026, 0.0045, 0.027, 0.011)      # sleeve outer radius, wall, height (7 mm lower than first: the user); lens depth


def shroud_mesh(fr, k):
    """A silvery sleeve (the user: more silver than brass) on a black nut: the outer wall, the rolled lip and the inner wall down to the
    lens, smooth shaded."""
    r, t, h, _ld = SHROUD
    r, t, h = r * k, t * k, h * k
    segs = 18
    ring = lambda d, rad: [fr.vec(rad * math.cos(2 * math.pi * q / segs), rad * math.sin(2 * math.pi * q / segs), d)
                           for q in range(segs)]
    m = knob_mesh(fr, r * 1.22, 0.008 * k, "knob_blk", segs=segs, worn=0)
    prof = [ring(0.006 * k, r), ring(h - t * 0.5, r), ring(h, r - t * 0.5), ring(h - t * 0.5, r - t), ring(h * 0.3, r - t)]
    m.grid(prof, lambda i, j, p: sw("shroud"), out_hint=lambda c: sub(c, mul(fr.normal, dot(c, fr.normal))),
           closed_j=True)                       # one sheet: the outer wall faces out, so the inner faces in
    return m


HALO_R = 2.0                      # a lamp's halo reaches this many bezel radii (0.029 ft x its scale)
HALO_GAIN = 0.45                  # its brightness at the bezel's edge, on the paint's own colour (the
                                  # user: softer)


def halo_r(lid, fr, a, b, k):
    """The halo's reach (ft): HALO_R bezels, but stopping short of any neighbouring switch, lamp
    or instrument on the same panel, since its disc of paint would cover a switch's slot."""
    R = 0.029 * k * HALO_R
    obst = [(t[2], t[3], 0.032) for t in SWITCHES if len(t) > 3 and t[1] is fr]
    obst += [(l[2], l[3], 0.029 * LAMP_SCALE.get(l[0], 1.0)) for l in LAMPS if l[1] is fr and l[0] != lid]
    obst += [(d["a"], d["b"], d["r"] * 1.1) for d in DIALS if d["fr"] is fr]
    for oa, ob, orr in obst:
        R = min(R, math.hypot(oa - a, ob - b) - orr - 0.004)
    return max(R, 0.029 * k * 1.15)


def paint_halos(P):
    """The light a lit lamp throws on the paint round it (LIT texture): the paint's colour in the
    lamp's light, falling off from the bezel to HALO_R; shown only by the lamp's own halo disc
    (lamps()), so it follows that lamp."""
    from PIL import ImageChops
    for lid, fr, a, b, colour, _dref, _label in LAMPS:
        if lid in SHROUDED:
            continue                                     # the sleeve keeps the light in
        k = LAMP_SCALE.get(lid, 1.0)
        r0, r1 = 0.029 * k * PPF, halo_r(lid, fr, a, b, k) * PPF
        cx, cy = fr.px(a, b)
        x0, y0 = int(cx - r1) - 1, int(cy - r1) - 1
        w = h = int(2 * r1) + 3
        # distance from the centre as a radial gradient (0 at the centre, 255 at r1), then the falloff
        g = Image.radial_gradient("L").resize((int(2 * r1), int(2 * r1)), Image.BILINEAR)
        lut = []
        for v in range(256):
            dd = v / math.sqrt(2.0) * (2 * r1 / 256.0)      # radial_gradient is distance x sqrt 2, 256 px
            f = 0.0 if dd >= r1 else (1.0 if dd <= r0 else ((r1 - dd) / (r1 - r0)) ** 2)
            lut.append(int(255 * HALO_GAIN * f))
        g = g.point(lut)
        mask = Image.new("L", (w, h), 0)
        mask.paste(g, (int(cx - r1) - x0, int(cy - r1) - y0))
        col = LAMP_LIT.get(colour, LAMP_LIT["amber"])
        alb = P.im.crop((x0, y0, x0 + w, y0 + h)).convert("RGB")
        lit = ImageChops.multiply(alb, Image.new("RGB", (w, h), col)).point(lambda v: min(255, v * 2))
        lit = ImageChops.multiply(lit, Image.merge("RGB", (mask,) * 3))
        P.lit.paste(ImageChops.add(P.lit.crop((x0, y0, x0 + w, y0 + h)), lit), (x0, y0))


def lamps(root):
    for lid, fr, a, b, colour, dref, _label in LAMPS:
        k = LAMP_SCALE.get(lid, 1.0)
        shrouded = lid in SHROUDED
        if not shrouded:              # the halo disc: the paint again, a hair proud, lit with the lamp
            R, segs = halo_r(lid, fr, a, b, k), 24
            pts = [(a + R * math.cos(2 * math.pi * q / segs), b + R * math.sin(2 * math.pi * q / segs)) for q in range(segs)]
            hm = Mesh()
            hm.poly([fr.p(u, v, 0.002) for u, v in pts], [fr.uv(u, v) for u, v in pts], fr.normal)
            hn = Node(lid + "_halo", hm)
            hn.light = (0, 1, dref)
            root.add(hn)
        bez = Node(lid + "_bezel", shroud_mesh(fr, k) if shrouded else knob_mesh(fr, 0.029 * k, 0.008 * k, "knob_blk", segs=14, worn=0))
        bez.at(fr.p(a, b))
        root.add(bez)
        if shrouded:                  # the lens down inside the sleeve, a little smaller
            n = Node(lid, dome_mesh(fr, (SHROUD[0] - SHROUD[1]) * k * 0.98, 0.012 * k, colour if colour in JEWEL_COLS else "amber"))
            n.at(fr.p(a, b, SHROUD[3] * k))
        else:
            n = Node(lid, dome_mesh(fr, 0.022 * k, 0.016 * k, colour if colour in JEWEL_COLS else "amber"))
            n.at(fr.p(a, b, 0.004))
        n.light = (0, 1, dref)
        if lid.startswith("lt_cags"):
            n.manip = "ATTR_manip_command button hs125/cags/cancel CAGS attention light: click to cancel"
        elif lid in LAMP_TESTS:
            text = TIPS.get(lid) or TIPS.get(lid[:-1]) or (" ".join(_label.split()) + ": press to test")
            n.manip = "ATTR_manip_command button %s %s" % (LAMP_TESTS[lid], text)
        else:
            text = TIPS.get(lid) or TIPS.get(lid[:-1]) or (" ".join(_label.split()) + " warning light")
            n.manip = tip_manip(text)
        root.add(n)


# Toggles pivot inside the switch body, about 20 mm behind the panel face, and their levers swing
# through a slot (design guide 4).  The tables give throws of about 25 degrees as at the panel
# face; about the rear pivot the same tip travel is about 15 degrees.
TOGGLE_PIVOT = 0.065           # ft behind the face
TOGGLE_K = 0.6                 # throw scale
SLOTS = []                     # (frame, surface point, axis, angles, lever radius, width): drawn by slots()


def _rotate(v, axis, deg):
    """Rodrigues rotation of v about the unit axis."""
    t = math.radians(deg)
    c, s_ = math.cos(t), math.sin(t)
    return add(add(mul(v, c), mul(cross(axis, v), s_)), mul(axis, dot(axis, v) * (1 - c)))


class Pivoted(Node):
    """A control that pivots `depth` behind its frame's face.  at() takes the point on the face;
    rotations are scaled by k; with slot=(radius, width) the first rotation records a slot in the
    face for the lever to swing through."""

    def __init__(self, name, mesh, fr, depth, k=1.0, slot=None):
        super().__init__(name, mesh)
        self.fr, self.depth, self.k, self.slot, self.surface = fr, depth, k, slot, None

    def at(self, p):
        self.surface = p
        return super().at(add(p, mul(self.fr.normal, -self.depth)))

    def _record(self, axis, angles):
        if self.slot and self.surface is not None:
            SLOTS.append((self.fr, self.surface, norm(axis), angles, self.depth) + tuple(self.slot))
            self.slot = None

    def rot(self, axis, a1, a2, v1, v2, dref):
        self._record(axis, (a1 * self.k, a2 * self.k))
        return super().rot(axis, a1 * self.k, a2 * self.k, v1, v2, dref)

    def rot_keys(self, axis, keys, dref):
        keys = [(v, a * self.k) for v, a in keys]
        self._record(axis, [a for _v, a in keys])
        return super().rot_keys(axis, keys, dref)


def toggle_mesh(fr, knob="rubber", depth=TOGGLE_PIVOT):
    """The lever from just behind the face (hidden) to its tip 0.075 ft proud, about the pivot."""
    m = Mesh()
    r, h = 0.011, 0.075
    ring = lambda d, rad: [fr.vec(rad * math.cos(2 * math.pi * k / 8), rad * math.sin(2 * math.pi * k / 8), d) for k in range(8)]
    d0, d1 = depth - 0.02, depth + h - 0.016
    m.grid([ring(d0, r * 0.8), ring(d1, r * 0.75)], lambda i, j, p: sw("lever"),
           out_hint=lambda c: sub(c, fr.vec(0, 0, (d0 + d1) / 2)), closed_j=True)
    # the white rubber boot over the lever's top (photographs; the user): a sleeve of one width
    # all the way up, closed by a rounded end, like a finger stall
    rb, top = r * 1.2, d1 + 0.022
    tip = [ring(d1 - 0.03, rb), ring(top - rb, rb)]
    tip += [ring(top - rb + rb * math.sin(math.pi / 2 * t / 4), rb * math.cos(math.pi / 2 * t / 4)) for t in range(1, 4)]
    tip.append(ring(top, rb * 0.15))
    m.grid(tip, lambda i, j, p: sw(knob), out_hint=lambda c: sub(c, fr.vec(0, 0, d1)), closed_j=True)
    m.poly(ring(d1 - 0.03, rb)[::-1], [sw(knob)] * 8, mul(fr.normal, -1))
    m.poly(ring(top, rb * 0.15), [sw(knob)] * 8, fr.normal)
    # the boot's end grubby and glossy from fingers, the shaft's top a little polished
    return wear_mesh(m, lambda p: (dot(p, fr.normal) - (d1 - 0.04)) / (top - d1 + 0.03))


def toggle_node(name, fr, knob="rubber"):
    return Pivoted(name, toggle_mesh(fr, knob), fr, TOGGLE_PIVOT, TOGGLE_K, slot=(0.011 * 0.8, 0.024))


def slots(root):
    """A dark slot in the face under each pivoted lever, as long as the lever's sweep where it
    passes through the face, with rounded ends."""
    m = Mesh()
    for fr, p, axis, angles, depth, rad, width in SLOTS:
        stem = mul(fr.normal, depth)
        offs = [sub(_rotate(stem, axis, a), stem) for a in list(angles) + [0.0]]
        along = norm(cross(axis, fr.normal))
        s0 = min(dot(o, along) for o in offs) - rad
        s1 = max(dot(o, along) for o in offs) + rad
        side = norm(cross(fr.normal, along))
        hw = width / 2
        pts = []
        for k in range(7):                           # one rounded end, then the other
            t = math.pi / 2 + math.pi * k / 6
            pts.append((s0 + hw * math.cos(t) + hw, hw * math.sin(t)))
        for k in range(7):
            t = -math.pi / 2 + math.pi * k / 6
            pts.append((s1 + hw * math.cos(t) - hw, hw * math.sin(t)))
        if s1 - s0 < width:
            pts = [(0.5 * (s0 + s1) + hw * math.cos(2 * math.pi * k / 12), hw * math.sin(2 * math.pi * k / 12)) for k in range(12)]
        pts3 = [add(p, add(add(mul(along, u), mul(side, v)), mul(fr.normal, 0.0012))) for u, v in pts]
        if dot(cross(sub(pts3[1], pts3[0]), sub(pts3[2], pts3[0])), fr.normal) < 0:
            pts3 = pts3[::-1]
        m.poly(pts3, [sw("face")] * len(pts3), fr.normal)
    root.add(Node("lever_slots", m))


# ganged switches (photographs): a second lever beside each and a bar across the lever tips; the
# auto-pilot masters' bar is striped yellow and black.  (switch ids, the twin's offset, striped)
GANGS = [(["sw_ts", "sw_ts2", "sw_horizon", "sw_horizon2"], 0.0, False),      # INSTRUMENTS: one bar
         (["sw_ap_m1", "sw_ap_m2", "sw_ap_m3", "sw_ap_m4"], 0.0, True)]


def gangs(root):
    by_id = {t[0]: t for t in SWITCHES}
    for ids, twin, striped in GANGS:
        sws = [by_id[i] for i in ids]
        fr, b, dref = sws[0][1], sws[0][3], sws[0][4]
        a_s = [t[2] for t in sws]
        if twin:
            n = toggle_node(ids[0] + "_twin", fr)
            n.at(fr.p(a_s[0] + twin, b)).rot(fr.right, 25, -25, 0, 1, dref)
            root.add(n)
            a_s.append(a_s[0] + twin)
        a0, a1 = min(a_s) - 0.018, max(a_s) + 0.018
        m = Mesh()
        segs = max(2, int((a1 - a0) / 0.03)) if striped else 1
        for k in range(segs):
            x0, x1 = a0 + (a1 - a0) * k / segs, a0 + (a1 - a0) * (k + 1) / segs
            col = ("yellow" if k % 2 == 0 else "knob_blk") if striped else "knob_blk"
            pts = lambda xa: [fr.vec(xa - (a0 + a1) / 2, yy, zz + TOGGLE_PIVOT) for yy, zz in ((-0.009, 0.052), (0.009, 0.052), (0.009, 0.068), (-0.009, 0.068))]
            p0, p1 = pts(x0), pts(x1)
            for q in range(4):
                m.poly([p0[q], p0[(q + 1) % 4], p1[(q + 1) % 4], p1[q]], [sw(col)] * 4)
            m.poly(p0[::-1], [sw(col)] * 4)
            m.poly(p1, [sw(col)] * 4)
        n = Pivoted(ids[0] + "_gang", m, fr, TOGGLE_PIVOT, TOGGLE_K)
        n.at(fr.p((a0 + a1) / 2, b)).rot(fr.right, 25, -25, 0, 1, dref)
        root.add(n)


def acoll_switches(root):
    for sid, (a, b), k, _label in ACOLL:
        fr = ROOF
        n = toggle_node(sid, fr)
        n.at(fr.p(a, b)).rot_keys(fr.right, [(0, -25), (1, 0), (2, 25)], "hs125/sw/acoll[%d]" % k)
        n.manip = ("ATTR_manip_command_axis hand %.4f %.4f %.4f hs125/lights/acoll%d_down hs125/lights/acoll%d_up "
                   "Anti-collision lights, %s: WHITE (up) / OFF / RED (down)") % (
            -fr.up[0] * 0.02, -fr.up[1] * 0.02, -fr.up[2] * 0.02, k, k, _label.lower())
        root.add(n)


def paint_acoll(P, small):
    (a0, b0), (a1, b1) = ACOLL[0][1], ACOLL[1][1]
    P.text(ROOF.px((a0 + a1) / 2, b0 + 0.075), "Anti Coll", small * 0.6)
    P.text(ROOF.px(a0, b0 + 0.045), "Upper", small * 0.55)
    P.text(ROOF.px(a1, b1 + 0.045), "Lower", small * 0.55)
    x0, y0 = ROOF.px((a0 + a1) / 2 - 0.03, b0 + 0.03)
    x1, y1 = ROOF.px((a0 + a1) / 2 + 0.03, b0 - 0.035)
    P.d.rectangle([x0, y0, x1, y1], fill=(120, 138, 150, 255))     # the blue-grey legend patch
    for txt, db in (("White", 0.02), ("Off", 0.0), ("Red", -0.022)):
        P.text(ROOF.px((a0 + a1) / 2, b0 + db), txt, small * 0.45)


def switches(root):
    acoll_switches(root)
    for sid, fr, a, b, dref, label, _pos in SWITCHES:
        fr = loc(fr, b)
        n = toggle_node(sid, fr)
        # +rotation about 'right' tips the lever towards -up, so ON (towards the legend top) is negative
        n.at(fr.p(a, b)).rot(fr.right, 25, -25, 0, 1, dref)
        n.manip = "ATTR_manip_toggle button 1 0 %s %s" % (dref, TIPS.get(sid) or "%s switch: %s / %s" % (label, _pos[0], _pos[1]))
        root.add(n)
    sid, fr, a, b, dref, label, _pos = START_SEL
    n = toggle_node(sid, fr)
    # +rotation about 'up' tips the lever towards +right: ENG 1 is to the left
    n.at(fr.p(a, b)).rot_keys(fr.up, [(0, 0), (1, -28), (2, 28)], dref)
    n.manip = "ATTR_manip_command_axis hand %.4f %.4f %.4f hs125/start/sel_right hs125/start/sel_left %s" % (
        fr.right[0] * 0.02, fr.right[1] * 0.02, fr.right[2] * 0.02, TIPS[sid])
    root.add(n)
    sid, fr, a, b, cmd, label, held = START_BTN
    m = Mesh()
    ring = lambda d, rad: [fr.vec(rad * math.cos(2 * math.pi * k / 12), rad * math.sin(2 * math.pi * k / 12), d) for k in range(12)]
    m.grid([ring(0.0, 0.026), ring(0.03, 0.026)], lambda i, j, p: sw("knob_red"),
           out_hint=lambda c: sub(c, fr.vec(0, 0, 0.015)), closed_j=True)
    m.poly(ring(0.03, 0.026), [sw("knob_red")] * 12, fr.normal)
    n = Node(sid, m)
    n.at(fr.p(a, b)).trans((0, 0, 0), fr.vec(0, 0, -0.015), 0, 1, held)
    n.manip = "ATTR_manip_command button %s %s" % (cmd, TIPS[sid])
    root.add(n)


AIRFOIL = [(1.0, 0.0), (0.75, 0.035), (0.5, 0.06), (0.3, 0.075), (0.12, 0.07), (0.03, 0.045), (0.0, 0.02),
           (0.0, 0.0)]                 # upper surface, trailing edge to leading edge; the underside is flat


def lever_mesh(knob, r=None):
    """A pedestal lever, its grip worn glossy and grubby by hands (WORN); r the surface's radius
    about its pivot."""
    r = r or PED_R
    top = r + 0.32
    return wear_mesh(_lever_mesh(knob, r), lambda p: (p[1] - (top - 0.1)) / 0.13)


def _lever_mesh(knob, r):
    """A pedestal lever drawn upright from its pivot, r below the surface.  Flat bars for the
    airbrake and throttles, a round rod for the handbrake (the user's description, Fig G)."""
    m = Mesh()
    top = r + 0.32
    if knob == "handbrake":           # a round rod, its grip a shroud with a thumb recess aft
        _tube(m, [(0.0, r - 0.05, 0.0), (0.0, top, 0.0)], 0.014, "lever", 10)
        m.cylinder((0.0, top - 0.02, 0.0), (0.0, top + 0.06, 0.0), 0.028, 0.026, sw("knob_blk"), segs=14)
        m.box((-0.012, top + 0.035, 0.02), (0.012, top + 0.062, 0.03), sw("lever"))      # the recess's lip
        m.cylinder((0.0, top + 0.06, 0.0), (0.0, top + 0.072, 0.0), 0.012, 0.012, sw("knob_red"), segs=10)  # button
        return m
    w, t = 0.013, 0.005               # flat bar, edge on to the direction of travel
    if knob == "airbrake":            # a flat bar, then the black cylinder handle across it (Fig G
        k0, k1 = r + 0.2, r + 0.27    # item 12), short enough to clear throttle 1 beside it
        m.box((-w, r - 0.05, -t), (w, k1, t), sw("lever"))
        _tube(m, [(-0.055, k1 + 0.03, 0.0), (0.055, k1 + 0.03, 0.0)], 0.03, "knob_blk", 14)
        return m
    m.box((-w, r - 0.05, -t), (w, top, t), sw("lever"))
    if knob == "throttle":            # a white plastic disc on top, its faces across (item 9)
        m.cylinder((-0.016, top + 0.04, 0.0), (0.016, top + 0.04, 0.0), 0.055, 0.055, sw("white"), segs=18)
    elif knob == "flap":              # a white "wing section" handle, flat side down; the button
        span, chord = 0.11, 0.12      # on top of the bar under it (item 13)
        sec = [(chord * (u - 0.5), 0.012 + chord * 3.4 * v) for u, v in AIRFOIL]   # very fat (user: 2x); leading edge forward
        for x0, x1 in ((-span / 2, span / 2),):
            ring0 = [(x0, top + y, z) for z, y in sec]
            ring1 = [(x1, top + y, z) for z, y in sec]
            m.grid([ring0, ring1], lambda i, j, p: sw("white"), out_hint=lambda c: sub(c, (0.0, top + 0.03, 0.0)),
                   closed_j=True)
            for ring, nx in ((ring0, -1.0), (ring1, 1.0)):
                pts = ring if dot(cross(sub(ring[1], ring[0]), sub(ring[2], ring[0])), (nx, 0, 0)) > 0 else ring[::-1]
                m.poly(pts, [sw("white")] * len(pts), (nx, 0.0, 0.0))
        m.cylinder((0.0, top - 0.005, 0.0), (0.0, top + 0.012, 0.0), 0.008, 0.008, sw("knob_red"), segs=8)
    return m


FLAP_IND = (0.26, 0.62, 0.03, 0.09)   # the flaps indicator (Fig G item 14): a, along the top, half width, half length;
                                      # in line with the flap lever and just forward of it (the user)
BIAS_GUARD = (0.035, 0.12, 0.08)      # the rudder bias override switch's guard: half width, length, height (over the toggle)


def paint_flap_indicator(P, small):
    a, along, w, L = FLAP_IND
    b = top_b(along)
    x0, y0 = PED.px(a - w, b + L)
    x1, y1 = PED.px(a + w, b - L)
    P.d.rectangle([x0, y0, x1, y1], fill=(40, 40, 42, 255), outline=(150, 150, 150, 255), width=2)
    for txt, f in (("UP", 0.0), ("15", 0.3), ("25", 0.5), ("50", 1.0)):
        bb = b + L * 0.85 - 2 * L * 0.85 * f
        P.line([PED.px(a + w + 0.004, bb), PED.px(a + w + 0.016, bb)], COL["white"], 3)
        P.text(PED.px(a + w + 0.04, bb), txt, small * 0.22)
    P.text(PED.px(a, b + L + 0.03), "FLAPS", small * 0.3)


def flap_indicator(root):
    """The flaps indicator's pointer: a white bar moving aft along the window as the flaps go down."""
    a, along, w, L = FLAP_IND
    fr = PED.at(top_b(along))
    m = Mesh()
    m.poly([fr.vec(-w * 0.8, -0.004, 0.0015), fr.vec(w * 0.8, -0.004, 0.0015), fr.vec(w * 0.8, 0.004, 0.0015),
            fr.vec(-w * 0.8, 0.004, 0.0015)], [sw("white")] * 4, fr.normal)
    n = Node("flap_ind_pointer", m)
    n.at(fr.p(a, top_b(along))).trans(fr.vec(0, L * 0.85, 0), fr.vec(0, -L * 0.85, 0), 0, 50,
                                      "sim/flightmodel2/wing/flap1_deg[0]")        # the flaps themselves, 0-50 deg
    n.light = (0, 1, LIGHTS)
    n.manip = tip_manip("Flaps indicator: UP / 15 / 25 / 50")
    root.add(n)


def bias_guard(root):
    """The rudder bias override switch's guard (the user): a red sheet-metal cover curved over the
    switch, hinged at its aft end, flipped up forward to reach the switch."""
    sid = "sw_rud_bias"
    t = next(t for t in SWITCHES if t[0] == sid)
    fr, a, b = loc(t[1], t[3]), t[2], t[3]
    r, L, h = BIAS_GUARD
    m = Mesh()
    rows = []
    for k in range(13):
        th = math.pi * k / 12
        rows.append([fr.vec(r * math.cos(th), y, 0.004 + h * math.sin(th)) for y in (0.0, L)])
    m.grid(rows, lambda i, j, p: sw("knob_red"), out_hint=lambda c: sub(c, mul(fr.normal, dot(c, fr.normal) * 0.0)))
    face_poly(m, [fr.vec(r * math.cos(math.pi * k / 12), L, 0.004 + h * math.sin(math.pi * k / 12)) for k in range(13)],
              [sw("knob_red")] * 13, fr.up)
    m.cylinder(fr.vec(-r - 0.01, 0.0, 0.01), fr.vec(r + 0.01, 0.0, 0.01), 0.008, 0.008, sw("lever"), segs=8)   # the hinge
    n = Node("rud_bias_guard", m)
    n.at(fr.p(a, b - L / 2)).rot(fr.right, 0, 105, 0, 1, "hs125/ui/rud_bias_guard")
    n.manip = "ATTR_manip_toggle hand 1 0 hs125/ui/rud_bias_guard RUDDER BIAS guard: lift to reach the switch"
    root.add(n)


def paint_aft_face(P, small):
    """The LP housing's legends (PLP): the PRESSN O'RIDE, X-FEED/TRANSFER and LP cock levers on its
    curve, the LP cocks' slots (the photograph of the pedestal out of the aircraft; the user)."""
    fr, R = PLP, LP_HOUSING[2]
    bdeg = lambda d: R * (math.radians(d) - math.pi / 4)
    for lid, a, b, _d, _l in COCKS:
        if b is not None:
            P.line([fr.px(a, bdeg(LP_DEG[0] - 4)), fr.px(a, bdeg(LP_DEG[1] + 4))], (10, 10, 10), 12, lit=False)
    P.text(fr.px(0.09, 0.17), "LP COCKS", small * 0.24)
    P.text(fr.px(0.19, bdeg(LP_DEG[1])), "OPEN", small * 0.2)
    P.text(fr.px(0.19, bdeg(LP_DEG[0])), "SHUT", small * 0.2)
    a, b = XFEED
    P.text(fr.px(a, 0.17), "X-FEED", small * 0.22)
    P.text(fr.px(a - 0.05, 0.05), "OFF", small * 0.18)
    P.text(fr.px(a - 0.05, -0.05), "TRANS", small * 0.18)


def levers(root):
    for lid, a, ph0, ph1, dref, v0, v1, label, knob, manip in LEVERS:
        n = Node(lid, lever_mesh(knob, PED_R if lid in ARC_LEVERS else PLATE_R + PLATE_RISE * 0.5))
        n.at(lever_pivot(lid, a))
        # +rotation about +x swings the top aft
        if manip == "handbrake":
            n.rot_keys((1, 0, 0), [(0, ph0), (1, (ph0 + ph1) / 2), (2, ph1)], dref)
        else:
            n.rot((1, 0, 0), ph0, ph1, v0, v1, dref)
        tip = {"lv_airbrake": "Airbrake lever: forward SHUT, aft OPEN", "lv_flap": "Flap lever: UP / 15 / 25 / 50, aft for more flap",
               "lv_park": "Handbrake: NORMAL / STANDBY / PARK"}.get(lid, label.title() + ": forward to open")
        if manip == "drag":
            dz = 0.045 if ph1 > ph0 else -0.045      # metres of drag for full travel
            n.manip = "ATTR_manip_drag_axis hand 0 0 %.3f %d %d %s %s" % (dz, v0, v1, dref, tip)
        elif manip == "handbrake":
            n.manip = ("ATTR_manip_command_axis hand 0 0 0.03 hs125/brake/handbrake_aft hs125/brake/handbrake_fwd "
                       "Handbrake: NORMAL forward, STANDBY, PARK aft")
        else:
            n.manip = ("ATTR_manip_command_axis hand 0 0 0.03 sim/flight_controls/flaps_down "
                       "sim/flight_controls/flaps_up " + tip)
        root.add(n)
    for lid, a, b, dref, label in COCKS:
        if b is None:                                   # an HP cock: down the slope from its centre
            m = Mesh()
            m.box((-0.008, PED_R - 0.06, -0.006), (0.008, PED_R + 0.14, 0.006), sw("lever"))
            m.cylinder((0.0, PED_R + 0.12, 0.0), (0.0, PED_R + 0.22, 0.0), 0.024, 0.022, sw("knob_red"), segs=14)
            n = Node(lid, wear_mesh(m, lambda p: (p[1] - PED_R - 0.1) / 0.1))
            n.at((a, PED_CY, PED_CZ)).rot((1, 0, 0), HP_DEG[1], HP_DEG[0], 0, 1, dref)
            n.manip = "ATTR_manip_toggle hand 1 0 %s %s: up the slot OPEN, down SHUT" % (dref, label.title().replace("Hp", "HP"))
            root.add(n)
            continue
        # an LP cock: a lever from its housing's axis, up its curve OPEN, down SHUT
        R = LP_HOUSING[2]
        m = Mesh()
        m.box((-0.007, R - 0.04, -0.005), (0.007, R + 0.09, 0.005), sw("lever"))
        m.cylinder((0.0, R + 0.07, 0.0), (0.0, R + 0.15, 0.0), 0.02, 0.019, sw("knob_red"), segs=12)
        n = Node(lid, wear_mesh(m, lambda p, R=R: (p[1] - R - 0.06) / 0.08))
        n.at((a, -2.0, PED_AFT)).rot((1, 0, 0), 90 - LP_DEG[0], 90 - LP_DEG[1], 0, 1, dref)
        n.manip = "ATTR_manip_toggle hand 1 0 %s %s: up OPEN, down SHUT" % (dref, label.title().replace("Lp", "LP"))
        root.add(n)
        continue
        fr = PAFT
        # (design guide 4); k keeps the knob's travel near the tables' 30 degrees at the face
        depth, k = (0.25, 0.32) if "hp" in lid else (0.12, 0.45)
        m = Mesh()
        _tube(m, [fr.vec(0, 0, depth - 0.03), fr.vec(0, 0, depth + 0.09)], 0.01, "lever", 8)
        _tube(m, [fr.vec(0, 0, depth + 0.06), fr.vec(0, 0, depth + 0.13)], 0.024, "knob_red", 14)   # cylindrical handle
        n = Pivoted(lid, m, fr, depth, k, slot=(0.01, 0.03))
        # +rotation about 'right' tips the lever towards -up: OPEN (towards the top) is negative
        n.at(fr.p(a, b)).rot(fr.right, 30, -30, 0, 1, dref)
        n.manip = "ATTR_manip_toggle hand 1 0 %s %s: up OPEN, down SHUT" % (dref, label.replace("HP", "HP").title().replace("Hp", "HP").replace("Lp", "LP"))
        root.add(n)
    flap_indicator(root)
    bias_guard(root)


def pedestal_body(root):
    """The pedestal (design guide "Centre pedestal"): its top and aft curve (the painted strip PED
    down the middle, plain shoulders), its sides to the plan (ped_x), the front, the aft face
    (PAFT), the LP cocks' rounded housing low on the aft face, and the throttle plate."""
    m = Mesh()
    T0, T1 = PED_S_OFF, PED_S_OFF + 2.0                  # the painted strip's extent along the surface
    ss = [_S1 * k / 40 for k in range(41)] + [_S1 + (_S2 - _S1) * k / 24 for k in range(1, 25)]
    ss = sorted(set(ss + [T0, T1]))
    P_ = lambda s_, x: add(ped_point(s_)[0], (x, 0.0, 0.0))
    xl = lambda s_: ped_x(ped_point(s_)[0][2], -1)
    xr = lambda s_: ped_x(ped_point(s_)[0][2], 1)
    out = lambda c: sub(c, (c[0], PED_CY, min(c[2], PED_CZ))) if c[2] > PED_CZ else (0.0, 1.0, 0.0)
    painted = [s_ for s_ in ss if T0 <= s_ <= T1]
    m.grid([[P_(s_, x) for x in (-0.42, -0.21, 0.0, 0.21, 0.42)] for s_ in painted],
           lambda i, j, p: PED.uv(dot(p, (1, 0, 0)), 1.0 - (painted[i] - PED_S_OFF)), out_hint=out)
    for part in ([s_ for s_ in ss if s_ <= T0], [s_ for s_ in ss if s_ >= T1]):
        if len(part) > 1:
            m.grid([[P_(s_, -0.42), P_(s_, 0.42)] for s_ in part], lambda i, j, p: sw("panel"), out_hint=out)
    for side in (-1, 1):                                  # the shoulders outside the strip
        rows = [[P_(s_, side * 0.42), P_(s_, (xl if side < 0 else xr)(s_))] for s_ in ss]
        m.grid(rows, lambda i, j, p: sw("panel"), out_hint=out)
    # the sides, from the floor up to the top's edge, to the plan
    for side in (-1, 1):
        xf = xl if side < 0 else xr
        rows = [[(xf(s_), -2.0, ped_point(s_)[0][2]), (xf(s_), ped_point(s_)[0][1], ped_point(s_)[0][2])] for s_ in ss]
        m.grid(rows, lambda i, j, p: sw("panel"), out_hint=lambda c, sd=side: (sd, 0.0, 0.0))
    # the front (under the radio console's foot) and the aft face
    face_poly(m, [(ped_x(PED_Z0, -1), -2.0, PED_Z0), (ped_x(PED_Z0, 1), -2.0, PED_Z0), (ped_x(PED_Z0, 1), PED_TOP, PED_Z0),
                  (ped_x(PED_Z0, -1), PED_TOP, PED_Z0)], [sw("panel")] * 4, (0.0, 0.0, -1.0))
    xa, xb = ped_x(PED_AFT, -1), ped_x(PED_AFT, 1)
    aft = [(xa, -2.0), (xb, -2.0), (xb, PED_CY), (xa, PED_CY)]
    face_poly(m, [(x, y, PED_AFT) for x, y in aft], [PAFT.uv(x, y - PAFT.origin[1]) for x, y in aft], (0.0, 0.0, 1.0))
    # the LP cocks' housing: a quarter cylinder along the aft face's foot (its art PLP), its ends flat
    lx0, lx1, R = LP_HOUSING
    ths = [math.pi / 2 * k / 16 for k in range(17)]
    bb = lambda th: max(PLP.b0, min(PLP.b1, R * (th - math.pi / 4)))
    m.grid([[(x, -2.0 + R * math.sin(th), PED_AFT + R * math.cos(th)) for x in (lx0, (lx0 + lx1) / 2, lx1)] for th in ths],
           lambda i, j, p: PLP.uv(p[0], bb(ths[i])), out_hint=lambda c: (0.0, c[1] + 2.0, c[2] - PED_AFT))
    for x, sd in ((lx0, -1), (lx1, 1)):
        face_poly(m, [(x, -2.0, PED_AFT)] + [(x, -2.0 + R * math.sin(th), PED_AFT + R * math.cos(th)) for th in ths],
                  [sw("panel")] * (len(ths) + 1), (sd, 0.0, 0.0))
    n = Node("pedestal_body", m)
    n.light = (0, 1, LIGHTS)
    root.add(n)
    # the throttle plate: a flat sheet, very slightly arched, screwed on over its cutout (the user)
    pm = Mesh()
    zs = [PED_Z0 + PLATE_Z[0] + (PLATE_Z[1] - PLATE_Z[0]) * k / 16 for k in range(17)]
    xs = [PLATE_X[0] + (PLATE_X[1] - PLATE_X[0]) * k / 6 for k in range(7)]
    pm.grid([[(x, plate_y(z), z) for x in xs] for z in zs],
            lambda i, j, p: PED.uv(xs[j], top_b(zs[i] - PED_Z0)), out_hint=lambda c: (0.0, 1.0, 0.0))
    for x in (PLATE_X[0], PLATE_X[1]):                    # its edges, down to the top
        face_poly(pm, [(x, PED_TOP, zs[0]), (x, PED_TOP, zs[-1]), (x, plate_y(zs[-1]), zs[-1]), (x, plate_y(zs[0]), zs[0])],
                  [sw("panel")] * 4, (1.0 if x > 0 else -1.0, 0.0, 0.0))
    for z in (zs[0], zs[-1]):
        face_poly(pm, [(PLATE_X[0], PED_TOP, z), (PLATE_X[1], PED_TOP, z), (PLATE_X[1], plate_y(z), z), (PLATE_X[0], plate_y(z), z)],
                  [sw("panel")] * 4, (0.0, 0.0, 1.0 if z > PLATE_CZ else -1.0))
    for x in (PLATE_X[0] + 0.03, PLATE_X[1] - 0.03):      # its screws
        for z in (zs[0] + 0.03, zs[-1] - 0.03):
            pm.cylinder((x, plate_y(z), z), (x, plate_y(z) + 0.006, z), 0.012, 0.012, sw("lever"), segs=8)
    n = Node("throttle_plate", pm)
    n.light = (0, 1, LIGHTS)
    root.add(n)


def digit_dref(i):
    return "%s[%d]" % (RADIO_DIGITS2, i - 100) if i >= 100 else "%s[%d]" % (RADIO_DIGITS, i)


DRUM_BULGE = 0.004               # a counter drum's face curves this far out between its window's edges
DRUM_FRAME = (0.0015, 0.003, 0.006)   # the window's surround: gap to the digit, width, height


def counter_window(root, fr, name, a0, b, pitch, n, w=None, h=None):
    """The raised surround of a counter's window (the user: relief on counters): a black frame
    standing off the panel round its n drums, from a0 at the given pitch, and a bar between each
    pair of drums where there is room."""
    w, h = w or DIGIT_W, h or DIGIT_H
    g, fw, fh = DRUM_FRAME
    span = (n - 1) * pitch
    m = counter_window_mesh(fr, span + w, h)
    bar = pitch - w - 2 * g
    for k in range(n - 1):
        if bar > 0.0015:
            c = (k + 0.5) * pitch - span / 2
            m.merge(box_mesh(fr, c - bar / 2, -h / 2 - g, c + bar / 2, h / 2 + g, fh))
    node = Node(name + "_window", m)
    node.at(fr.p(a0 + span / 2, b))
    root.add(node)


def box_mesh(fr, a0, b0, a1, b1, h):
    """A black block on the frame from (a0, b0) to (a1, b1), h proud."""
    m = Mesh()
    c = [(a0, b0), (a1, b0), (a1, b1), (a0, b1)]
    face_poly(m, [fr.vec(x, y, h) for x, y in c], [sw("face")] * 4, fr.normal)
    for (xa, ya), (xb, yb) in zip(c, c[1:] + c[:1]):
        out = norm(add(mul(fr.right, (xa + xb) / 2 - (a0 + a1) / 2), mul(fr.up, (ya + yb) / 2 - (b0 + b1) / 2)))
        face_poly(m, [fr.vec(xa, ya, 0.0), fr.vec(xb, yb, 0.0), fr.vec(xb, yb, h), fr.vec(xa, ya, h)], [sw("face")] * 4, out)
    return m


def counter_window_mesh(fr, w, h):
    """A rectangular window frame round w x h (centred), DRUM_FRAME wide and high."""
    g, fw, fh = DRUM_FRAME
    m = Mesh()
    xi, yi = w / 2 + g, h / 2 + g
    xo, yo = xi + fw, yi + fw
    inner = [(-xi, -yi), (xi, -yi), (xi, yi), (-xi, yi)]
    outer = [(-xo, -yo), (xo, -yo), (xo, yo), (-xo, yo)]
    for k in range(4):
        i0, i1, o0, o1 = inner[k], inner[(k + 1) % 4], outer[k], outer[(k + 1) % 4]
        face_poly(m, [fr.vec(*o0, fh), fr.vec(*o1, fh), fr.vec(*i1, fh), fr.vec(*i0, fh)], [sw("face")] * 4, fr.normal)
        mid = ((i0[0] + i1[0]) / 2, (i0[1] + i1[1]) / 2)
        inward = norm(add(mul(fr.right, -mid[0]), mul(fr.up, -mid[1])))
        face_poly(m, [fr.vec(*i0, 0.0), fr.vec(*i1, 0.0), fr.vec(*i1, fh), fr.vec(*i0, fh)], [sw("face")] * 4, inward)
        face_poly(m, [fr.vec(*o0, 0.0), fr.vec(*o1, 0.0), fr.vec(*o1, fh), fr.vec(*o0, fh)], [sw("face")] * 4,
                  mul(inward, -1))
    return m


def digit_glyphs(root, fr, name, a, b, dref, w=None, h=None):
    """One counter digit: ten glyph faces, each shown only at its value, curved like the drum they
    are printed on, in a raised window."""
    gx, gy, gw, gh = GLYPH
    w, h = w or DIGIT_W, h or DIGIT_H
    pos = Node(name)
    pos.at(fr.p(a, b, 0.002))
    strips = 6
    for dgt in range(10):
        m = Mesh()
        u0, u1 = (gx + dgt * gw + 4) / TEX, (gx + (dgt + 1) * gw - 4) / TEX
        v0, v1 = 1.0 - (gy + gh - 3) / TEX, 1.0 - (gy + 3) / TEX
        for k in range(strips):
            t0, t1 = k / strips, (k + 1) / strips
            ang = lambda t: (t - 0.5) * math.radians(110)
            y = lambda t: h / 2 * math.sin(ang(t)) / math.sin(math.radians(55))
            z = lambda t: DRUM_BULGE * (math.cos(ang(t)) - math.cos(math.radians(55))) / (1 - math.cos(math.radians(55)))
            tm = (t0 + t1) / 2
            nrm = norm(add(mul(fr.normal, math.cos(ang(tm))), mul(fr.up, math.sin(ang(tm)))))
            m.poly([fr.vec(-w / 2, y(t0), z(t0)), fr.vec(w / 2, y(t0), z(t0)), fr.vec(w / 2, y(t1), z(t1)),
                    fr.vec(-w / 2, y(t1), z(t1))],
                   [(u0, v0 + (v1 - v0) * t0), (u1, v0 + (v1 - v0) * t0), (u1, v0 + (v1 - v0) * t1),
                    (u0, v0 + (v1 - v0) * t1)], nrm)
        g = Node("%s_%d" % (name, dgt), m)
        g.hide(-1, dgt - 0.5, dref).hide(dgt + 0.5, 99, dref)
        g.light = (0, 1, LIGHTS)
        pos.add(g)
    root.add(pos)


def paint_radio_switches(P, small):
    R = RLEFT
    x0, y0 = R.px(RSP_PLATE[0], RSP_B + RADIO_PLATE_H)
    x1, y1 = R.px(RSP_PLATE[1], RSP_B - RADIO_PLATE_H)
    P.d.rectangle([x0, y0, x1, y1], fill=(44, 46, 48, 255), outline=(110, 110, 110, 255), width=3)
    for _id, a, _d, label, states in RADIO_SW:
        P.text(R.px(a + 0.04, RSP_B + 0.022), label + (" " + states[-1] if len(states) == 3 else ""), small * 0.32)
        P.text(R.px(a + 0.04, RSP_B - 0.022), states[0], small * 0.32)
        if len(states) == 3:
            P.text(R.px(a + 0.045, RSP_B), states[1], small * 0.28)
    a, b = VERT_GYRO
    x0, y0 = R.px(a - 0.085, b + RADIO_PLATE_H)
    x1, y1 = R.px(a + 0.085, b - RADIO_PLATE_H)
    P.d.rectangle([x0, y0, x1, y1], fill=(44, 46, 48, 255), outline=(110, 110, 110, 255), width=3)
    P.text(R.px(a, b + 0.033), "VERT GYRO", small * 0.3)
    P.text(R.px(a, b - 0.031), "PUSH FAST ERECTION", small * 0.24)
    P.text(MAIN.px(HORN_ISO_AB[0], HORN_ISO_AB[1] - 0.05), "HORN\nISOLATE", small * 0.8, mixed=True)


def radio_switches(root):
    fr = RLEFT
    for sid, a, dref, label, states in RADIO_SW:
        n = toggle_node(sid, fr)
        if len(states) == 3:
            n.at(fr.p(a, RSP_B)).rot_keys(fr.right, [(0, 25), (1, 0), (2, -25)], dref)
            n.manip = "ATTR_manip_command_axis hand %.4f %.4f %.4f hs125/rad/marker_up hs125/rad/marker_down %s" % (
                fr.up[0] * 0.02, fr.up[1] * 0.02, fr.up[2] * 0.02, "MKR switch: HI / OFF / LO")
        else:
            n.at(fr.p(a, RSP_B)).rot(fr.right, 25, -25, 0, 1, dref)
            n.manip = "ATTR_manip_toggle hand 1 0 %s %s switch: %s / %s" % (dref, label, states[0], states[1])
        root.add(n)
    # VERT GYRO: a square amber light that is also the fast-erection pushbutton
    a, b = VERT_GYRO
    m = Mesh()
    lo, hi = fr.vec(-0.032, -0.022, 0.0), fr.vec(0.032, 0.022, 0.014)
    m.box(tuple(min(x, y) for x, y in zip(lo, hi)), tuple(max(x, y) for x, y in zip(lo, hi)), sw("knob_blk"))
    bez = Node("vert_gyro_bezel", m)
    bez.at(fr.p(a, b))
    root.add(bez)
    m = Mesh()
    lo, hi = fr.vec(-0.026, -0.016, 0.014), fr.vec(0.026, 0.016, 0.02)
    m.box(tuple(min(x, y) for x, y in zip(lo, hi)), tuple(max(x, y) for x, y in zip(lo, hi)), sw("amber"))
    n = Node("lt_vert_gyro", m)
    n.at(fr.p(a, b)).trans((0, 0, 0), fr.vec(0, 0, -0.005), 0, 1, "hs125/rad/vg_held")
    n.light = (0, 1, "hs125/lt/vert_gyro")
    n.manip = ("ATTR_manip_command button hs125/rad/vg_erect VERT GYRO: hold for fast erection; the light "
               "flashes when the gyro is erect, steady while it is erecting")
    root.add(n)


def radios(root):
    radio_switches(root)
    for rid, label, b, first, n, _dp, coarse, fine in RADIOS:
        fr = RLEFT
        counter_window(root, fr, rid, DIGIT_A0, b, DIGIT_PITCH, n)
        for k in range(n):
            digit_glyphs(root, fr, "%s_d%d" % (rid, k), DIGIT_A0 + k * DIGIT_PITCH, b, digit_dref(first + k))
        for r, h, cmds, what in ((0.027, 0.028, coarse, "coarse"), (0.017, 0.05, fine, "fine")):
            if not cmds:
                continue
            kn = Node("%s_%s" % (rid, what), knob_mesh(fr, r, h, "knob_blk"))
            kn.at(fr.p(RADIO_TUNE_A, b))
            kn.manip = "ATTR_manip_command_knob hand %s %s %s: %s tuning" % (cmds[0], cmds[1], label, what)
            root.add(kn)
        if rid in RADIO_PWR:
            # VOL-OFF: a small cap on the fine knob that stands up when on
            dref, tip = RADIO_PWR[rid]
            cap = Node(rid + "_pwr", knob_mesh(fr, 0.018, 0.02, "knob_blk", 10))
            cap.at(fr.p(RADIO_VOL_A, b)).trans((0, 0, 0), fr.vec(0, 0, 0.008), 0, 1, dref)
            cap.manip = "ATTR_manip_toggle hand 1 0 %s %s" % (dref, tip)
            root.add(cap)


# ------------------------------------------------------------------ navigation radio (PN Pt I Ch 14)
FUEL_DEICE_SW = (0.90, 1.62)       # MAIN: FUEL DE-ICE AUTO / OFF / MANUAL, between the LP PUMP switches (Fig D item 10)
# IFF controller and coder on the co-pilot's side console: (id, a, b, dataref, legend, positions)
# (SIDEI a, b: a outboard, b forward down the slope)
IFF_ROTARIES = [("iff_left", -0.18, 0.12, "hs125/iff/left", "hs125/iff/left_cw", "hs125/iff/left_ccw",
                 ["OFF", "STD BY", "NORM"]),
                ("iff_right", 0.0, 0.12, "hs125/iff/right", "hs125/iff/right_cw", "hs125/iff/right_ccw",
                 ["OUT", "MODE 2", "EMERG"])]
IFF_ROT_DEG = [-45, 0, 45]
IFF_SWITCHES = [("sw_iff_mode3", 0.14, 0.13, "hs125/iff/mode3", "MODE 3", ("OUT", "MODE 3"))]
IFF_IP = (0.23, 0.13)
IFF_CODE = (-0.21, -0.14)           # first of the four Mode 3 code wheels
IFF_CODE_PITCH = 0.07


def paint_uhf(P, small):
    fr = RRIGHT
    # the Decca flight log controller: a finger-dial of ten holes, four lamps
    a, b, r = DECCA
    c = fr.px(a, b)
    P.disc(c, r * PPF * 1.15, (44, 46, 48), outline=(110, 110, 110, 255), width=3)
    P.disc(c, r * PPF, (20, 20, 21), outline=(160, 160, 160, 255), width=2)
    for k in range(10):
        P.disc(polar(c, r * PPF * 0.72, -150 + 30 * k), r * PPF * 0.16, (70, 72, 74))
    for k in range(4):
        P.disc(fr.px(0.12 + 0.06 * (k % 2), b + 0.04 - 0.07 * (k // 2)), 0.018 * PPF, (90, 30, 20), lit=(180, 60, 30))
    P.text(fr.px(a, b + r + 0.03), "DECCA", small * 0.34)
    # the Mk 7 compass controller: its white windows (Fig G item 8)
    x0, y0 = fr.px(-0.26, -0.03)
    x1, y1 = fr.px(0.26, -0.27)
    P.d.rectangle([x0, y0, x1, y1], fill=(44, 46, 48, 255), outline=(110, 110, 110, 255), width=3)
    P.text(fr.px(0.0, -0.05), "COMPASS CONTROLLER", small * 0.32)
    a0, a1, b0, b1 = UHF_PLATE
    x0, y0 = fr.px(a0, b1)
    x1, y1 = fr.px(a1, b0)
    P.d.rectangle([x0, y0, x1, y1], fill=(44, 46, 48, 255), outline=(110, 110, 110, 255), width=3)
    for k, (a, b) in enumerate(UHF_MANUAL):          # the MANUAL windows (digits: uhf_controls)
        x0, y0 = fr.px(a - 0.017, UHF_WIN_B + 0.019)
        x1, y1 = fr.px(a + 0.017, UHF_WIN_B - 0.019)
        P.d.rectangle([x0, y0, x1, y1], fill=(8, 8, 8, 255), outline=(120, 120, 120, 255), width=2)
    P.disc(fr.px((UHF_MANUAL[2][0] + UHF_MANUAL[3][0]) / 2, UHF_WIN_B - 0.012), 0.003 * PPF, (230, 230, 230))
    P.text(fr.px((UHF_MANUAL[0][0] + UHF_MANUAL[-1][0]) / 2, b1 - 0.115), "MANUAL", small * 0.36)
    a, b, r = UHF_CHAN
    c = fr.px(a, b)
    P.disc(c, r * PPF, (25, 25, 26), outline=(150, 150, 150, 255), width=2)
    for k, deg in enumerate(UHF_CHAN_DEG):
        P.text(polar(c, r * PPF * 0.8, deg), str(k + 1) if k < 18 else "GM"[k - 18], small * 0.26)
    P.text(fr.px(a, b - r - 0.025), "CHAN", small * 0.36)
    P.text(fr.px(a0 + 0.02, (b0 + b1) / 2), "U\nH\nF", small * 0.4)
    a, b = UHF_MODE
    c = fr.px(a, b)
    for name, deg in zip(("OFF", "T/R", "T/R+G", "ADF"), UHF_MODE_DEG):
        P.text(polar(c, 0.05 * PPF, deg), name, small * 0.3)
    P.text(fr.px(UHF_VOL[0], UHF_VOL[1] - 0.035), "VOL", small * 0.32)
    # the HF controller: a frequency window over its four knobs, the function switch, RF SENS
    a0, a1, b0, b1 = HF_PLATE
    x0, y0 = fr.px(a0, b1)
    x1, y1 = fr.px(a1, b0)
    P.d.rectangle([x0, y0, x1, y1], fill=(44, 46, 48, 255), outline=(110, 110, 110, 255), width=3)
    P.text(fr.px(a0 + 0.02, b1 - 0.016), "HF", small * 0.36)
    x0, y0 = fr.px(HF_FREQ[0][0] - 0.012, b1 - 0.03)
    x1, y1 = fr.px(HF_FREQ[-1][0] + 0.012, b1 - 0.06)
    P.d.rectangle([x0, y0, x1, y1], fill=(8, 8, 8, 255), outline=(120, 120, 120, 255), width=2)
    P.text(fr.px((HF_FREQ[0][0] + HF_FREQ[-1][0]) / 2, b1 - 0.045), "0 5 . 6 8 0", small * 0.36)
    P.text(fr.px((HF_FREQ[0][0] + HF_FREQ[-1][0]) / 2, HF_FREQ[0][1] - 0.028), "MC", small * 0.28)
    c = fr.px(*HF_FUNC)
    for name, deg in zip(("OFF", "USB", "LSB", "AM", "DATA", "CW"), (-100, -60, -20, 20, 60, 100)):
        P.text(polar(c, 0.038 * PPF, deg), name, small * 0.24)
    P.text(fr.px(HF_SENS[0], HF_SENS[1] - 0.03), "RF SENS", small * 0.26)


def uhf_controls(root):
    """The UHF controller (PN Pt I Ch 13 para 6), worked through COM 2 by the radio script: the
    four MANUAL knobs under their digit windows, the CHAN selector (1-18, G, M), the function
    switch, VOL; the HF controller's knobs (drawn, not worked); the Decca controller's dial."""
    f = RRIGHT

    def pointer_knob(name, a, b, r, h):
        m = knob_mesh(f, r, h, "knob_blk")
        m.poly([f.vec(-0.0035, r * 0.2, h + 0.0005), f.vec(0.0035, r * 0.2, h + 0.0005),
                f.vec(0.0035, r * 0.9, h + 0.0005), f.vec(-0.0035, r * 0.9, h + 0.0005)], [sw("white")] * 4, f.normal)
        n = Node(name, m)
        n.at(f.p(a, b))
        return n

    for k, (a, b) in enumerate(UHF_MANUAL):
        counter_window(root, f, "uhf_man%d" % k, a, UHF_WIN_B, 0.0, 1, w=0.026, h=0.032)   # a window over each knob
        digit_glyphs(root, f, "uhf_man_d%d" % k, a, UHF_WIN_B, "%s[%d]" % (RADIO_DIGITS3, k), w=0.026, h=0.032)
        n = pointer_knob("uhf_man%d" % k, a, b, 0.018, 0.022)
        n.rot(f.normal, 0, -324, 0, 9, "%s[%d]" % (RADIO_DIGITS3, k))
        n.manip = ("ATTR_manip_command_knob hand hs125/uhf/man%d_cw hs125/uhf/man%d_ccw UHF MANUAL frequency, %s"
                   % (k + 1, k + 1, ("hundreds (2-3)", "tens", "units", "tenths")[k]))
        root.add(n)
    a, b, r = UHF_CHAN
    n = pointer_knob("uhf_chan", a, b, 0.03, 0.03)
    n.rot_keys(f.normal, [(k + 1, -d) for k, d in enumerate(UHF_CHAN_DEG)], "hs125/uhf/chan")
    n.manip = ("ATTR_manip_command_knob hand hs125/uhf/chan_cw hs125/uhf/chan_ccw UHF CHAN: presets 1-18 (each a "
               "VHF frequency for COM 2), G 121.5, M the MANUAL frequency")
    root.add(n)
    n = pointer_knob("uhf_mode", UHF_MODE[0], UHF_MODE[1], 0.022, 0.025)
    n.rot_keys(f.normal, [(k, -d) for k, d in enumerate(UHF_MODE_DEG)], "hs125/uhf/mode")
    n.manip = "ATTR_manip_command_knob hand hs125/uhf/mode_cw hs125/uhf/mode_ccw UHF function: OFF / T/R / T/R+G / ADF (30 s warm-up)"
    root.add(n)
    n = pointer_knob("uhf_vol", UHF_VOL[0], UHF_VOL[1], 0.018, 0.02)
    n.rot(f.normal, 135, -135, 0, 1, "hs125/uhf/vol")
    n.manip = "ATTR_manip_command_knob hand hs125/uhf/vol_cw hs125/uhf/vol_ccw UHF VOL"
    root.add(n)
    # HF (not worked)
    rows = [(a, b, 0.014, 0.018, "HF frequency selector") for a, b in HF_FREQ]
    rows += [(HF_FUNC[0], HF_FUNC[1], 0.02, 0.022, "HF function: OFF / USB / LSB / AM / DATA / CW"),
             (HF_SENS[0], HF_SENS[1], 0.016, 0.02, "HF RF SENS")]
    for k, (a, b, r, h, tip) in enumerate(rows):
        n = pointer_knob("hf_knob%d" % k, a, b, r, h)
        n.manip = tip_manip(tip + " (the HF set is not worked)")
        root.add(n)
    n = Node("decca_knob", knob_mesh(f, 0.022, 0.025, "knob_blk"))
    n.at(f.p(DECCA[0], DECCA[1]))
    n.manip = tip_manip("Decca flight log controller (not worked)")
    root.add(n)


def paint_radio(P, small):
    fr = MAIN
    # course window above the RMS
    a, b = COURSE_WIN
    cw, ch, cp = CRS_DIGIT
    x0, y0 = fr.px(a - cw * 0.7, b + ch * 0.62)
    x1, y1 = fr.px(a + 2 * cp + cw * 0.7, b - ch * 0.62)
    P.d.rectangle([x0, y0, x1, y1], fill=COL["face"] + (255,), outline=(95, 95, 95, 255), width=2)
    pass                                  # the course window is inside the RMS dial: no legend
    P.text(fr.px(COURSE_KNOB[0], COURSE_KNOB[1] - 0.035), "CRS", small * 0.45)
    P.text(MAIN.px(-1.244, 1.475), "MARKER", small * 0.5)
    # marker switch on the console
    fr = MAIN
    a, b = FUEL_DEICE_SW
    P.text(fr.px(a, b + 0.078), "FUEL DE-ICE", small * 0.45)
    P.text(fr.px(a, b + 0.046), "AUTO", small * 0.42)
    P.text(fr.px(a, b - 0.05), "MANUAL", small * 0.42)
    # side console: IFF controller (forward) and coder (aft), two units on the slope (Fig F 5, 6)
    fr = SIDEI
    for b0_, b1_ in ((0.25, 0.02), (-0.02, -0.25)):
        x0, y0 = fr.px(-0.27, b0_)
        x1, y1 = fr.px(0.27, b1_)
        P.d.rectangle([x0, y0, x1, y1], fill=(40, 42, 44, 255), outline=(110, 110, 110, 255), width=3)
    P.text(fr.px(-0.09, 0.232), "IFF Mk 10", small * 0.45)
    for _id, a, b, _d, _up, _dn, names in IFF_ROTARIES:
        c = fr.px(a, b)
        for name, deg in zip(names, IFF_ROT_DEG):
            P.text(polar(c, 0.075 * PPF, deg), name.replace(" ", "\n"), small * 0.45)
    for _id, a, b, _d, _name, (off, on) in IFF_SWITCHES:
        P.text(fr.px(a, b - 0.062), off, small * 0.5)
        P.text(fr.px(a, b + 0.052), on, small * 0.5)
    P.text(fr.px(IFF_IP[0], IFF_IP[1] - 0.062), "I/P", small * 0.6)
    a, b = IFF_CODE
    x0, y0 = fr.px(a - 0.04, b + 0.045)
    x1, y1 = fr.px(a + 3 * IFF_CODE_PITCH + 0.04, b - 0.045)
    P.d.rectangle([x0, y0, x1, y1], fill=COL["face"] + (255,), outline=(95, 95, 95, 255), width=2)
    P.text(fr.px(a + 1.5 * IFF_CODE_PITCH, b + 0.075), "MODE 3 CODE", small * 0.5)
    P.text(fr.px(IFF_SWITCHES[0][1], -0.235), "RADIO SWITCH", small * 0.35)


def nav_radio(root):
    # course window and knob on the RMS
    a, b = COURSE_WIN
    cw, ch, cp = CRS_DIGIT
    counter_window(root, MAIN, "rms_crs", a, b, cp, 3, cw, ch)
    for k in range(3):
        digit_glyphs(root, MAIN, "rms_crs_d%d" % k, a + k * cp, b, digit_dref(14 + k), cw, ch)
    kn = Node("rms_crs_knob", knob_mesh(MAIN, 0.02, 0.02, "knob_blk"))
    kn.at(MAIN.p(*COURSE_KNOB))
    kn.manip = "ATTR_manip_command_knob hand sim/radios/obs1_up sim/radios/obs1_down RMS course: set the VOR radial"
    root.add(kn)
    # MARKER HI-OFF-LO
    fr = RRIGHT
    # FUEL DE-ICE on the co-pilot's panel: 2 AUTO (up), 1 OFF, 0 MANUAL (down), as the MARKER switch
    fr = MAIN
    a, b = FUEL_DEICE_SW
    n = toggle_node("sw_fuel_deice", fr)
    n.at(fr.p(a, b)).rot_keys(fr.right, [(0, 25), (1, 0), (2, -25)], "hs125/sw/fuel_deice")
    n.manip = "ATTR_manip_command_axis hand %.4f %.4f %.4f hs125/fuel/deice_up hs125/fuel/deice_down %s" % (
        fr.up[0] * 0.02, fr.up[1] * 0.02, fr.up[2] * 0.02, "FUEL DE-ICE switch: AUTO / OFF / MANUAL")
    root.add(n)
    # IFF on the starboard console's slope (Fig F items 5 and 6)
    fr = SIDEI
    for rid, a, b, dref, up, dn, names in IFF_ROTARIES:
        m = knob_mesh(fr, 0.03, 0.02, "knob_blk")
        m.poly([fr.vec(-0.004, 0.0, 0.0201), fr.vec(0.004, 0.0, 0.0201), fr.vec(0.004, 0.036, 0.0201),
                fr.vec(-0.004, 0.036, 0.0201)], [sw("white")] * 4, fr.normal)       # the pointer line
        n = Node(rid, m)
        n.at(fr.p(a, b)).rot_keys(fr.normal, [(k, -d) for k, d in enumerate(IFF_ROT_DEG)], dref)
        n.manip = "ATTR_manip_command_knob hand %s %s IFF %s: %s" % (up, dn, "mode" if rid == "iff_left" else "mode 2 / emergency",
                                                                      " / ".join(names))
        root.add(n)
    for sid, a, b, dref, label, (off, on) in IFF_SWITCHES:
        n = toggle_node(sid, fr)
        n.at(fr.p(a, b)).rot(fr.right, 25, -25, 0, 1, dref)
        n.manip = "ATTR_manip_toggle hand 1 0 %s %s switch: %s / %s" % (dref, label, off, on)
        root.add(n)
    n = toggle_node("sw_iff_ip", fr)
    n.at(fr.p(*IFF_IP)).rot(fr.right, 0, -25, 0, 1, "hs125/iff/ip")
    n.manip = "ATTR_manip_command button hs125/iff/ip I/P: identification of position (spring-loaded)"
    root.add(n)
    a, b = IFF_CODE
    counter_window(root, fr, "iff_code", a, b, IFF_CODE_PITCH, 4)
    for k in range(4):
        x = a + k * IFF_CODE_PITCH
        digit_glyphs(root, fr, "iff_code_d%d" % k, x, b, "%s[%d]" % (RADIO_DIGITS2, 4 + k))
        for db, cmd, word in ((0.04, "up", "up"), (-0.04, "down", "down")):
            z = Mesh()
            z.poly([fr.vec(-0.025, -0.02, 0.01), fr.vec(0.025, -0.02, 0.01), fr.vec(0.025, 0.02, 0.01),
                    fr.vec(-0.025, 0.02, 0.01)], [sw("knob_blk")] * 4, fr.normal)
            zn = Node("iff_code%d_%s" % (k, cmd), z)
            zn.at(fr.p(x, b + db))
            zn.invisible = True
            zn.manip = "ATTR_manip_command button hs125/iff/code%d_%s Mode 3 code, digit %d: click %s" % (k + 1, cmd, k + 1, word)
            root.add(zn)
    # the console itself: a box under the panel, down to the floor
    f = Mesh()
    console_body(f, 1)
    root.add(Node("side_console", f))
    side_linings(root)
    wall_mouldings(root)


# ------------------------------------------------------------------ SEP 2C auto-pilot (PN Pt I Ch 7)
# control panel on the radio console, laid out as PN fig 1: (id, a, b, dataref, legend, hover text)
AP_PULLS = [
    ("ap_power", 0.18, 0.064, "hs125/ap/power", "POWER", "POWER: pull on; RDY shows about 60 s later (springs back in unless all four AUTO-PILOT masters on the roof are ON, with DC and an inverter)"),
    ("ap_damper", 0.0, -0.03, "hs125/ap/damper", "DAMPER", "DAMPER: pull on to engage the yaw damper (springs back in until the indicator shows RDY)"),
    ("ap_glide", 0.18, -0.05, "hs125/ap/glide", "GLIDE", "GLIDE: pull on to couple to the ILS glide path"),
    ("ap_beam", -0.17, -0.09, "hs125/ap/beam", "BEAM", "BEAM: pull on to couple to the VOR radial or localiser (magnetic hold-on: springs back in until RDY)"),
    ("ap_height", 0.0, -0.17, "hs125/ap/height", "HEIGHT", "HEIGHT lock: pull on to hold the present height"),
]
AP_TOGGLES = [("ap_a", -0.07, 0.07, "hs125/ap/a", "A", "Aileron channel: up IN, down OUT"),
              ("ap_e", 0.06, 0.08, "hs125/ap/e", "E", "Elevator channel: up IN, down OUT")]
AP_ENGAGE = (-0.17, 0.06)
AP_PITCH = (0.16, -0.19)
AP_BANK = (-0.14, -0.255)
AP_BANK_L = 0.062                   # the BANK knob's pointer, hub centre to tip
AP_PULL_R = 0.046                   # the pull switches' radius (Fig 1: about a fifth of the face's width)
AP_FCS = (0.08, -0.36)              # RRIGHT: the flight control selector (Fig G item 27)
# the control panel is a unit standing proud of the console (PN Pt I Ch 7 Fig 1): its face plate
AP_PLATE = 0.03                          # ft proud of the console
AP_RECT = (-0.27, 0.27, -0.33, 0.15)     # a0, a1, b0, b1 on CONSOLE
APF = Frame("console", add(CONSOLE.origin, mul(CONSOLE.normal, AP_PLATE)), CONSOLE.right, CONSOLE.up,
            CONSOLE.a0, CONSOLE.a1, CONSOLE.b0, CONSOLE.b1, CONSOLE.tex_x / ATLAS_K, CONSOLE.tex_y / ATLAS_K)
# small knurled knobs of Fig 1 that the simulation does not use: (a, b, legend)
AP_KNURLED = [(-0.005, 0.085, None), (-0.08, -0.09, None), (0.09, -0.075, None), (0.0, -0.293, "IAS")]
FCS_POS = ["TRUE", "MAG", "MAG VOR", "MAG ILS"]
FCS_DEG = [-60, -20, 20, 60]
# magnetic indicators on the 1st pilot's panel: id, a, b, dataref, legend, states (value, text)
AP_MIS = [("mi_yd", -0.95, 0.5, "hs125/ap/mi_yd", "YAW\nDAMPER", [(1, "IN")]),
          ("mi_ap", -0.78, 0.5, "hs125/ap/mi_ap", "AUTO-\nPILOT", [(1, "RDY"), (2, "IN"), (3, "RDY\nIN")]),
          # hydraulic FLOW (PN Pt I Ch 3 para 7): diagonal lines with no power, NORM, FAIL
          ("mi_flow1", -2.2, 0.22, "hs125/ind/hyd_flow[0]", "FLOW 1", [(0, "///"), (1, "NORM"), (2, "FAIL")]),
          ("mi_flow2", -2.105, 0.22, "hs125/ind/hyd_flow[1]", "FLOW 2", [(0, "///"), (1, "NORM"), (2, "FAIL")]),
          ("mi_sbyl", -2.01, 0.22, "hs125/ind/sby_brake[0]", "SBY BRK L", [(1, "ON")]),
          ("mi_sbyr", -1.915, 0.22, "hs125/ind/sby_brake[1]", "SBY BRK R", [(1, "ON")]),
          ("mi_oxy_p", -1.12, 0.5, "hs125/ind/oxy_flow[0]", "OXY FLOW", [(1, "|||")]),
          ("mi_oxy_c", 1.85, 0.90, "hs125/ind/oxy_flow[1]", "OXY FLOW", [(1, "|||")]),
          ("mi_air_l", -0.58, -0.06, "hs125/ind/air_valve[0]", "AIR L", [(0, "///"), (1, "SHUT"), (2, "OPEN")], ROOF2),
          ("mi_air_r", -0.47, -0.06, "hs125/ind/air_valve[1]", "AIR R", [(0, "///"), (1, "SHUT"), (2, "OPEN")], ROOF2),
          ("mi_comp_mode", -1.28, 0.5, "hs125/ind/comp_mode", "COMPASS", [(0, "///"), (1, "TRUE"), (2, "MAG")]),
          # flags in the faces of instruments: no window of their own (label None)
          ("mi_dg", -1.5, 0.63, "hs125/ind/dg_flag", None, [(1, "DG")]),
          ("mi_hgu_off", -1.39, 1.06, "hs125/ind/hgu_off", None, [(1, "OFF")]),
          ("mi_ts_off", -0.78, 0.72, "hs125/ind/ts_off", None, [(1, "OFF")]),
          ("mi_xfer", 0.06, 0.06, "hs125/ind/fuel_transfer", "FUEL\nTRANSFER", [(0, "///"), (1, "SHUT"), (2, "OPEN")], PAFT),
          # airbrake position indicators (PN Pt V Fig C item 19): turning through as the airbrakes move
          ("mi_ab_l", 0.428, 1.41, "sim/cockpit2/controls/speedbrake_ratio", "L", [(0, "IN"), (1, "OUT")]),
          ("mi_ab_r", 0.518, 1.41, "sim/cockpit2/controls/speedbrake_ratio", "R", [(0, "IN"), (1, "OUT")])]
MI_TILE = tuple(v * ATLAS_K for v in (1500, 2420, 64, 44))   # atlas x, y of the first tile and its size
MI_TEXTS = ["IN", "RDY", "RDY\nIN", "NORM", "FAIL", "///", "SHUT", "OPEN", "ON", "|||", "TRUE", "MAG", "DG", "OFF", "OUT"]
MI_W, MI_H = 0.064, 0.058          # nearly square windows (photographs)
HDGSEL_ALTER = (-0.585, 1.31)
HDGSEL_KNOB = (-0.258, 1.31)


def paint_ap(P, small):
    fr = CONSOLE
    x0, y0 = fr.px(-0.27, 0.15)
    x1, y1 = fr.px(0.27, -0.33)
    P.d.rectangle([x0, y0, x1, y1], fill=(40, 42, 44, 255), outline=(110, 110, 110, 255), width=3)
    P.text(fr.px(0.0, 0.18), "AUTO-PILOT  SEP 2C", small * 0.75)
    for _id, a, b, _d, label, _t in AP_PULLS:
        P.text(fr.px(a, b + AP_PULL_R + 0.015), label, small * 0.55)
    for a, b, label in AP_KNURLED:
        if label:
            P.text(fr.px(a, b + 0.035), label, small * 0.5)
    for _id, a, b, _d, label, _t in AP_TOGGLES:
        P.text(fr.px(a, b + 0.05), label, small * 0.7)
        P.text(fr.px(a, b - 0.05), "OUT", small * 0.5)
    P.text(fr.px(AP_ENGAGE[0], AP_ENGAGE[1] + 0.06), "ENGAGE", small * 0.6)
    a, b = AP_PITCH
    P.text(fr.px(a, b + 0.047), "PITCH", small * 0.5)           # Fig 1: over the frame, DOWN and UP
    P.text(fr.px(a + 0.073, b + 0.04), "D\nO\nW\nN", small * 0.45)   # lettered downwards at its right,
    P.text(fr.px(a + 0.073, b - 0.035), "U\nP", small * 0.45)          # DOWN forward, UP aft
    a, b = AP_BANK
    P.text(fr.px(a, b + AP_BANK_L + 0.03), "BANK", small * 0.6)
    P.text(fr.px(a - 0.07, b - 0.035), "LEFT", small * 0.5)
    P.text(fr.px(a + 0.07, b - 0.035), "RIGHT", small * 0.5)
    c = fr.px(a, b)
    for k in range(-6, 7):
        deg = k * 10
        P.line([polar(c, (AP_BANK_L + 0.004) * PPF, deg), polar(c, (AP_BANK_L + 0.014) * PPF, deg)], COL["white"], 2)
    fr = RRIGHT
    a, b = AP_FCS
    c = fr.px(a, b)
    P.text(fr.px(a, b + 0.1), "FLIGHT CONTROL\nSELECTOR", small * 0.5)
    for name, deg in zip(FCS_POS, FCS_DEG):
        P.text(polar(c, 0.065 * PPF, deg), name.replace(" ", "\n"), small * 0.45)
    # magnetic indicator windows, legends and state tiles
    for mi in AP_MIS:
        _id, a, b, _d, label, _st = mi[:6]
        fr = mi[6] if len(mi) > 6 else MAIN
        if label is None:
            continue
        x0, y0 = fr.px(a - MI_W * 0.6, b + MI_H * 0.6)
        x1, y1 = fr.px(a + MI_W * 0.6, b - MI_H * 0.6)
        P.d.rectangle([x0, y0, x1, y1], fill=(8, 8, 8, 255), outline=(95, 95, 95, 255), width=2)
        lb = b + 0.065 if _id in MI_LABEL_ABOVE else b - 0.065
        P.text(fr.px(a, lb), label, small * 0.55)
    tx, ty, tw, th = MI_TILE
    for k, txt in enumerate(MI_TEXTS):
        P.d.rectangle([tx + k * tw, ty, tx + (k + 1) * tw - 1, ty + th - 1], fill=(225, 225, 215, 255))
        if txt == "///":                       # off: bold black and white diagonal stripes (Fig D)
            st = Image.new("RGBA", (tw, th), (225, 225, 215, 255))
            sd = ImageDraw.Draw(st)
            period = tw / 3.5                         # a few broad bands at 45 deg (photograph)
            j = -th
            while j < tw + th:
                sd.polygon([(j, th - 1), (j + period / 2, th - 1), (j + period / 2 + th, 0), (j + th, 0)],
                           fill=(12, 12, 12, 255))
                j += period
            P.im.paste(st, (tx + k * tw, ty))
            P.dl.rectangle([tx + k * tw, ty, tx + (k + 1) * tw - 1, ty + th - 1], fill=(60, 55, 45))
            continue
        f = P.font(th * (0.36 if "\n" in txt else (0.42 if len(txt) > 3 else 0.6)))
        P.d.multiline_text((tx + k * tw + tw / 2, ty + th / 2), txt, font=f, fill=(15, 15, 15, 255), anchor="mm",
                           align="center", spacing=0)
        P.dl.rectangle([tx + k * tw, ty, tx + (k + 1) * tw - 1, ty + th - 1], fill=(120, 110, 90))
    P.text(MAIN.px(HDGSEL_ALTER[0], HDGSEL_ALTER[1] - 0.04), "ALTER HDG", small * 0.5)
    P.text(MAIN.px(HDGSEL_KNOB[0], HDGSEL_KNOB[1] - 0.04), "SET HDG", small * 0.5)


# Venetian-blind magnetic indicators (design guide 2c, PN Pt V Fig D): a black housing standing
# MI_PROUD off the panel with a clear window; behind it a row of slats, prisms with a face for each
# state, that turn together about their horizontal axes, so each state's legend is made up of the
# slats' faces.  The off face always shows the diagonal stripes, unless the table gives another legend.
MI_PROUD = 0.026                   # 8 mm
MI_SLATS = 5
MI_RIM = 0.005                     # the housing's wall thickness (thin)


def mi_tile_uv(txt, f0, f1):
    """UVs of a horizontal band (f0..f1 from the top) of a state tile, as (u0, u1, v_top, v_bottom)."""
    tx, ty, tw, th = MI_TILE
    k = MI_TEXTS.index(txt)
    u0, u1 = (tx + k * tw + 2) / TEX, (tx + (k + 1) * tw - 2) / TEX
    y0, y1 = ty + 2 + (th - 4) * f0, ty + 2 + (th - 4) * f1
    return u0, u1, 1.0 - y0 / TEX, 1.0 - y1 / TEX


def mi_tile_uv_col(txt, f0, f1):
    """UVs of a vertical band (f0..f1 from the left) of a state tile, as (u_left, u_right, v_top, v_bottom)."""
    tx, ty, tw, th = MI_TILE
    k = MI_TEXTS.index(txt)
    x0, x1 = tx + k * tw + 2 + (tw - 4) * f0, tx + k * tw + 2 + (tw - 4) * f1
    return x0 / TEX, x1 / TEX, 1.0 - (ty + 2) / TEX, 1.0 - (ty + th - 2) / TEX


def mi_housing(fr, a, b):
    """The housing (photographs, the user's description): thin black walls with slightly rounded
    corners standing MI_PROUD (8 mm) off the panel round the near-square window, a clear plastic
    cover across the front (cockpit_glass.obj); the slats sit inside."""
    m = Mesh()
    hw, hh = MI_W / 2, MI_H / 2
    rect = [(-hw, -hh), (hw, -hh), (hw, hh), (-hw, hh)]
    c = fr.p(a, b)
    P = lambda q, d: add(c, fr.vec(q[0], q[1], d))
    inner = rounded_pts(rect, 0.006, 0.0, segs=4)
    outer = rounded_pts(rect, 0.006, MI_RIM, segs=4)
    col = lambda i, j, p: sw("face")
    m.grid([[P(q, 0.0) for q in outer], [P(q, MI_PROUD) for q in outer]], col,
           out_hint=lambda q: sub(q, P((0, 0), q and MI_PROUD / 2)), closed_j=True)              # outside
    m.grid([[P(q, MI_PROUD) for q in outer], [P(q, MI_PROUD) for q in inner]], col,
           out_hint=lambda q: fr.normal, closed_j=True)                                         # the wall's edge
    m.grid([[P(q, MI_PROUD) for q in inner], [P(q, 0.004) for q in inner]], col,
           out_hint=lambda q: sub(c, q), closed_j=True)                                         # inside
    back = [P(q, 0.004) for q in inner]
    if dot(cross(sub(back[1], back[0]), sub(back[2], back[0])), fr.normal) < 0:
        back = back[::-1]
    m.poly(back, [sw("face")] * len(back), fr.normal)
    return m


def venetian_mi(root, mid, fr, a, b, dref, states):
    root.add(Node(mid + "_housing", mi_housing(fr, a, b)))
    vals = dict(states)
    faces = [vals.get(0, "///")]           # face 0: off, the diagonal stripes on every MI (the user)
    keys = [(0, 0.0)]
    for v, txt in states:
        if v == 0:
            continue
        faces.append(txt)
    n = 3 if len(faces) <= 3 else 4
    faces += [None] * (n - len(faces))
    step = 360.0 / n
    for v, txt in states:
        if v != 0:
            keys.append((v, step * faces.index(txt)))
    keys.sort()
    keys = [(keys[0][0] - 1e6, keys[0][1])] + keys + [(keys[-1][0] + 1e6, keys[-1][1])]
    # the slats stand vertically, side by side, each turning about its upright axis (the user)
    hh, w = MI_H / 2, MI_W / MI_SLATS
    apo = w / 2 / math.tan(math.pi / n)                           # the prism's apothem
    d_front = MI_PROUD - 0.008
    for i in range(MI_SLATS):
        xc = -MI_W / 2 + w * (i + 0.5)
        m = Mesh()
        for k, txt in enumerate(faces):
            ph = math.radians(step * k)
            nk = sub(mul(fr.normal, math.cos(ph)), mul(fr.right, math.sin(ph)))   # face normal
            tk = add(mul(fr.right, math.cos(ph)), mul(fr.normal, math.sin(ph)))   # face 'right'
            ctr = mul(nk, apo)
            hs = w * 0.47                                 # each slat a hair short of its pitch
            pts = [add(ctr, add(mul(tk, x), mul(fr.up, y))) for x, y in
                   ((-hs, -hh), (hs, -hh), (hs, hh), (-hs, hh))]
            if txt is None:
                uvs = [sw("face")] * 4
            else:
                ul, ur, vt, vb = mi_tile_uv_col(txt, i / MI_SLATS, (i + 1) / MI_SLATS)
                uvs = [(ul, vb), (ur, vb), (ur, vt), (ul, vt)]
            m.poly(pts, uvs, nk)
        sl = Node("%s_slat%d" % (mid, i), m)
        sl.at(fr.p(a + xc, b, d_front - apo)).rot_keys(fr.up, keys, dref)
        sl.light = (0, 1, LIGHTS)
        root.add(sl)


# Battery selector (PN Pt I Ch 1; design guide 2c; photographs): on the fibreglass moulding left of
# the 1st pilot's instrument panel, a dark half-disc ("half a cheese round") stands out from the
# moulding's aft, slightly downward-facing flat on its cut edge, its D-shaped faces looking in and
# out board.  The black lever pivots at the middle of the straight edge, on the inboard face (a
# chrome boss), runs out past the rim and ends in a ribbed walking-cane grip hanging down.  It
# swings in the D's plane: INT START up and aft, NORMAL, EMERG down; to move it, it is pulled
# out of the rim's gate, turned 90 deg, swung, turned back and let in (systems script).  Below,
# a small panel: INT START AVAILABLE light, CRASH ISOLATE and FAN switches (photograph).
_BT = math.radians(15)
BATF = Frame("batf", (-2.72, -0.08, 7.24), (1, 0, 0), (0, math.cos(_BT), math.sin(_BT)),
             -0.15, 0.15, -0.52, 0.36, 3060, 1745)
BAT_C = (0.0, 0.05)                 # BATF: the pivot (middle of the D's straight edge)
BAT_DR, BAT_DX = 0.15, (-0.055, -0.01)      # the D's radius; its sides across (BATF a)
BATD = Frame("batd", add(BATF.p(*BAT_C), mul(BATF.right, BAT_DX[1] + 0.0005)), mul(BATF.normal, -1), BATF.up,
             -0.16, 0.16, -0.16, 0.16, 1400, 3560)
BATL = Frame("batl", BATF.p(0.0, -0.37, 0.002), (1, 0, 0), BATF.up, -0.13, 0.13, -0.12, 0.12, 1700, 3560)
BAT_SWING = 30.0                    # deg each side of NORMAL
BAT_LEVER_K = 2.0                   # the lever's size over the first estimate (the user: twice)
BAT_K = 2.0                         # the half-disc housing's size over the first estimate (twice, with the lever)
# each position's legend this far (deg) towards 'up' of its stop, and out (of the D's radius),
# beside the lever rather than under it (the user: at NORMAL the lever hid NORMAL); EMERG's
# nearer its stop, so the lever resting at NORMAL clears it
BAT_LABEL_DEG, BAT_LABEL_R = {"INT START": 17.0, "NORMAL": 17.0, "EMERG": 13.0}, 0.78
BAT_REST = 135.0                    # NORMAL: the lever's angle from 'up', towards aft (BATD -a)
BAT_POS = [("INT START", -BAT_SWING), ("NORMAL", 0.0), ("EMERG", BAT_SWING)]
BAT_KNOB = (-0.09, 0.03)            # BATL: the black knob (not modelled further)
BAT_RELAY = (0.02, -0.04)           # BATL: STANDBY RELAY (a chrome ring)


def _bat_dir(deg):
    """BATD (a, b) unit vector of the lever at deg from NORMAL (+ towards EMERG)."""
    t = math.radians(BAT_REST + deg)
    return (-math.sin(t), math.cos(t))


def paint_battery(P, small):
    fr = BATD
    P.d.ellipse([fr.px(-BAT_DR, BAT_DR)[0], fr.px(-BAT_DR, BAT_DR)[1], fr.px(BAT_DR, -BAT_DR)[0],
                 fr.px(BAT_DR, -BAT_DR)[1]], fill=(52, 54, 57, 255))
    for name, deg in BAT_POS:
        da, db = _bat_dir(deg)
        P.line([fr.px(da * BAT_DR * 0.8, db * BAT_DR * 0.8), fr.px(da * BAT_DR * 0.97, db * BAT_DR * 0.97)],
               COL["white"], 3)
        la, lb = _bat_dir(deg - BAT_LABEL_DEG[name])
        P.text(fr.px(la * BAT_DR * BAT_LABEL_R, lb * BAT_DR * BAT_LABEL_R), name.replace(" ", "\n"), small * 0.33)
    P.text(fr.px(-0.035, 0.1), "BATTERY", small * 0.38)
    fr = BATL
    P.text(fr.px(BAT_RELAY[0], 0.025), "Standby\nRelay", small * 0.3)
    fr = PORTF                                       # Fig E items 10-13
    P.text(fr.px(-0.11, 0.115), "CRASH SERVICES", small * 0.32)
    P.text(fr.px(0.11, 0.115), "INT START\nAVAILABLE", small * 0.3)
    P.text(fr.px(-0.11, -0.115), "ISOLATE", small * 0.3)
    P.text(fr.px(0.11, -0.115), "FAN ON", small * 0.3)


def bat_moulding(root):
    """The fibreglass moulding: a rounded block from the panel's plane aft to the tilted face, its
    top swelling into a hood (photograph); the small panel below the selector."""
    fr = BATF
    m = Mesh()
    w, b0, b1, rc = 0.15, -0.52, 0.36, 0.06

    def section(inset):
        pts = []
        for (cx, cy), t0 in (((w - rc, b1 - rc), 0), ((-w + rc, b1 - rc), 90), ((-w + rc, b0 + rc), 180),
                             ((w - rc, b0 + rc), 270)):
            for k in range(4):
                t = math.radians(t0 + 30 * k)
                pts.append((cx + (rc - inset) * math.cos(t), cy + (rc - inset) * math.sin(t)))
        return pts
    sec = section(0.0)
    back = [(lambda q: (q[0], q[1], PANEL_Z - 0.03))(fr.p(u, v)) for u, v in sec]
    hood = lambda u, v: 0.05 * max(0.0, (v - 0.2) / 0.16)     # the hood bulges aft at the top
    mid = [fr.p(u, v, -0.02 + hood(u, v)) for u, v in sec]
    front = [fr.p(u, v, hood(u, v)) for u, v in section(0.022)]
    m.grid([back, mid, front], lambda i, j, p: sw("glassfibre"), out_hint=lambda c: sub(c, fr.p(0, 0, -0.15)),
           closed_j=True)
    m.poly(front[::-1] if dot(cross(sub(front[1], front[0]), sub(front[2], front[0])), fr.normal) < 0 else front,
           [sw("glassfibre")] * len(front), fr.normal)
    root.add(Node("bat_moulding", m))
    q = Mesh()
    out = [(-0.13, -0.12), (0.13, -0.12), (0.13, 0.12), (-0.13, 0.12)]
    q.poly([BATL.p(a, b) for a, b in out], [BATL.uv(a, b) for a, b in out], BATL.normal)
    for a, b, r, h, col in ((BAT_KNOB[0], BAT_KNOB[1], 0.022, 0.02, "knob_blk"), (BAT_RELAY[0], BAT_RELAY[1], 0.02, 0.008, "lever")):
        ring = lambda d, rr: [BATL.p(a + rr * math.cos(2 * math.pi * k / 12), b + rr * math.sin(2 * math.pi * k / 12), d)
                              for k in range(12)]
        q.grid([ring(0.0, r), ring(h, r * 0.92)], lambda i, j, p, col=col: sw(col),
               out_hint=lambda c, a=a, b=b: sub(c, BATL.p(a, b)), closed_j=True)
        q.poly(ring(h, r * 0.92), [sw(col)] * 12, BATL.normal)
    n = Node("panel_batl", q)
    n.light = (0, 1, LIGHTS)
    root.add(n)


def battery_selector(root):
    bat_moulding(root)
    fr = BATF
    c = fr.p(*BAT_C)
    # the half-disc: two D faces and the rim; the inboard face carries the legends (BATD)
    m = Mesh()
    segs = 16
    D = lambda x, rr=BAT_DR * BAT_K: [add(c, add(mul(fr.right, x), add(mul(fr.up, rr * math.cos(math.pi * k / segs)),
                                                                   mul(fr.normal, rr * math.sin(math.pi * k / segs)))))
                              for k in range(segs + 1)]
    dx0 = BAT_DX[1] + (BAT_DX[0] - BAT_DX[1]) * 1.6               # thicker with its size
    m.grid([D(dx0), D(BAT_DX[1])], lambda i, j, p: sw("ap_face"), out_hint=lambda q: sub(q, c), closed_j=False)
    outb = D(dx0)
    if dot(cross(sub(outb[1], outb[0]), sub(outb[2], outb[0])), mul(fr.right, -1)) < 0:
        outb = outb[::-1]
    m.poly(outb, [sw("ap_face")] * len(outb), mul(fr.right, -1))
    inb = D(BAT_DX[1] + 0.0005)
    uvs = [BATD.uv(*(lambda q: (dot(sub(q, BATD.origin), BATD.right) / BAT_K,
                                 dot(sub(q, BATD.origin), BATD.up) / BAT_K))(q)) for q in inb]
    if dot(cross(sub(inb[1], inb[0]), sub(inb[2], inb[0])), fr.right) < 0:
        inb, uvs = inb[::-1], uvs[::-1]
    m.poly(inb, uvs, fr.right)
    root.add(Node("bat_sel_housing", m))
    # its legends are click spots (the user: the lever is hard to drag): clicking INT START,
    # NORMAL or EMERG moves the selector there
    for k, (name, deg) in enumerate(BAT_POS):
        da, db = _bat_dir(deg - BAT_LABEL_DEG[name])
        ca, cb = da * BAT_DR * BAT_LABEL_R * BAT_K, db * BAT_DR * BAT_LABEL_R * BAT_K
        hw_, hh_ = 0.045, 0.035
        q = [add(BATD.p(ca + x, cb + y), mul(fr.right, 0.004)) for x, y in ((-hw_, -hh_), (hw_, -hh_), (hw_, hh_), (-hw_, hh_))]
        if dot(cross(sub(q[1], q[0]), sub(q[2], q[0])), fr.right) < 0:
            q = q[::-1]
        hm = Mesh()
        hm.poly(q, [sw("ap_face")] * 4, fr.right)
        hn = Node("bat_sel_spot%d" % k, hm)
        hn.invisible = True
        hn.manip = "ATTR_manip_radio hand %d hs125/sw/bat_sel Battery selector: click for %s" % (k, name)
        root.add(hn)
    # the lever, drawn at NORMAL about the pivot (BATD plane, just inboard of the D's face)
    lv = Mesh()
    K = BAT_LEVER_K
    d_in = BAT_DX[1] + 0.014 * K
    V = lambda a, b: add(mul(fr.right, d_in), add(mul(BATD.right, a), mul(BATD.up, b)))
    da, db = _bat_dir(0.0)
    ga, gb = _bat_dir(35.0)                                   # the grip bends down
    L0 = BAT_DR * BAT_K + 0.03 * K
    shaft_end = (da * L0, db * L0)
    grip_end = (shaft_end[0] + ga * 0.13 * K, shaft_end[1] + gb * 0.13 * K)
    _tube(lv, [V(0, 0), V(*shaft_end)], 0.011 * K, "knob_blk", 10)
    _tube(lv, [V(*shaft_end), V((shaft_end[0] + grip_end[0]) / 2, (shaft_end[1] + grip_end[1]) / 2), V(*grip_end)],
          0.019 * K, "knob_blk", 12)
    for k in range(6):                                        # the grip's ribs
        t = 0.15 + 0.13 * k
        q = (shaft_end[0] + (grip_end[0] - shaft_end[0]) * t, shaft_end[1] + (grip_end[1] - shaft_end[1]) * t)
        _tube(lv, [add(V(*q), mul(fr.right, -0.004 * K)), add(V(*q), mul(fr.right, 0.004 * K))], 0.022 * K, "hub", 12)
    _tube(lv, [add(V(0, 0), mul(fr.right, -0.004 * K)), add(V(0, 0), mul(fr.right, 0.012 * K))], 0.024 * K, "lever", 12)
    swing = Node("bat_sel", None)
    # +rotation about BATF.right swings the lever from aft towards down: towards EMERG
    swing.at(c).rot_keys(fr.right, [(k, deg) for k, (_n, deg) in enumerate(BAT_POS)], "hs125/anim/bat_sel_pos")
    lift = Node("bat_sel_lever", lv)
    axis = norm(V(da, db) if False else add(mul(BATD.right, da), mul(BATD.up, db)))
    lift.trans((0, 0, 0), mul(fr.right, 0.02), 0, 1, "hs125/anim/bat_sel_out")     # out of the gate
    lift.rot(axis, 0, 90, 0, 1, "hs125/anim/bat_sel_turn")
    lift.manip = "ATTR_manip_command_axis hand %.4f %.4f %.4f hs125/elec/batsel_down hs125/elec/batsel_up %s" % (
        -fr.up[0] * 0.02, -fr.up[1] * 0.02, -fr.up[2] * 0.02,
        "Battery selector: drag down towards EMERG, up towards INT START")
    swing.add(lift)
    root.add(swing)


# Undercarriage operating lever and override lever (PN Pt V Fig C items 20 and 18; photograph
# reference/dominie_cockpit_5.jpg): to the right of the engine group, the operating lever with its
# white wheel-shaped knob runs in a long vertical slot, UP at the top, DOWN at the foot; beside it a
# LANDING GEAR placard, then the dark override lever in a short slot.  On the ground the operating
# lever cannot be raised unless the override lever is down (panel script).
GEAR_SLOT = (0.27, 1.36, 1.82)          # MAIN a, b DOWN, b UP
GEAR_OVR = (0.35, 1.6, 1.76)            # override lever: a, b down (OVERRIDE), b up (normal)


def paint_gear(P, small):
    a, b0, b1 = GEAR_SLOT
    for (aa, lo, hi, w) in ((a, b0, b1, 0.014), (GEAR_OVR[0], GEAR_OVR[1], GEAR_OVR[2], 0.012)):
        x0, y0 = MAIN.px(aa - w, hi + w)
        x1, y1 = MAIN.px(aa + w, lo - w)
        P.d.rounded_rectangle([x0, y0, x1, y1], radius=int(w * PPF) - 2, fill=(10, 10, 10, 255))
    # the placard between the two, its legend running down it
    x0, y0 = MAIN.px(0.296, 1.86)
    x1, y1 = MAIN.px(0.324, 1.3)
    P.d.rectangle([x0, y0, x1, y1], fill=(120, 124, 128, 255))
    txt = "LANDING GEAR"
    for k, ch in enumerate(txt):
        P.text(MAIN.px(0.31, 1.83 - k * 0.043), ch, small * 0.5)
    P.text(MAIN.px(a, b1 + 0.05), "UP", small * 0.5)
    P.text(MAIN.px(a, b0 - 0.07), "DOWN", small * 0.5)
    P.text(MAIN.px(GEAR_OVR[0], GEAR_OVR[1] - 0.05), "O'RIDE", small * 0.38)


GEAR_IND = (0.473, 1.599, 0.095)       # MAIN: the undercarriage indicator's housing


GEAR_RING_R = 0.056                  # the lamps' ring round the knob


def _gear_ring():
    """The undercarriage indicator's six lamps on a ring round the locking knob (photograph): the
    reds across the top (port, nose, starboard), the greens across the bottom; half the usual size."""
    a0, b0, _r = GEAR_IND
    deg = {"lt_gear_red1": -50, "lt_gear_red0": 0, "lt_gear_red2": 50,
           "lt_gear_grn1": -130, "lt_gear_grn0": 180, "lt_gear_grn2": 130}
    for k, t in enumerate(LAMPS):
        if t[0] in deg:
            th = math.radians(deg[t[0]])
            LAMPS[k] = (t[0], MAIN, a0 + GEAR_RING_R * math.sin(th), b0 + GEAR_RING_R * math.cos(th)) + tuple(t[4:])
            LAMP_SCALE[t[0]] = 0.5


def gear_lock_knob(root):
    """The undercarriage indicator's locking knob, in the middle of its housing (photograph)."""
    fr = MAIN
    m = knob_mesh(fr, 0.02, 0.018, "knob_blk")
    m.box((-0.004, -0.017, 0.0), (0.004, 0.017, 0.022), sw("white"))
    n = Node("gear_lock", m)
    n.at(fr.p(GEAR_IND[0], GEAR_IND[1])).rot(fr.normal, 0, -90, 0, 1, "hs125/ui/gear_lock")
    n.manip = "ATTR_manip_toggle hand 1 0 hs125/ui/gear_lock Undercarriage indicator locking knob"
    root.add(n)


def gear_levers(root):
    fr = MAIN
    a, b0, b1 = GEAR_SLOT
    m = Mesh()
    _tube(m, [fr.vec(0, 0, -0.02), fr.vec(0, 0, 0.09)], 0.011, "lever", 8)
    # the wheel: a white disc on the stem's end, its axle across the panel
    _tube(m, [fr.vec(-0.018, 0, 0.11), fr.vec(0.018, 0, 0.11)], 0.042, "white", 16)
    for x in (-0.019, 0.019):
        pts = [fr.vec(x, 0.042 * math.cos(2 * math.pi * k / 16), 0.11 + 0.042 * math.sin(2 * math.pi * k / 16)) for k in range(16)]
        if x < 0:
            pts = pts[::-1]
        m.poly(pts, [sw("white")] * 16, fr.right if x > 0 else mul(fr.right, -1))
    wear_mesh(m, lambda p: (dot(p, fr.normal) - 0.06) / 0.08)
    n = Node("gear_lever", m)
    n.at(fr.p(a, b1)).trans((0, 0, 0), fr.vec(0, b0 - b1, 0), 0, 1, "sim/cockpit2/controls/gear_handle_down")
    n.manip = ("ATTR_manip_toggle hand 1 0 sim/cockpit2/controls/gear_handle_down "
               "Undercarriage lever: UP / DOWN (on the ground it will not come up without the override lever)")
    root.add(n)
    a, lo, hi = GEAR_OVR
    m = Mesh()
    _tube(m, [fr.vec(0, 0, -0.02), fr.vec(0, 0, 0.05)], 0.008, "lever", 8)
    p0, p1 = fr.vec(-0.012, -0.03, 0.05), fr.vec(0.012, 0.012, 0.075)
    m.box(tuple(map(min, p0, p1)), tuple(map(max, p0, p1)), sw("knob_blk"))
    n = Node("gear_override", m)
    n.at(fr.p(a, hi)).trans((0, 0, 0), fr.vec(0, lo - hi, 0), 0, 1, "hs125/sw/uc_override")
    n.manip = ("ATTR_manip_toggle hand 1 0 hs125/sw/uc_override "
               "Undercarriage override lever: down to let the undercarriage lever come up on the ground")
    root.add(n)


# Panel screws and fasteners (photographs).  The roof panel's large slotted fasteners, measured from
# the overhead photograph (pixels, panel crop origin 70, 200); on the other panels slotted screws
# along the edges and seams and at the plates' corners, where nothing else is in the way.
ROOF_FASTENERS = [(200, 62), (268, 62), (356, 98), (367, 188), (632, 58), (492, 190), (636, 200), (806, 42),
                  (767, 133), (30, 60), (52, 155), (73, 243), (147, 198), (492, 93), (857, 264), (165, 300),
                  (365, 298), (488, 300), (640, 300)]
SCREW_PITCH = 0.3


def screw_head(m, fr, a, b, r, slot_deg=35.0, h=0.004):
    """A slotted, slightly domed head on the frame's face."""
    c = fr.p(a, b)
    ring = lambda rr, d: [add(c, fr.vec(rr * math.cos(2 * math.pi * k / 10), rr * math.sin(2 * math.pi * k / 10), d))
                          for k in range(10)]
    m.grid([ring(r, 0.0), ring(r, h * 0.6), ring(r * 0.6, h)], lambda i, j, p: sw("lever"),
           out_hint=lambda q: sub(q, c), closed_j=True)
    m.poly(ring(r * 0.6, h), [sw("lever")] * 10, fr.normal)
    t = math.radians(slot_deg)
    u, v = (math.cos(t), math.sin(t)), (-math.sin(t), math.cos(t))
    w = r * 0.16
    q = [add(c, fr.vec(su * u[0] * r * 0.9 + sv * v[0] * w, su * u[1] * r * 0.9 + sv * v[1] * w, h + 0.0005))
         for su, sv in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    if dot(cross(sub(q[1], q[0]), sub(q[2], q[0])), fr.normal) < 0:
        q = q[::-1]
    m.poly(q, [sw("face")] * 4, fr.normal)


def _occupied(fr):
    """(a, b, radius) of everything already on a frame."""
    out = [(d["a"], d["b"], d["r"] * 1.15) for d in DIALS if d["fr"] is fr]
    out += [(t[2], t[3], 0.035) for t in SWITCHES + LAMPS if t[1] is fr]
    out += [(mi[1], mi[2], 0.06) for mi in AP_MIS if (mi[6] if len(mi) > 6 else MAIN) is fr]
    if fr is MAIN:
        out += [(a, b, r * 1.1) for _h, a, b, r, _w in HORIZONS] + [(a, b, r * 1.1) for _c, a, b, r, _d in COMPASSES]
        out += [(GEAR_SLOT[0], (GEAR_SLOT[1] + GEAR_SLOT[2]) / 2, 0.3), (GEAR_OVR[0], (GEAR_OVR[1] + GEAR_OVR[2]) / 2, 0.12)]
    return out


def screws(root):
    m = Mesh()
    for X, Y in ROOF_FASTENERS:                       # the roof panel's fasteners
        a, b = roof_ab(2 * (X + 70), 2 * (Y + 200))
        screw_head(m, ROOF, a, b, 0.018, slot_deg=(X * 37) % 180, h=0.006)
    # the instrument panel: along the foot and the seams between its three panels
    occ = _occupied(MAIN)
    spots = []
    for a0, a1 in ((-2.5, -0.66), (-0.58, 0.58), (0.66, 2.5)):
        n = int((a1 - a0) / SCREW_PITCH)
        spots += [(a0 + (a1 - a0) * k / n, 0.14) for k in range(n + 1)]
    for a in (-0.66, -0.58, 0.58, 0.66):
        top = interp(PANEL_TOP, a) - 0.05
        n = int((top - 0.14) / SCREW_PITCH)
        spots += [(a, 0.14 + (top - 0.14) * k / n) for k in range(1, n + 1)]
    for a, b in spots:
        if all(math.hypot(a - oa, b - ob) > orr + 0.02 for oa, ob, orr in occ):
            screw_head(m, MAIN, a, b, 0.011, slot_deg=(a * 97) % 180)
    # plate corners: side consoles, pedestal side, station box, the moulding's small panel
    for fr, a0, a1, b0, b1 in ((SIDE, SIDE_PLATE_A[0], SIDE_PLATE_A[1], -0.28, 0.28), (PORT, -0.7, 0.7, -0.28, 0.28),
                               (PAFT, ped_x(PED_AFT, -1), ped_x(PED_AFT, 1), LP_HOUSING[2] - 0.5, PED_CY + 1.5),
                               (STN, STN.a0, STN.a1, STN.b0, STN.b1),
                               (BATL, -0.13, 0.13, -0.12, 0.12), (FIREP, FIREP.a0, FIREP.a1, FIREP.b0, FIREP.b1)):
        occ = _occupied(fr)
        e = 0.03
        for a, b in ((a0 + e, b0 + e), (a1 - e, b0 + e), (a1 - e, b1 - e), (a0 + e, b1 - e)):
            if all(math.hypot(a - oa, b - ob) > orr + 0.01 for oa, ob, orr in occ):
                screw_head(m, fr, a, b, 0.01, slot_deg=(a * 53 + b * 31) % 180, h=0.003)
    root.add(Node("screws", m))


def alt_window(dl):
    _id, up, pitch, w, h = ALT_DRUMS
    return dl["a"] - pitch, dl["b"] + up


# The white line round each pilot's basic T (dominie_cockpit_5.jpg; the user): ASI, horizon and
# altimeter across the top, the compass below the horizon; the Mach meter and VSI stay outside.
T_GROUPS = (("p_asi", "p_horizon", "p_alt", "p_compass"), ("c_asi", "c_horizon", "c_alt", "c_compass"))
T_MARGIN = 0.022                  # clear of the bezels' outer edge (ft)
T_LINE_W = 0.005                  # 1.5 mm
T_MARGIN_COL = 0.011


def _round_parts():
    """id -> (a, b, outer radius) of every round instrument on the main panel, bezel included."""
    out = {d["id"]: (d["a"], d["b"], d["r"]) for d in DIALS if d["fr"] is MAIN}
    out.update({h[0]: (h[1], h[2], h[3]) for h in HORIZONS})
    out.update({c[0]: (c[1], c[2], c[3]) for c in COMPASSES})
    return {k: (a, b, r + max(0.012, 0.11 * r)) for k, (a, b, r) in out.items()}


def t_outline(ids):
    """The outline's corners (a, b) round one basic T, clockwise from top left.  Each edge sits
    T_MARGIN outside the group's bezels, or halfway across the gap to a neighbouring instrument
    when that is closer (the panel is more crowded than the photographed one)."""
    parts = _round_parts()
    others = [v for k, v in parts.items() if k not in ids]

    def edge(lo, hi, extent, sgn, axis, margin=T_MARGIN):
        """Where an edge goes: from the group's extent outwards (sgn), past instruments whose
        span on the other axis overlaps lo..hi."""
        best = extent + sgn * margin
        for a, b, r in others:
            along, across = (a, b) if axis == 0 else (b, a)
            if across + r < lo or across - r > hi:
                continue
            near = along - sgn * r
            if (near - extent) * sgn > 0:
                mid = (near + extent) / 2
                if (mid - best) * sgn < 0:
                    best = mid
        return best

    asi, hor, alt, com = (parts[k] for k in ids)
    top = (asi, hor, alt)
    L0, R0 = min(a - r for a, b, r in top), max(a + r for a, b, r in top)
    T0 = max(b + r for a, b, r in top)
    cL0, cR0, Bb0 = com[0] - com[2], com[0] + com[2], com[1] - com[2]
    BtL0 = min(asi[1] - asi[2], hor[1] - hor[2])
    BtR0 = min(alt[1] - alt[2], hor[1] - hor[2])
    T = edge(L0, R0, T0, 1, 1)
    L = edge(BtL0, T0, L0, -1, 0)
    R = edge(BtR0, T0, R0, 1, 0)
    BtL = edge(L0, cL0, BtL0, -1, 1)
    BtR = edge(cR0, R0, BtR0, -1, 1)
    # the compass column hugs its bezel (the pilot's COMPASS legend and the yellow engine-gauge
    # surround are close by)
    cL = edge(Bb0, BtL0, cL0, -1, 0, T_MARGIN_COL)
    cR = edge(Bb0, BtR0, cR0, 1, 0, T_MARGIN_COL)
    Bb = edge(cL0, cR0, Bb0, -1, 1, T_MARGIN_COL)
    if ids[0] == "p_asi":
        # the pilot's compass dips into the oil gauges' yellow placard: the line runs along its
        # top edge, as in the photograph, and passes under the bezel
        Bb = max(Bb, oil_placard_top() + T_LINE_W / 2 + 0.004)
    return [(L, T), (R, T), (R, BtR), (cR, BtR), (cR, Bb), (cL, Bb), (cL, BtL), (L, BtL)]


def paint_t_outlines(P):
    for ids in T_GROUPS:
        pts = [MAIN.px(a, b) for a, b in t_outline(ids)]
        P.line(pts + [pts[0]], COL["white"], max(2, int(T_LINE_W * PPF)), lit=False)


def paint_alt_drums(P):
    dl = next(d for d in DIALS if d["id"] == ALT_DRUMS[0])
    _id, up, pitch, w, h = ALT_DRUMS
    a, b = alt_window(dl)
    x0, y0 = dl["fr"].px(a - w * 0.75, b + h * 0.65)
    x1, y1 = dl["fr"].px(a + 2 * pitch + w * 0.75, b - h * 0.65)
    P.d.rectangle([x0, y0, x1, y1], fill=(6, 6, 6, 255), outline=(150, 150, 150, 255), width=2)
    for did in BARO:
        dl = DIAL_BY_ID[did]
        a, b, w, h, pitch = baro_window(dl)
        x0, y0 = dl["fr"].px(a - w * 0.75, b + h * 0.65)
        x1, y1 = dl["fr"].px(a + 3 * pitch + w * 0.75, b - h * 0.65)
        P.d.rectangle([x0, y0, x1, y1], fill=(6, 6, 6, 255), outline=(150, 150, 150, 255), width=2)


def baro_window(dl):
    """The millibar window: its first digit's (a, b), digit w, h and pitch."""
    r = dl["r"]
    down, w, h, pitch = (k * r for k in BARO_WIN)
    return dl["a"] - 1.5 * pitch, dl["b"] - down, w, h, pitch


def alt_drums(root):
    dl = next(d for d in DIALS if d["id"] == ALT_DRUMS[0])
    _id, up, pitch, w, h = ALT_DRUMS
    a, b = alt_window(dl)
    counter_window(root, dl["fr"], "alt_drums", a, b, pitch, 3, w, h)
    for k in range(3):
        digit_glyphs(root, dl["fr"], "alt_drum%d" % k, a + k * pitch, b, "hs125/ind/alt_drum[%d]" % k, w, h)
    # the millibar windows and the setting knobs
    for did, (first, up, dn, dref) in BARO.items():
        dl = DIAL_BY_ID[did]
        fr = dl["fr"]
        a, b, w, h, pitch = baro_window(dl)
        counter_window(root, fr, did + "_mb", a, b, pitch, 4, w, h)
        for k in range(4):
            digit_glyphs(root, fr, "%s_mb%d" % (did, k), a + k * pitch, b, "hs125/ind/baro_mb[%d]" % (first + k), w, h)
        rr = dl["r"] * 1.11 + 0.03
        kn = Node(did + "_baro_knob", knob_mesh(fr, 0.024, 0.04, "knob_blk", 24))
        kn.at(fr.p(dl["a"] - rr * 0.7071, dl["b"] - rr * 0.7071)).rot(fr.normal, 0, -3600, 28.0, 31.0, dref)
        kn.manip = ("ATTR_manip_command_knob hand %s %s Altimeter pressure setting (QFE / QNH): 1 mb a click, "
                    "shown in the MB window" % (up, dn))
        root.add(kn)


def glass(out_path, tex):
    """The clear glass of the instruments and magnetic indicators, in an object of its own since
    the cockpit object does not blend (GLOBAL_no_blend): a faint tinted disc inside each bezel,
    a pane in each magnetic indicator's window."""
    o = Obj(tex)
    o.header = ["GLOBAL_specular 1.0"]
    m = Mesh()
    rows = [(loc(dl["fr"], dl["b"]), dl["a"], dl["b"], dl["r"], -0.012 if dl["id"] in RECESSED else GLASS_D) for dl in DIALS]
    rows += [(MAIN, a, b, r, GLASS_D) for _h, a, b, r, _w in HORIZONS]
    rows += [(MAIN, a, b, r, GLASS_D) for _c, a, b, r, _d in COMPASSES]
    for fr, a, b, r, dg in rows:
        c = fr.p(a, b, dg)
        pts = [add(c, fr.vec(r * math.cos(2 * math.pi * k / 32), r * math.sin(2 * math.pi * k / 32))) for k in range(32)]
        m.poly(pts, [sw("glass")] * 32, fr.normal)
    for mi in AP_MIS:
        mid, a, b, _d, label = mi[:5]
        if label is None:
            continue
        fr = loc(mi[6] if len(mi) > 6 else MAIN, b)
        hw, hh = MI_W / 2, MI_H / 2
        c = fr.p(a, b, MI_PROUD - 0.002)
        m.poly([add(c, fr.vec(x, y)) for x, y in ((-hw, -hh), (hw, -hh), (hw, hh), (-hw, hh))], [sw("glass")] * 4, fr.normal)
    # inside views only: an interior-lit object is drawn over the exterior's paint outside
    o.root.add(Node("glass", m)).hide(0.5, 1.5, "sim/graphics/view/view_is_external")
    return o.write(out_path)


def knob_mesh(fr, r, h, colour, segs=12, worn=1.0):
    """A plain round knob; worn (0 for bezels) glossy and grubby towards its top, where fingers
    turn it; black turning knobs knurled round their sides."""
    if worn and colour == "knob_blk" and h >= 0.012:
        segs = max(segs, 24)                         # enough facets for the knurling
    m = Mesh()
    ring = lambda d, rad: [fr.vec(rad * math.cos(2 * math.pi * k / segs), rad * math.sin(2 * math.pi * k / segs), d)
                           for k in range(segs)]
    m.grid([ring(0.0, r), ring(h, r * 0.92)], lambda i, j, p: sw(colour), out_hint=lambda c: sub(c, fr.vec(0, 0, h / 2)),
           closed_j=True)
    m.poly(ring(h, r * 0.92), [sw(colour)] * segs, fr.normal)
    if worn and colour == "knob_blk" and h >= 0.012:
        _knurl(m, fr, 2 * segs)
    return wear_mesh(m, lambda p: 0.2 + dot(p, fr.normal) / h, worn) if worn else m


def _knurl(m, fr, nv):
    """Knurled grip on a turning knob's side (the user): the side's normals tilt alternately either
    way round the axis, so the shading ribs like a fluted edge."""
    for i in range(nv):
        p, n, uv = m.v[i]
        rad = sub(p, mul(fr.normal, dot(p, fr.normal)))
        if dot(rad, rad) < 1e-18:
            continue
        rad = norm(rad)
        tan = cross(fr.normal, rad)
        j = i % (nv // 2)
        t = math.radians(28) * (1 if j % 2 else -1)
        m.v[i] = (p, norm(add(add(mul(rad, math.cos(t)), mul(tan, math.sin(t))), mul(fr.normal, dot(n, fr.normal)))), uv)

def pull_knob_mesh(fr, r, h):
    """Fig 1 pull switch: a plain cylinder, its face dished inside a narrow lip, a bar across the
    dish running fore and aft (the drawing's slot)."""
    m = Mesh()
    ri = r * 0.78
    ring = lambda d, rad: [fr.vec(rad * math.cos(2 * math.pi * k / 24), rad * math.sin(2 * math.pi * k / 24), d)
                           for k in range(24)]
    blk = lambda i, j, p: sw("knob_blk")
    m.grid([ring(0.0, r), ring(h, r * 0.95)], blk, out_hint=lambda c: sub(c, fr.vec(0, 0, h / 2)), closed_j=True)
    m.grid([ring(h, r * 0.95), ring(h, ri)], blk, out_hint=lambda c: fr.normal, closed_j=True)       # the lip
    # the dish: an inner wall down from the lip, and its floor
    m.grid([ring(h, ri), ring(h - 0.006, ri)], blk, out_hint=lambda c: sub(fr.vec(0, 0, h), c), closed_j=True)
    m.poly(ring(h - 0.006, ri), [sw("knob_blk")] * 24, fr.normal)
    lo, hi = fr.vec(-0.0045, -ri * 0.85, h - 0.006), fr.vec(0.0045, ri * 0.85, h - 0.001)
    m.box(tuple(min(x, y) for x, y in zip(lo, hi)), tuple(max(x, y) for x, y in zip(lo, hi)), sw("lever"))
    return m


def knurled_trim_mesh(fr, r, h):
    """Fig 1's small knurled knob: a round collar on the face, the knob in it, finely knurled,
    a slot across its face."""
    m = knob_mesh(fr, r * 1.45, 0.006, "knob_blk", 24, worn=0)            # the collar
    k = knob_mesh(fr, r, h, "knob_blk", 24)
    m.merge(k)
    lo, hi = fr.vec(-r * 0.6, -0.0025, h - 0.001), fr.vec(r * 0.6, 0.0025, h + 0.0012)
    m.box(tuple(min(x, y) for x, y in zip(lo, hi)), tuple(max(x, y) for x, y in zip(lo, hi)), sw("white"))
    return m


def pointer_knob_mesh(fr, r, length, h):
    """Fig 1's BANK knob: a tapered pointer ("chicken-head") over a round hub, pointing along +b,
    a white index line along its top."""
    m = Mesh()
    # outline: the right side of the tip, round the hub's lower half, the left side of the tip
    pts = [(r * 0.32, length)] + [(r * math.cos(math.radians(d)), r * math.sin(math.radians(d)))
                                  for d in range(-20, -161, -10)] + [(-r * 0.32, length)]
    if sum(pts[i][0] * pts[(i + 1) % len(pts)][1] - pts[(i + 1) % len(pts)][0] * pts[i][1] for i in range(len(pts))) < 0:
        pts = pts[::-1]                      # anticlockwise seen from the front
    rows = [[fr.vec(a, b, 0.0) for a, b in pts], [fr.vec(a * 0.92, b * 0.97, h) for a, b in pts]]
    m.grid(rows, lambda i, j, p: sw("knob_blk"), out_hint=lambda c: sub(c, fr.vec(0, length * 0.3, h / 2)), closed_j=True)
    m.poly(rows[1], [sw("knob_blk")] * len(pts), fr.normal)
    lo, hi = fr.vec(-0.0035, r * 0.2, h), fr.vec(0.0035, length * 0.93, h + 0.0012)
    m.box(tuple(min(x, y) for x, y in zip(lo, hi)), tuple(max(x, y) for x, y in zip(lo, hi)), sw("white"))
    return wear_mesh(m, lambda p: 0.2 + dot(p, fr.normal) / h)


def ap_unit(root):
    """The control panel's body: face plate with its rim and corner fasteners, the ENGAGE bezel,
    bosses under the toggles, the PITCH switch's recess and the knurled knobs (Fig 1)."""
    a0, a1, b0, b1 = AP_RECT
    fr = CONSOLE
    m = Mesh()
    # the plate: front face carries the painted legends; the edges are dark
    pts = [(a0, b0), (a1, b0), (a1, b1), (a0, b1)]
    m.poly([fr.p(a, b, AP_PLATE) for a, b in pts], [fr.uv(a, b) for a, b in pts], fr.normal)
    for (pa, pb), (qa, qb) in zip(pts, pts[1:] + pts[:1]):
        side = [fr.p(pa, pb, 0.0), fr.p(qa, qb, 0.0), fr.p(qa, qb, AP_PLATE), fr.p(pa, pb, AP_PLATE)]
        out = norm(sub(fr.p((pa + qa) / 2, (pb + qb) / 2), fr.p((a0 + a1) / 2, (b0 + b1) / 2)))
        if dot(cross(sub(side[1], side[0]), sub(side[2], side[0])), out) < 0:
            side = side[::-1]
        m.poly(side, [sw("knob_blk")] * 4, out)
    # raised rim round the face
    f = APF
    for (pa, pb, qa, qb) in ((a0, b1 - 0.012, a1, b1), (a0, b0, a1, b0 + 0.012), (a0, b0, a0 + 0.012, b1), (a1 - 0.012, b0, a1, b1)):
        lo, hi = f.p(pa, pb, 0.0), f.p(qa, qb, 0.006)
        m.box(tuple(min(x, y) for x, y in zip(lo, hi)), tuple(max(x, y) for x, y in zip(lo, hi)), sw("ap_face"))
    root.add(Node("ap_plate", m))
    # mounting lugs: round bosses standing out past the face's corners, a slotted screw in each
    # (Fig 1)
    for a, b in ((a0 - 0.004, b1 + 0.004), (a1 + 0.004, b1 + 0.004), (a0 - 0.004, b0 - 0.004), (a1 + 0.004, b0 - 0.004)):
        lug = knob_mesh(fr, 0.026, AP_PLATE * 0.7, "knob_blk", 20, worn=0)
        head = knob_mesh(fr, 0.012, 0.004, "lever", 12, worn=0).translated(fr.vec(0, 0, AP_PLATE * 0.7))
        lo, hi = fr.vec(-0.009, -0.0015, AP_PLATE * 0.7 + 0.004), fr.vec(0.009, 0.0015, AP_PLATE * 0.7 + 0.0045)
        head.box(tuple(min(x, y) for x, y in zip(lo, hi)), tuple(max(x, y) for x, y in zip(lo, hi)), sw("knob_blk"))
        lug.merge(head)
        n = Node("ap_lug", lug)
        n.at(fr.p(a, b))
        root.add(n)
    # ENGAGE bezel, toggle bosses, PITCH recess
    n = Node("ap_engage_bezel", knob_mesh(APF, 0.052, 0.011, "knob_blk", 24, worn=0))   # below the button's face (0.016)
    n.at(APF.p(*AP_ENGAGE))
    root.add(n)
    for _id, a, b, _d, _l, _t in AP_TOGGLES:
        n = Node(_id + "_boss", knob_mesh(APF, 0.026, 0.012, "knob_blk", 24, worn=0.4))     # knurled ring nut
        n.at(APF.p(a, b))
        root.add(n)
    a, b = AP_PITCH
    m = Mesh()
    # PITCH: a landscape frame round the rocker (Fig 1)
    for (pa, pb, qa, qb) in ((-0.052, 0.026, 0.052, 0.034), (-0.052, -0.034, 0.052, -0.026), (-0.052, -0.034, -0.044, 0.034),
                             (0.044, -0.034, 0.052, 0.034)):
        lo, hi = APF.vec(pa, pb, 0.0), APF.vec(qa, qb, 0.012)
        m.box(tuple(min(x, y) for x, y in zip(lo, hi)), tuple(max(x, y) for x, y in zip(lo, hi)), sw("knob_blk"))
    n = Node("ap_pitch_recess", m)
    n.at(APF.p(a, b))
    root.add(n)
    for k, (a, b, _l) in enumerate(AP_KNURLED):
        n = Node("ap_knurl%d" % k, knurled_trim_mesh(APF, 0.016, 0.028))
        n.at(APF.p(a, b))
        n.manip = tip_manip("Knurled control (not used in the Dominie)" if not _l else "IAS knob (not used in the Dominie)")
        root.add(n)


def autopilot(root):
    ap_unit(root)
    fr = APF
    for pid, a, b, dref, _label, tip in AP_PULLS:
        n = Node(pid, pull_knob_mesh(fr, AP_PULL_R, 0.04))
        n.at(fr.p(a, b)).trans((0, 0, 0), fr.vec(0, 0, 0.012), 0, 1, dref)
        n.manip = "ATTR_manip_toggle hand 1 0 %s %s" % (dref, tip)
        root.add(n)
    for tid, a, b, dref, _label, tip in AP_TOGGLES:
        n = toggle_node(tid, fr)
        n.at(fr.p(a, b)).rot(fr.right, 25, -25, 0, 1, dref)
        n.manip = "ATTR_manip_toggle hand 1 0 %s %s" % (dref, tip)
        root.add(n)
    n = Node("ap_engage", knob_mesh(fr, 0.032, 0.016, "white", 16))
    n.at(fr.p(*AP_ENGAGE)).trans((0, 0, 0), fr.vec(0, 0, -0.01), 0, 1, "hs125/ap/engage_held")
    n.light = (0, 1, LIGHTS)
    n.manip = "ATTR_manip_command button hs125/ap/engage ENGAGE: engages the A and E channels that are switched in"
    root.add(n)
    # PITCH: spring-loaded thumb switch; hold forward (DOWN) or aft (UP), harder for the fast rate
    a, b = AP_PITCH
    m = Mesh()
    lo, hi = fr.vec(-0.04, -0.017, 0.0), fr.vec(0.04, 0.017, 0.02)       # the rocker paddle
    m.box(tuple(min(x, y) for x, y in zip(lo, hi)), tuple(max(x, y) for x, y in zip(lo, hi)), sw("knob_blk"))
    m.merge(knob_mesh(fr, 0.011, 0.003, "lever", 12, worn=0).translated(fr.vec(0, 0, 0.02)))   # its slotted boss
    lo, hi = fr.vec(-0.0015, -0.008, 0.023), fr.vec(0.0015, 0.008, 0.0235)
    m.box(tuple(min(x, y) for x, y in zip(lo, hi)), tuple(max(x, y) for x, y in zip(lo, hi)), sw("knob_blk"))
    n = Node("ap_pitch", m)
    n.at(fr.p(a, b)).rot(fr.right, -18, 18, -2, 2, "hs125/ap/pitch_sw")
    root.add(n)
    for name, db, cmd, tip in (("ap_pitch_dn", 0.017, "hs125/ap/pitch_down", "PITCH DOWN: hold; over 1 s gives the fast rate"),
                               ("ap_pitch_up", -0.017, "hs125/ap/pitch_up", "PITCH UP: hold; over 1 s gives the fast rate")):
        z = Mesh()
        z.poly([fr.vec(-0.045, -0.017, 0.026), fr.vec(0.045, -0.017, 0.026), fr.vec(0.045, 0.017, 0.026),
                fr.vec(-0.045, 0.017, 0.026)], [sw("knob_blk")] * 4, fr.normal)
        zn = Node(name, z)
        zn.at(fr.p(a, b + db))
        zn.invisible = True                  # click zone only
        zn.manip = "ATTR_manip_command button %s %s" % (cmd, tip)
        root.add(zn)
    # BANK knob: pointer knob with a centre detent, 5 degrees of bank a click
    a, b = AP_BANK
    m = knob_mesh(fr, 0.034, 0.006, "knob_blk", 24, worn=0)              # the skirt
    m.merge(pointer_knob_mesh(fr, 0.026, AP_BANK_L, 0.03).translated(fr.vec(0, 0, 0.006)))
    n = Node("ap_bank", m)
    n.at(fr.p(a, b)).rot(fr.normal, 60, -60, -1, 1, "hs125/ap/bank")
    n.manip = "ATTR_manip_command_knob hand hs125/ap/bank_right hs125/ap/bank_left BANK: turn for a bank angle, centre for wings level"
    root.add(n)
    fr = RRIGHT
    a, b = AP_FCS
    m = knob_mesh(fr, 0.028, 0.02, "knob_blk")
    m.box((-0.005, 0.0, 0.0), (0.005, 0.04, 0.024), sw("white"))
    n = Node("ap_fcs", m)
    n.at(fr.p(a, b)).rot_keys(fr.normal, [(k, -d) for k, d in enumerate(FCS_DEG)], "hs125/ap/fcs")
    n.manip = ("ATTR_manip_command_knob hand hs125/ap/fcs_right hs125/ap/fcs_left "
               "Flight control selector: TRUE / MAG / MAG VOR / MAG ILS")
    root.add(n)
    # magnetic indicators: venetian blinds in their housings; flags inside instrument faces stay
    # a tile for each state, shown only at that value
    tx, ty, tw, th = MI_TILE
    for mi in AP_MIS:
        mid, a, b, dref, _label, states = mi[:6]
        mfr = loc(mi[6] if len(mi) > 6 else MAIN, b)
        if _label is not None:
            venetian_mi(root, mid, mfr, a, b, dref, states)
            continue
        holder = Node(mid)
        holder.at(mfr.p(a, b, 0.003))
        holder.manip = None
        for v, txt in states:
            k = MI_TEXTS.index(txt)
            u0, u1 = (tx + k * tw + 2) / TEX, (tx + (k + 1) * tw - 2) / TEX
            v0, v1 = 1.0 - (ty + th - 2) / TEX, 1.0 - (ty + 2) / TEX
            q = Mesh()
            hw, hh = MI_W / 2, MI_H / 2
            q.poly([mfr.vec(-hw, -hh), mfr.vec(hw, -hh), mfr.vec(hw, hh), mfr.vec(-hw, hh)],
                   [(u0, v0), (u1, v0), (u1, v1), (u0, v1)], mfr.normal)
            t = Node("%s_%d" % (mid, v), q)
            t.hide(-99, v - 0.5, dref).hide(v + 0.5, 99, dref)
            t.light = (0, 1, LIGHTS)
            holder.add(t)
        root.add(holder)
    # heading selector: heading pointer, ALTER HEADING button, SET HEADING knob
    cid, ca, cb, cr, _d = COMPASSES[3]
    n = Node("ap_hdg_pointer", needle_mesh(MAIN, cr * 0.95, 0.004, NEEDLE_D, tail=0.95))
    n.at(MAIN.p(ca, cb)).rot(MAIN.normal, 0, -360, 0, 360, "hs125/ap/pointer_rel")
    n.light = (0, 1, LIGHTS)
    root.add(n)
    n = Node("ap_alter", knob_mesh(MAIN, 0.018, 0.012, "knob_blk"))
    n.at(MAIN.p(*HDGSEL_ALTER)).trans((0, 0, 0), MAIN.vec(0, 0, -0.008), 0, 1, "hs125/ap/alter_held")
    n.manip = "ATTR_manip_command button hs125/ap/alter_heading ALTER HEADING: hold 2 s to turn onto the heading pointer"
    root.add(n)
    n = Node("ap_set_hdg", knob_mesh(MAIN, 0.022, 0.02, "knob_blk"))
    n.at(MAIN.p(*HDGSEL_KNOB))
    n.manip = "ATTR_manip_command_knob hand hs125/ap/hdg_up hs125/ap/hdg_down SET HEADING knob"
    root.add(n)



# ------------------------------------------------------------------ first cockpit-detail batch
# trim handwheels: id, frame, a, b, radius, dataref, drag direction (metres), hover text
TRIM_WHEELS = [
    ("tw_elev", EWHEEL, 0.0, 0.0, EWHEEL_R, "sim/cockpit2/controls/elevator_trim", (0, 0, 0.08),
     "ELEVATOR TRIM handwheel: drag or scroll; top aft for nose up"),
    ("tw_ail", PED, -0.24, ped_b(68), 0.095, "sim/cockpit2/controls/aileron_trim", (0.06, 0, 0),
     "AILERON TRIM handwheel: drag or scroll"),
    ("tw_rud", PED, -0.27, ped_b(22), 0.1, "sim/cockpit2/controls/rudder_trim", (0.06, 0, 0),
     "RUDDER TRIM handwheel: drag or scroll"),
]
# fire panel SHOT selectors: id, a, dataref, up command, down command
FIRE_SHOTS = [("sw_shot1", FIRE_A["sw_shot1"], "hs125/sw/fire_shot[0]", "hs125/fire/shot1_up", "hs125/fire/shot1_down"),
              ("sw_shot2", FIRE_A["sw_shot2"], "hs125/sw/fire_shot[1]", "hs125/fire/shot2_up", "hs125/fire/shot2_down")]
# spring-loaded test switches on the roof: id, a, b, command, held dataref, legend
ROOF_TESTS = [("sw_fire_test1", 0.7, 0.44, "hs125/fire/test1", "hs125/sw/fire_test[0]", "FIRE 1"),
              ("sw_fire_test2", 0.84, 0.44, "hs125/fire/test2", "hs125/sw/fire_test[1]", "FIRE 2"),
              ("sw_stall_test1", 0.7, 0.24, "hs125/stall/test1", "hs125/sw/stall_test[0]", "STALL 1"),
              ("sw_stall_test2", 0.84, 0.24, "hs125/stall/test2", "hs125/sw/stall_test[1]", "STALL 2"),
              # MACH/ASI TEST (PN Pt I Ch 6 para 7): sounds the overspeed horn (overhead photograph)
              ("sw_mach_test", 0.98, 0.24, "hs125/test/mach_asi", "hs125/sw/mach_test", "MACH/ASI")]
FUEL_GONE = (0.82, 1.416)                 # first digit of the FUEL GONE LB counter; a fixed 0 follows
FUEL_GONE_RESET = (0.975, 1.33)


FIRE_RED = (0.495, (172, 34, 30))      # the fire controls' plate, |a| < this, is painted red (the user, photograph)
# hinged guards over the SHOT selectors (the user; PN Fig C items 5 and 9): each one piece of
# curved sheet, yellow and black diagonal stripes, hinged along the top; lifted (hs125/ui/fire_guard) before the selector moves.
GUARD = (0.064, 0.123, 0.071, 0.235, -105.0)  # half width, hinge b (just atop the plate: the user), bend radius
                                              # (25 % tighter than the first 0.094: the user), length, lift
GUARD_HINGE_D = -0.012                        # the hinge on the plate's top edge, just behind the face
GUARD_SLOT = (0.018, 0.044)                   # the slot for the lever: half width, half length
GUARD_TILE = tuple(v * ATLAS_K for v in (3872, 1936, 160, 190))  # atlas x, y, w, h of the stripes


def guard_uv(f_a, f_b):
    """UV on the stripe tile, f_a 0..1 across the guard, f_b 0..1 down from the hinge."""
    tx, ty, tw, th = GUARD_TILE
    return ((tx + 4 + f_a * (tw - 8)) / TEX, 1.0 - (ty + 4 + f_b * (th - 8)) / TEX)


def paint_fire(P, small):
    """The CAGS and FIRE panel's legends: under each item, and over the selectors and lamps; the
    red plate behind the fire controls; the guards' stripes."""
    fr, k = FIREP, small * 0.34
    x0, y0 = fr.px(-FIRE_RED[0], fr.b1)
    x1, y1 = fr.px(FIRE_RED[0], fr.b0)
    P.d.rectangle([x0, y0, x1, y1], fill=FIRE_RED[1] + (255,))
    tx, ty, tw, th = GUARD_TILE
    st = Image.new("RGBA", (tw, th), COL["yellow"] + (255,))
    sd = ImageDraw.Draw(st)
    period = th / 5.5                                 # about six broad bands down the taller guard (photograph)
    j = -tw
    while j < th + tw:
        sd.polygon([(0, j), (0, j + period / 2), (tw, j + period / 2 + tw), (tw, j + tw)], fill=(14, 14, 14, 255))
        j += period
    P.im.paste(st, (tx, ty))
    lo, hi = FIRE_B - 0.075, FIRE_B + 0.07
    under = {"cags_cancel": "CANCEL", "lt_fire1": "ENG 1 FIRE", "sw_bell1": "ISOL",
             "sw_shot1": "SHOT 1", "lt_ext1": "1", "lt_ext2": "2", "sw_shot2": "SHOT 1", "sw_bell2": "ISOL",
             "lt_fire2": "ENG 2 FIRE"}             # the big CAGS lights carry no legends (photographs)
    over = {"sw_bell1": "BELL", "sw_shot1": "SHOT 2", "sw_shot2": "SHOT 2", "sw_bell2": "BELL",
            }
    for key, a in FIRE_A.items():
        if key in under:
            P.text(fr.px(a, lo), under[key], k)
        if key in over:
            P.text(fr.px(a, hi), over[key], k)
    P.text(fr.px(0.0, hi), "EXT FIRED", k)


# Elevator trim strip indicator (the user; photograph from aft of the pedestal): on top of the
# pedestal's port shoulder, just inboard of the handwheel's rim where it rises above the shoulder,
# a small housing whose top is curved about the handwheel's axis.  In it, a long narrow window
# running fore and aft, ELEVATOR TRIM printed along it and the positions beside it.  Behind the
# window, an indicator wheel a little smaller than the curve, a line painted on its edge: at the
# forward end (NOSE DOWN) at full nose-down trim, at the aft end (NOSE UP) at full nose-up.
ELEV_STRIP = (0.42, 22.0, 0.028)   # the top's radius about the handwheel's axis, half its sweep (deg), window width
ELEV_STRIP_X = (-0.44, -0.30)      # the housing's sides across (x): at the top's port edge, inboard of the wheel
ELEV_STRIP_MARKS = [(-1.0, "NOSE DN"), (-0.5, ""), (0.0, "0"), (0.5, ""), (1.0, "NOSE UP")]
# the top's art, unrolled: a across (inboard +), b along the curve (forward +); geometry is built
# directly (etrim_top), this frame only places the art in the atlas
ETRIM = Frame("etrim", (0.0, 0.0, 0.0), (1, 0, 0), (0, 1, 0), -0.08, 0.08, -0.175, 0.175, 2900, 1830)
ETRIM_SLOT_A = -0.02               # the window's centre across the top


def _etrim_centre():
    """The indicator housing's top is curved about this centre: tighter than the handwheel (the
    user), on the handwheel's axis's plane, a little aft of its centre."""
    return (0.0, PED_TOP - 0.23, EWHEEL.origin[2])     # over the handwheel's axle (the user)


def paint_elev_strip(P, small):
    fr = ETRIM
    R, sweep, w = ELEV_STRIP
    P.d.rectangle(fr.box(), fill=COL["panel"] + (255,))
    spray_paint(P, fr.box(), 31)
    L = R * math.radians(sweep)                                  # half the window's length
    x0, y0 = fr.px(ETRIM_SLOT_A - w / 2, L)
    x1, y1 = fr.px(ETRIM_SLOT_A + w / 2, -L)
    P.d.rectangle([x0, y0, x1, y1], fill=(40, 40, 42, 255), outline=(150, 150, 150, 255), width=2)
    for v, label in ELEV_STRIP_MARKS:
        bb = -v * L * 0.94                                      # nose down forward (+b)
        P.line([fr.px(ETRIM_SLOT_A + w / 2 + 0.004, bb), fr.px(ETRIM_SLOT_A + w / 2 + (0.022 if label else 0.014), bb)],
               COL["white"], 3)
        if label:
            P.text(fr.px(ETRIM_SLOT_A + w / 2 + 0.05, bb), label.replace(" ", "\n"), small * 0.28)
    # ELEVATOR TRIM along the window, on its outboard side, reading from aft
    t = Image.new("RGBA", (int(2 * L * PPF), 40 * ATLAS_K), (0, 0, 0, 0))
    td = ImageDraw.Draw(t)
    td.text((t.size[0] / 2, 20 * ATLAS_K), "ELEVATOR TRIM", font=P.font(small * 0.3), fill=COL["white"] + (255,), anchor="mm")
    t = t.rotate(90, expand=True)
    cx, cy = fr.px(ETRIM_SLOT_A - w / 2 - 0.02, 0.0)
    P.im.paste(t, (int(cx - t.size[0] / 2), int(cy - t.size[1] / 2)), t)


def etrim_housing(root):
    """The strip indicator's housing on the pedestal's port shoulder: a curved top (the art),
    straight sides down into the shoulder, and its ends."""
    R, sweep, w = ELEV_STRIP
    c = _etrim_centre()
    xa, xb = ELEV_STRIP_X
    xm = (xa + xb) / 2
    L = R * math.radians(sweep)
    ext = math.degrees(0.03 / R)                       # the top runs a little past the window's ends
    angs = [-(sweep + ext) + 2 * (sweep + ext) * k / 16 for k in range(17)]   # from forward to aft
    pt = lambda x, al, rr=R: (x, c[1] + rr * math.cos(math.radians(al)), c[2] + rr * math.sin(math.radians(al)))
    m = Mesh()
    # the top: across (a) from xa to xb, along the curve (b = -arc length from the top, forward +)
    rows = [[pt(x, al) for al in angs] for x in (xa, xb)]
    uv = lambda i, j, p: ETRIM.uv((xa, xb)[i] - xm, -R * math.radians(angs[j]))
    m.grid(rows, uv, out_hint=lambda q: sub(q, (q[0], c[1], c[2])))
    foot = PED_TOP - 0.01
    for x, sgn in ((xa, -1), (xb, 1)):                 # the sides
        side = [pt(x, al) for al in angs] + [(x, foot, pt(x, angs[-1])[2]), (x, foot, pt(x, angs[0])[2])]
        if dot(cross(sub(side[1], side[0]), sub(side[2], side[0])), (sgn, 0, 0)) < 0:
            side = side[::-1]
        m.poly(side, [sw("panel")] * len(side), (sgn, 0.0, 0.0))
    for al, sgn in ((angs[0], -1), (angs[-1], 1)):     # the ends, fore and aft
        q = [pt(xa, al), pt(xb, al), (xb, foot, pt(xb, al)[2]), (xa, foot, pt(xa, al)[2])]
        if dot(cross(sub(q[1], q[0]), sub(q[2], q[0])), (0, 0, sgn)) < 0:
            q = q[::-1]
        m.poly(q, [sw("panel")] * 4, (0.0, 0.0, sgn))
    n = Node("elev_trim_housing", m)
    n.light = (0, 1, LIGHTS)
    root.add(n)
    # the line on the indicator wheel's edge, in the window: it turns about the handwheel's axis
    xs_ = xm + ETRIM_SLOT_A
    lm = Mesh()
    rr = R + 0.0015
    lm.poly([(xs_ - w * 0.45, rr, 0.004), (xs_ + w * 0.45, rr, 0.004), (xs_ + w * 0.45, rr, -0.004), (xs_ - w * 0.45, rr, -0.004)],
            [sw("white")] * 4, (0.0, 1.0, 0.0))
    ln = Node("elev_trim_line", lm)
    ln.at((0.0, c[1], c[2])).rot((1, 0, 0), -sweep * 0.94, sweep * 0.94, -1, 1, "sim/cockpit2/controls/elevator_trim")
    ln.light = (0, 1, LIGHTS)
    ln.manip = tip_manip("Elevator trim indicator: NOSE DOWN forward, NOSE UP aft")
    root.add(ln)


# Aileron and rudder trim strip indicators (PN Pt I Ch 5 paras 3 and 4; photograph from aft of
# the pedestal; the user): the AILERON TRIM indicator above its handwheel, a straight window
# across the pedestal with the line moving left and right; the RUDDER TRIM indicator forward of
# its handwheel, a window curved round the wheel, the line swinging left and right.
AIL_STRIP = (-0.25, ped_b(50), 0.072, 0.026)   # PED a, b of the window's centre (above its handwheel); half its length; width
RUD_STRIP = (-0.27, ped_b(5), 0.072, 0.026)    # the rudder trim's: straight (the user), above its handwheel
STRIP_MARKS = [-1.0, -0.5, 0.0, 0.5, 1.0]


def paint_trim_strips(P, small):
    """The aileron and rudder trim strip indicators (both straight windows across the slope, each
    above its handwheel: the user), L and R at the ends."""
    fr = PED
    for (a, b, L, w), title in ((AIL_STRIP, "AILERON TRIM"), (RUD_STRIP, "RUDDER TRIM")):
        x0, y0 = fr.px(a - L - 0.008, b + w / 2)
        x1, y1 = fr.px(a + L + 0.008, b - w / 2)
        P.d.rectangle([x0, y0, x1, y1], fill=(40, 40, 42, 255), outline=(150, 150, 150, 255), width=2)
        for v in STRIP_MARKS:
            P.line([fr.px(a + v * L, b + w / 2 + 0.004), fr.px(a + v * L, b + w / 2 + (0.02 if v in (-1, 0, 1) else 0.012))],
                   COL["white"], 3)
        P.text(fr.px(a - L - 0.03, b), "L", small * 0.3)
        P.text(fr.px(a + L + 0.03, b), "R", small * 0.3)
        P.text(fr.px(a, b + 0.05), title, small * 0.34)


def trim_strip_lines(root):
    """The lines on the aileron and rudder trim indicators' wheels, sliding along their windows."""
    for (a, b, L, w), dref, name in ((AIL_STRIP, "sim/cockpit2/controls/aileron_trim", "ail"),
                                     (RUD_STRIP, "sim/cockpit2/controls/rudder_trim", "rud")):
        fr = loc(PED, b)
        lm = Mesh()
        lm.poly([fr.vec(-0.004, -w * 0.45, 0.0015), fr.vec(0.004, -w * 0.45, 0.0015), fr.vec(0.004, w * 0.45, 0.0015),
                 fr.vec(-0.004, w * 0.45, 0.0015)], [sw("white")] * 4, fr.normal)
        n = Node(name + "_trim_line", lm)
        n.at(fr.p(a, b)).trans(mul(fr.right, -L), mul(fr.right, L), -1, 1, dref)
        n.light = (0, 1, LIGHTS)
        n.manip = tip_manip("%s trim indicator: L - R" % ("Aileron" if name == "ail" else "Rudder"))
        root.add(n)


def paint_pedestal(P, small):
    """The pedestal's legends: the slots and markings on the throttle plate, the flap lever's and the
    HP cocks' slots down the curve (PED), the aft face's (PAFT) and the LP housing's (PLP)."""
    for lid, a, ph0, ph1, _d, _v0, _v1, label, _k, _m in LEVERS:
        pad = 3.0 if lid in ARC_LEVERS else 0.5
        lo, hi = min(ph0, ph1) - pad, max(ph0, ph1) + pad
        P.line([PED.px(a, lever_b(lid, lo)), PED.px(a, lever_b(lid, hi))], (10, 10, 10), 12, lit=False)
    for lid, a, b, _d, _l in COCKS:
        if b is None:
            P.line([PED.px(a, ped_b(HP_DEG[0] - 3)), PED.px(a, ped_b(HP_DEG[1] + 3))], (10, 10, 10), 12, lit=False)
    P.text(PED.px(0.11, plate_b(-0.26)), "OPEN", small * 0.24)
    P.text(PED.px(0.11, plate_b(0.27)), "SHUT", small * 0.24)
    P.text(PED.px(0.11, plate_b(0.0)), "THR", small * 0.24)
    P.text(PED.px(-0.075, plate_b(-0.20)), "SHUT", small * 0.22)
    P.text(PED.px(-0.075, plate_b(0.283)), "OPEN", small * 0.22)
    P.text(PED.px(-0.075, plate_b(0.05)), "A/B", small * 0.22)
    P.text(PED.px(-0.11, DUMP_ZONE[1] - 0.06), "DUMP", small * 0.26)
    for txt, u in (("NORM", -0.20), ("SBY", -0.06), ("PARK", 0.08)):
        P.text(PED.px(0.30, plate_b(u)), txt, small * 0.22)
    ph0, ph1 = 8, 35
    for txt, f in (("UP", 0.0), ("15", 0.3), ("25", 0.5), ("50", 1.0)):
        P.text(PED.px(0.33, ped_b(ph0 + (ph1 - ph0) * f)), txt, small * 0.24)
    P.text(PED.px(0.075, ped_b(HP_DEG[0] - 9)), "HP COCKS", small * 0.28)
    P.text(PED.px(0.19, ped_b(HP_DEG[0])), "OPEN", small * 0.22)
    P.text(PED.px(0.19, ped_b(HP_DEG[1])), "SHUT", small * 0.22)
    paint_flap_indicator(P, small)
    paint_aft_face(P, small)


def paint_detail(P, small):
    for _id, fr, a, b, r, _d, _v, _t in TRIM_WHEELS:
        if fr is not EWHEEL:                      # (the elevator trim wheel stands clear of any panel)
            P.disc(fr.px(a, b), r * PPF * 1.08, (30, 30, 31))
    paint_elev_strip(P, small)
    paint_trim_strips(P, small)
    paint_fire(P, small)
    for _id, a, b, _c, _h, label in ROOF_TESTS:
        P.text(ROOF.px(a, b - 0.04), label, small * 0.4)
    # FUEL GONE counter window with its fixed zero
    a, b = FUEL_GONE
    x0, y0 = MAIN.px(a - DIGIT_W * 0.7, b + DIGIT_H * 0.62)
    x1, y1 = MAIN.px(a + 3 * DIGIT_PITCH + DIGIT_W * 0.7, b - DIGIT_H * 0.62)
    P.d.rectangle([x0, y0, x1, y1], fill=COL["face"] + (255,), outline=(95, 95, 95, 255), width=2)
    P.text(MAIN.px(a + 3 * DIGIT_PITCH, b), "0", DIGIT_H * PPF * 0.8)
    P.text(MAIN.px(a + 1.5 * DIGIT_PITCH, b + 0.06), "FUEL GONE LB", small * 0.5)
    P.text(MAIN.px(FUEL_GONE_RESET[0], FUEL_GONE_RESET[1] - 0.04), "RESET", small * 0.45)


def wheel_mesh(fr, r):
    """The elevator trim handwheel (Fig G item 25; the user: a chunky three-spoke casting): a thick
    round rim, three broad spokes tapering from a deep hub and dished out towards the rim, a white
    index mark on the rim."""
    m = Mesh()
    rt = 0.034                                             # the rim's section radius
    segs = 40
    rim_d = 0.07                                           # the rim stands this far out from the hub's face
    rings = []
    for k in range(segs + 1):
        t = 2 * math.pi * k / segs
        c, rad = (math.cos(t), math.sin(t)), r - rt
        rings.append([add(fr.vec(rad * c[0], rad * c[1], rim_d), add(mul(add(mul(fr.right, c[0]), mul(fr.up, c[1])), rt * math.cos(2 * math.pi * j / 10)),
                                                                      mul(fr.normal, rt * math.sin(2 * math.pi * j / 10)))) for j in range(10)])
    m.grid(rings, lambda i, j, p: sw("knob_blk"), out_hint=None, closed_j=True)
    hub_r, hub_d = 0.075, 0.09
    for k in range(3):                                     # the spokes: flat castings, broad at the hub
        t = math.pi / 2 + 2 * math.pi * k / 3
        ax, side = (math.cos(t), math.sin(t)), (-math.sin(t), math.cos(t))
        rows = []
        for f, w, d in ((0.0, 0.05, hub_d - 0.02), (0.5, 0.036, (hub_d - 0.02 + rim_d) / 2), (1.0, 0.026, rim_d)):
            rr = hub_r * 0.8 + (r - rt - hub_r * 0.8) * f
            ctr = (rr * ax[0], rr * ax[1])
            rows.append([fr.vec(ctr[0] + s_ * w * side[0], ctr[1] + s_ * w * side[1], d + dz)
                         for s_, dz in ((-1, -0.012), (1, -0.012), (1, 0.012), (-1, 0.012))])
        m.grid(rows, lambda i, j, p: sw("knob_blk"), out_hint=None, closed_j=True)
    ring = lambda d, rad: [fr.vec(rad * math.cos(2 * math.pi * k / 18), rad * math.sin(2 * math.pi * k / 18), d) for k in range(18)]
    m.grid([ring(0.0, hub_r), ring(hub_d, hub_r * 0.92), ring(hub_d + 0.006, hub_r * 0.7)], lambda i, j, p: sw("knob_blk"),
           out_hint=lambda c: sub(c, fr.vec(0, 0, hub_d / 2)), closed_j=True)
    m.poly(ring(hub_d + 0.006, hub_r * 0.7), [sw("lever")] * 18, fr.normal)
    m.poly([fr.vec(-0.012, r - 0.012, rim_d + rt + 0.002), fr.vec(0.012, r - 0.012, rim_d + rt + 0.002),
            fr.vec(0.012, r + 0.008, rim_d + rt * 0.6), fr.vec(-0.012, r + 0.008, rim_d + rt * 0.6)], [sw("white")] * 4, fr.normal)
    # the rim, where the hand rolls it, worn glossy; the spokes less towards the hub
    return wear_mesh(m, lambda p: (math.hypot(dot(p, fr.right), dot(p, fr.up)) - 0.3 * r) / (0.6 * r))


def fluted_mesh(fr, r, h, lobes=8):
    """Fluted trim knob (Fig G items 20 and 22), its axis along the frame normal."""
    m, segs = Mesh(), lobes * 4
    rr = lambda k: r * (1.0 - 0.12 * (0.5 + 0.5 * math.cos(2 * math.pi * lobes * k / segs)))
    ring = lambda d, f: [fr.vec(f * rr(k) * math.cos(2 * math.pi * k / segs), f * rr(k) * math.sin(2 * math.pi * k / segs), d)
                         for k in range(segs)]
    m.grid([ring(0.0, 1.0), ring(h * 0.85, 1.0), ring(h, 0.85)], lambda i, j, p: sw("knob_blk"),
           out_hint=lambda c: sub(c, fr.vec(0, 0, h / 2)), closed_j=True)
    m.poly(ring(h, 0.85), [sw("knob_blk")] * segs, fr.normal)
    m.poly([fr.vec(-0.006, r * 0.45, h + 0.001), fr.vec(0.006, r * 0.45, h + 0.001), fr.vec(0.006, r * 0.8, h + 0.001),
            fr.vec(-0.006, r * 0.8, h + 0.001)], [sw("white")] * 4, fr.normal)
    return wear_mesh(m, lambda p: 0.35 + dot(p, fr.normal) / h)          # turned constantly


def detail(root):
    for wid, fr, a, b, r, dref, (dx, dy, dz), tip in TRIM_WHEELS:
        fr = loc(fr, b)
        n = Node(wid, wheel_mesh(fr, r) if wid == "tw_elev" else fluted_mesh(fr, r, 0.05))
        n.at(fr.p(a, b)).rot(fr.normal, 180, -180, -1, 1, dref)
        n.manip = "ATTR_manip_drag_axis hand %.3f %.3f %.3f -1 1 %s %s\n\t\tATTR_manip_wheel 0.02" % (dx, dy, dz, dref, tip)
        root.add(n)
    etrim_housing(root)
    # the elevator trim handwheel's axle, from the pedestal's port side out to its hub
    ez = EWHEEL.origin[2]
    am = Mesh()
    am.cylinder((ped_x(ez, -1) + 0.01, EWHEEL.origin[1], ez), EWHEEL.origin, 0.035, 0.03, sw("knob_blk"), segs=12)
    root.add(Node("elev_trim_axle", am))
    trim_strip_lines(root)
    fr = FIREP
    for sid, a, dref, up, dn in FIRE_SHOTS:
        n = toggle_node(sid, fr, "knob_red")
        n.at(fr.p(a, FIRE_B)).rot_keys(fr.right, [(0, 25), (1, 0), (2, -25)], dref)
        n.manip = "ATTR_manip_command_axis hand %.4f %.4f %.4f %s %s %s" % (
            fr.up[0] * 0.02, fr.up[1] * 0.02, fr.up[2] * 0.02, up, dn,
            "Extinguisher selector: SHOT 2 / OFF / SHOT 1; each shot fires one bottle into this engine")
        root.add(n)
    for tid, a, b, cmd, held, label in ROOF_TESTS:
        n = toggle_node(tid, ROOF)
        n.at(ROOF.p(a, b)).rot(ROOF.right, 0, -25, 0, 1, held)
        n.manip = "ATTR_manip_command button %s %s TEST: hold" % (cmd, label)
        root.add(n)
    a, b = FUEL_GONE
    counter_window(root, MAIN, "fuel_gone", a, b, DIGIT_PITCH, 3)
    for k in range(3):
        digit_glyphs(root, MAIN, "fuel_gone_d%d" % k, a + k * DIGIT_PITCH, b, "hs125/ind/fuel_gone_digits[%d]" % k)
    n = Node("fuel_gone_reset", knob_mesh(MAIN, 0.018, 0.015, "knob_blk"))
    n.at(MAIN.p(*FUEL_GONE_RESET))
    n.manip = "ATTR_manip_command button hs125/fuel/gone_reset FUEL GONE counter: press to reset"
    root.add(n)
    # the striped guards over the SHOT selectors, hinged along the top
    fr = FIREP
    hw, hb, hd, ln, lift = GUARD
    for e, (sid, a, _d, _u, _dn) in enumerate(FIRE_SHOTS):
        g = Mesh()
        th = 0.006
        # one piece of sheet (the user): hinged just atop the panel (the user), it bends out through
        # a quarter circle of radius hd to stand off the face, then runs flat down over the lever.
        # A short slot in the flat lets the selector's lever through when the guard is down.
        # Striped outside, yellow inside.
        R = hd
        bend_len, total = math.pi / 2 * R, math.pi / 2 * R + (ln - R)
        po = [(-R + R * math.cos(math.pi / 2 * q / 12), R * math.sin(math.pi / 2 * q / 12)) for q in range(13)]
        pi_ = [(-R + (R - th) * math.cos(math.pi / 2 * q / 12), (R - th) * math.sin(math.pi / 2 * q / 12)) for q in range(13)]
        acc = [0.0]
        for (y0, d0), (y1, d1) in zip(po, po[1:]):
            acc.append(acc[-1] + math.hypot(y1 - y0, d1 - d0))
        outward = lambda c: add(mul(fr.up, dot(c, fr.up) + R), mul(fr.normal, dot(c, fr.normal)))
        rows = lambda pr: [[fr.vec(x, y, d) for y, d in pr] for x in (-hw, hw)]
        g.grid(rows(po), lambda i, j, p: guard_uv(float(i), acc[j] / total), out_hint=outward)
        g.grid(rows(pi_), lambda i, j, p: sw("yellow"), out_hint=lambda c: mul(outward(c), -1))
        for x, sgn in ((-hw, -1), (hw, 1)):           # the bend's cut edges either side
            g.grid([[fr.vec(x, y, d) for y, d in po], [fr.vec(x, y, d) for y, d in pi_]],
                   lambda i, j, p: sw("yellow"), out_hint=lambda c, sgn=sgn: mul(fr.right, sgn))

        def quad(pts, n, uv):
            if dot(cross(sub(pts[1], pts[0]), sub(pts[2], pts[0])), n) < 0:
                pts, uv = pts[::-1], uv[::-1]
            g.poly(pts, uv, n)
        # the flat, round the slot: left and right strips, the pieces above and below the slot
        yc = FIRE_B - hb                              # the lever's height on the guard
        sw_, sl = GUARD_SLOT
        ys0, ys1 = yc - sl, yc + sl
        vv = lambda y: (bend_len + (-R - y)) / total
        for x0, x1, y0, y1 in ((-hw, -sw_, -ln, -R), (sw_, hw, -ln, -R), (-sw_, sw_, ys1, -R), (-sw_, sw_, -ln, ys0)):
            cs = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
            quad([fr.vec(x, y, R) for x, y in cs], fr.normal, [guard_uv((x + hw) / (2 * hw), vv(y)) for x, y in cs])
            quad([fr.vec(x, y, R - th) for x, y in cs], mul(fr.normal, -1), [sw("yellow")] * 4)
        edge = lambda p0, p1, n: quad([fr.vec(p0[0], p0[1], R), fr.vec(p1[0], p1[1], R), fr.vec(p1[0], p1[1], R - th),
                                       fr.vec(p0[0], p0[1], R - th)], n, [sw("knob_blk")] * 4)
        edge((-hw, -R), (-hw, -ln), mul(fr.right, -1))
        edge((hw, -R), (hw, -ln), fr.right)
        edge((-hw, -ln), (hw, -ln), mul(fr.up, -1))
        edge((-sw_, ys0), (-sw_, ys1), fr.right)       # the slot's sides, facing into it
        edge((sw_, ys0), (sw_, ys1), mul(fr.right, -1))
        edge((-sw_, ys1), (sw_, ys1), mul(fr.up, -1))
        edge((-sw_, ys0), (sw_, ys0), fr.up)
        _tube(g, [fr.vec(-hw * 0.9, 0.0, 0.0), fr.vec(hw * 0.9, 0.0, 0.0)], 0.008, "knob_blk", 8)   # the hinge, on the plate's top edge
        n = Node("fire_guard%d" % (e + 1), g)
        n.at(fr.p(a, hb, GUARD_HINGE_D)).rot(fr.right, 0, lift, 0, 1, "hs125/ui/fire_guard[%d]" % e)
        n.manip = ("ATTR_manip_command button hs125/fire/guard%d Engine %d extinguisher guard: click to lift or close"
                   % (e + 1, e + 1))
        root.add(n)
    # the FIRE panel's case on the coaming
    f = Mesh()
    # (the CAGS panel is the glareshield's face: no case of its own)
    # CAGS CANCEL (PN Pt V Fig C item 1)
    n = Node("cags_cancel", knob_mesh(FIREP, 0.016, 0.02, "lever"))
    n.at(FIREP.p(FIRE_A["cags_cancel"], FIRE_B))
    n.manip = "ATTR_manip_command button hs125/cags/cancel CAGS CANCEL: cancel the attention lights"
    root.add(n)
    f = Mesh()
    root.add(Node("fire_case", f))



# ------------------------------------------------------------------ second cockpit-detail batch
XFEED = (-0.09, 0.0)                # PLP (the LP housing's curve): X-FEED/TRANSFER lever (Fig G item 18), between PRESSN O'RIDE and the LP cocks
CAB_CLIMB = (0.14, -0.26)           # ROOF: CABIN ALT CLIMB/DESCEND (spring-loaded)
CAB_KNOB = (0.924, 0.193)             # MAIN: CABIN PRES CONTROLLER knob


def paint_batch2(P, small):
    paint_battery(P, small)
    # (the X-FEED/TRANSFER legends are on the aft face: paint_aft_face)
    a, b = CAB_CLIMB
    P.text(ROOF.px(a, b + 0.035), "CLIMB", small * 0.35)
    P.text(ROOF.px(a, b - 0.035), "DESCEND", small * 0.35)
    P.text(MAIN.px(CAB_KNOB[0], CAB_KNOB[1] - 0.035), "SET", small * 0.45)


def batch2(root):
    battery_selector(root)
    # X-FEED/TRANSFER lever on the pedestal, X-shaped knob; down the gate = aft
    fr = loc(PLP, XFEED[1])
    m = Mesh()
    _tube(m, [fr.vec(0, 0, 0), fr.vec(0, 0, 0.1)], 0.01, "lever", 8)
    m.box(add(fr.vec(0, 0, 0.1), (-0.035, -0.008, -0.008)), add(fr.vec(0, 0, 0.1), (0.035, 0.008, 0.008)), sw("knob_blk"))
    m.box(add(fr.vec(0, 0, 0.1), (-0.008, -0.035, -0.008)), add(fr.vec(0, 0, 0.1), (0.008, 0.035, 0.008)), sw("knob_blk"))
    n = Node("xfeed", m)
    n.at(fr.p(*XFEED)).rot_keys(fr.right, [(0, -25), (1, 0), (2, 25)], "hs125/sw/xfeed")
    n.manip = "ATTR_manip_command_axis hand 0 0 0.03 hs125/fuel/xfeed_down hs125/fuel/xfeed_up X-FEED/TRANSFER: OFF / X-FEED / TRANSFER"
    root.add(n)
    # CABIN ALT CLIMB/DESCEND: spring-loaded, hold either half
    a, b = CAB_CLIMB
    n = toggle_node("cab_climb", ROOF)
    n.at(ROOF.p(a, b)).rot(ROOF.right, 25, -25, -1, 1, "hs125/sw/cabin_climb")
    root.add(n)
    for name, db, cmd, tip in (("cab_climb_up", 0.03, "hs125/cabin/climb", "CABIN ALT CLIMB (manual): hold"),
                               ("cab_climb_dn", -0.03, "hs125/cabin/descend", "CABIN ALT DESCEND (manual): hold")):
        z = Mesh()
        z.poly([ROOF.vec(-0.025, -0.025, 0.05), ROOF.vec(0.025, -0.025, 0.05), ROOF.vec(0.025, 0.025, 0.05),
                ROOF.vec(-0.025, 0.025, 0.05)], [sw("knob_blk")] * 4, ROOF.normal)
        zn = Node(name, z)
        zn.at(ROOF.p(a, b + db))
        zn.invisible = True
        zn.manip = "ATTR_manip_command button %s %s" % (cmd, tip)
        root.add(zn)
    n = Node("cab_knob", knob_mesh(MAIN, 0.016, 0.015, "knob_blk"))
    n.at(MAIN.p(*CAB_KNOB))
    n.manip = "ATTR_manip_command_knob hand hs125/cabin/set_up hs125/cabin/set_down CABIN PRES CONTROLLER: cabin height"
    root.add(n)
    # the port console itself
    f = Mesh()
    console_body(f, -1)
    root.add(Node("port_console", f))



# ------------------------------------------------------------------ third cockpit-detail batch
HANDPUMP = (-0.42, 0.18)            # the aux. hydraulic handpump handle in its socket (Fig G item 26): x, along the top


def paint_batch3(P, small):
    for txt, u in (("NORM", -0.40), ("SBY", -0.31), ("PARK", -0.22)):
        P.text(PED.px(0.27, plate_b(u)), txt, small * 0.32)

    P.text(PORT.px(-0.25, 0.24), "OXYGEN", small * 0.6)


def batch3(root):
    x, along = HANDPUMP
    m = Mesh()
    m.cylinder((0.0, -0.02, 0.0), (0.0, 0.04, 0.0), 0.03, 0.03, sw("knob_blk"), segs=12)      # the socket
    _tube(m, [(0.0, 0.0, 0.0), (0.0, 0.95, 0.0)], 0.012, "lever", 8)                     # the handle, standing in it
    _tube(m, [(0.0, 0.88, 0.0), (0.0, 1.0, 0.0)], 0.022, "knob_blk", 10)
    n = Node("handpump", m)
    n.at((x, PED_TOP, PED_Z0 + along)).rot((1, 0, 0), 0, -12, 0, 1, "hs125/ind/handpump")
    n.manip = "ATTR_manip_command button hs125/gear/handpump Auxiliary hydraulic handpump: one stroke a click (EMERG UC pulled first)"
    root.add(n)



# ------------------------------------------------------------------ sixth cockpit-detail batch
WS_POWER = (0.37, -0.24)            # ROOF: W/SCREEN HEAT POWER SUPPLY ON / - / OFF (spring-loaded)
METHANOL = (-0.07, -0.06)           # PORT: windscreen methanol handpump plunger


def paint_batch6(P, small):
    a, b = WS_POWER
    P.text(ROOF.px(a, b + 0.032), "ON", small * 0.4)
    P.text(ROOF.px(a, b - 0.037), "POWER SUPPLY", small * 0.35)
    P.text(ROOF.px(a + 0.04, b - 0.012), "OFF", small * 0.35)
    a, b = METHANOL
    P.text(PORT.px(a, b - 0.06), "W/S METHANOL", small * 0.6)


def batch6(root):
    # POWER SUPPLY: spring-loaded to the centre; hold ON or OFF
    a, b = WS_POWER
    n = toggle_node("ws_power", ROOF)
    n.at(ROOF.p(a, b)).rot(ROOF.right, 25, -25, -1, 1, "hs125/sw/ws_power")
    root.add(n)
    for name, db, cmd, tip in (("ws_power_on", 0.03, "hs125/ws/power_on", "W/SCREEN HEAT POWER SUPPLY: hold ON to start the alternator"),
                               ("ws_power_off", -0.03, "hs125/ws/power_off", "W/SCREEN HEAT POWER SUPPLY: hold OFF")):
        z = Mesh()
        z.poly([ROOF.vec(-0.025, -0.025, 0.05), ROOF.vec(0.025, -0.025, 0.05), ROOF.vec(0.025, 0.025, 0.05),
                ROOF.vec(-0.025, 0.025, 0.05)], [sw("knob_blk")] * 4, ROOF.normal)
        zn = Node(name, z)
        zn.at(ROOF.p(a, b + db))
        zn.invisible = True
        zn.manip = "ATTR_manip_command button %s %s" % (cmd, tip)
        root.add(zn)
    # methanol handpump: a plunger knob that moves in on each stroke
    a, b = METHANOL
    n = Node("methanol_pump", knob_mesh(PORT, 0.02, 0.03, "knob_blk"))
    n.at(PORT.p(a, b)).trans((0, 0, 0), tuple(-0.02 * c for c in PORT.normal), 0, 1, "hs125/ind/methanol_pump")
    n.manip = "ATTR_manip_command button hs125/ws/methanol Windscreen methanol de-icing pump: one stroke a click"
    root.add(n)


# ------------------------------------------------------------------ seventh cockpit-detail batch
# co-pilot's panel (on the real aircraft these are on the roof panel, which is full here):
# WIPERS L and R FAST / OFF / SLOW with a spring-loaded PARK switch beside each, and the hot-rod
# ice detector's ICE IND LIGHT / off / HEAT switch (HEAT spring-loaded)
WIPER_PARK_DA = -0.085            # the PARK switch, inboard of the wiper switch (photograph)
WIPER_FR = None                   # set below to ROOF2 (on the real aircraft on the roof panel)
WIPER_SW = [(-0.58, -0.1, 0, "L"), (-0.36, -0.1, 1, "R")]   # a, b, index, side; PARK at a + 0.1
ICE_IND = (-0.1, 0.08)
# the windscreen: the centre post lies along the glass from (0, 1.5, 5.75) to (0, 2.52, 7.3)
_GU = norm((0.0, 1.02, 1.55))                  # up the glass
_GN = norm(cross(_GU, (1, 0, 0)))              # out through the glass: up and forward
WIPER_SWEEP, WIPER_PARK_DEG = 150.0, 15.0    # deg: the blade's sweep, and its parked angle above the glass foot
WIPER_PIVOT = [(-1.3, 0, 1), (1.3, 1, -1)]      # x of the pivot, index, inboard direction (+x or -x)
ROD_BASE = (-1.4, 5.75)                         # hot-rod ice detector: x, z on the nose, just over the glareshield from the left seat


def paint_batch7(P, small):
    fr = WIPER_FR
    for a, b, _i, side in WIPER_SW:
        P.text(fr.px(a, b + 0.032), "FAST", small * 0.35)
        P.text(fr.px(a, b - 0.032), "SLOW", small * 0.35)
        P.text(fr.px(a + WIPER_PARK_DA, b + 0.032), "PARK " + side, small * 0.35)
    a, b = ICE_IND
    P.text(fr.px(a, b + 0.045), "ICE IND\nLIGHT", small * 0.35)
    P.text(fr.px(a, b - 0.035), "HEAT", small * 0.35)


def _bar(m, p0, along, across, out, length, width, thick, colour):
    """A flat bar from p0 along 'along', both faces, lifted 'thick' off the glass."""
    c = [add(add(p0, mul(across, s_ * width / 2)), mul(along, t * length)) for t, s_ in ((0, -1), (1, -1), (1, 1), (0, 1))]
    c = [add(q, mul(out, thick)) for q in c]
    m.poly(c, [sw(colour)] * 4, out)
    m.poly(c[::-1], [sw(colour)] * 4, mul(out, -1))


def batch7(root):
    fr = WIPER_FR
    for a, b, i, side in WIPER_SW:
        lo = side.lower()
        n = toggle_node("wiper_sw_" + lo, fr)
        n.at(fr.p(a, b)).rot_keys(fr.right, [(-1, 25), (0, 0), (1, -25)], "hs125/sw/wiper[%d]" % i)
        n.manip = "ATTR_manip_command_axis hand %.4f %.4f %.4f hs125/wiper/%s_up hs125/wiper/%s_down %s" % (
            fr.up[0] * 0.02, fr.up[1] * 0.02, fr.up[2] * 0.02, lo, lo, "WIPERS %s: FAST / OFF / SLOW" % side)
        root.add(n)
        n = toggle_node("wiper_park_" + lo, fr)
        n.at(fr.p(a + WIPER_PARK_DA, b)).rot(fr.right, 0, 25, 0, 1, "hs125/sw/wiper_park[%d]" % i)
        n.manip = "ATTR_manip_command button hs125/wiper/%s_park WIPERS %s PARK: hold, with the wiper switch OFF" % (lo, side)
        root.add(n)
    a, b = ICE_IND
    n = toggle_node("ice_ind", fr)
    n.at(fr.p(a, b)).rot(fr.right, 25, -25, -1, 1, "hs125/sw/ice_rod")
    root.add(n)
    for name, db, cmd, tip in (("ice_ind_light", 0.03, "hs125/icerod/light", "ICE IND: LIGHT on / off (lights the detector vane)"),
                               ("ice_ind_heat", -0.03, "hs125/icerod/heat", "ICE IND: hold to HEAT (sheds the ice from the vane)")):
        z = Mesh()
        z.poly([fr.vec(-0.025, -0.025, 0.05), fr.vec(0.025, -0.025, 0.05), fr.vec(0.025, 0.025, 0.05),
                fr.vec(-0.025, 0.025, 0.05)], [sw("knob_blk")] * 4, fr.normal)
        zn = Node(name, z)
        zn.at(fr.p(a, b + db))
        zn.invisible = True
        zn.manip = "ATTR_manip_command button %s %s" % (cmd, tip)
        root.add(zn)
    # wiper blades on the outside of each forward panel: pivot low and outboard, parked lying
    # inboard along the bottom of the glass, sweeping up and over through WIPER_SWEEP
    for x, i, inward in WIPER_PIVOT:
        pivot, along, up, out = wiper_frame(i)
        m = Mesh()
        _bar(m, (0, 0, 0), along, up, out, 0.95, 0.025, 0.02, "knob_blk")                       # arm
        _bar(m, add(mul(along, 0.15), mul(up, 0.03)), along, up, out, 0.8, 0.035, 0.025, "knob_blk")  # blade
        n = Node("wiper_%d" % i, m)
        # positive rotation about the outward normal turns 'along' towards -inward x up: pick the
        # sign that sweeps the blade up the glass
        up_sign = 1 if dot(cross(out, along), up) > 0 else -1
        # parked WIPER_PARK_DEG above the inboard horizontal, sweeping WIPER_SWEEP (the user: about
        # 150 degrees) to as far above the outboard horizontal
        n.at(pivot).rot(out, WIPER_PARK_DEG * up_sign, (WIPER_PARK_DEG + WIPER_SWEEP) * up_sign, 0, WIPER_SWEEP,
                        "hs125/ind/wiper_deg[%d]" % i)
        root.add(n)
    # hot-rod ice detector: a rod with a vane at the top facing forward, lit by its lamp; ice
    # builds on the vane's leading face in three visible stages
    x0, z0 = ROD_BASE
    y0 = skin_y(x0, z0) - 0.02
    m = Mesh()
    m.cylinder((x0, y0, z0), (x0, y0 + 0.3, z0), 0.012, 0.012, sw("lever"), segs=8)
    root.add(Node("ice_rod", m))
    v = Mesh()
    v.box((x0 - 0.05, y0 + 0.26, z0 - 0.006), (x0 + 0.05, y0 + 0.36, z0 + 0.006), sw("lamp_white"))
    n = Node("ice_vane", v)
    n.light = (0, 1, "hs125/lt/ice_rod")
    root.add(n)
    for k, (t, show) in enumerate(((0.012, 0.15), (0.028, 0.45), (0.05, 0.8))):
        ice = Mesh()
        ice.box((x0 - 0.055 - t * 0.3, y0 + 0.25, z0 - 0.006 - t), (x0 + 0.055 + t * 0.3, y0 + 0.37 + t * 0.3, z0 - 0.006),
                sw("white"))
        n = Node("rod_ice_%d" % k, ice)
        n.show(show, 1.0, "hs125/ind/rod_ice")
        n.hide(0.0, show, "hs125/ind/rod_ice")
        root.add(n)


# ------------------------------------------------------------------ eighth batch: station box
# facility push-switches (each with a volume ring) in two rows, and the TRANSMITTERS selector
STN_FAC = [(n, a * STN_K, b * STN_K) for n, a, b in
           [("UHF", -0.24, 0.06), ("VHF", -0.13, 0.06), ("HF", -0.02, 0.06), ("ADF 1", 0.09, 0.06),
            ("MKR", -0.24, -0.07), ("VOR", -0.13, -0.07), ("ADF 2", -0.02, -0.07), ("IC", 0.09, -0.07)]]
STN_CMDS = ["uhf", "vhf", "hf", "adf1", "mkr", "vor", "adf2", "ic"]
STN_TX = (0.21 * STN_K, -0.01 * STN_K)
TX_POS = ["OFF", "UHF", "VHF", "HF"]
TX_DEG = [-60, -20, 20, 60]


def paint_batch8(P, small):
    for fr in (STN, STN2):
        paint_stnbox(P, small, fr)
    fr = SIDEF                                       # Fig F items 1-3
    P.text(fr.px(SIDEF_FAN[0], SIDEF_FAN[1] - 0.06), "FAN ON", small * 0.3)
    P.text(fr.px(SIDEF_PRIME[0], SIDEF_PRIME[1] + 0.07), "AIRFRAME DE-ICE", small * 0.28)
    c = fr.px(*SIDEF_PRIME)
    for k in range(9):                               # its dial, 0-8 minutes, PRIME
        deg = 135 - 270 * k / 8
        P.line([polar(c, 0.045 * PPF, deg), polar(c, 0.052 * PPF, deg)], COL["white"], 2)
    P.text(polar(c, 0.062 * PPF, 135), "0", small * 0.25)
    P.text(polar(c, 0.062 * PPF, -135), "8", small * 0.25)
    P.text(fr.px(SIDEF_PRIME[0], SIDEF_PRIME[1] - 0.07), "PRIME (MIN)", small * 0.25)


SIDEF_FAN = (0.19, -0.06)            # SIDEF: FAN ON switch (Fig F item 1)
SIDEF_DUCT = (-0.1, 0.0)             # INLET DUCT gauge (item 2)
SIDEF_PRIME = (0.1, 0.05)            # AIRFRAME DE-ICE time switch (item 3)


def paint_stnbox(P, small, fr):
    k = STN_K
    P.text(fr.px(-0.07 * k, 0.125 * k), "STATION BOX", small * 0.5 * k)
    for label, a, b in STN_FAC:
        P.text(fr.px(a, b + 0.042 * k), label, small * 0.45 * k)
    a, b = STN_TX
    c = fr.px(a, b)
    for name, deg in zip(TX_POS, TX_DEG):
        P.text(polar(c, 0.055 * k * PPF, deg), name, small * 0.42 * k)
    P.text(fr.px(a, b - 0.085 * k), "TRANSMITTERS", small * 0.42 * k)


def batch8(root):
    fr = STN2                                        # the co-pilot's: not worked (manual section 1)
    K = STN_K
    m = Mesh()
    for (label, a, b) in STN_FAC:
        m.merge(knob_mesh(fr, 0.03 * K, 0.008, "knob_blk", worn=0), sub(fr.p(a, b), (0, 0, 0)))
        m.merge(knob_mesh(fr, 0.018 * K, 0.02, "lamp_white"), fr.p(a, b, 0.008))
    m.merge(knob_mesh(fr, 0.026 * K, 0.02, "knob_blk"), fr.p(*STN_TX))
    n = Node("stn2_knobs", m)
    n.manip = tip_manip("Co-pilot's station box (not worked: the co-pilot is not modelled)")
    root.add(n)
    # the airframe de-ice priming time switch (Fig F item 3; PN Pt I Ch 11): 0-8 minutes
    fr = SIDEF
    km = knob_mesh(fr, 0.032, 0.03, "knob_blk")
    km.poly([fr.vec(-0.004, 0.0, 0.0301), fr.vec(0.004, 0.0, 0.0301), fr.vec(0.004, 0.03, 0.0301), fr.vec(-0.004, 0.03, 0.0301)],
            [sw("white")] * 4, fr.normal)
    n = Node("deice_prime", km)
    n.at(fr.p(*SIDEF_PRIME)).rot(fr.normal, 135, -135, 0, 8, "hs125/sw/deice_prime")
    n.manip = ("ATTR_manip_command_knob hand hs125/deice/prime_up hs125/deice/prime_down "
               "AIRFRAME DE-ICE time switch: turn to run the pump to prime (0-8 min)")
    root.add(n)
    fr = STN
    K = STN_K
    # (the box's face is a plate on the console's slope: panels())
    for k, ((label, a, b), cmd) in enumerate(zip(STN_FAC, STN_CMDS)):
        # volume ring: drag or scroll
        ring = Node("stn_vol_%s" % cmd, knob_mesh(fr, 0.03 * K, 0.008, "knob_blk"))
        ring.at(fr.p(a, b))
        ring.manip = ("ATTR_manip_drag_axis hand %.3f %.3f %.3f 0 1 hs125/audio/vol[%d] %s volume: drag or scroll"
                      "\n\t\tATTR_manip_wheel 0.05" % (fr.up[0] * 0.05, fr.up[1] * 0.05, fr.up[2] * 0.05, k, label))
        root.add(ring)
        # push-switch: stays partly in when selected, lit with the panel lights
        n = Node("stn_btn_%s" % cmd, knob_mesh(fr, 0.018 * K, 0.02, "lamp_white"))
        n.at(fr.p(a, b, 0.008)).trans((0, 0, 0), tuple(-0.008 * c for c in fr.normal), 0, 1, "hs125/audio/sel[%d]" % k)
        n.light = (0, 1, "hs125/audio/lit[%d]" % k)
        n.manip = "ATTR_manip_command button hs125/audio/%s %s: push to select or deselect" % (cmd, label)
        root.add(n)
    a, b = STN_TX
    m = knob_mesh(fr, 0.026 * K, 0.02, "knob_blk")
    m.poly([fr.vec(-0.004, 0.0, 0.0201), fr.vec(0.004, 0.0, 0.0201), fr.vec(0.004, 0.03 * K, 0.0201),
            fr.vec(-0.004, 0.03 * K, 0.0201)], [sw("white")] * 4, fr.normal)     # the pointer line
    n = Node("stn_tx", m)
    n.at(fr.p(a, b)).rot_keys(fr.normal, [(k, -d) for k, d in enumerate(TX_DEG)], "hs125/audio/tx")
    n.manip = "ATTR_manip_command_knob hand hs125/audio/tx_right hs125/audio/tx_left TRANSMITTERS: OFF / UHF / VHF / HF"
    root.add(n)


# ------------------------------------------------------------------ ninth batch: portable oxygen, extinguisher
PORT_SEL = (-0.08, -0.11)            # PORTO2: supply selector
PORT_SEL_POS = ["NORMAL", "30,000", "42,000", "EMER"]
PORT_SEL_DEG = [-80, -28, 28, 80]
EXTING = (-1.45, 10.9)                # hand extinguisher on the rear bulkhead: x, z


def paint_batch9(P, small):
    fr = PORTO2
    P.text(fr.px(0.0, 0.175), "PORTABLE OXYGEN", small * 0.45)
    a, b = PORT_SEL
    c = fr.px(a, b)
    for name, deg in zip(PORT_SEL_POS, PORT_SEL_DEG):
        P.text(polar(c, 0.062 * PPF, deg), name, small * 0.3)


def batch9(root):
    fr = PORTO2
    a, b = PORT_SEL
    m = knob_mesh(fr, 0.02, 0.018, "knob_blk")
    m.box((-0.004, 0.0, 0.0), (0.004, 0.028, 0.02), sw("white"))
    n = Node("port_o2_sel", m)
    n.at(fr.p(a, b)).rot_keys(fr.normal, [(k, -d) for k, d in enumerate(PORT_SEL_DEG)], "hs125/sw/port_o2_sel")
    n.manip = ("ATTR_manip_command_knob hand hs125/o2/port_sel_right hs125/o2/port_sel_left "
               "Portable oxygen supply selector: NORMAL / 30,000 / 42,000 / EMER")
    root.add(n)
    # the set's cylinder below its panel, and the box behind the panel
    c = Mesh()
    c.cylinder((-1.9, -0.75, 10.88), (-1.9, 0.04, 10.88), 0.085, 0.085, sw("green"), segs=14)
    c.box((-2.11, 0.04, 10.97), (-1.69, 0.46, 11.0), sw("panel"))
    root.add(Node("port_o2_cyl", c))
    # hand fire extinguisher in its bracket
    x, z = EXTING
    e = Mesh()
    e.cylinder((x, -0.75, z), (x, -0.05, z), 0.075, 0.075, sw("knob_red"), segs=14)
    e.box((x - 0.02, -0.05, z - 0.02), (x + 0.02, 0.06, z + 0.02), sw("knob_blk"))
    e.box((x - 0.06, 0.04, z - 0.015), (x + 0.02, 0.07, z + 0.015), sw("knob_blk"))
    n = Node("hand_ext", e)
    n.manip = "ATTR_manip_command button hs125/fire/hand_ext Hand fire extinguisher: hold to operate"
    root.add(n)


# ------------------------------------------------------------------ zero reader
# the selector and PITCH levers sit low on the round heading-selector face (photograph)
ZR_FACE = (-0.425, 1.764, 0.15)       # MAIN: the zero reader's heading selector face
ZR_SEL = (-0.345, 1.685)              # MAIN, centre panel: FLT INST / INBOUND / GLIDE PATH
ZR_PITCH = (-0.505, 1.685)            # MAIN: PITCH control
ZR_SEL_NAMES = ["FLT INST", "INBOUND", "GLIDE PATH"]
ZR_SEL_DEG = [-45, 0, 45]


def paint_zr(P, small):
    c = MAIN.px(*ZR_AB)
    k = ZR_R * PPF * 0.7
    for d in (-2, -1, 1, 2):
        P.disc((c[0] + d * k / 2, c[1]), 3, COL["white"], lit=(200, 160, 100))
        P.disc((c[0], c[1] + d * k / 2), 3, COL["white"], lit=(200, 160, 100))
    P.line([(c[0] - 12, c[1]), (c[0] + 12, c[1])], COL["white"], 2)
    # the heading selector face (photograph): a heading scale across the top behind the big white
    # course arrow, OUTBOUND and INBOUND either side, PITCH and the selector's GLIDE PATH low down
    fa, fb, fr_ = ZR_FACE
    c = MAIN.px(fa, fb)
    R = fr_ * PPF
    for k in range(-7, 8):
        a = k * 10
        P.line([polar(c, R * (0.78 if k % 3 else 0.7), a), polar(c, R * 0.9, a)], COL["white"], 3 if k % 3 == 0 else 2)
        if k % 3 == 0:
            P.text(polar(c, R * 0.6, a), "%d" % ((k * 10) % 360 // 10), small * 0.4)
    arrow = [(0, -0.92), (0.17, -0.55), (0.06, -0.55), (0.06, 0.15), (-0.06, 0.15), (-0.06, -0.55), (-0.17, -0.55)]
    P.d.polygon([(c[0] + x * R, c[1] + y * R) for x, y in arrow], fill=(235, 235, 228, 255))
    P.text((c[0] - R * 0.62, c[1] - R * 0.2), "OUTBOUND", small * 0.36)
    P.text((c[0] + R * 0.62, c[1] - R * 0.2), "INBOUND", small * 0.36)
    a, b = ZR_SEL
    cc = MAIN.px(a, b)
    for name, deg in zip(ZR_SEL_NAMES, ZR_SEL_DEG):
        P.text(polar(cc, 0.04 * PPF, deg), name.replace(" ", "\n"), small * 0.28)
    P.text(MAIN.px(ZR_PITCH[0], ZR_PITCH[1] + 0.045), "PITCH", small * 0.36)


def zero_reader(root):
    fr = MAIN
    a, b = ZR_AB
    k = ZR_R * 0.7
    # pointers: the vertical one moves sideways (steering), the horizontal one up and down (pitch)
    for name, dref, vertical in (("zr_vert", "hs125/zr/vert", True), ("zr_horiz", "hs125/zr/horiz", False)):
        m = Mesh()
        shape = [(-0.005, -0.09), (0.005, -0.09), (0.005, 0.09), (-0.005, 0.09)] if vertical else \
            [(-0.09, -0.005), (0.09, -0.005), (0.09, 0.005), (-0.09, 0.005)]
        m.poly([fr.vec(x, y, 0.004 if vertical else 0.006) for x, y in shape], [sw("white")] * 4, fr.normal)
        n = Node(name, m)
        travel = fr.vec(k, 0, 0) if vertical else fr.vec(0, k, 0)
        n.at(fr.p(a, b)).trans(mul(travel, -1), travel, -1, 1, dref)
        n.light = (0, 1, LIGHTS)
        root.add(n)
    # two OFF flags, shown with no power
    for dx in (-0.06, 0.06):
        m = Mesh()
        m.poly([fr.vec(dx - 0.025, -0.06, 0.008), fr.vec(dx + 0.025, -0.06, 0.008), fr.vec(dx + 0.025, -0.035, 0.008),
                fr.vec(dx - 0.025, -0.035, 0.008)], [sw("knob_red")] * 4, fr.normal)
        n = Node("zr_off%d" % (dx > 0), m)
        n.at(fr.p(a, b)).hide(-1.0, 0.5, "hs125/zr/off").show(0.5, 1.5, "hs125/zr/off")
        root.add(n)
    a, b = ZR_SEL
    m = knob_mesh(fr, 0.022, 0.02, "knob_blk")
    m.box((-0.004, 0.0, 0.0), (0.004, 0.032, 0.024), sw("white"))
    n = Node("zr_sel", m)
    n.at(fr.p(a, b)).rot_keys(fr.normal, [(i, -d) for i, d in enumerate(ZR_SEL_DEG)], "hs125/zr/mode")
    n.manip = "ATTR_manip_command_knob hand hs125/zr/mode_cw hs125/zr/mode_ccw Zero reader selector: FLT INST / INBOUND / GLIDE PATH"
    root.add(n)
    m = knob_mesh(fr, 0.016, 0.015, "knob_blk")
    m.box((-0.004, 0.0, 0.0), (0.004, 0.03, 0.018), sw("white"))          # the white lever (photograph)
    n = Node("zr_pitch_knob", m)
    n.at(fr.p(*ZR_PITCH))
    n.manip = "ATTR_manip_command_knob hand hs125/zr/pitch_up hs125/zr/pitch_down Zero reader PITCH: set the pitch attitude wanted"
    root.add(n)



# ------------------------------------------------------------------ airbrake DUMP
DUMP_ZONE = (-0.03, plate_b(0.36))  # PED: just aft of the airbrake lever's OPEN (aft) end, behind the plate


def dump_control(root):
    a, b = DUMP_ZONE
    fr = PED.at(b)
    z = Mesh()
    z.poly([fr.vec(-0.05, -0.04, 0.06), fr.vec(0.05, -0.04, 0.06), fr.vec(0.05, 0.04, 0.06),
            fr.vec(-0.05, 0.04, 0.06)], [sw("knob_blk")] * 4, fr.normal)
    n = Node("abrk_dump", z)
    n.at(PED.p(a, b))
    n.invisible = True
    n.manip = ("ATTR_manip_command button hs125/brake/dump Airbrake DUMP: with the lever at OPEN and LANDING flap, "
               "click to lift it to DUMP (flaps to 73 deg); click again to come back")
    root.add(n)
    m = Mesh()
    m.box((-0.02, -0.01, 0.0), (0.02, 0.01, 0.03), sw("knob_red"))
    t = Node("abrk_dump_tab", m)
    t.at(fr.p(a - 0.11, b)).trans((0, 0, 0), fr.vec(0, 0, 0.02), 0, 1, "hs125/sw/dump")       # on the shoulder, off the plate
    root.add(t)



# ------------------------------------------------------------------ flight instruments batch
FAST_ERECT_AB = (-1.806, 0.997)
ET_KNOB_AB = (-1.04, 1.62)
ACCEL_SET_AB = (-2.25, 0.335)        # (the accelerometer and this button raised clear of the port console's end, which meets the panel at b 0.30)
SYNC_BTN = [(-0.2, -0.2, "hs125/comp/sync_l", "L"), (-0.1, -0.2, "hs125/comp/sync_r", "R")]


def paint_instr(P, small):
    # elapsed-time dial at 9 o'clock on the clock, 15 minutes round
    c = MAIN.px(CLOCK_AB[0] - 0.032, CLOCK_AB[1])
    P.disc(c, 0.02 * PPF, (25, 25, 26), outline=(140, 140, 140, 255), width=1)
    P.text(MAIN.px(*ET_KNOB_AB), "", small)
    P.text(MAIN.px(ET_KNOB_AB[0], ET_KNOB_AB[1] - 0.03), "ET", small * 0.4)
    P.text(MAIN.px(ACCEL_SET_AB[0], ACCEL_SET_AB[1] + 0.035), "PUSH TO SET", small * 0.35)
    P.text(MAIN.px(FAST_ERECT_AB[0], FAST_ERECT_AB[1] - 0.03), "FAST ERECT", small * 0.35)
    for _a, _b, _c, label in SYNC_BTN:
        P.text(RRIGHT.px(_a, _b - 0.035), label, small * 0.5)
    P.text(RRIGHT.px(SYNC_AB[0], SYNC_AB[1] + 0.06), "COMPASS SYNC", small * 0.45)
    P.text(PORT.px(0.19, 0.24), "INSTRUMENTS", small * 0.6)
    # standby compass ball: a black band, white ticks every 10 deg and the headings every 30, set
    # out as on a whisky compass (read from aft, the headings run right to left)
    fr = STBYF
    P.d.rectangle(fr.box(), fill=(18, 18, 19, 255))
    for k in range(36):
        th = -180 + 10 * k                          # longitude, deg (0 faces aft)
        a = fr.a0 + (th + 180) / 360 * (fr.a1 - fr.a0)
        h = (-th) % 360
        x, y = fr.px(a, 0.0)
        L = (0.016 if h % 30 == 0 else 0.01) * PPF
        P.d.rectangle([x - 0.6 * ATLAS_K, y + 0.006 * PPF, x + 0.6 * ATLAS_K, y + 0.006 * PPF + L], fill=(225, 225, 215, 255))
    for k in range(12):
        th = -180 + 30 * k
        h = (-th) % 360
        a = fr.a0 + (th + 180) / 360 * (fr.a1 - fr.a0)
        x, y = fr.px(a, 0.0)
        label = {0: "N", 90: "E", 180: "S", 270: "W"}.get(h % 360, str(h // 10))
        P.text((x, y - 0.012 * PPF), label, 0.026 * PPF)


def instruments2(root):
    def button(name, fr, ab, cmd, tip, r=0.014, held=None):
        n = Node(name, knob_mesh(fr, r, 0.012, "knob_blk"))
        n.at(fr.p(*ab))
        if held:
            n.trans((0, 0, 0), fr.vec(0, 0, -0.006), 0, 1, held)
        n.manip = "ATTR_manip_command button %s %s" % (cmd, tip)
        root.add(n)
    button("fast_erect", MAIN, FAST_ERECT_AB, "hs125/hgu/fast_erect", "Horizon fast erection: hold (not within 40 s of switch-on)")
    button("et_knob", MAIN, ET_KNOB_AB, "hs125/clock/et", "Elapsed time: press to start, stop, return")
    button("accel_set", MAIN, ACCEL_SET_AB, "hs125/accel/reset", "Accelerometer PUSH TO SET")
    button("horn_isolate", MAIN, HORN_ISO_AB, "hs125/cab/horn_isolate",
           "HORN ISOLATE: silences the cabin altitude horn (the CABIN ALT light stays on)", r=0.02,
           held="hs125/cab/horn_iso_held")
    # the FIRE panel's own lamp (Fig C item 7): a hooded lamp between the EXT FIRED lights
    lm = knob_mesh(FIREP, 0.02, 0.012, "knob_blk", 16, worn=0)
    lm.merge(knob_mesh(FIREP, 0.012, 0.004, "lens_clear" if "lens_clear" in COL else "white", 12, worn=0).translated(FIREP.vec(0, 0, 0.012)))
    n = Node("fire_panel_lamp", lm)
    n.at(FIREP.p(*FIRE_LAMP_AB))
    n.manip = tip_manip("FIRE panel lamp (lit with the ROOF lamps)")
    root.add(n)
    for a, b, cmd, label in SYNC_BTN:
        button("sync_" + label.lower(), RRIGHT, (a, b), cmd,
               "Compass synchronisation %s: hold; L increases the heading, R decreases it" % label, r=0.016)
    # elapsed-time minute hand on the small dial
    n = Node("clock_et", needle_mesh(MAIN, 0.018, 0.0025, NEEDLE_D - NEEDLE_STEP))
    n.at(MAIN.p(CLOCK_AB[0] - 0.032, CLOCK_AB[1])).rot(MAIN.normal, 0, -360, 0, 360, "hs125/ind/clock[3]")
    n.light = (0, 1, LIGHTS)
    root.add(n)
    # E2B standby compass: the ball turning in its bowl, the bowl's black housing open aft, the
    # lubber line across the window, the deviation-corrector box above and the bracket up to the
    # dimmer box's underside (with its lighting lead)
    fr = STBYF
    cx, cy, cz = STBY_C
    nlat, nlon = 9, 37
    rows = []
    for i in range(nlat):
        ph = -math.pi / 2 + math.pi * i / (nlat - 1)
        rows.append([(STBY_R * math.cos(ph) * math.sin(math.radians(-180 + 10 * j)), STBY_R * math.sin(ph),
                      STBY_R * math.cos(ph) * math.cos(math.radians(-180 + 10 * j))) for j in range(nlon)])
    ball = Mesh()
    ball.grid(rows, lambda i, j, p: fr.uv(fr.a0 + j / (nlon - 1) * (fr.a1 - fr.a0),
                                          fr.b0 + i / (nlat - 1) * (fr.b1 - fr.b0)), out_hint=lambda q: q)
    card = Node("stby_card", ball)
    card.at(STBY_C).rot((0, 1, 0), 0, 360, 0, 360, "hs125/ind/stby_hdg")
    card.light = (0, 1, LIGHTS)
    card.manip = tip_manip(TIPS["stby_compass"])
    root.add(card)
    m = Mesh()
    R = STBY_R + 0.018
    win = math.radians(58)                     # the aft window's half-angle
    shell = []
    for i in range(10):                        # from the window's rim round to the forward pole
        a_ = win + (math.pi - win) * i / 9
        shell.append([(cx + R * math.sin(a_) * math.cos(2 * math.pi * k / 24), cy + R * math.sin(a_) * math.sin(2 * math.pi * k / 24),
                       cz + R * math.cos(a_)) for k in range(24)])
    m.grid(shell, lambda i, j, p: sw("knob_blk"), out_hint=lambda q: sub(q, STBY_C), closed_j=True)
    rim_in = [(cx + (STBY_R + 0.006) * math.sin(win) * math.cos(2 * math.pi * k / 24),
               cy + (STBY_R + 0.006) * math.sin(win) * math.sin(2 * math.pi * k / 24), cz + R * math.cos(win)) for k in range(24)]
    m.grid([shell[0], rim_in], lambda i, j, p: sw("knob_blk"), out_hint=lambda q: (0.0, 0.0, 1.0), closed_j=True)
    zl = cz + STBY_R + 0.006
    m.box((cx - 0.0025, cy - 0.045, zl), (cx + 0.0025, cy + 0.045, zl + 0.003), sw("white"))      # lubber line
    m.cylinder((cx, cy + R * 0.8, cz), (cx, cy + R + 0.055, cz), 0.05, 0.05, sw("knob_blk"), segs=16)     # corrector box
    for k in range(12):                        # its ribs
        a_ = 2 * math.pi * k / 12
        p0 = (cx + 0.05 * math.cos(a_), cy + R * 0.8 + 0.008, cz + 0.05 * math.sin(a_))
        m.cylinder(p0, add(p0, (0.0, 0.045, 0.0)), 0.006, 0.006, sw("knob_blk"), segs=5)
    top = ROOFE.origin[1]
    m.cylinder((cx, cy + R + 0.055, cz), (cx, top, cz), 0.014, 0.014, sw("knob_blk"), segs=8)           # bracket stem
    m.box((cx - 0.07, top - 0.012, cz - 0.04), (cx + 0.07, top, cz + 0.04), sw("knob_blk"))             # its foot
    _tube(m, [(cx + 0.05, cy + R + 0.03, cz + 0.02), (cx + 0.09, cy + R + 0.06, cz + 0.05), (cx + 0.1, top - 0.005, cz + 0.03)],
          0.006, "knob_blk", 6)                                                                         # lighting lead
    root.add(Node("stby_box", m))


# ------------------------------------------------------------------ aft roof panel controls
TEMP_INCDEC = (-0.24, 0.14)
TEMP_SEL = (2.356, 0.664)          # MAIN, co-pilot's panel: AIR CONDITIONING COOL/HOT selector (PN Pt V Fig D)
INSTR_DIM = (0.22, 0.12)
AMPS_35 = (0.46, -0.14)


def paint_roof2(P, small):
    fr = ROOF2
    a, b = TEMP_INCDEC
    P.text(TEMP_FR.px(a, b + 0.045), "INCREASE", small * 0.4)
    P.text(TEMP_FR.px(a, b - 0.045), "DECREASE", small * 0.4)
    a, b = TEMP_SEL
    c = MAIN.px(a, b)
    for name, deg in (("COOL", -100), ("16", -60), ("27", 60), ("HOT", 100)):
        P.text(polar(c, 0.055 * PPF, deg), name, small * 0.42)
    P.text(MAIN.px(a, b + 0.075), "AIR CONDITIONING", small * 0.42)
    P.text(AMPS_FR.px(AMPS_35[0], AMPS_35[1] + 0.04), "0-35\nAMPS", small * 0.38)


def roof2_controls(root):
    fr = TEMP_FR
    a, b = TEMP_INCDEC
    n = toggle_node("temp_incdec", fr)
    n.at(fr.p(a, b)).rot(fr.right, 25, -25, -1, 1, "hs125/sw/temp_incdec")
    root.add(n)
    for name, db, cmd, tip in (("temp_inc", 0.03, "hs125/temp/increase", "CABIN TEMP INCREASE (manual): hold"),
                               ("temp_dec", -0.03, "hs125/temp/decrease", "CABIN TEMP DECREASE (manual): hold")):
        z = Mesh()
        z.poly([fr.vec(-0.025, -0.025, 0.05), fr.vec(0.025, -0.025, 0.05), fr.vec(0.025, 0.025, 0.05),
                fr.vec(-0.025, 0.025, 0.05)], [sw("knob_blk")] * 4, fr.normal)
        zn = Node(name, z)
        zn.at(fr.p(a, b + db))
        zn.invisible = True
        zn.manip = "ATTR_manip_command button %s %s" % (cmd, tip)
        root.add(zn)
    a, b = TEMP_SEL
    m = knob_mesh(MAIN, 0.022, 0.02, "knob_blk")
    m.box((-0.004, 0.0, 0.0), (0.004, 0.032, 0.024), sw("white"))
    n = Node("temp_sel", m)
    n.at(MAIN.p(a, b)).rot_keys(MAIN.normal, [(16, 60), (27, -60)], "hs125/sw/temp_sel")
    n.manip = "ATTR_manip_command_knob hand hs125/temp/sel_up hs125/temp/sel_down Cabin temperature selector, 16 to 27 C"
    root.add(n)
    # rotary dimmers on the roof panel's forward lip, facing the floor
    for k, (a, label, dref, tip) in enumerate(DIMMERS):
        m = knob_mesh(ROOFE, 0.03, 0.03, "knob_blk")
        m.box((-0.005, 0.0, 0.0), (0.005, 0.035, 0.032), sw("white"))
        n = Node("dimmer_%d" % k, m)
        n.at(ROOFE.p(a, 0.0)).rot(ROOFE.normal, 135, -135, 0, 1, dref)
        n.manip = "ATTR_manip_axis_knob hand 0 1 0.05 0.02 %s %s" % (dref, tip)
        root.add(n)
    fr = AMPS_FR
    n = Node("amps_35", knob_mesh(fr, 0.015, 0.012, "knob_blk"))
    n.at(fr.p(*AMPS_35)).trans((0, 0, 0), fr.vec(0, 0, -0.006), 0, 1, "hs125/sw/amps_35")
    n.manip = "ATTR_manip_command button hs125/elec/amps_35 0-35 AMPS: hold for the sensitive ammeter scale"
    root.add(n)



def _loft(m, rings, colour, cap_ends=True):
    """Join a list of closed rings (same point count) into a tube; flat caps at the ends."""
    n = len(rings[0])
    c0 = mul(tuple(map(sum, zip(*rings[0]))), 1.0 / n)
    m.grid(rings, lambda i, j, p: sw(colour), closed_j=True,
           out_hint=lambda c: sub(c, mul(tuple(map(sum, zip(*rings[min(len(rings) - 1, 1)]))), 1.0 / n)))
    if cap_ends:
        for ring, sgn in ((rings[0], -1), (rings[-1], 1)):
            cen = mul(tuple(map(sum, zip(*ring))), 1.0 / n)
            nrm = norm(cross(sub(ring[1], ring[0]), sub(ring[2], ring[0])))
            other = mul(tuple(map(sum, zip(*rings[1 if sgn < 0 else -2]))), 1.0 / n)
            pts = ring if dot(nrm, sub(cen, other)) > 0 else ring[::-1]
            m.poly(pts, [sw(colour)] * n)
    return m


def _tube(m, path, radius, colour, segs=10):
    """A round tube along a polyline (local frames from the path's tangent)."""
    rings = []
    for k, p in enumerate(path):
        t = norm(sub(path[min(k + 1, len(path) - 1)], path[max(k - 1, 0)]))
        a = norm(cross(t, (0.0, 0.0, 1.0))) if abs(t[2]) < 0.9 else norm(cross(t, (1.0, 0.0, 0.0)))
        b = cross(t, a)
        r = radius(k / (len(path) - 1)) if callable(radius) else radius
        rings.append([add(p, add(mul(a, r * math.cos(2 * math.pi * q / segs)), mul(b, r * math.sin(2 * math.pi * q / segs))))
                      for q in range(segs)])
    return _loft(m, rings, colour)


# control column (PN Pt II ground-lock illustration and the photographs): a tapered column pivoted
# at the floor for pitch, a round hub at the top about which the ram's-horn handwheel turns for roll,
# and a small box on the outboard horn with a red switch (the auto-pilot cut-out)
YOKE_PIVOT_Y = -1.85          # column pivot, just above the floor
YOKE_HUB_Y = -0.52            # hub centre, level with the foot of the instrument panel
YOKE_SY, YOKE_SX = 2.0, 1.4   # handwheel height and width over the first estimate (photographs)
# one arm of the handwheel from the hub to the tip (x outboard, y up, z aft of the hub), from PN
# Pt I Ch 5 Fig 1: apex 0.28 ft out and 0.49 ft up, tip 0.56 ft out and 0.44 ft up
YOKE_ARM = [(0.04, 0.0, 0.12), (0.09, 0.12, 0.125), (0.15, 0.28, 0.13), (0.22, 0.42, 0.13), (0.29, 0.49, 0.13),
            (0.37, 0.5, 0.13), (0.46, 0.475, 0.13), (0.54, 0.44, 0.13)]
YOKE_Z = 8.05
YOKE_PITCH = 12.0             # degrees of column travel each way


def yoke(root, x, who):
    s = -1 if who == "pilot" else 1                      # outboard side
    h = YOKE_HUB_Y - YOKE_PIVOT_Y
    # floor boot round the pivot (fixed)
    b = Mesh()
    rect = lambda w, d, y: [(-w, y, -d), (w, y, -d), (w, y, d), (-w, y, d)]
    _loft(b, [[add(p, (x, 0.0, YOKE_Z)) for p in rect(0.16, 0.12, -2.0)],
              [add(p, (x, 0.0, YOKE_Z)) for p in rect(0.09, 0.07, YOKE_PIVOT_Y + 0.12)]], "yoke")
    boot = Node("yoke_boot_" + who, b)
    # click the boot to hide the yoke (and again to show it), so it does not block the panel
    hide = "hs125/ui/yoke_hide[%d]" % (0 if who == "pilot" else 1)
    boot.manip = "ATTR_manip_toggle hand 1 0 %s Hide or show the %s's control column" % (hide, "1st pilot" if who == "pilot" else "co-pilot")
    root.add(boot)
    # the column, pitching about the floor pivot; tapered and slightly cranked aft at the top
    col = Mesh()
    rings = []
    for f in (0.0, 0.2, 0.45, 0.75, 0.92):
        w, d = 0.14 - 0.07 * f, 0.075 - 0.03 * f              # broad at the foot, tapering (PN Fig 1)
        rings.append([add(p, (0.0, 0.0, 0.05 * f * f)) for p in rect(w, d, f * h)])
    _loft(col, rings, "yoke")
    col.cylinder((0.0, h, 0.02), (0.0, h, 0.1), 0.09, 0.09, sw("yoke"), segs=16)       # hub
    n = Node("yoke_" + who, col)
    n.hide(0.5, 1.0, hide)
    n.at((x, YOKE_PIVOT_Y, YOKE_Z))
    n.rot((1, 0, 0), -YOKE_PITCH, YOKE_PITCH, -1, 1, "sim/cockpit2/controls/yoke_pitch_ratio")
    n.trans((0, 0, -0.012), (0, 0, 0.012), -1.2, 1.2, "hs125/ind/shaker")      # stick shaker
    # the handwheel (PN Pt I Ch 5 Fig 1): a "ram's horn" without a stem: from the hub boss each arm
    # sweeps up and out in a smooth curve to its apex, then out and slightly down to a rounded
    # tip.  Proportions from the drawing, scaled by the column (floor to hub 1.48 ft)
    hw = Mesh()
    hw.cylinder((0.0, 0.0, 0.1), (0.0, 0.0, 0.14), 0.1, 0.1, sw("lever"), segs=20)     # hub boss
    arm = YOKE_ARM
    for side in (-1, 1):
        path = [(side * x, y, z) for x, y, z in arm]
        _tube(hw, path, 0.034, "knob_blk", 12)
        t = path[-1]                                       # rounded tip
        hw.cylinder(t, add(t, (side * 0.02, -0.006, 0.0)), 0.034, 0.012, sw("knob_blk"), segs=12)
    hw.cylinder((0.0, -0.03, 0.12), (0.0, 0.05, 0.12), 0.05, 0.05, sw("knob_blk"), segs=12)  # the arms' root
    wear_mesh(hw, lambda p: (abs(p[0]) - 0.1) / 0.22)        # the horns, where the hands hold them
    wheel = Node("yoke_wheel_" + who, hw)
    wheel.at((0.0, h, 0.0))
    wheel.rot((0, 0, 1), 70, -70, -1, 1, "sim/cockpit2/controls/yoke_roll_ratio")
    n.add(wheel)
    # switch box on the outboard arm below its apex, red switch on its face (auto-pilot cut-out)
    bx = Mesh()
    bp = (s * 0.16, 0.3)                                     # on the outboard rising arm
    bx.box((bp[0] - 0.05, bp[1] - 0.04, 0.15), (bp[0] + 0.05, bp[1] + 0.04, 0.22), sw("yoke"))
    wheel.add(Node("ap_cutout_box_" + who, bx))
    c = Mesh()
    c.box((bp[0] - 0.013, bp[1] - 0.013, 0.22), (bp[0] + 0.013, bp[1] + 0.013, 0.26), sw("knob_red"))
    cut = Node("ap_cutout_" + who, c)
    cut.manip = "ATTR_manip_command button hs125/ap/cutout Auto-pilot cut-out: press to disengage"
    wheel.add(cut)
    root.add(n)


def section_at(z):
    rows = S.FUSELAGE
    for (z0, t0, b0, w0), (z1, t1, b1, w1) in zip(rows, rows[1:]):
        if z0 <= z <= z1:
            f = (z - z0) / (z1 - z0)
            return (t0 + f * (t1 - t0), b0 + f * (b1 - b0), w0 + f * (w1 - w0))
    return rows[-1][1:]


def glass_y(x, z, k=0.955):
    """Height of the inside of the windscreen at x, z: the round skin, or the flat pane where
    that is lower."""
    yt, yb, hw = section_at(z)
    yc, hh = (yt + yb) / 2, (yt - yb) / 2
    t = max(-1.0, min(1.0, x / (k * hw)))
    y = yc + k * hh * math.cos(math.asin(t))
    n, h = flat_plane(-1 if x < 0 else 1)
    if 5.0 < z < 7.6 and abs(x) < 2.4:
        y = min(y, (h - 0.05 - n[0] * x - n[2] * z) / n[1])
    return y


def lip_y(x):
    """The glareshield's lip: level over the centre panel, then a straight line down to each end,
    above the side panels' kinked tops (the gap behind is dark)."""
    # its wings lifted clear of the side panels' tops, leaving a gap in which the windscreen
    # struts show behind the panels (the user)
    hi, lo, w = 2.17, 1.66, 0.7
    ax = abs(x)
    if ax <= w:
        return hi
    return hi + (min(ax, 2.55) - w) / (2.55 - w) * (lo - hi)


def panel_top(x):
    """Height of the top edge of the main panel outline at x (MAIN frame: y = b)."""
    top = PANEL_TOP
    if x <= top[0][0]:
        return top[0][1]
    for (x0, y0), (x1, y1) in zip(top, top[1:]):
        if x <= x1:
            return y0 + (y1 - y0) * (x - x0) / (x1 - x0)
    return top[-1][1]


def glareshield(root):
    """The black padded glareshield: a rolled lip over the panel top that follows the panel
    outline, so it droops to the side pillars ("gull wing" in the photographs), with its top
    sloping forward under the windscreen to the coaming.  The FIRE panel sits on it at the
    centre; round lamps at each end."""
    xl, xr = FIRE_X + FIREP.a0 + 0.02, FIRE_X + FIREP.a1 - 0.02   # the bare metal runs just inside the panel's ends
    xs = sorted(set([round(-2.5 + 0.05 * i, 4) for i in range(101)] + [-0.5, 0.5, xl, xr] +
                    [xl - FIRE_TAPER * k / 8 for k in range(1, 8)] + [xr + FIRE_TAPER * k / 8 for k in range(1, 8)]))
    rows = []
    for x in xs:
        yl = lip_y(x) + PANEL_DY                          # lip height
        yf = min(COAMING_Y, yl)                                # front edge meets the coaming
        # the shroud's crown just above the lip and its front edge on the coaming, both kept
        # inside the skin: towards the sides, where the fuselage curves in, the shroud is shorter
        zc = 6.75
        while zc < 7.0 and glass_y(x, zc) - 0.05 < yl + 0.04:
            zc += 0.01
        yt = min(yl + 0.06, glass_y(x, zc) - 0.05)
        zf = 6.0
        while zf < zc - 0.1 and glass_y(x, zf) - 0.03 < yf:
            zf += 0.02
        prof = [(zf, min(yf, glass_y(x, zf) - 0.03)), (zc, yt), (7.02, max(yt, yl + 0.04)), (7.16, yl + 0.06), (7.24, yl + 0.04), (7.28, yl - 0.01),
                (7.24, yl - 0.07), (7.12, yl - 0.1), (7.0, yl - 0.1), (6.9, yl - 0.05)]
        # at the CAGS and FIRE panel the vinyl roll tapers sharply into its sides, leaving the bare
        # metal under it, the profile shrunk about a core point (the user, photograph)
        t = min(1.0, max(0.0, max(xl - x, x - xr) / FIRE_TAPER))
        k = 0.6 + 0.4 * t * t * (3 - 2 * t)          # the vinyl tapers into the panel's sides; the metal
                                                      # under it stays behind the panel's face
        zc0, yc0 = 7.02, yl - 0.03
        prof = [(zc0 + (z - zc0) * k, yc0 + (y - yc0) * k) if z > 6.95 else (z, y) for z, y in prof]
        rows.append([(x, y, z) for z, y in prof])
    # black vinyl over rubber (the user): a leather-grain tile; the profile cut finer than the
    # tile's padding, the same number of steps on each segment for every row
    nseg = len(rows[0])
    steps = [max(1, math.ceil(max(math.dist(r[k], r[(k + 1) % nseg]) for r in rows) / 0.045)) for k in range(nseg)]
    rows = [[add(mul(r[k], 1 - t / steps[k]), mul(r[(k + 1) % nseg], t / steps[k]))
             for k in range(nseg) for t in range(steps[k])] for r in rows]
    m = Mesh()
    cen = lambda c: (c[0], panel_top(c[0]) + PANEL_DY + 0.02, 7.0)
    il, ir = xs.index(xl), xs.index(xr)
    tiled_grid(m, rows[:il + 1], "vinyl", out_hint=lambda c: sub(c, cen(c)), closed_j=True)
    tiled_grid(m, rows[ir:], "vinyl", out_hint=lambda c: sub(c, cen(c)), closed_j=True)
    m.grid(rows[il:ir + 1], lambda i, j, p: sw("alu"), out_hint=lambda c: sub(c, cen(c)), closed_j=True)
    for row, sgn in ((rows[0], -1), (rows[-1], 1)):
        pts = row if sgn > 0 else row[::-1]
        m.poly(pts, [sw("coaming")] * len(pts), (sgn, 0.0, 0.0))
    root.add(Node("glareshield", m))
    # stitching (the user): a row of thread along the top of the vinyl, just forward of the roll,
    # where the cover is sewn; it stops where the vinyl tapers into the FIRE panel
    st = Mesh()
    x = -2.42
    while x < 2.42:
        x1 = x + 0.016
        if all(max(xl - q, q - xr) >= FIRE_TAPER + 0.02 for q in (x, x1)):
            ends = [(q, lip_y(q) + PANEL_DY + 0.0525, 7.2) for q in (x, x1)]
            _tube(st, ends, 0.0022, "hub", 4)
        x += 0.03
    root.add(Node("glareshield_stitching", st))
    # punkah louvres at the ends of the glareshield (photographs): white plastic eyeball vents of
    # the period: a bezel ring, a ball that swivels in it, and a nozzle that twists to open or shut
    for k, x in enumerate((-2.38, 2.38)):
        yl = lip_y(x) + PANEL_DY - 0.01
        c = (x, yl, 7.29)
        bez = Mesh()
        ring = lambda r, z: [(x + r * math.cos(2 * math.pi * j / 16), yl + r * math.sin(2 * math.pi * j / 16), z)
                             for j in range(16)]
        bez.grid([ring(0.062, 7.2), ring(0.062, 7.285), ring(0.056, 7.3), ring(0.044, 7.3), ring(0.042, 7.28)],
                 lambda i, j, p: sw("rubber"), out_hint=lambda q: sub(q, (x, yl, 7.24)), closed_j=True)
        bz = Node("vent_bezel%d" % k, bez)
        bz.manip = "ATTR_manip_drag_axis hand 0.03 0 0 -1 1 hs125/ui/vent_aim[%d] Air vent: drag across to swivel it" % k
        root.add(bz)
        ball = Mesh()
        rows = []
        for i in range(7):                                  # the visible cap of the ball
            t = math.radians(-70 + 140 * i / 6)
            rows.append([(0.042 * math.cos(t) * math.cos(2 * math.pi * j / 14), 0.042 * math.cos(t) * math.sin(2 * math.pi * j / 14),
                          0.042 * math.sin(t)) for j in range(14)])
        ball.grid(rows, lambda i, j, p: sw("rubber"), out_hint=lambda q: q, closed_j=True)
        # the nozzle and its dark bore
        nz = lambda r, z: [(r * math.cos(2 * math.pi * j / 12), r * math.sin(2 * math.pi * j / 12), z) for j in range(12)]
        ball.grid([nz(0.026, 0.035), nz(0.026, 0.058), nz(0.019, 0.06), nz(0.019, 0.045)],
                  lambda i, j, p: sw("rubber"), out_hint=lambda q: (q[0], q[1], 0.0), closed_j=True)
        ball.poly(nz(0.019, 0.046), [sw("face")] * 12, (0, 0, 1))
        bn = Node("vent%d" % k, None)
        bn.at(c).rot((0, 1, 0), -25, 25, -1, 1, "hs125/ui/vent_aim[%d]" % k)
        tw = Node("vent_ball%d" % k, ball)
        # the damper vanes inside the bore turn with the twist; the nozzle turns 90 deg
        vanes = Mesh()
        for sgn in (-1, 1):
            vanes.poly([(-0.018, sgn * 0.002, 0.05), (0.018, sgn * 0.002, 0.05), (0.018, sgn * 0.002, 0.057),
                        (-0.018, sgn * 0.002, 0.057)], [sw("lever")] * 4, (0, sgn, 0))
        tw.add(Node("vent_vanes%d" % k, vanes))
        tw.rot((0, 0, 1), 0, 90, 0, 1, "hs125/ui/vent_open[%d]" % k)
        tw.manip = ("ATTR_manip_toggle hand 1 0 hs125/ui/vent_open[%d] Air vent: click to twist open or shut" % k)
        bn.add(tw)
        root.add(bn)
    # (no dark backing between the side panels' tops and the lip: the gap is open, and the
    # windscreen struts show through it)


COAMING_Y = 1.40 + PANEL_DY

# ------------------------------------------------------------------ flight-deck glazing
# From the "Main Dimensions" three-view (PN Leading Particulars) at 47.9 px/ft (side) and 50 px/ft
# (front), checked against the brochure photograph:
#   the two forward panes, seen from the front: |x| 0.12 to 1.79 (1.69 at the top), y 1.13 to 2.14
#   three windows each side, seen from the side (z, y): the corner pane, the direct-vision panel
#   and a small rear window, on the flank outboard of |x| 1.95 (the pillar at the forward panes)
# (outer edge: the foot reaches nearly to the glareshield's end, reference/dominie_cockpit_bare_metalwork.jpg)
# (the user, reference/dominie_cockpit_bare_metalwork.jpg: the frames all but touch, at the centre
# post and at the slim pillar outboard, where the forward pane meets the direct-vision window)
GLASS_FWD = (0.085, None, None, 1.13, 2.14)      # x inner (the frames nearly meet), (unused), y foot, y head
# Each forward pane is flat (flat_plane) across the nose, then wraps round the corner onto the
# curved side (the user): its rear edge is a straight line in side view, its foot where the
# glareshield meets the cockpit side, parallel to the DV window's forward edge.
FWD_REAR = (7.05, 0.93, 1.0)                     # rear edge: foot z, foot y, dz/dy: 45 deg, parallel to the DV's forward edge (the user)
DV_GAP = 0.35                                    # ft (z) from the pane's rear edge to the DV's forward edge:
                                                 # both frames show, with a slim pillar between
GLASS_FWD_R = 0.18                                 # the forward panes' corner radius (photographs)
# Six windows in all (photographs): each forward pane wraps round the corner to the slim pillar
# at the end of the glareshield ("p1" below is that wrap-round, seen from the side), then the
# direct-vision panel and a small rear window each side, between slim pillars
# the corner pillar: a straight bar along this line (side view z, y), the panes meeting under it
CORNER_PILLAR = ((6.66, 0.88), (7.41, 2.01))
CENTRE_POST_Y = (1.13, 2.14)
# The direct-vision panel and the rear window, measured from the Main Dimensions side view (dom
# PDF page 14, at 148.6 px/ft, anchored on the corner pillar's foot and the side post): each is
# its own opening, framed, with well-rounded corners (GLASS_SIDE_R): the direct-vision panel a
# parallelogram, its forward edge parallel to the corner pillar; the rear window an upright
# rectangle, a frame's width aft of it
# The corner pane's aft edge (the corner pillar) runs parallel to the direct-vision panel's forward
# edge (dz/dy 0.663), its foot at the glareshield's end (|x| 2.55), so the forward windows' lower
# corners are as wide as the glareshield's
# The direct-vision window (the user, the red outline on a photograph from the right seat): as
# tall as the windscreen (y 1.13 to 2.14), its forward edge parallel to the forward pane's outer
# edge a slim pillar aft of it, its aft edge nearly upright (leaning aft at the top), so it is
# wide at the foot and narrow at the head (about 0.45).  There is no other window between it and
# the forward pane.
DV_RAKE = 45.0                                   # deg from upright: the DV's forward edge (the user), and
                                                 # the pane's rear edge parallel to it (FWD_REAR)


def _dv():
    """The DV window: its forward edge DV_GAP aft of the pane's rear edge at mid height, raked
    DV_RAKE about that point; its aft edge nearly upright, leaning aft at the top."""
    z0, y0, s_ = FWD_REAR
    y1 = GLASS_FWD[4]
    ym = (y0 + y1) / 2
    zm = z0 + DV_GAP + s_ * (ym - y0)
    t = math.tan(math.radians(DV_RAKE))
    zf0, zf1 = zm - t * (ym - y0), zm + t * (y1 - ym)
    return [(zf0, y0), (zf1, y1), (DV_AFT_Z, y1), (DV_AFT_Z, y0)]


# the DV's aft edge upright (the user), and the pillar to the rear window thin, the two frames
# (FRAME_W each) just meeting, so the view out to the side is clearer (the user)
DV_AFT_Z, REAR_FWD_Z = 8.99, 9.14
GLASS_SIDE = {"p2": _dv(),
              # the rear side window a little taller than the DV window (the user): 1.30 ft to its 1.21
              "p3": [(REAR_FWD_Z, 0.88), (REAR_FWD_Z, 2.18), (9.87, 2.18), (9.87, 0.88)]}
GLASS_SIDE_R = {"p2": 0.1, "p3": 0.1}
# the frame between the direct-vision panel and the rear window: a bar on this line
SIDE_POST = (((DV_AFT_Z + REAR_FWD_Z) / 2, 1.05), ((DV_AFT_Z + REAR_FWD_Z) / 2, 2.05))


def inset_poly(poly, r):
    """A convex polygon with its edges moved inward by r (ft)."""
    if r <= 0:
        return list(poly)
    area = sum(x0 * y1 - x1 * y0 for (x0, y0), (x1, y1) in zip(poly, poly[1:] + poly[:1]))
    sgn = 1.0 if area > 0 else -1.0                   # counter-clockwise: inward is to the left
    lines = []
    for (x0, y0), (x1, y1) in zip(poly, poly[1:] + poly[:1]):
        dx, dy = x1 - x0, y1 - y0
        L = math.hypot(dx, dy)
        nx, ny = -dy / L * sgn, dx / L * sgn
        lines.append(((x0 + nx * r, y0 + ny * r), (dx, dy)))
    out = []
    for k in range(len(lines)):
        (p, d), (q, e) = lines[k - 1], lines[k]
        den = d[0] * e[1] - d[1] * e[0]
        t = ((q[0] - p[0]) * e[1] - (q[1] - p[1]) * e[0]) / den
        out.append((p[0] + d[0] * t, p[1] + d[1] * t))
    return out


def rounded_outline(name, segs=5):
    """The window's outline with its corners rounded, for drawing."""
    r = GLASS_SIDE_R.get(name, 0.0)
    poly = GLASS_SIDE[name]
    if r <= 0:
        return list(poly)
    inner = inset_poly(poly, r)
    out = []
    n = len(poly)
    for k in range(n):
        c = inner[k]
        # the normals of the edges either side of this corner
        a0, a1 = poly[k - 1], poly[k]
        b0, b1 = poly[k], poly[(k + 1) % n]
        def nrm(u, v):
            dx, dy = v[0] - u[0], v[1] - u[1]
            L = math.hypot(dx, dy)
            return (dy / L, -dx / L)
        na, nb = nrm(a0, a1), nrm(b0, b1)
        area = sum(x0 * y1 - x1 * y0 for (x0, y0), (x1, y1) in zip(poly, poly[1:] + poly[:1]))
        if area < 0:                                   # clockwise: flip to the outward side
            na, nb = (-na[0], -na[1]), (-nb[0], -nb[1])
        t0, t1 = math.atan2(na[1], na[0]), math.atan2(nb[1], nb[0])
        while t1 - t0 > math.pi:
            t1 -= 2 * math.pi
        while t0 - t1 > math.pi:
            t1 += 2 * math.pi
        for j in range(segs + 1):
            t = t0 + (t1 - t0) * j / segs
            out.append((c[0] + r * math.cos(t), c[1] + r * math.sin(t)))
    return out
GLASS_SIDE_X = 1.4          # (the DV window's head reaches round onto the roof's curve)


def _in_poly(p, poly):
    x, y = p
    inside = False
    for (x0, y0), (x1, y1) in zip(poly, poly[1:] + poly[:1]):
        if (y0 > y) != (y1 > y) and x < x0 + (y - y0) * (x1 - x0) / (y1 - y0):
            inside = not inside
    return inside


def skin_point(z, th, k=1.0):
    yt, yb, hw = section_at(z)
    yc, hh = (yt + yb) / 2, (yt - yb) / 2
    return (k * hw * math.sin(th), yc + k * hh * math.cos(th), z)


def _poly_field(p, poly):
    """Signed distance from p to the polygon's edge, positive inside (ft)."""
    best = 1e9
    for (x0, y0), (x1, y1) in zip(poly, poly[1:] + poly[:1]):
        dx, dy = x1 - x0, y1 - y0
        t = max(0.0, min(1.0, ((p[0] - x0) * dx + (p[1] - y0) * dy) / (dx * dx + dy * dy)))
        best = min(best, math.hypot(p[0] - x0 - t * dx, p[1] - y0 - t * dy))
    return best if _in_poly(p, poly) else -best


def pane_fields(z, th, k=1.0):
    """A smooth field for each pane, positive inside the glass and roughly the distance (ft) to
    its edge: the shell is clipped along the zero line, so the openings have clean edges.  k is
    the section scale of the surface being cut (the shell is the inside skin, 0.955), so the
    opening is measured where that surface actually is and meets the frames (the user: the
    shell clipped some frame edges and fell short of others)."""
    x, y, _ = skin_point(z, th, k)
    side = "L" if x < 0 else "R"
    ax = abs(x)
    # the forward pane: its front-view outline (rounded corners, exactly the bolted frame's inner
    # edge), on the nose ahead of the flat windscreen's plane; the side skin behind it is closed.
    # (The corner "wrap-round" is the same pane seen from the side: its aft edge is this pane's
    # outboard edge, so there is no separate opening there.)
    u = dev_u(ax, y, z, k)
    out = {"fwd_" + side: _poly_field((u, y), fwd_poly()[1]) + GLASS_FWD_R}
    for name in ("p2", "p3"):
        r = GLASS_SIDE_R[name]
        out[name + "_" + side] = min(_poly_field((z, y), _INSET[name]) + r, ax - GLASS_SIDE_X)
    return out


_INSET = {k: inset_poly(v, GLASS_SIDE_R[k]) for k, v in GLASS_SIDE.items()}
# The forward pane is laid out "unrolled": u is the distance (ft) along the glass at height y,
# from the centreline across the flat pane to the crease where the plane meets the round skin,
# then round the skin aft.  The opening, its frame, the rain glass and the exterior paint all use
# this one outline (fwd_poly), so they meet.
_DEV = {}


def _dev_row(y, k):
    """(s, crease x, crease z, z table, u table) for the surface of scale k at height y."""
    key = (y, k)
    if key not in _DEV:
        n, _h = flat_plane(1)
        s_ = math.hypot(1.0, n[0] / n[2])
        lo, hi = 0.0, 3.3
        for _ in range(40):
            xm = (lo + hi) / 2
            if skin_at_zy(flat_z(xm, y), y, 1, k)[0] > xm:
                lo = xm
            else:
                hi = xm
        zc = flat_z(lo, y)
        zs, us = [zc], [lo * s_]
        prev = skin_at_zy(zc, y, 1, k)
        for i in range(1, 141):
            z = zc + 0.02 * i
            q = skin_at_zy(z, y, 1, k)
            zs.append(z)
            us.append(us[-1] + math.dist(prev, q))
            prev = q
        _DEV[key] = (s_, lo, zc, zs, us)
    return _DEV[key]


def _dev_u1(ax, y, z, k):
    s_, xc, zc, zs, us = _dev_row(y, k)
    if z <= zc:
        return min(ax * s_, us[0])
    i = min(len(zs) - 2, int((z - zc) / 0.02))
    return us[i] + (us[i + 1] - us[i]) * (z - zs[i]) / 0.02


def dev_u(ax, y, z, k=1.0):
    """The unrolled coordinate of the skin point (|x|, y, z) on the surface of scale k: across
    the flat pane by its |x|, round the corner by the arc length aft of the crease."""
    k = round(k * 200) / 200
    yq = math.floor(y * 100) / 100
    f = (y - yq) * 100
    a, b = _dev_u1(ax, yq, z, k), _dev_u1(ax, round(yq + 0.01, 2), z, k)
    return a + (b - a) * f


def dev_to3(u, y, side, k=1.0):
    """The point at unrolled (u, y) on the forward pane's glass, and its outward normal."""
    s_, xc, zc, zs, us = _dev_row(round(y, 3), k)
    n, _h = flat_plane(side)
    if u <= us[0]:
        x = u / s_
        return (side * x, y, flat_z(side * x, y)), n
    i = bisect.bisect_right(us, u) - 1
    i = max(0, min(len(us) - 2, i))
    z = zs[i] + 0.02 * (u - us[i]) / (us[i + 1] - us[i])
    p = skin_at_zy(z, y, side, k)
    yt, yb, hw = section_at(z)
    yc, hh = (yt + yb) / 2, (yt - yb) / 2
    return p, norm((p[0] / (hw * hw), (y - yc) / (hh * hh), 0.0))


_FWD = []


def fwd_poly():
    """The forward pane's outline in (u, y) and its inset by the corner radius: the inner edge at
    GLASS_FWD's x, the head level, the rear edge on FWD_REAR's line (round the corner), and the
    foot falling from GLASS_FWD's to the glareshield's end."""
    if not _FWD:
        z0, y0, s_ = FWD_REAR
        ui = GLASS_FWD[0] * _dev_row(1.5, 1.0)[0]
        # the rear edge straight (the user): its two ends only, a straight line on the unrolled glass
        rear = [(dev_u(2.9, y, z0 + s_ * (y - y0)), y) for y in (y0, GLASS_FWD[4])]
        poly = [(ui, GLASS_FWD[3])] + rear + [(ui, GLASS_FWD[4])]
        _FWD.extend([poly, inset_poly(poly, GLASS_FWD_R)])
    return _FWD


def rounded_pts(poly, r, e=0.0, segs=5):
    """The convex polygon with its corners rounded at radius r, grown outward by e: the same
    number of points for any e, so outlines at two offsets pair up."""
    inner = inset_poly(poly, r)
    area = sum(x0 * y1 - x1 * y0 for (x0, y0), (x1, y1) in zip(poly, poly[1:] + poly[:1]))
    out, n = [], len(poly)
    for k in range(n):
        def nrm(u, v):
            dx, dy = v[0] - u[0], v[1] - u[1]
            L = math.hypot(dx, dy)
            return (dy / L, -dx / L) if area > 0 else (-dy / L, dx / L)     # outward
        na, nb = nrm(poly[k - 1], poly[k]), nrm(poly[k], poly[(k + 1) % n])
        t0, t1 = math.atan2(na[1], na[0]), math.atan2(nb[1], nb[0])
        while t1 - t0 > math.pi:
            t1 -= 2 * math.pi
        while t0 - t1 > math.pi:
            t1 += 2 * math.pi
        c = inner[k]
        for j in range(segs + 1):
            t = t0 + (t1 - t0) * j / segs
            out.append((c[0] + (r + e) * math.cos(t), c[1] + (r + e) * math.sin(t)))
    return out


def glass_field(z, th, k=1.0):
    return max(pane_fields(z, th, k).values())


def window_at(z, th):
    """Name of the pane at skin angle th (0 at the crown, + to starboard) and station z, or None.
    Names: fwd_L / fwd_R, p1_L .. p3_R (L is port, the 1st pilot's side)."""
    f = pane_fields(z, th)
    name = max(f, key=f.get)
    return name if f[name] > 0 else None


def skin_on(x, y):
    """Station z where the nose skin passes through (x, y), searching aft from the nose tip."""
    lo, hi = 4.0, 9.0
    if skin_y(x, hi) < y:
        return None
    for _ in range(40):
        mid = (lo + hi) / 2
        if skin_y(x, mid) < y:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


def wiper_frame(idx):
    """Pivot, inboard direction, up-the-glass direction and outward normal for wiper idx: the
    blade sweeps in the plane through the pivot that best follows the curved forward pane."""
    x, _i, inward = WIPER_PIVOT[idx]
    y0 = GLASS_FWD[3] + 0.07
    p0 = (x, y0, flat_z(x, y0))
    pin = (x + inward, y0, flat_z(x + inward, y0))
    pup = (x, GLASS_FWD[4] - 0.15, flat_z(x, GLASS_FWD[4] - 0.15))
    along = norm(sub(pin, p0))
    out = norm(cross(along, norm(sub(pup, p0))))
    if out[1] < 0:
        out = mul(out, -1)
    up = norm(cross(out, along))
    if dot(up, sub(pup, p0)) < 0:
        up = mul(up, -1)
    return p0, along, up, out


def skin_y(x, z):
    yt, yb, hw = section_at(z)
    yc, hh = (yt + yb) / 2, (yt - yb) / 2
    t = max(-1.0, min(1.0, x / hw))
    return yc + hh * math.cos(math.asin(t))


def skin_at_zy(z, y, side, k=0.955):
    """The point on the (inside) skin at station z and height y, on one side (-1 port)."""
    yt, yb, hw = section_at(z)
    yc, hh = (yt + yb) / 2, (yt - yb) / 2
    c = max(-1.0, min(1.0, (y - yc) / (k * hh)))
    return (side * k * hw * math.sqrt(1 - c * c), y, z)


def pillars(m):
    """The straight centre post and corner pillars (photographs): square bars just inside the
    skin, covering the joints where the panes meet."""
    y0, y1 = CENTRE_POST_Y
    bars = []                       # (the centre post is the frame between the panes: window_frames)
    (za, ya), (zb, yb) = CORNER_PILLAR
    for side in (-1, 1):
        a, b = skin_at_zy(za, ya, side), skin_at_zy(zb, yb, side)
        bars.append((add(a, (-side * 0.04, 0.0, 0.02)), add(b, (-side * 0.04, 0.0, 0.02)), 0.075))
    (za, ya), (zb, yb) = SIDE_POST
    for side in (-1, 1):
        ends = []
        for z, y in ((za, ya), (zb, yb)):
            xs = []
            for name in ("p2", "p3"):
                n, h = side_plane(name, side)
                xs.append((h - n[1] * y - n[2] * z) / n[0])
            x = sum(xs) / 2 - side * 0.05
            ends.append((x, y, z))
        bars.append((ends[0], ends[1], 0.06))
    return                          # the window frames are the pillars (window_frames)


# ------------------------------------------------------------------ flat windscreen
# The two forward panes are flat (plan view: a V from the centre post to the corner pillars).
# Each is a plane fitted through the post and the pillar; the skin inside the pane is moved onto
# it along the section's radius, blending back to the round loft over FLAT_BLEND ft outside it.
FLAT_BLEND = 1.5
_PLANES = {}


def flat_plane(side):
    if side not in _PLANES:
        y0, y1 = CENTRE_POST_Y
        pb, pt = (0.0, y0, skin_on(0.0, y0)), (0.0, y1, skin_on(0.0, y1))
        (za, ya), (zb, yb) = CORNER_PILLAR
        qb, qt = skin_at_zy(za, ya, side, 1.0), skin_at_zy(zb, yb, side, 1.0)
        n = norm(cross(sub(qt, pb), sub(qb, pt)))
        if dot(n, (side, 1.0, -1.0)) < 0:
            n = mul(n, -1)                                 # outward: up, outboard, forward
        h = sum(dot(n, q) for q in (pb, pt, qb, qt)) / 4
        _PLANES[side] = (n, h)
    return _PLANES[side]


def flat_weight(z, th):
    if not (3.0 < z < 9.0):
        return 0.0
    x, y, _ = skin_point(z, th)
    f = pane_fields(z, th)["fwd_" + ("L" if x < 0 else "R")]
    t = max(0.0, min(1.0, 1.0 + f / FLAT_BLEND))
    # the fairing runs long above and behind the panes, but stops short of the cheat line below
    # them and of the nose ahead (the round nose and its markings are unchanged)
    def ramp(v, a, b):
        u = max(0.0, min(1.0, (v - a) / (b - a)))
        return u * u * (3 - 2 * u)
    t *= ramp(y, GLASS_FWD[3] - 0.45, GLASS_FWD[3]) * ramp(z, 4.9, 5.55)
    # ...and stops at the direct-vision window, a slim pillar outboard: the skin there is the DV
    # window's own (flat_dx), so its opening is not dragged off its frame
    fv = pane_fields(z, th)["p2_" + ("L" if x < 0 else "R")]
    t *= ramp(-fv, 0.0, 0.12)
    return t * t * (3 - 2 * t)


def flat_dz(z, th, k=1.0):
    """How far aft the skin at z, th moves to lie on the flat windscreen (0 off it).  The skin moves
    fore and aft only, so the panes' edges keep their drawn heights and stay straight."""
    w = flat_weight(z, th)
    if w <= 0:
        return 0.0
    x, y, _ = skin_point(z, th, k)
    zp = flat_z(x if x else -1e-4 if th < 0 else 1e-4, y) + (0.05 if k < 1 else 0.0)
    # only ever aft: where the skin is behind the plane it stays round (the wrap-round)
    return w * max(0.0, zp - z)


def flat_point(z, th, k=1.0):
    """The skin point, moved onto the flat windscreen where the forward panes are."""
    p = skin_point(z, th, k)
    return (p[0] + flat_dx(z, th, k), p[1], p[2] + flat_dz(z, th, k))


_SIDE_PLANES = {}
SIDE_BLEND = 0.4


def side_plane(name, side):
    """Plane through the four corners of side window name (each pane is flat)."""
    key = (name, side)
    if key not in _SIDE_PLANES:
        pts = [skin_at_zy(z, y, side, 1.0) for z, y in GLASS_SIDE[name]]
        n = norm(cross(sub(pts[2], pts[0]), sub(pts[3], pts[1])))
        if n[0] * side < 0:
            n = mul(n, -1)                                 # outward
        _SIDE_PLANES[key] = (n, sum(dot(n, q) for q in pts) / 4)
    return _SIDE_PLANES[key]


def flat_dx(z, th, k=1.0):
    """How far inboard the skin moves to lie on a flat side window (0 off them)."""
    if not (6.4 < z < 9.9):
        return 0.0
    x, y, _ = skin_point(z, th, k)
    if abs(x) < 1.0:
        return 0.0
    side = -1 if x < 0 else 1
    f = pane_fields(z, th)
    best = 0.0
    for name in ("p2", "p3"):
        fv = f.get(name + ("_L" if side < 0 else "_R"), -9)
        t = max(0.0, min(1.0, 1.0 + fv / SIDE_BLEND))
        w = t * t * (3 - 2 * t)
        if w <= 0:
            continue
        n, h = side_plane(name, side)
        xp = (h - (0.05 if k < 1 else 0.0) - n[1] * y - n[2] * z) / n[0]
        d = xp - x
        if d * side < 0:                                   # only ever inboard
            best = d * w if abs(d * w) > abs(best) else best
    return best


def flat_z(x, y):
    """Station of the flat windscreen at (x, y)."""
    n, h = flat_plane(-1 if x < 0 else 1)
    return (h - n[0] * x - n[1] * y) / n[2]


# Window frames (photograph reference/dominie_cockpit_bare_metalwork.jpg): inside, a dark frame
# round each opening, proud of the skin, with a row of bolt heads holding the glass
FRAME_W = 0.075                     # band width
FRAME_PROUD = 0.03                  # in front of the inner skin
BOLT_PITCH = 0.075


def _frame(m, pts_in, pts_out, to3, inward, d0, d1, closed=True, bolts=True, colour="coaming"):
    """A band between two paired outlines (2-D, mapped by to3), d0..d1 inward of the glass, with
    its edges, and bolt heads along its middle.  Open (closed=False): a band along a polyline."""
    inw = inward if callable(inward) else (lambda q: inward)
    P = lambda q, d: add(to3(q), mul(inw(q), d))
    n = len(pts_in)
    col = [sw(colour)] * 4
    for k in range(n if closed else n - 1):
        i0, i1, o0, o1 = pts_in[k], pts_in[(k + 1) % n], pts_out[k], pts_out[(k + 1) % n]
        for q, nn in (([P(i0, d1), P(o0, d1), P(o1, d1), P(i1, d1)], inw(i0)),
                      ([P(i0, d0), P(i0, d1), P(i1, d1), P(i1, d0)], None),
                      ([P(o0, d1), P(o0, d0), P(o1, d0), P(o1, d1)], None)):
            nrm = norm(cross(sub(q[1], q[0]), sub(q[3], q[0])))
            if nn is not None and dot(nrm, nn) < 0:
                q, nrm = q[::-1], mul(nrm, -1)
            m.poly(q, col, nrm)
    inward = inw(pts_in[0])
    if not bolts:
        return
    # bolt heads along the band's middle line, evenly pitched
    mid = [((a[0] + b[0]) / 2, (a[1] + b[1]) / 2) for a, b in zip(pts_in, pts_out)]
    pts3 = [P(q, d1) for q in mid] + ([P(mid[0], d1)] if closed else [])
    acc, nxt = 0.0, 0.0
    for p0, p1 in zip(pts3, pts3[1:]):
        L = math.dist(p0, p1)
        while nxt <= acc + L:
            t = (nxt - acc) / L if L > 0 else 0
            c = add(p0, mul(sub(p1, p0), t))
            u = norm(sub(p1, p0)) if L > 0 else (1, 0, 0)
            v = norm(cross(inward, u))
            ring = [add(c, add(mul(u, 0.009 * math.cos(math.pi * j / 3)), mul(v, 0.009 * math.sin(math.pi * j / 3))))
                    for j in range(6)]
            top = [add(q, mul(inward, 0.006)) for q in ring]
            for j in range(6):
                q = [ring[j], ring[(j + 1) % 6], top[(j + 1) % 6], top[j]]
                nrm = norm(cross(sub(q[1], q[0]), sub(q[3], q[0])))
                if dot(nrm, sub(q[0], c)) < 0:
                    q, nrm = q[::-1], mul(nrm, -1)
                m.poly(q, [sw("lever")] * 4, nrm)
            if dot(cross(sub(top[1], top[0]), sub(top[2], top[0])), inward) < 0:
                top = top[::-1]
            m.poly(top, [sw("lever")] * 6, inward)
            nxt += BOLT_PITCH
        acc += L


DV_LATCH = (0.08, 0.25, 0.85)       # the DV window's latch rod: inset from its forward edge, from-to (fractions up)


# The windscreen struts (the user; reference photograph from the seats): folded sheet-metal
# channels, riveted, one each side.  Each starts on the cockpit wall about 200 mm aft of the
# instrument panel and runs inboard and forward, parallel with the forward panes' foot, to an apex
# on the centreline forward of the centre panel (hidden under the glareshield there).  Outboard
# they pass aft of the side panels' plane, which is why those panels' tops are cut down while the
# glareshield runs straight.  The sweep is the panes' own (flat_plane), about 64 deg from the
# centreline as the three-view's corner pillar fixes it.
STRUT_Z_WALL = PANEL_Z + 0.66             # where each strut meets the wall (200 mm aft of the panel)
STRUT_Y = (0.83, 0.92)                     # its web, bottom and top: thin, clear above the side panels (the user)
STRUT_FLANGE = 0.05                        # the folded flanges, running forward from the web


def strut_line(side):
    """The strut's web line in plan: (x, z) at the wall and at the apex, parallel to the panes' foot."""
    n, _h = flat_plane(side)
    dzdx = abs(n[0] / n[2])                # the panes' foot line: z rises dzdx per ft outboard
    xw = abs(skin_at_zy(STRUT_Z_WALL, sum(STRUT_Y) / 2, side)[0]) - 0.01
    return (side * xw, STRUT_Z_WALL), (0.0, STRUT_Z_WALL - xw * dzdx)


def windscreen_struts(root):
    m = Mesh()
    y0, y1 = STRUT_Y
    for side in (-1, 1):
        (xw, zw), (xa, za) = strut_line(side)
        d = norm((xa - xw, 0.0, za - zw))                  # wall to apex
        aft = norm((-d[2], 0.0, d[0])) if side > 0 else norm((d[2], 0.0, -d[0]))
        if aft[2] < 0:
            aft = mul(aft, -1)                             # the web faces aft, to the pilots
        fwd = mul(aft, -1)
        W, A = (xw, 0.0, zw), (xa, 0.0, za)
        P = lambda base, y, off=0.0: add(add(base, (0.0, y, 0.0)), mul(fwd, off))
        # the web, then the top and bottom flanges folded forward, and their lips folded down/up
        faces = [([P(W, y0), P(A, y0), P(A, y1), P(W, y1)], aft),
                 ([P(W, y1), P(A, y1), P(A, y1, STRUT_FLANGE), P(W, y1, STRUT_FLANGE)], (0.0, 1.0, 0.0)),
                 ([P(W, y0), P(W, y0, STRUT_FLANGE), P(A, y0, STRUT_FLANGE), P(A, y0)], (0.0, -1.0, 0.0)),
                 ([P(W, y1, STRUT_FLANGE), P(A, y1, STRUT_FLANGE), P(A, y1 - 0.018, STRUT_FLANGE), P(W, y1 - 0.018, STRUT_FLANGE)], fwd)]
        for q, nn in faces:
            if dot(cross(sub(q[1], q[0]), sub(q[2], q[0])), nn) < 0:
                q = q[::-1]
            m.poly(q, [sw("panel")] * 4, nn)
        # rivets along the web, two rows near the folds
        L = math.dist((xw, zw), (xa, za))
        right = d if side < 0 else mul(d, -1)
        fr = Frame("strut", add(P(W, (y0 + y1) / 2), mul(aft, 0.001)), right, (0.0, 1.0, 0.0), 0, 0, 0, 0, 0, 0)
        if dot(fr.normal, aft) < 0:
            fr = Frame("strut", add(P(W, (y0 + y1) / 2), mul(aft, 0.001)), mul(right, -1), (0.0, 1.0, 0.0), 0, 0, 0, 0, 0, 0)
        sgn = 1.0 if dot(fr.right, d) > 0 else -1.0
        k = 1
        while 0.06 * k < L - 0.05:
            for bb in (-(y1 - y0) / 2 + 0.018, (y1 - y0) / 2 - 0.018):
                screw_head(m, fr, sgn * 0.06 * k, bb, 0.0065, h=0.0025)
            k += 1
    root.add(Node("windscreen_struts", m))


def window_frames(root):
    """The forward panes in black bolted frames (photographs: the bolts hold the glass); the corner,
    direct-vision and rear windows in plain frames, the DV window with its latch rod."""
    m = Mesh()
    for side in (-1, 1):
        n, h = flat_plane(side)
        to3 = lambda q, side=side: (side * q[0], q[1], flat_z(side * q[0], q[1]))
        poly = fwd_poly()[0]
        pin = rounded_pts(poly, GLASS_FWD_R, 0.0)
        pout = rounded_pts(poly, GLASS_FWD_R, FRAME_W)
        to3 = lambda q, side=side: dev_to3(q[0], q[1], side)[0]
        inward = lambda q, side=side: mul(dev_to3(q[0], q[1], side)[1], -1)
        _frame(m, pin, pout, to3, inward, 0.03, 0.035 + FRAME_PROUD)
        for name in ("p2", "p3"):
            n2, h2 = side_plane(name, side)
            to3s = lambda q, n2=n2, h2=h2: ((h2 - n2[1] * q[1] - n2[2] * q[0]) / n2[0], q[1], q[0])
            r = GLASS_SIDE_R[name]
            pin = rounded_pts(GLASS_SIDE[name], r, 0.0)
            pout = rounded_pts(GLASS_SIDE[name], r, FRAME_W)
            _frame(m, pin, pout, to3s, mul(n2, -1), 0.03, 0.06 + FRAME_PROUD, bolts=False, colour="wall")
            if name == "p2":                    # the latch rod along the DV window's forward edge
                (z0, y0), (z1, y1) = GLASS_SIDE["p2"][0], GLASS_SIDE["p2"][1]
                ends = []
                for f in DV_LATCH[1:]:
                    q = (z0 + (z1 - z0) * f + DV_LATCH[0], y0 + (y1 - y0) * f)
                    ends.append(add(to3s(q), mul(n2, -0.15)))
                _tube(m, ends, 0.012, "lever", 8)
                for e in ends:
                    _tube(m, [e, add(e, mul(n2, 0.07))], 0.016, "lever", 8)
    root.add(Node("window_frames", m))


def shell(root):
    """Inside skin of the flight deck, open where the glazing is.  Cells crossing a pane's edge
    are clipped along the panes' smooth field (pane_fields), so the openings have clean edges;
    the strips between the panes (centre post, pillars) are this skin, in the structure colour."""
    m = Mesh()
    k, nseg = 0.955, 240
    zs = [5.0 + 0.08 * i for i in range(64)] + [10.2, 10.4, 10.65, 11.0]
    ths = [2 * math.pi * j / nseg - math.pi for j in range(nseg + 1)]
    # the roof panel's opening: the panel is boxed into the roof (roof_housing), its top corners
    # above this skin; grid lines on the opening's edges, so it is cut square
    hx, hz0, hz1 = ROOF_HOLE
    zs = sorted(set([round(z, 4) for z in zs if abs(z - hz0) > 0.015 and abs(z - hz1) > 0.015] + [hz0, hz1]))
    yt_, yb_, hw_ = section_at((hz0 + hz1) / 2)
    th_h = math.asin(hx / (k * hw_))
    ths = sorted([t for t in ths if min(abs(t - th_h), abs(t + th_h)) > 0.01] + [th_h, -th_h])
    vid = {}
    ft = TILES["fibreglass"][2]
    R_ARC = 2.4                         # ft: arc length round the section ~ th x this

    kcache = {}

    def kk(z, th):
        """The skin's section scale: the inside skin (k) everywhere but round the forward panes,
        where it swells out to the outer skin, so it meets the frames at the windscreen's top
        outboard corners (which reach the outer skin) instead of hiding them."""
        key = (round(z, 5), round(th, 6))
        if key not in kcache:
            if not (5.0 < z < 10.3):
                kcache[key] = k
            else:
                # (and round the side windows, whose heads reach the outer skin where the roof
                # curves in: the user saw sky between the wall and their frames)
                f = pane_fields(z, th, 1.0)
                f = max(max(v_ for n_, v_ in f.items() if n_.startswith("fwd")) / 0.6,
                        max(v_ for n_, v_ in f.items() if not n_.startswith("fwd")) / 0.8)
                g = max(0.0, min(1.0, 1.0 + f))
                kcache[key] = k + (0.995 - k) * g * g * (3 - 2 * g)
        return kcache[key]

    def v(z, th, cell):
        """A vertex, its UV in the painted glass-fibre tile counted from its cell's tile corner."""
        iu, iv = cell
        key = (round(z, 5), round(th, 6), iu, iv)
        if key not in vid:
            p = flat_point(z, th, kk(z, th))
            yt, yb, hw = section_at(z)
            hh = (yt - yb) / 2
            n = norm((-math.sin(th) / hw, -math.cos(th) / hh, 0.0))
            vid[key] = m.vert(p, n, tile_uv("fibreglass", th * R_ARC - iu * ft, z - iv * ft))
        return vid[key]

    def cell_of(z0, t0):
        return (math.floor(t0 * R_ARC / ft), math.floor(z0 / ft))

    def skin(z, th):
        """Positive where there is skin: outside the glazing and above the floor."""
        x, y, _ = skin_point(z, th, k)
        hole = 1.0
        if y > 1.5 and hz0 - 0.2 < z < hz1 + 0.2:
            xh = flat_point(z, th, kk(z, th))[0]
            hole = max(abs(xh) - hx, hz0 - z, z - hz1)
        return min(-glass_field(z, th, kk(z, th)), y + 2.0, hole)

    def quad(z0, z1, t0, t1):
        cl = cell_of(z0, t0)
        a, b, c, d = v(z0, t0, cl), v(z1, t0, cl), v(z1, t1, cl), v(z0, t1, cl)
        m.tri(a, c, b); m.tri(a, d, c)                     # facing inward

    cache = {}

    def g(z, th):
        key = (round(z, 5), round(th, 6))
        if key not in cache:
            cache[key] = skin(z, th)
        return cache[key]

    for z0, z1 in zip(zs, zs[1:]):
        for t0, t1 in zip(ths, ths[1:]):
            sq = [(z0, t0), (z1, t0), (z1, t1), (z0, t1)]
            vals = [g(a, b) for a, b in sq]
            if all(val >= 0 for val in vals) and g((z0 + z1) / 2, (t0 + t1) / 2) >= 0:
                quad(z0, z1, t0, t1)
                continue
            if all(val < 0 for val in vals):
                continue
            # clip the cell to the skin side of the zero line (edges interpolated)
            poly = []
            for (pa, va), (pb, vb) in zip(zip(sq, vals), zip(sq[1:] + sq[:1], vals[1:] + vals[:1])):
                if va >= 0:
                    poly.append(pa)
                if (va >= 0) != (vb >= 0):
                    f = va / (va - vb)
                    poly.append((pa[0] + f * (pb[0] - pa[0]), pa[1] + f * (pb[1] - pa[1])))
            if len(poly) >= 3:
                cl = cell_of(z0, t0)
                ids = [v(a, b, cl) for a, b in poly]
                for q in range(1, len(ids) - 1):
                    m.tri(ids[0], ids[q + 1], ids[q])       # facing inward, as quad()
    # floor and rear bulkhead
    # (all clipped to the inside of the skin: their corners showed through the exterior, the user)
    clipped_quad(m, (-3.1, -2.0, 5.0), (3.1, -2.0, 5.0), (3.1, -2.0, 11.0), (-3.1, -2.0, 11.0), sw("floor"), (0, 1, 0), 0.25)
    # (with the doorway to the vestibule in its middle, x +-0.8, up to y 2.2: cabin.DOOR_W, DOOR_H;
    # its sliding curtain is the cabin's)
    for x0, x1, y0 in ((-3.1, -0.8, -2.0), (0.8, 3.1, -2.0), (-0.8, 0.8, 2.2)):
        tiled_quad(m, (x0, y0, 11.0), (x1, y0, 11.0), (x1, 3.1, 11.0), (x0, 3.1, 11.0), (0, 0, -1), "fibreglass",
                   clip=lambda q: inside_skin(q, 0.97))
    # flat coaming under the windscreen, below the glareshield, and a wall closing off the nose
    clipped_quad(m, (-2.5, COAMING_Y, 5.3), (2.5, COAMING_Y, 5.3), (2.3, COAMING_Y, 6.9), (-2.3, COAMING_Y, 6.9),
                 sw("coaming"), (0, 1, 0), 0.1, f=lambda q: inside_skin(q, 0.94))
    # (the wall stops at the panel's lower edge: below it is the footwell, footwell())
    tiled_quad(m, (-3.1, FOOT_CEIL, PANEL_Z - 0.03), (3.1, FOOT_CEIL, PANEL_Z - 0.03), (3.1, COAMING_Y, PANEL_Z - 0.03), (-3.1, COAMING_Y, PANEL_Z - 0.03), (0, 0, 1), "fibreglass",
               clip=lambda q: inside_skin(q, 0.97))
    for sx in (-1, 1):                                  # outboard of the footwell, closed as before
        x0, x1 = sorted((sx * FOOT_X, sx * 3.1))
        tiled_quad(m, (x0, -2.0, PANEL_Z - 0.03), (x1, -2.0, PANEL_Z - 0.03), (x1, FOOT_CEIL, PANEL_Z - 0.03),
                   (x0, FOOT_CEIL, PANEL_Z - 0.03), (0, 0, 1), "fibreglass", clip=lambda q: inside_skin(q, 0.97))
    pillars(m)
    root.add(Node("shell", m))
    glareshield(root)
    seats(root)
    moved_controls(root)
    roof_tunnel(root)


# The footwell under the instrument panel (design guide 2c): open forward to a bulkhead, with the
# rudder pedals; the pedestal runs forward through it as a tunnel.
FOOT_CEIL = PANEL_DY + 0.1          # the panel's lower edge (MAIN b = 0.1)
FOOT_Z = 5.75                       # the forward bulkhead
FOOT_X = 2.3                        # side walls
PEDAL_Z = 6.35                      # pedal faces at neutral
PEDAL_TRAVEL = 0.16                 # ft fore and aft at full rudder
PEDAL_DX = 0.27                     # each pedal's offset from the seat's centre line


def footwell(root):
    m = Mesh()
    z0, z1, yc = FOOT_Z, PANEL_Z - 0.03, FOOT_CEIL
    m.poly([(-FOOT_X, yc, z0), (FOOT_X, yc, z0), (FOOT_X, yc, z1), (-FOOT_X, yc, z1)], [sw("coaming")] * 4, (0, -1, 0))
    tiled_quad(m, (-FOOT_X, -2.0, z0), (FOOT_X, -2.0, z0), (FOOT_X, yc, z0), (-FOOT_X, yc, z0), (0, 0, 1), "fibreglass")
    for sx in (-1, 1):
        x = sx * FOOT_X
        q = [(x, -2.0, z0), (x, -2.0, z1), (x, yc, z1), (x, yc, z0)]
        tiled_quad(m, q[0], q[1], q[2], q[3], (-sx, 0, 0), "fibreglass")
    # sloping heel boards under each pilot's pedals
    for sx in (-1, 1):
        xc = sx * 1.15
        q = [(xc - 0.5, -2.0, 6.9), (xc + 0.5, -2.0, 6.9), (xc + 0.5, -1.86, z0), (xc - 0.5, -1.86, z0)]
        m.poly(q[::-1], [sw("floor")] * 4, norm((0, 1, 0.1)))
    # the pedestal's tunnel forward to the bulkhead
    tiled_box(m, (-0.42, -2.0, z0), (0.42, yc - 0.002, PANEL_Z - 0.04), "lining", skip=((0, 0, -1),))
    root.add(Node("footwell", m))


def pedal_mesh():
    """One pedal, at its pivot on the floor rail: an arm rising forward and the pedal pad, its face
    tilted back towards the pilot, ribbed."""
    m = Mesh()
    _tube(m, [(0.0, 0.0, 0.0), (0.0, 0.32, -0.05)], 0.018, "lever", 8)
    w, h = 0.11, 0.17
    c = (0.0, 0.42, -0.03)
    t = math.radians(18)                             # the face leans back
    up, n_ = (0.0, math.cos(t), math.sin(t)), (0.0, -math.sin(t), math.cos(t))
    P = lambda x, y, d=0.0: add(c, add((x, 0.0, 0.0), add(mul(up, y), mul(n_, d))))
    m.box((-w, c[1] - h - 0.02, c[2] - 0.05), (w, c[1] - h + 0.01, c[2] + 0.0), sw("knob_blk"))
    pts = [P(-w, -h), P(w, -h), P(w, h), P(-w, h)]
    m.poly(pts, [sw("knob_blk")] * 4, n_)
    back = [P(-w, -h, -0.03), P(-w, h, -0.03), P(w, h, -0.03), P(w, -h, -0.03)]
    m.poly(back, [sw("knob_blk")] * 4, mul(n_, -1))
    for (x0, y0), (x1, y1) in (((-w, -h), (w, -h)), ((w, -h), (w, h)), ((w, h), (-w, h)), ((-w, h), (-w, -h))):
        q = [P(x0, y0), P(x0, y0, -0.03), P(x1, y1, -0.03), P(x1, y1)]
        nn = norm(cross(sub(q[1], q[0]), sub(q[3], q[0])))
        if dot(nn, sub(P((x0 + x1) / 2, (y0 + y1) / 2), c)) < 0:
            q, nn = q[::-1], mul(nn, -1)
        m.poly(q, [sw("knob_blk")] * 4, nn)
    for k in range(6):                               # anti-slip ribs
        y = -h + 0.03 + k * (2 * h - 0.06) / 5
        m.poly([P(-w * 0.85, y - 0.006, 0.004), P(w * 0.85, y - 0.006, 0.004), P(w * 0.85, y + 0.006, 0.004),
                P(-w * 0.85, y + 0.006, 0.004)], [sw("lever")] * 4, n_)
    return m


def pedals(root):
    """Rudder pedals for each pilot: they slide fore and aft against each other with the rudder
    (left pedal forward for left rudder), and tilt forward at the top under toe-brake pressure."""
    rud = "sim/cockpit2/controls/yoke_heading_ratio"
    for who, xc in (("pilot", -1.15), ("copilot", 1.15)):
        rail = Mesh()
        for dx in (-PEDAL_DX, PEDAL_DX):                    # a track under each pedal
            rail.box((xc + dx - 0.03, -2.0, PEDAL_Z - 0.26), (xc + dx + 0.03, -1.95, PEDAL_Z + 0.26), sw("hub"))
        root.add(Node("pedal_rail_" + who, rail))
        for side, sgn, brake in (("L", -1, "sim/cockpit2/controls/left_brake_ratio"),
                                 ("R", 1, "sim/cockpit2/controls/right_brake_ratio")):
            n = Node("pedal_%s_%s" % (side, who))
            n.at((xc + sgn * PEDAL_DX, -1.94, PEDAL_Z))
            # left rudder (ratio -1): left pedal forward (-z), right pedal aft
            n.trans((0, 0, sgn * PEDAL_TRAVEL), (0, 0, -sgn * PEDAL_TRAVEL), -1, 1, rud)
            pad = Node("pedal_pad_%s_%s" % (side, who), pedal_mesh())
            pad.rot((1, 0, 0), 0, -14, 0, 1, brake)
            n.add(pad)
            root.add(n)


# The pilots' seats (PN Pt I Ch 8, "Emergency equipment and exits"; photographs): grey painted metal
# on a box pedestal, a rounded pan with the cushion in it notched at the front, a tall back with a
# rounded top, folding armrests on stalks, the height lever down the side; the cushion and back
# under sheepskin covers.
SEAT_Z = 9.4                       # the pan's centre
SEAT_TILT = math.radians(18)       # the back leans aft
SEAT_W = 1.5                       # widths x this (the user: half as wide again)
# each seat's outboard edge (the outer armrest) against the side console's inboard edge, leaving
# the widest gap between the seats to climb through (the user); the yokes and eyes stay at 1.15
SEAT_X = 2.02 - 0.02 - (0.47 * SEAT_W + 0.045)    # 2.02: CONSOLE_X[0]


def superellipsoid(m, centre, half, e, uvf, colour=None, deform=None, rot=None):
    """A rounded block (half-sizes half = (x, y, z); e < 1 squarer), smooth shaded.  uvf(local) ->
    uv, or a swatch colour; deform(local) -> local moves points before rotation (rot: x-axis deg)."""
    sg = lambda v, p: math.copysign(abs(v) ** p, v)
    rows = []
    for i in range(13):
        ph = -math.pi / 2 + math.pi * i / 12
        row = []
        for j in range(24):
            la = -math.pi + 2 * math.pi * j / 24
            q = (half[0] * sg(math.cos(ph), e) * sg(math.cos(la), e), half[1] * sg(math.sin(ph), e),
                 half[2] * sg(math.cos(ph), e) * sg(math.sin(la), e))
            if deform:
                q = deform(q)
            row.append(q)
        rows.append(row)
    loc = {}

    def world(q):
        if rot:
            c, s_ = math.cos(rot), math.sin(rot)
            q = (q[0], q[1] * c - q[2] * s_, q[1] * s_ + q[2] * c)
        return add(centre, q)
    pts = [[world(q) for q in row] for row in rows]
    for i, row in enumerate(rows):
        for j, q in enumerate(row):
            loc[(i, j)] = q
    uv = (lambda i, j, p: uvf(loc[(i, j)])) if uvf else (lambda i, j, p: sw(colour))
    m.grid(pts, uv, out_hint=lambda q: sub(q, centre), closed_j=True)


def small_lever_mesh(fr, length=0.07, r=0.009, knob="knob_blk"):
    """A small lever standing out of its boss along the frame normal (rotated by its node)."""
    m = Mesh()
    m.cylinder(fr.vec(0, 0, -0.005), fr.vec(0, 0, length), r, r * 0.8, sw("lever"), segs=8)
    m.cylinder(fr.vec(0, 0, length - 0.004), fr.vec(0, 0, length + 0.018), r * 1.7, r * 1.5, sw(knob), segs=10)
    return m


def moved_controls(root):
    """Controls placed where the Pilot's Notes put them (the user):
    - each pilot's Mk 17F regulator box carries its supply ON/OFF and NORMAL/100% OXYGEN levers
      (PN Pt I Ch 9 para 4);
    - the DUMP VALVE selector lever at the left-hand side of the co-pilot's seat (Ch 10 para 4),
      in a small floor quadrant;
    - the control column gust lock in its clips on the battery selector's moulding (Pt V Fig E
      item 15)."""
    for s_, side, k in ((-1, "port", 0), (1, "stbd", 1)):
        x = s_ * (REG_X[0] + REG_X[1]) / 2
        reg = Frame("reg", (x, (REG_Y[0] + REG_Y[1]) / 2, REG_Z - 0.001), (-1, 0, 0), (0, 1, 0), -0.1, 0.1, -0.1, 0.1, 0, 0)
        for name, da, dref, tip in (("o2_supply", 0.12, "hs125/sw/oxy_reg[%d]" % k, "Oxygen regulator SUPPLY: ON / OFF"),
                                    ("o2_100", -0.12, "hs125/sw/oxy_100[%d]" % k, "Oxygen regulator: NORMAL / 100% OXYGEN")):
            boss = Node("%s_boss_%s" % (name, side), knob_mesh(reg, 0.022, 0.008, "knob_blk", 12, worn=0))
            boss.at(reg.p(da, -0.13))
            root.add(boss)
            n = Node("%s_%s" % (name, side), small_lever_mesh(reg, 0.06))
            n.at(reg.p(da, -0.13, 0.004)).rot(reg.right, 30, -30, 0, 1, dref)
            n.manip = "ATTR_manip_toggle hand 1 0 %s %s (%s pilot)" % (dref, tip, "1st" if k == 0 else "co-")
            root.add(n)
    # DUMP VALVE: a quadrant on the floor at the left of the co-pilot's seat, its lever forward SHUT
    x, z = SEAT_X - 0.47 * SEAT_W - 0.07, SEAT_Z - 0.15
    q = Mesh()
    q.box((x - 0.035, -2.0, z - 0.14), (x + 0.035, -1.9, z + 0.14), sw("knob_blk"))
    root.add(Node("dump_quadrant", q))
    m = Mesh()
    m.cylinder((0, 0, 0), (0, 0.32, 0), 0.012, 0.01, sw("lever"), segs=8)
    m.cylinder((0, 0.3, 0), (0, 0.36, 0), 0.022, 0.02, sw("red"), segs=10)
    n = Node("dump_valve", m)
    n.at((x, -1.92, z)).rot((1, 0, 0), -25, 20, 0, 1, "hs125/sw/dump_valve")
    n.manip = "ATTR_manip_toggle hand 1 0 hs125/sw/dump_valve DUMP VALVE lever: forward SHUT, aft OPEN (normally wire-locked SHUT)"
    root.add(n)
    # gust lock stowed: a rod with its claws, in two clips along the foot of the battery moulding
    fr = BATF
    g = Mesh()
    g.cylinder(fr.p(-0.12, -0.47, 0.02), fr.p(0.1, -0.47, 0.02), 0.012, 0.012, sw("lever"), segs=8)
    for db in (-0.012, 0.012):                                                   # the claws
        g.cylinder(fr.p(0.1, -0.47 + db, 0.02), fr.p(0.135, -0.47 + db * 1.6, 0.02), 0.006, 0.005, sw("lever"), segs=6)
    g.cylinder(fr.p(-0.12, -0.47, 0.02), fr.p(-0.135, -0.47, 0.02), 0.02, 0.02, sw("knob_blk"), segs=10)   # the ring
    for da in (-0.07, 0.05):                                                     # the clips
        lo, hi = fr.vec(da - 0.008, -0.47 - 0.018, 0.0), fr.vec(da + 0.008, -0.47 + 0.018, 0.036)
        lo, hi = add(fr.origin, lo), add(fr.origin, hi)
        g.box(tuple(min(u, v) for u, v in zip(lo, hi)), tuple(max(u, v) for u, v in zip(lo, hi)), sw("knob_blk"))
    n = Node("gust_lock", g)
    n.manip = tip_manip("Control column gust lock (stowed): fit round the port grip on the ground only")
    root.add(n)


def seats(root):
    f = Mesh()
    ft = TILES["sheepskin"][2]
    k = SEAT_W
    for x in (-SEAT_X, SEAT_X):
        # the pedestal and the pan
        f.box((x - 0.3 * k, -2.0, SEAT_Z - 0.38), (x + 0.3 * k, -1.2, SEAT_Z + 0.4), sw("seatmetal"))
        superellipsoid(f, (x, -1.12, SEAT_Z), (0.44 * k, 0.08, 0.5), 0.25, None, "seatmetal")
        # the cushion, notched at the front (the drawing)
        notch = lambda q: (q[0], q[1], q[2] + 0.07 * math.exp(-(q[0] / 0.09) ** 2) * max(0.0, -q[2] / 0.34))
        superellipsoid(f, (x, -0.96, SEAT_Z - 0.01), (0.41 * k, 0.11, 0.47), 0.45,
                       lambda q: tile_uv("sheepskin", (q[0] + 0.7) * 1.1, (q[2] + 0.5) * 1.1), deform=notch)
        # the back: a grey shell, the sheepskin cover in front of it, leaning aft
        bc = (x, 0.05, SEAT_Z + 0.48 + 1.0 * math.sin(SEAT_TILT))
        superellipsoid(f, add(bc, (0.0, 0.0, 0.07)), (0.4 * k, 1.05, 0.05), 0.3, None, "seatmetal", rot=SEAT_TILT)
        superellipsoid(f, bc, (0.37 * k, 0.98, 0.09), 0.45,
                       lambda q: tile_uv("sheepskin", (q[0] + 0.6) * 1.1, (1.05 - q[1]) * 0.75), rot=SEAT_TILT)
        # folding armrests on stalks, and the height lever on the outboard side
        for sx in (-1, 1):
            ax = x + sx * 0.47 * k
            _tube(f, [(ax, -1.12, SEAT_Z + 0.3), (ax, -0.62, SEAT_Z + 0.22)], 0.018, "seatmetal", 8)
            f.box((ax - 0.045, -0.62, SEAT_Z - 0.12), (ax + 0.045, -0.56, SEAT_Z + 0.26), sw("knob_blk"))
        so = x + (0.47 * k if x > 0 else -0.47 * k)
        _tube(f, [(so, -1.2, SEAT_Z + 0.25), (so, -1.25, SEAT_Z - 0.3), (so, -1.15, SEAT_Z - 0.42)], 0.012, "lever", 8)
    root.add(Node("seats", f))


# The tunnel along the cockpit roof (overhead photograph): a fairing on the centre line from the
# roof panel's housing aft to the rear bulkhead, its sides blended smoothly into the roof
ROOF_HOLE = (0.955, ROOF.p(0.0, -0.37, -0.02)[2] - 0.004, ROOF.p(0.0, 0.37)[2] + 0.004)   # the lining's opening: half-width, z from, z to
TUNNEL = (ROOF.p(0.0, 0.37)[2], 10.95, 0.2, 0.44, 0.17)   # z from (the panel's top edge), z to, half-width of its flat, of its blend, depth


def _roof_y(x, z, k=0.955):
    yt, yb, hw = section_at(z)
    yc, hh, hwk = (yt + yb) / 2, (yt - yb) / 2 * k, hw * k
    return yc + hh * math.cos(math.asin(max(-1.0, min(1.0, x / hwk))))


def roof_tunnel(root):
    z0, z1, wf, wb, depth = TUNNEL
    xs = [-wb + 2 * wb * k / 24 for k in range(25)]
    zs = [z0 + 0.05 * k for k in range(7)] + [z0 + 0.3 + (z1 - z0 - 0.3) * k / 18 for k in range(1, 19)]

    def drop(x, z):
        ax = abs(x)
        f = 1.0 if ax <= wf else (0.5 + 0.5 * math.cos(math.pi * (ax - wf) / (wb - wf)) if ax < wb else 0.0)
        taper = min(1.0, (z1 - z) / 0.35)                  # it fades out at the bulkhead
        # and rises into the roof at the panel's top edge (hanging lower, its front hid the
        # panel's top legends, ENG START and ICE PROTECTION)
        taper = min(taper, (z - z0) / 0.3)
        return depth * f * max(0.0, taper)
    rows = [[(x, _roof_y(x, z) - drop(x, z) - 0.003, z) for x in xs] for z in zs]
    m = Mesh()
    m.grid(rows, lambda i, j, p: sw("glassfibre"), out_hint=lambda q: (0.0, -1.0, 0.0))
    root.add(Node("roof_tunnel", m))


def panels(root):
    for fr, outline in ((MAIN, MAIN_OUTLINE),
                        (ROOF, [(-0.95, -0.37), (0.95, -0.37), (0.95, 0.37), (-0.95, 0.37)]),
                        (ROOFE, [(DIM_A[0], -0.045), (DIM_A[1], -0.045), (DIM_A[1], 0.045), (DIM_A[0], 0.045)]),
                        (DIMF, [(DIM_A[0], DIMF.b0), (DIM_A[1], DIMF.b0), (DIM_A[1], DIMF.b1), (DIM_A[0], DIMF.b1)]),
                        (CONSOLE, [(-0.31, -0.36), (0.31, -0.36), (0.31, 0.2), (-0.31, 0.2)]),
                        (RLEFT, [(-0.31, RLEFT.b0), (0.31, RLEFT.b0), (0.31, RLEFT.b1), (-0.31, RLEFT.b1)]),
                        (RRIGHT, [(-0.28, RRIGHT.b0), (0.28, RRIGHT.b0), (0.28, RRIGHT.b1), (-0.28, RRIGHT.b1)]),
                        (SIDE, [(SIDE_PLATE_A[0], -0.28), (SIDE_PLATE_A[1], -0.28), (SIDE_PLATE_A[1], 0.28), (SIDE_PLATE_A[0], 0.28)]),
                        (SIDEI, [(-0.28, -0.26), (0.28, -0.26), (0.28, 0.26), (-0.28, 0.26)]),
                        (PORT, [(-0.7, -0.28), (0.7, -0.28), (0.7, 0.28), (-0.7, 0.28)]),
                        (STN, [(STN.a0, STN.b0), (STN.a1, STN.b0), (STN.a1, STN.b1), (STN.a0, STN.b1)]),
                        (PORTF, [(-0.28, -0.14), (0.28, -0.14), (0.28, 0.14), (-0.28, 0.14)]),
                        (SIDEF, [(-0.28, -0.14), (0.28, -0.14), (0.28, 0.14), (-0.28, 0.14)]),
                        (STN2, [(STN2.a0, STN2.b0), (STN2.a1, STN2.b0), (STN2.a1, STN2.b1), (STN2.a0, STN2.b1)]),
                        (PORTO2, [(-0.2, -0.2), (0.2, -0.2), (0.2, 0.2), (-0.2, 0.2)]),
                        (PORTG, [(-0.2, -0.16), (0.2, -0.16), (0.2, 0.16), (-0.2, 0.16)])):
        m = Mesh()
        m.poly([fr.p(a, b) for a, b in outline], [fr.uv(a, b) for a, b in outline], fr.normal)
        if fr in (SIDE, PORT):
            # the side consoles' switch panels are plates standing on the console top: their edges
            for (a0, b0), (a1, b1) in zip(outline, outline[1:] + outline[:1]):
                q = [fr.p(a0, b0), fr.p(a0, b0, -CONSOLE_PLATE), fr.p(a1, b1, -CONSOLE_PLATE), fr.p(a1, b1)]
                nn = norm(cross(sub(q[1], q[0]), sub(q[3], q[0])))
                mid = fr.p((a0 + a1) / 2, (b0 + b1) / 2)
                if dot(nn, sub(mid, fr.origin)) < 0:
                    q, nn = q[::-1], mul(nn, -1)
                m.poly(q, [sw("panel")] * 4, nn)
        n = Node("panel_" + fr.name, m)
        n.light = (0, 1, LIGHTS)
        root.add(n)
    # the radio console's plain right-hand strip and its sides back to the instrument panel
    m = Mesh()
    q = [RCON.p(0.56, -RC_H / 2), RCON.p(RC_W, -RC_H / 2), RCON.p(RC_W, RC_H / 2), RCON.p(0.56, RC_H / 2)]
    m.poly(q, [sw("panel")] * 4, RCON.normal)
    for x, nx in ((-RC_W, -1.0), (RC_W, 1.0)):
        top, bot = RCON.p(x, RC_H / 2), RCON.p(x, -RC_H / 2)
        q = [top, bot, (x, bot[1], PANEL_Z), (x, top[1], PANEL_Z)]
        if dot(cross(sub(q[1], q[0]), sub(q[2], q[0])), (nx, 0, 0)) < 0:
            q = q[::-1]
        m.poly(q, [sw("panel")] * 4, (nx, 0, 0))
    root.add(Node("radio_console", m))
    # the CAGS and FIRE panel (the user, photograph): a plate with slightly rounded corners,
    # FIRE_THICK deep, mounted straight on the glareshield's bare metal (no surround); the
    # glareshield's vinyl roll tapers into its sides (glareshield())
    m = Mesh()
    fa0, fa1, fb0, fb1 = FIREP.a0, FIREP.a1, FIREP.b0, FIREP.b1
    out = rounded_pts([(fa0, fb0), (fa1, fb0), (fa1, fb1), (fa0, fb1)], FIRE_CORNER_R)
    m.poly([FIREP.p(a, b) for a, b in out], [FIREP.uv(a, b) for a, b in out], FIREP.normal)
    for (a0, b0), (a1, b1) in zip(out, out[1:] + out[:1]):
        q = [FIREP.p(a0, b0), FIREP.p(a0, b0, -FIRE_THICK), FIREP.p(a1, b1, -FIRE_THICK), FIREP.p(a1, b1)]
        nn = norm(sub(FIREP.p((a0 + a1) / 2, (b0 + b1) / 2), FIREP.origin))
        if dot(cross(sub(q[1], q[0]), sub(q[2], q[0])), nn) < 0:
            q = q[::-1]
        m.poly(q, [sw("coaming")] * 4, nn)
    n = Node("panel_fire", m)
    n.light = (0, 1, LIGHTS)
    root.add(n)
    # back of the roof panel so it is not see-through from above
    m = Mesh()
    pts = [ROOF.p(a, b, -0.02) for a, b in [(-0.95, -0.37), (0.95, -0.37), (0.95, 0.37), (-0.95, 0.37)]][::-1]
    m.poly(pts, [sw("panel")] * 4)
    # the panel's housing (the user: box it up): a box through an opening in the roof's lining
    # (ROOF_HOLE, cut by shell()), its walls from the panel's edges up past the lining, so the
    # panel's top corners (above the lining where the roof curves down) show, and the panel's
    # sides are closed
    def top_at(x, z):
        return (x, _roof_y(x, z) + 0.07, z)

    def wall(q, out):
        if dot(cross(sub(q[1], q[0]), sub(q[2], q[0])), out) < 0:
            q = q[::-1]
        m.poly(q, [sw("wall")] * len(q), out)
    for a in (-0.95, 0.95):
        p0, p1 = ROOF.p(a, -0.37, -0.02), ROOF.p(a, 0.37, 0.0)
        for i in range(8):
            f0, f1 = i / 8, (i + 1) / 8
            b0, b1 = add(p0, mul(sub(p1, p0), f0)), add(p0, mul(sub(p1, p0), f1))
            wall([b0, b1, top_at(a, b1[2]), top_at(a, b0[2])], (math.copysign(1.0, a), 0.0, 0.0))
    for i in range(12):
        a0, a1 = -0.95 + i * 1.9 / 12, -0.95 + (i + 1) * 1.9 / 12
        for b, d, out in ((0.37, 0.0, (0.0, 0.0, 1.0)), (-0.37, -0.02, (0.0, 0.0, -1.0))):
            p0, p1 = ROOF.p(a0, b, d), ROOF.p(a1, b, d)
            wall([p0, p1, top_at(a1, p1[2]), top_at(a0, p0[2])], out)
    root.add(Node("roof_back", m))


# The side consoles run from the instrument panel to the rear of the flight deck.  Their top (z,
# y in feet, forward to aft) slopes gently down going forward, is flat under the switch panels
# (SIDE and PORT frames, z 8.2-9.6), then sweeps up to meet the instrument panel (the user's
# description of the aircraft; design guide 7).  Edit this table to reshape them.
CONSOLE_PROFILE = [(7.03, -0.45), (7.3, -0.6), (7.7, -0.71), (8.2, -0.75), (9.6, -0.75), (10.0, -0.71), (10.4, -0.66)]
CONSOLE_X = (2.02, 2.62)                 # inboard edge, outboard (wall) edge
CONSOLE_FILLET = 0.025                   # the folded inboard edge's radius (design guide 3)
CONSOLE_PLATE = 0.013                    # the switch panels stand this far above the console top
FLOOR_Y = -2.0


def console_profile(s_):
    return CONSOLE_PROFILE_PORT                     # both consoles the same shape (the user)


def console_y(z, s_=1):
    """The console's sheet top (below the switch plates, which sit at the profile)."""
    pr = console_profile(s_)
    zs = [q[0] for q in pr]
    return interp(list(zip(zs, [q[1] for q in pr])), min(max(z, zs[0]), zs[-1])) - CONSOLE_PLATE


def console_body(m, s_):
    """One side console: a folded sheet section swept along CONSOLE_PROFILE.  The flat top runs
    from the wall to the inboard edge, rounds over the fillet and drops as the side face to the
    floor; the ends are closed."""
    xi, xo, r = s_ * CONSOLE_X[0], s_ * CONSOLE_X[1], CONSOLE_FILLET
    # the section: (x, dy below the top), outboard to inboard and down
    sec = [(xo, 0.0), (xi - s_ * r, 0.0)]
    for k in range(1, 4):
        t = math.pi / 2 * k / 3
        sec.append((xi - s_ * r + s_ * r * math.sin(t), -r + r * math.cos(t)))
    prof = [(z, y - CONSOLE_PLATE) for z, y in console_profile(s_)]
    for (z0, y0), (z1, y1) in zip(prof, prof[1:]):
        for (xa, da), (xb, db) in zip(sec, sec[1:]):
            q = [(xa, y0 + da, z0), (xb, y0 + db, z0), (xb, y1 + db, z1), (xa, y1 + da, z1)]
            n = norm(cross(sub(q[1], q[0]), sub(q[3], q[0])))
            if dot(n, (-s_, 1.0, 0.0)) < 0:                # the top and the fillet face up and inboard
                n = mul(n, -1)
            tiled_quad(m, q[0], q[1], q[2], q[3], n, "lining")
        # the inboard side face down to the floor
        ye0, ye1 = y0 - r, y1 - r
        q = [(xi, FLOOR_Y, z0), (xi, FLOOR_Y, z1), (xi, ye1, z1), (xi, ye0, z0)]
        tiled_quad(m, q[0], q[1], q[2], q[3], (-s_, 0.0, 0.0), "lining")
    for z, nz in ((console_profile(s_)[0][0], -1.0), (console_profile(s_)[-1][0], 1.0)):
        yt = console_y(z, s_)
        x0, x1 = min(xi, xo), max(xi, xo)
        q = [(x0, FLOOR_Y, z), (x1, FLOOR_Y, z), (x1, yt, z), (x0, yt, z)]
        tiled_quad(m, q[0], q[1], q[2], q[3], (0.0, 0.0, nz), "lining", clip=lambda p: inside_skin(p, 0.97))


LINING_X, LINING_TOP = 2.62, 0.3        # side lining above the consoles (inboard face, top)
LINING_Z = (7.6, 10.0)


# ------------------------------------------------------------------ cockpit wall mouldings
# The fibreglass mouldings on each cockpit wall (the user's screenshots of the starboard wall from
# the left seat and the port wall from the pilot's left shoulder):
# - a sill under the direct-vision panel and the rear window, its top a shelf into which the DV
#   panel's two tracks are set.  The panel opens from its handle at the rear: pulled inboard
#   there first, then slid aft once both runners are in the straight part of the track.  The
#   front runner's track curls up at the DV's forward lower corner and kinks inboard; the rear
#   runner's starts at the DV's rear frame with a hook inboard, then runs aft along the rear
#   window's sill;
# - a bulge below the sill, from the instrument panel aft under the DV (MOULD_OUTLINE, side view
#   z, y): on the starboard wall an L, shallow forward and deeper aft; on the port wall its lower
#   edge falls in steps past the battery selector towards the console;
# - the panel lamp in an oval in the bulge's forward part: the pilots' instrument panels are lit
#   from here, not from under the coaming (the user);
# - a smooth cover over the fuselage frame at the post between the DV and rear windows, from the
#   sill down to the console.
SILL_Y = 0.86                                   # the shelf's top, just below both windows' feet
SILL_Z = (7.12, 10.05)
SILL_D = 0.15                                   # how far the shelf stands inboard of the skin
TRACK_D = (0.035, 0.08)                         # the tracks' inboard offsets: seated, and straight run
MOULD_D, MOULD_R = 0.13, 0.07                   # the bulge's standout and its edges' rounding
MOULD_OUTLINE = {
    1: [(7.10, SILL_Y), (8.70, SILL_Y), (8.70, -0.17), (7.73, -0.17), (7.73, 0.36), (7.10, 0.36)],
    # port: the battery selector's block (bat_moulding) is this moulding's forward lower lobe
    # (the user): the bulge runs forward behind it, its lower edge falling aft towards the console
    -1: [(7.10, SILL_Y), (8.70, SILL_Y), (8.70, -0.55), (8.30, -0.60), (7.68, -0.40), (7.30, -0.30),
         (7.10, -0.30)]}
FRAME_COVER = ((DV_AFT_Z + REAR_FWD_Z) / 2, 0.2, 0.06)   # z, width, standout
WALL_LAMP = {1: (7.50, 0.62), -1: (7.42, 0.62)}  # the panel lamp's oval: z, y on the bulge
CUP_AB = {1: (-0.45, 0.12), -1: (0.45, 0.12)}   # the cup holders (SIDE, PORT frames): z 8.85


def _wall(z, y, side, d):
    """The point d ft inboard of the inside skin at station z, height y."""
    p = skin_at_zy(z, y, side)
    return (p[0] - side * d, y, z)


def _wall_frame(z, y, side, d):
    """The point d inboard of the skin at (z, y), the wall's inboard normal there, and its
    along (aft) and up tangents."""
    c = _wall(z, y, side, d)
    u = norm(sub(_wall(z + 0.02, y, side, d), _wall(z - 0.02, y, side, d)))
    v = norm(sub(_wall(z, y + 0.02, side, d), _wall(z, y - 0.02, side, d)))
    n = norm(cross(u, v))
    if n[0] * side > 0:
        n = mul(n, -1)
    v = norm(cross(n, u)) if dot(cross(n, u), (0, 1, 0)) > 0 else mul(norm(cross(n, u)), -1)
    return c, n, u, v


def _seg_dist(p, a, b):
    dx, dy = b[0] - a[0], b[1] - a[1]
    t = max(0.0, min(1.0, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / (dx * dx + dy * dy)))
    return math.hypot(a[0] + t * dx - p[0], a[1] + t * dy - p[1])


def _inside(p, poly):
    c = False
    for (x0, y0), (x1, y1) in zip(poly, poly[1:] + poly[:1]):
        if (y0 > p[1]) != (y1 > p[1]) and p[0] < x0 + (p[1] - y0) * (x1 - x0) / (y1 - y0):
            c = not c
    return c


def bulge_mesh(side, poly, depth, rad, open_top=True, step=0.03):
    """A moulding standing off the wall over a side-view outline (z, y): full depth inside,
    its edges rounded over rad; the top edge (the outline's first) left square to run up under
    the sill."""
    zs = [q[0] for q in poly]
    ys = [q[1] for q in poly]
    nz = int((max(zs) - min(zs)) / step) + 1
    ny = int((max(ys) - min(ys)) / step) + 1
    edges = list(zip(poly, poly[1:] + poly[:1]))
    if open_top:
        edges = edges[1:]

    def d(z, y):
        if not _inside((z, y), poly):
            return None
        e = min(_seg_dist((z, y), a, b) for a, b in edges)
        return 0.003 + depth * math.sin(0.5 * math.pi * min(1.0, e / rad))
    pts, dd = [], []
    for i in range(nz + 1):
        z = min(zs) + (max(zs) - min(zs)) * i / nz
        row, drow = [], []
        for j in range(ny + 1):
            y = min(ys) + (max(ys) - min(ys)) * j / ny
            v = d(z, y)
            drow.append(v)
            row.append(_wall(z, y, side, v if v is not None else 0.0))
        pts.append(row)
        dd.append(drow)
    m = Mesh()
    keep_ids = {}
    for i in range(nz):
        for j in range(ny):
            keep_ids[(i, j)] = sum(1 for a in (0, 1) for b in (0, 1) if dd[i + a][j + b] is not None) >= 3
    # (grid's keep tests a quad's centre point: look its corners up)
    lookup = {}
    for i in range(nz):
        for j in range(ny):
            c = mul(add(add(pts[i][j], pts[i + 1][j]), add(pts[i + 1][j + 1], pts[i][j + 1])), 0.25)
            lookup[tuple(round(v, 6) for v in c)] = keep_ids[(i, j)]
    m.grid(pts, lambda i, j, p: sw("glassfibre"), out_hint=lambda c: (-side, 0.0, 0.0),
           keep=lambda c: lookup.get(tuple(round(v, 6) for v in c), False))
    return m


def sill_mesh(side):
    """The sill: a profile swept along the windows' feet, its nose rounded, its top a shelf."""
    prof = [(0.0, -0.28), (0.04, -0.2), (0.1, -0.11), (0.135, -0.06), (SILL_D, -0.025), (SILL_D - 0.008, 0.0),
            (0.0, 0.0)]
    zs = [SILL_Z[0] + (SILL_Z[1] - SILL_Z[0]) * k / 40 for k in range(41)]
    rings = [[_wall(z, SILL_Y + dy, side, dd) for dd, dy in prof] for z in zs]
    m = Mesh()
    m.grid(rings, lambda i, j, p: sw("glassfibre"), out_hint=lambda c: (-side, 1.0, 0.0))
    for ring, nz in ((rings[0], -1.0), (rings[-1], 1.0)):     # the ends
        face_poly(m, ring, [sw("glassfibre")] * len(ring), (0.0, 0.0, nz))
    return m


def dv_tracks_mesh(side):
    """The DV panel's two tracks set into the shelf (the user): dark channels, the front one
    curling up the window's forward edge and kinking inboard, the rear one hooking inboard at
    the DV's rear frame, then running aft along the rear window's sill."""
    (zf0, yf0), (zf1, yf1), (zr1, _yr1), (zr0, _yr0) = GLASS_SIDE["p2"]
    rake = (zf1 - zf0) / (yf1 - yf0)
    y = SILL_Y + 0.002
    ds, dr = TRACK_D
    front = [_wall(zf0 + 0.04 + rake * 0.13, yf0 + 0.13, side, ds), _wall(zf0 + 0.05 + rake * 0.05, yf0 + 0.05, side, ds),
             _wall(zf0 + 0.08, y, side, ds), _wall(zf0 + 0.2, y, side, (ds + dr) / 2), _wall(zf0 + 0.3, y, side, dr),
             _wall(zr0 - 0.12, y, side, dr)]
    rear = [_wall(zr0 - 0.06, y, side, ds), _wall(zr0 + 0.04, y, side, ds + 0.01), _wall(zr0 + 0.16, y, side, dr),
            _wall(SILL_Z[1] - 0.06, y, side, dr)]
    m = Mesh()
    for path in (front, rear):
        _tube(m, path, 0.009, "knob_blk", 8)
    return m


def dv_handle_mesh(side):
    """The DV panel's handle at its rear lower corner, just above the shelf (the user's
    screenshot): a base plate on the frame's foot and a bar along it, standing inboard."""
    zr0 = GLASS_SIDE["p2"][3][0]
    y = SILL_Y + 0.035
    m = Mesh()
    lo, hi = _wall(zr0 - 0.26, y - 0.015, side, 0.0), _wall(zr0 - 0.04, y + 0.015, side, 0.02)
    m.box(tuple(min(a, b) for a, b in zip(lo, hi)), tuple(max(a, b) for a, b in zip(lo, hi)), sw("lever"))
    _tube(m, [_wall(zr0 - 0.24, y, side, 0.015), _wall(zr0 - 0.21, y + 0.01, side, 0.06),
              _wall(zr0 - 0.09, y + 0.01, side, 0.06), _wall(zr0 - 0.06, y, side, 0.015)], 0.01, "lever", 8)
    return m


def wall_lamp_mesh(side):
    """The panel lamp's oval in the bulge: a white rim round a dark cup, and the point its
    lenses sit at (they face the instrument panel)."""
    z, y = WALL_LAMP[side]
    c, n, u, v = _wall_frame(z, y, side, MOULD_D + 0.003)
    ell = lambda k, ra, rb, dn: add(add(add(c, mul(u, ra * math.cos(2 * math.pi * k / 20))),
                                        mul(v, rb * math.sin(2 * math.pi * k / 20))), mul(n, dn))
    m = Mesh()
    m.grid([[ell(k, 0.1, 0.055, 0.0) for k in range(20)], [ell(k, 0.09, 0.047, 0.006) for k in range(20)],
            [ell(k, 0.078, 0.038, 0.0) for k in range(20)]], lambda i, j, p: sw("white"), out_hint=lambda q: n,
           closed_j=True)
    m.grid([[ell(k, 0.078, 0.038, 0.0) for k in range(20)], [ell(k, 0.07, 0.032, -0.03) for k in range(20)]],
           lambda i, j, p: sw("face"), out_hint=lambda q: sub(c, q), closed_j=True)
    face_poly(m, [ell(k, 0.07, 0.032, -0.03) for k in range(20)], [sw("face")] * 20, n)
    return m


def wall_lamp_points(side):
    """Where the red and white lenses sit in the oval, red forward."""
    z, y = WALL_LAMP[side]
    c, n, u, v = _wall_frame(z, y, side, MOULD_D - 0.02)
    return {g: add(c, mul(u, dz)) for g, dz in (("red", -0.035), ("white", 0.035))}


def wall_mouldings(root):
    for side, name in ((-1, "port"), (1, "stbd")):
        m = sill_mesh(side)
        m.merge(bulge_mesh(side, MOULD_OUTLINE[side], MOULD_D, MOULD_R))
        zc, w, d = FRAME_COVER
        yb = console_y(zc, side) + CONSOLE_PLATE + 0.01
        m.merge(bulge_mesh(side, [(zc - w / 2, SILL_Y), (zc + w / 2, SILL_Y), (zc + w / 2, yb), (zc - w / 2, yb)],
                           d, 0.05, step=0.02))
        m.merge(wall_lamp_mesh(side))
        n = Node("wall_moulding_" + name, m)
        root.add(n)
        root.add(Node("dv_tracks_" + name, dv_tracks_mesh(side)))
        h = Node("dv_handle_" + name, dv_handle_mesh(side))
        h.manip = tip_manip("Direct-vision panel handle: pull in at the rear, then slide aft")
        root.add(h)


def side_linings(root):
    """Above each side console (PN Pt V Figs E and F): aft, the oxygen regulator with its hose and mic/tel lead, and the chart stowage; on the
    shelf, the cup holder and (port) the nosewheel steering handwheel."""
    m = Mesh()
    for s_ in (-1, 1):
        x = s_ * LINING_X
        z0, z1 = LINING_Z
        n_in = (-s_, 0.0, 0.0)
        # (no wall lining or armrest moulding above the console: the user, they matched nothing
        # in the photographs and got in the way; the shell wall runs down to the console)
        if s_ < 0:
            # port: the chart recess in the console's flat top, aft of the switch plate (Fig E
            # item 3; the user): its dark well inside a raised lip
            cx0, cx1, cz0, cz1 = CHART_RECESS
            yt = console_y(cz0, s_) + CONSOLE_PLATE
            for (xa, xb, za, zb_), col, dy in (((cx0 - 0.02, cx1 + 0.02, cz0 - 0.02, cz1 + 0.02), "glassfibre", 0.006),
                                              ((cx0, cx1, cz0, cz1), "face", 0.008)):
                op = [(-xa, yt + dy, za), (-xb, yt + dy, za), (-xb, yt + dy, zb_), (-xa, yt + dy, zb_)]
                if dot(cross(sub(op[1], op[0]), sub(op[2], op[0])), (0, 1, 0)) < 0:
                    op = op[::-1]
                m.poly(op, [sw(col)] * 4, (0, 1, 0))
        else:
            # chart stowage: an open pocket on the lining, aft of the console
            px0, px1 = x, x - s_ * 0.22
            tiled_box(m, (min(px0, px1), -1.05, 10.02), (max(px0, px1), -0.35, 10.38), "lining")     # Fig F item 8
            op = [(x - s_ * 0.02, -0.349, 10.05), (x - s_ * 0.2, -0.349, 10.05), (x - s_ * 0.2, -0.349, 10.35), (x - s_ * 0.02, -0.349, 10.35)]
            if dot(cross(sub(op[1], op[0]), sub(op[2], op[0])), (0, 1, 0)) < 0:
                op = op[::-1]
            m.poly(op, [sw("face")] * 4, (0, 1, 0))
        # oxygen regulator: a grey box on the rear bulkhead, outboard, its face forward (PN Pt V
        # Figs E item 2 and F item 9; the user)
        rx0, rx1 = s_ * REG_X[0], s_ * REG_X[1]
        m.box((min(rx0, rx1), REG_Y[0], REG_Z), (max(rx0, rx1), REG_Y[1], 11.0), sw("panel"))
    root.add(Node("side_linings", m))
    for s_, side in ((-1, "port"), (1, "stbd")):
        x = s_ * (REG_X[0] + REG_X[1]) / 2
        reg = Frame("reg", (x, (REG_Y[0] + REG_Y[1]) / 2, REG_Z - 0.001), (-1, 0, 0), (0, 1, 0), -0.1, 0.1, -0.1, 0.1, 0, 0)
        n = Node("o2_reg_dial_" + side, knob_mesh(reg, 0.085, 0.012, "face", 20))
        n.at(reg.p(0.0, 0.04))
        n.manip = tip_manip("Oxygen regulator (Mk 17): flow and contents for this pilot's mask")
        root.add(n)
        n = Node("o2_reg_knob_" + side, knob_mesh(reg, 0.025, 0.03, "knob_blk"))
        n.at(reg.p(0.0, -0.13))
        root.add(n)
        h = Mesh()
        # corrugated mask hose from the regulator, and the mic/tel lead (Fig E items 1 and 2)
        # (lying across the console's aft end: forward, it lay over the co-pilot's oxygen gauge)
        _tube(h, [(x - s_ * 0.05, REG_Y[0], REG_Z + 0.12), (x - s_ * 0.1, -0.5, REG_Z - 0.05), (x - s_ * 0.2, -0.71, 10.22),
                  (x - s_ * 0.42, -0.71, 10.06)], 0.04, "knob_blk", 10)
        _tube(h, [(x + s_ * 0.08, REG_Y[1], REG_Z + 0.12), (x + s_ * 0.05, REG_Y[1] + 0.12, REG_Z + 0.05),
                  (x - s_ * 0.1, REG_Y[1] + 0.15, REG_Z - 0.15)], 0.018, "knob_blk", 8)
        root.add(Node("o2_hose_" + side, h))
        # cup holder on the shelf, towards the aft end (Fig E item 5, Fig F item 7)
        fr = PORT if s_ < 0 else SIDE
        c = Mesh()
        ring = lambda d, r: [add(fr.vec(r * math.cos(2 * math.pi * k / 16), r * math.sin(2 * math.pi * k / 16), d), (0, 0, 0))
                             for k in range(16)]
        # an oval plastic cup set into the top, its rim just proud (the user's screenshots)
        oval = lambda d, r: [fr.vec(r * 1.35 * math.cos(2 * math.pi * k / 20), r * math.sin(2 * math.pi * k / 20), d)
                             for k in range(20)]
        c.grid([oval(0.0, 0.062), oval(0.006, 0.06), oval(0.006, 0.05), oval(-0.1, 0.046)], lambda i, j, p: sw("white"),
               closed_j=True)
        c.poly(oval(-0.1, 0.046), [sw("white")] * 20, fr.normal)
        n = Node("cup_" + side, c)
        cup_ab = CUP_AB[s_]                     # both at the same place (the user): Fig E item 5, Fig F item 7
        n.at(fr.p(*cup_ab))
        root.add(n)
    # nosewheel steering handwheel (Fig E item 6; the user): on a raised housing on the port
    # console's down-slope, its face tilted aft at NWS_HOUSING[4] deg from the horizontal
    hx, hz, hw_, hl, tilt = NWS_HOUSING
    t = math.radians(tilt)
    fup = (0.0, math.sin(t), -math.cos(t))           # up the face: forward and up
    fn = (0.0, math.cos(t), math.sin(t))             # the face's normal: up and aft
    yb = console_y(hz, -1) + CONSOLE_PLATE
    fc = (hx, yb + 0.06 + hl / 2 * math.sin(t), hz)  # the face's centre
    nf = Frame("nws", fc, (1, 0, 0), fup, -0.1, 0.1, -0.1, 0.1, 0, 0)
    hm = Mesh()
    corners = [add(fc, add(mul((1, 0, 0), sx * hw_ / 2), mul(fup, sy * hl / 2))) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    hm.poly(corners, [sw("panel")] * 4, fn)
    foot = lambda p_: (p_[0], console_y(p_[2], -1) + CONSOLE_PLATE - 0.01, p_[2])
    for k in range(4):                                # its sides down to the console top
        p0_, p1_ = corners[k], corners[(k + 1) % 4]
        q = [p0_, foot(p0_), foot(p1_), p1_]
        mid = mul(add(p0_, p1_), 0.5)
        nn = norm(sub(mid, fc))
        nn = (nn[0], 0.0, nn[2]) if abs(nn[0]) + abs(nn[2]) > 1e-6 else nn
        if dot(cross(sub(q[1], q[0]), sub(q[2], q[0])), nn) < 0:
            q = q[::-1]
        hm.poly(q, [sw("panel")] * 4, norm(nn))
    root.add(Node("nws_housing", hm))
    n = Node("nws_wheel", fluted_mesh(nf, 0.075 * NWS_K, 0.06, 8))
    n.at(fc)
    n.manip = tip_manip("Nosewheel steering handwheel (steer with the rudder pedals or a tiller axis)")
    root.add(n)


REG_X, REG_Y, REG_Z = (2.25, 2.65), (-0.2, 0.25), 10.7    # the regulator boxes: |x| span, y span, face z


# The fuse and circuit-breaker panels (PN Pt I Ch 1 Fig 2, drawn looking aft from the
# glareshield; Figs 3-5; the user): on the forward faces of the rear bulkhead behind each pilot,
# from the doorway out to the skin.  Starboard, behind the co-pilot: radio fuse panel A (five rows
# of 14) on a face standing forward of the bulkhead, the panel lights switch at its inboard top
# corner, the fuse panel lamp under its sloping underside; on the bulkhead below, the fuse test
# lamp and the fuse and circuit breaker panel C (eight strips of 12, each turned a little
# inboard).  Port, behind the 1st pilot: the general services fuse panel G (ten rows, 6 to 17
# long, the short rows at the top where the fuselage curves in).  Not working.
CB_FACE = 11.0              # the bulkhead's forward face (z)
CB_PROUD = 0.2              # panel A's raised face stands this far forward of it
CB_A_Y = (1.28, 2.12)       # that face's bottom and top
CB_LEDGE = 0.2              # its underside slopes down this far to the bulkhead
CB_ROWS_G = (6, 7, 9, 11, 12, 13, 14, 15, 16, 17)


def cb_panels(root):
    m = Mesh()
    blk, wh, pnl = sw("knob_blk"), sw("white"), sw("panel")
    fwd = (0.0, 0.0, -1.0)
    inside = lambda q: inside_skin(q, 0.97)

    def plate(sx, x0, x1, y0, y1, z, uv=pnl):
        q = [(sx * x0, y0, z), (sx * x1, y0, z), (sx * x1, y1, z), (sx * x0, y1, z)]
        q, _ = clip_poly(q, [uv] * 4, inside)
        if len(q) >= 3:
            if dot(cross(sub(q[1], q[0]), sub(q[2], q[0])), fwd) < 0:
                q = q[::-1]
            m.poly(q, [uv] * len(q), fwd)

    def holder(p, n=fwd, r=0.016, empty=False):
        if inside_skin(p, 0.94) < 0:
            return
        if empty:           # an empty fuse holder: a white socket ring, flush
            m.cylinder(p, add(p, mul(n, 0.004)), r * 0.8, r * 0.8, wh, segs=8)
        else:
            m.cylinder(p, add(p, mul(n, 0.018)), r, r * 0.9, blk, segs=8)

    # ---- starboard: the raised face for panel A, then the panels
    zf = CB_FACE - CB_PROUD
    ya, yb = CB_A_Y
    yl = ya - CB_LEDGE
    xo = 3.1
    tiled_quad(m, (0.8, ya, zf), (xo, ya, zf), (xo, yb, zf), (0.8, yb, zf), fwd, "fibreglass", clip=inside)
    tiled_quad(m, (0.8, yb, zf), (xo, yb, zf), (xo, yb, CB_FACE), (0.8, yb, CB_FACE), (0.0, 1.0, 0.0), "fibreglass", clip=inside)
    ledge_n = norm((0.0, -CB_PROUD, -CB_LEDGE))
    tiled_quad(m, (0.8, yl, CB_FACE), (xo, yl, CB_FACE), (xo, ya, zf), (0.8, ya, zf), ledge_n, "fibreglass", clip=inside)
    tiled_quad(m, (0.8, yl, CB_FACE), (0.8, ya, zf), (0.8, yb, zf), (0.8, yb, CB_FACE), (-1.0, 0.0, 0.0), "fibreglass")
    # panel A: five rows of 14, a few holders empty (Fig. 2), a label strip under each row
    plate(1, 1.0, 2.25, ya + 0.04, yb - 0.08, zf - 0.004)
    for row in range(5):
        y = yb - 0.17 - row * 0.14
        for col in range(14):
            empty = (row * 5 + col * 3) % 7 == 0 or (col < 3 and row in (1, 3))
            holder((1.08 + col * 0.08, y, zf - 0.004), empty=empty)
        plate(1, 1.04, 2.2, y - 0.058, y - 0.044, zf - 0.006, wh)
    # the panel lights switch at its inboard top corner, the fuse panel lamp under the ledge
    sw_p = (0.92, yb - 0.09, zf)
    m.cylinder(sw_p, add(sw_p, (0.0, 0.0, -0.012)), 0.022, 0.022, blk, segs=10)
    m.cylinder(add(sw_p, (0.0, 0.0, -0.012)), add(sw_p, (0.0, 0.03, -0.045)), 0.006, 0.004, sw("shroud"), segs=6)
    lp = (1.55, (ya + yl) / 2, (zf + CB_FACE) / 2)
    m.cylinder(lp, add(lp, mul(ledge_n, 0.035)), 0.022, 0.02, sw("coaming"), segs=10)
    m.cylinder(add(lp, mul(ledge_n, 0.035)), add(lp, mul(ledge_n, 0.04)), 0.017, 0.017, sw("lamp_white"), segs=10)
    # fuse test lamp, inboard above panel C
    tp = (1.0, 0.72, CB_FACE)
    m.cylinder(tp, add(tp, (0.0, 0.0, -0.03)), 0.028, 0.026, sw("coaming"), segs=10)
    m.cylinder(add(tp, (0.0, 0.0, -0.03)), add(tp, (0.0, 0.0, -0.036)), 0.02, 0.02, sw("red"), segs=10)
    # panel C: eight strips of 12 on the bulkhead, each turned a little inboard (Fig. 4)
    plate(1, 0.92, 2.2, -1.05, 0.56, CB_FACE - 0.004)
    for k in range(8):
        xa, xb = 0.97 + k * 0.15, 0.97 + k * 0.15 + 0.12
        a, b = (xa, -0.98, CB_FACE - 0.008), (xb, -0.98, CB_FACE - 0.042)
        q = [a, b, (b[0], 0.48, b[2]), (a[0], 0.48, a[2])]
        n_ = norm(cross(sub(q[1], q[0]), sub(q[3], q[0])))
        if n_[2] > 0:
            n_ = mul(n_, -1)
            q = q[::-1]
        m.poly(q, [wh] * 4, n_)
        for j in range(12):
            c = ((xa + xb) / 2, -0.91 + j * 0.122, CB_FACE - 0.025)
            m.cylinder(c, add(c, mul(n_, 0.016)), 0.019, 0.017, blk, segs=8)
    plate(1, 1.0, 2.1, -1.75, -1.2, CB_FACE - 0.004)          # the blank cover below (Fig. 2)
    # ---- port: panel G, its rows ending short of the curving fuselage
    for row, n in enumerate(CB_ROWS_G):
        y = 1.85 - row * 0.135
        plate(-1, 0.9, 1.0 + (n - 1) * 0.1 + 0.07, y - 0.0675, y + 0.0675, CB_FACE - 0.004)
        for col in range(n):
            holder((-(1.0 + col * 0.1), y, CB_FACE - 0.004), r=0.0155, empty=(row >= 6 and col in (1, 4, 9)))
    root.add(Node("cb_panels", m))


def cabin_clicks(root):
    """Click zones for the cabin's controls (cabin.py draws them; X-Plane takes clicks only from
    the cockpit object): the Fig. J lighting controls on the students' console, and the entry
    door's inside handle."""
    from . import cabin as CB
    def zone(name, c, nrm, half, manip):
        ref = (0.0, 1.0, 0.0)
        a = norm(cross(ref, nrm))           # across, then up, in the zone's plane
        w = norm(cross(nrm, a))
        q = [add(c, add(mul(a, sa * half), mul(w, sb * half))) for sa, sb in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        m = Mesh()
        m.poly(q, [sw("knob_blk")] * 4, nrm)
        n = Node(name, m)
        n.invisible = True
        n.manip = manip
        root.add(n)
    for (fx, fy), kind, dref, tip in CB.CONSOLE_CONTROLS:
        c = CB.control_at((fx, fy), 0.06)
        if kind == "toggle":
            manip = "ATTR_manip_toggle hand 1 0 %s %s" % (dref, tip)
        else:
            manip = "ATTR_manip_axis_knob hand 0 1 0.05 0.02 %s %s" % (dref, tip)
        zone("cab_click_" + dref.split("/")[-1], c, (0.0, 0.0, -1.0), 0.06, manip)
    # the OXYGEN COCKPIT valve on the LOX cabinet in the vestibule
    vx, vy, vz = CB.OXY_VALVE
    zone("cab_click_oxy_cockpit", (vx - 0.09, vy, vz), (-1.0, 0.0, 0.0), 0.08,
         "ATTR_manip_toggle hand 1 0 %s OXYGEN COCKPIT valve: ON / OFF (beside the LOX pack)" % CB.OXY_VALVE_DREF)
    # the sliding curtains: over each curtain's drawn extent, from either side of a doorway
    for idx, name, start, d, L, prof, face, _b in CB.curtain_table():
        pts = prof(0.0)
        lo, hi = pts[0], pts[-1]
        mid_y = (lo[1] + hi[1]) / 2
        c = add(add(start, mul(d, L / 2)), (0.0, 0.0, 0.0))
        tip = "ATTR_manip_toggle hand 1 0 %s Curtain: draw / open" % (CB.CURTAIN_SET % idx)
        m = Mesh()
        if name.startswith("window"):
            x = (lo[0] + hi[0]) / 2
            q = [(x, lo[1], start[2]), (x, lo[1], start[2] + L), (x, hi[1], start[2] + L), (x, hi[1], start[2])]
            faces = (face,)
        else:
            a = add(start, (0.0, lo[1], 0.0))
            b = add(add(start, mul(d, L)), (0.0, lo[1], 0.0))
            q = [a, b, add(b, (0.0, hi[1] - lo[1], 0.0)), add(a, (0.0, hi[1] - lo[1], 0.0))]
            faces = (face, mul(face, -1))
        for f in faces:
            qq = q if dot(cross(sub(q[1], q[0]), sub(q[2], q[0])), f) > 0 else q[::-1]
            m.poly([add(p, mul(f, 0.08)) for p in qq], [sw("knob_blk")] * 4, f)
        cn = Node("curtain_click_%s" % name, m)
        cn.invisible = True
        cn.manip = tip
        root.add(cn)
    # the entry door: its whole face, inside (and outside, for X-Plane's outside views)
    m = Mesh()
    t0, t1 = CB.window_th(S.DOOR_Y[1], -1), CB.window_th(S.DOOR_Y[0], -1)
    n = 10
    for r, sgn in ((2.96, 1.0),):                 # (outside: outside_clicks())
        for k in range(n):
            ta, tb = t0 + (t1 - t0) * k / n, t0 + (t1 - t0) * (k + 1) / n
            pa = (r * math.sin(ta), r * math.cos(ta))
            pb = (r * math.sin(tb), r * math.cos(tb))
            q = [(pa[0], pa[1], S.DOOR_Z[0]), (pa[0], pa[1], S.DOOR_Z[1]), (pb[0], pb[1], S.DOOR_Z[1]), (pb[0], pb[1], S.DOOR_Z[0])]
            nm = mul(norm(((pa[0] + pb[0]) / 2, (pa[1] + pb[1]) / 2, 0.0)), -sgn)
            if dot(cross(sub(q[1], q[0]), sub(q[2], q[0])), nm) < 0:
                q = q[::-1]
            m.poly(q, [sw("knob_blk")] * 4, nm)
    dn = Node("door_click", m)
    dn.invisible = True
    dn.manip = "ATTR_manip_command hand hs125/door/toggle Entry door: open / shut (on the ground)"
    root.add(dn)


def outside_clicks(path):
    """cockpit_click.obj: the click zones that work from outside views, alone in a cockpit-flagged
    object shown only outside (4100).  The whole cockpit flagged so was drawn over the exterior's
    paint, and its inside zones took clicks straight through the fuselage (the user)."""
    from . import cabin as CB
    o = Obj("cockpit.png")
    m = Mesh()
    t0, t1 = CB.window_th(S.DOOR_Y[1], -1), CB.window_th(S.DOOR_Y[0], -1)
    r, n = 3.24, 10
    for k in range(n):
        ta, tb = t0 + (t1 - t0) * k / n, t0 + (t1 - t0) * (k + 1) / n
        pa, pb = (r * math.sin(ta), r * math.cos(ta)), (r * math.sin(tb), r * math.cos(tb))
        q = [(pa[0], pa[1], S.DOOR_Z[0]), (pa[0], pa[1], S.DOOR_Z[1]), (pb[0], pb[1], S.DOOR_Z[1]), (pb[0], pb[1], S.DOOR_Z[0])]
        nm = norm(((pa[0] + pb[0]) / 2, (pa[1] + pb[1]) / 2, 0.0))
        if dot(cross(sub(q[1], q[0]), sub(q[2], q[0])), nm) < 0:
            q = q[::-1]
        m.poly(q, [sw("knob_blk")] * 4, nm)
    dn = Node("door_click_out", m)
    dn.invisible = True
    dn.manip = "ATTR_manip_command hand hs125/door/toggle Entry door: open / shut (on the ground)"
    o.root.add(dn)
    return o.write(path)


def build(obj_path, out_dir, tex, tex_lit):
    paint(out_dir, tex, tex_lit)
    SLOTS.clear()
    o = Obj(tex, tex_lit, tex.replace(".png", "_NML.png"))
    o.header = ["GLOBAL_no_blend 0.5", "NORMAL_METALNESS"]
    r = o.root
    shell(r)
    panels(r)
    instruments(r)
    lamps(r)
    switches(r)
    levers(r)
    pedestal_body(r)
    radios(r)
    uhf_controls(r)
    autopilot(r)
    nav_radio(r)
    detail(r)
    batch2(r)
    batch3(r)
    batch6(r)
    batch7(r)
    gangs(r)
    batch8(r)
    batch9(r)
    zero_reader(r)
    dump_control(r)
    instruments2(r)
    roof2_controls(r)
    yoke(r, -1.15, "pilot")
    yoke(r, 1.15, "copilot")
    bezels(r)
    slots(r)
    footwell(r)
    pedals(r)
    gear_levers(r)
    gear_lock_knob(r)
    alt_drums(r)
    window_frames(r)
    windscreen_struts(r)
    screws(r)
    cb_panels(r)
    cabin_clicks(r)
    from . import kneecards
    kneecards.click_zones(r, Node, Mesh)        # the flight reference cards on the port wall
    floods(r, o)
    bake_scene(r, BAKE_SCENE)
    ao_check()
    return o.write(obj_path)


# ------------------------------------------------------------------ instrument layout
# Positions (a, b) and radii on the instrument panel, measured from the Pilot's Notes photographs
# (the radii are of the outer bezel, as seen in the photographs: the face is drawn inside it)
# of the three panels (Pt V Figs B, C, D) at about 0.0018 ft a pixel of the 80-dpi scans.  Items
# whose frame changes carry it first.  Applied to the tables above, so this is the one place the
# panel layout is defined.
LAYOUT = {
    # 1st pilot's panel (Fig B)
    "p_mach": (-2.34, 1.03, 0.133), "p_asi": (-2.047, 1.03, 0.139), "p_alt": (-1.206, 1.03, 0.172),
    "p_horizon": (-1.645, 1.174, 0.165), "p_rmi": (-0.83, 1.28, 0.188),
    "p_ils": (-2.318, 0.713, 0.128), "p_zr": (-2.02, 0.717, 0.135), "p_compass": (-1.617, 0.695, 0.225),
    "p_vsi": (-1.196, 0.667, 0.167), "p_turn": (-0.83, 0.896, 0.18), "ap_trim": (-0.88, 0.585, 0.11),
    "clock": (-0.895, 1.619, 0.125), "accel": (-2.111, 0.403, 0.09),
    "oilt1": (-1.916, 0.32, 0.09), "oilp1": (-1.714, 0.31, 0.093), "oilp2": (-1.498, 0.301, 0.093),
    "oilt2": (-1.279, 0.283, 0.095), "hyd": (-0.953, 0.246, 0.108),
    "lt_mkr_airways": (-1.343, 1.421), "lt_mkr_middle": (-1.244, 1.421), "lt_mkr_outer": (-1.138, 1.421),
    "sw_rms1": (-0.986, 1.408), "sw_rms2": (-0.666, 1.43), "sw_emerg_lts": ("MAIN", -0.70, 1.70),
    "mi_yd": (-1.352, 1.253), "mi_ap": (-1.2, 1.253), "mi_oxy_p": (-2.318, 0.475), "mi_comp_mode": (-1.906, 0.481),
    "mi_sbyl": (-1.169, 0.393), "mi_sbyr": (-1.056, 0.393), "mi_flow1": (-0.895, 0.389), "mi_flow2": (-0.766, 0.389),
    "mi_dg": (-1.617, 0.585), "mi_hgu_off": (-1.532, 1.122), "mi_ts_off": (-0.83, 0.808),
    # centre panel: the Dominie photographs, not the Notes' Fig C.  The Decca log has gone and the
    # instrument block (Fig C's arrangement) sits directly under the CAGS panel, the engine gauges in
    # a yellow surround; the auto-pilot panel and the radio stack run down below it
    "rpm1": (-0.113, 1.811, 0.104), "rpm2": (0.102, 1.811, 0.104),
    "jpt1": (-0.113, 1.603, 0.099), "jpt2": (0.102, 1.603, 0.099), "flap": (0.473, 1.813, 0.104),
    "pl1": (-0.113, 1.398, 0.099), "pl2": (0.102, 1.398, 0.099),
    "ap_hdgsel": (-0.421, 1.439, 0.16), "sw_zr_alt": (-0.425, 1.66),
    # the undercarriage indicator (photograph): reds over the locking knob, greens under it
    # (a ring round the locking knob, reds over greens: placed by _gear_ring below)
    "sw_emerg_uc": ("PED", -0.36, top_b(0.10)),       # Fig G item 30: the port front of the top, by the handpump
    "lt_stby_hyd": (-0.544, 1.212), "lt_rbay_hot": (-0.444, 1.212), "lt_duct_hot": ("MAIN", -0.34, 1.212),
    "lt_turb_hot1": (-0.236, 1.212), "lt_oilp1": (-0.132, 1.212), "sw_demist": ("MAIN", 0.0, 1.212),
    "lt_oilp2": (0.117, 1.212), "lt_turb_hot2": (0.227, 1.212), "lt_cabin_alt": (0.429, 1.212),
    # CAGS and FIRE panel (Fig C items 1-12)
    "lt_cags1": ("FIREP", FIRE_A["lt_cags1"], FIRE_B), "lt_cags2": ("FIREP", FIRE_A["lt_cags2"], FIRE_B),
    "lt_fire1": (FIRE_A["lt_fire1"], FIRE_B), "lt_fire2": (FIRE_A["lt_fire2"], FIRE_B),
    "sw_bell1": (FIRE_A["sw_bell1"], FIRE_B), "sw_bell2": (FIRE_A["sw_bell2"], FIRE_B),
    "lt_ext1": (FIRE_A["lt_ext1"], FIRE_B), "lt_ext2": (FIRE_A["lt_ext2"], FIRE_B),
    # co-pilot's panel (Fig D)
    "c_asi": (1.329, 1.132, 0.16), "c_horizon": (1.68, 1.153, 0.15), "c_alt": (2.007, 1.153, 0.145),
    "c_compass": (1.667, 0.78, 0.11), "c_vsi": (1.989, 0.798, 0.145),
    "ffl1": (0.769, 1.147, 0.105), "ffl2": (1.026, 1.147, 0.105),
    "fuel1": (0.769, 0.932, 0.105), "fuel2": (1.025, 0.93, 0.105), "oat": (1.538, 1.413, 0.1),
    "fuel_temp": (1.29, 1.44, 0.1),                    # Fig D item 13, left of the OAT gauge
    "cab_set": (1.005, 0.386, 0.165), "cab_rate": (1.363, 0.408, 0.155), "cab_diff": (1.667, 0.431, 0.11),
    "cab_alt": (1.905, 0.449, 0.097), "cabin_temp": ("MAIN", 2.306, 0.463, 0.092),
    "lt_fuelp1": (0.701, 0.727), "lt_fuelp2": (1.068, 0.741),
    "sw_lp_pump1": (0.767, 1.622), "sw_lp_pump2": (1.035, 1.613),
    "mi_air_l": ("MAIN", 0.785, 0.583), "mi_air_r": ("MAIN", 0.933, 0.592), "mi_xfer": ("MAIN", 1.094, 1.371),
    "mi_oxy_c": (2.115, 0.53),
}
# shorter legends for the lights along the foot of the centre panel (they are close together)
LEGENDS = {"lt_fire1": "", "lt_fire2": "", "lt_ext1": "", "lt_ext2": "", "lt_cags1": "", "lt_cags2": "",
           "lt_stby_hyd": "STBY\nHYD", "lt_rbay_hot": "R/BAY\nHOT", "lt_duct_hot": "IN/AIR\nHOT",
           "lt_turb_hot1": "TURB 1\nHOT", "lt_turb_hot2": "TURB 2\nHOT", "lt_oilp1": "OIL 1\nLP",
           "lt_oilp2": "OIL 2\nLP", "lt_cabin_alt": "CABIN\nALT", 
           "lt_mkr_airways": "AWY", "lt_mkr_middle": "MID", "lt_mkr_outer": "OUT",
           "lt_fuelp1": "FUEL 1\nLP", "lt_fuelp2": "FUEL 2\nLP", "lt_door_open": "DOOR\nOPEN"}
# magnetic indicators whose legend is above the window, as on the real panels
MI_LABEL_ABOVE = {"mi_yd", "mi_ap", "mi_sbyl", "mi_sbyr", "mi_flow1", "mi_flow2", "mi_comp_mode", "mi_air_l", "mi_air_r"}
FRAMES = {"MAIN": MAIN, "FIREP": FIREP, "ROOF2": ROOF2, "PED": PED}
WIPER_FR = ROOF2


def _place(entry):
    """(frame or None, a, b, r or None) from a LAYOUT entry."""
    fr = FRAMES[entry[0]] if isinstance(entry[0], str) else None
    rest = entry[1:] if fr else entry
    return fr, rest[0], rest[1], (rest[2] if len(rest) > 2 else None)


def _apply_layout():
    for d in DIALS:
        if d["id"] in LAYOUT:
            fr, a, b, r = _place(LAYOUT[d["id"]])
            d["fr"] = fr or d["fr"]
            d["a"], d["b"] = a, b
            if r:
                d["r"] = r / 1.1                     # dial bezels are drawn at 1.1 x the face
    for table, bezel in ((HORIZONS, 1.1), (COMPASSES, 1.12)):
        for k, t in enumerate(table):
            if t[0] in LAYOUT:
                _fr, a, b, r = _place(LAYOUT[t[0]])
                table[k] = (t[0], a, b, (r / bezel) if r else t[3]) + tuple(t[4:])
    for k, t in enumerate(LAMPS):
        if t[0] in LAYOUT:
            fr, a, b, _r = _place(LAYOUT[t[0]])
            LAMPS[k] = (t[0], fr or t[1], a, b, t[4], t[5], LEGENDS.get(t[0], t[6]))
    for k, t in enumerate(SWITCHES):
        if t[0] in LAYOUT:
            fr, a, b, _r = _place(LAYOUT[t[0]])
            SWITCHES[k] = (t[0], fr or t[1], a, b) + tuple(t[4:])
    for k, t in enumerate(AP_MIS):
        if t[0] in LAYOUT:
            fr, a, b, _r = _place(LAYOUT[t[0]])
            t = (t[0], a, b) + tuple(t[3:6])
            AP_MIS[k] = t + ((fr,) if fr and fr is not MAIN else ())


_apply_layout()
_gear_ring()
DIAL_BY_ID = {d["id"]: d for d in DIALS}
# the demist control is a switch here; short legends to fit the row
_SW_LEGENDS = {"sw_bell1": ("", ("", "")), "sw_bell2": ("", ("", "")), "sw_demist": ("DEMIST", ("W/S", "FOOT")), "sw_rms1": ("", ("VOR", "VOR/ADF")),
               "sw_rms2": ("", ("OFF", "ADF 2"))}
SWITCHES[:] = [(t[0], t[1], t[2], t[3], t[4]) + _SW_LEGENDS[t[0]] if t[0] in _SW_LEGENDS else t for t in SWITCHES]


def oil_placard_top():
    """The top edge (b) of the yellow placard behind the pilot's oil gauges."""
    oil = [d for d in DIALS if d["id"] in ("oilt1", "oilp1", "oilp2", "oilt2")]
    return max(d["b"] + d["r"] * 1.2 for d in oil) + 0.06


def paint_centre_back(P):
    """The yellow surround of the engine gauges, painted before the dials; and the yellow placard
    behind the pilot's oil gauges (photographs: pale in reference/dominie_cockpit_5.jpg, yellow in
    the colour ones), with its legends."""
    oil = [d for d in DIALS if d["id"] in ("oilt1", "oilp1", "oilp2", "oilt2")]
    a0 = min(d["a"] - d["r"] * 1.2 for d in oil)
    a1 = max(d["a"] + d["r"] * 1.2 for d in oil)
    b0 = min(d["b"] - d["r"] * 1.2 for d in oil)
    b1 = oil_placard_top()
    x0, y0 = MAIN.px(a0, b1)
    x1, y1 = MAIN.px(a1, b0)
    P.d.rectangle([x0, y0, x1, y1], fill=(222, 178, 32, 255), outline=(60, 60, 60, 255), width=3)
    ink, small = (20, 20, 20), 0.03 * PPF
    am = (a0 + a1) / 2
    P.text(MAIN.px((a0 + am) / 2, b1 - 0.025), "No 1 ENG", small * 0.45, col=ink, lit=False)
    P.text(MAIN.px((am + a1) / 2, b1 - 0.025), "No 2 ENG", small * 0.45, col=ink, lit=False)
    for d in oil:
        P.text(MAIN.px(d["a"], d["b"] + d["r"] * 1.1 + 0.012), "Temp" if d["id"].startswith("oilt") else "Pressure",
               small * 0.38, col=ink, lit=False)
    x0, y0 = MAIN.px(-0.235, 1.935)
    x1, y1 = MAIN.px(0.225, 1.28)
    P.d.rectangle([x0, y0, x1, y1], fill=(222, 178, 32, 255), outline=(60, 60, 60, 255), width=3)


def paint_centre(P, small):
    """Centre panel details from the Dominie photographs: the yellow surround of the engine
    gauges, the zero reader's heading selector face, a bezel round the undercarriage lights."""
    c = MAIN.px(-0.425, 1.764)
    P.disc(c, 0.15 * PPF, COL["face"], lit=(5, 4, 3), outline=(95, 95, 95, 255), width=3)
    c = MAIN.px(0.473, 1.599)
    P.disc(c, 0.095 * PPF, COL["face"], lit=(5, 4, 3), outline=(95, 95, 95, 255), width=3)
    P.text(MAIN.px(0.473, 1.47), "AIR BRAKE", small * 0.42)
    P.text(MAIN.px(0.473, 1.677), "UNLOCKED", small * 0.28)
    P.text(MAIN.px(0.473, 1.521), "LOCKED DOWN", small * 0.28)


# ------------------------------------------------------------------ roof panel layout
# Measured from the photograph of XS709's roof panel (reference/hs125_dominie_cockpit_overhead_panel.jpg,
# at twice its size): the panel's corners there are (165, 455) and (1955, 455) at its aft edge,
# (295, 1115) and (1880, 1115) at its forward edge, by the windscreen.  Sections, left to right:
# LIGHTS, ELECTRICAL POWER (with AC SUPPLIES), ENG START (with SCREEN HEAT), ICE PROTECTION, TEST
# with INSTRUMENTS and the auto-pilot masters, WIPERS, PRESS & AIR COND.
def roof_ab(X, Y):
    v = (Y - 455.0) / (1115.0 - 455.0)                 # 0 aft edge .. 1 forward edge
    xl, xr = 165.0 + 130.0 * v, 1955.0 - 75.0 * v
    u = (X - xl) / (xr - xl)
    return (round(-0.95 + 1.9 * u, 3), round(0.37 - 0.74 * v, 3))


_L, _R = (120, 380), (960, 380)                        # offsets of the two measured halves
ROOF_XY = {
    # LIGHTS
    "acoll_up": (_L, 114, 212), "acoll_low": (_L, 196, 212), "sw_cabin_stby": (_L, 180, 332),
    "sw_wing_lt": (_L, 162, 428), "sw_storm": (_L, 238, 428), "sw_nav": (_L, 222, 524),
    "sw_taxi": (_L, 204, 610), "sw_taxi_r": (_L, 276, 610), "sw_landing": (_L, 258, 692), "sw_landing_r": (_L, 332, 692),
    # ELECTRICAL POWER
    "sw_battery": (_L, 320, 185), "lt_bus_tie": (_L, 640, 155), "volts": (_L, 505, 240, 0.095),
    "sw_gen1": (_L, 360, 285), "sw_gen2": (_L, 650, 285), "lt_gen1": (_L, 410, 365), "lt_gen2": (_L, 620, 365),
    "lt_volts": (_L, 520, 390), "amps1": (_L, 435, 480, 0.088), "amps2": (_L, 635, 480, 0.088),
    "sw_ac26": (_L, 440, 690), "sw_inv1": (_L, 500, 690), "sw_inv2": (_L, 625, 690),
    "lt_inv1": (_L, 479, 605), "lt_ess": (_L, 549, 605), "lt_inv2": (_L, 615, 605),     # Fig H item 51
    "amps_35": (_L, 720, 565), "sw_gen_batt": (_L, 720, 665),
    # ENG START, SCREEN HEAT
    "lt_start_sel": (_L, 805, 215), "sw_eng_sel": (_L, 810, 320), "sw_relight1": (_L, 820, 435),
    "lt_start_op": (_R, 95, 225), "sw_start": (_R, 95, 310), "sw_relight2": (_R, 60, 420),
    "ws_power": (_R, 45, 530), "lt_altr": (_L, 815, 540), "lt_scr_l": (_L, 820, 600), "lt_scr_r": (_R, 100, 605),
    "sw_ws_l": (_L, 815, 690), "sw_ws_r": (_R, 100, 690),
    # ICE PROTECTION
    "sw_wing_tail": (_R, 296, 176), "sw_pitot_masts": (_R, 376, 176), "sw_pitot": (_R, 208, 690), "sw_pitot2": (_R, 258, 690),
    "mi_valve1": (_R, 260, 572), "mi_valve2": (_R, 352, 572), "deice_qty": (_R, 285, 305, 0.1),
    "ice_ind": (_R, 435, 265), "sw_antiice1": (_R, 240, 510), "sw_antiice2": (_R, 380, 510),
    "sw_ice_det": (_R, 305, 690), "lt_ice_warn": (_R, 380, 690),
    # TEST, INSTRUMENTS, auto-pilot masters
    "sw_fire_test1": (_R, 520, 180), "sw_fire_test2": (_R, 575, 180),
    "sw_stall_test1": (_R, 625, 180), "sw_stall_test2": (_R, 675, 180), "sw_mach_test": (_R, 725, 180),
    "sw_ts": (_R, 506, 336), "sw_ts2": (_R, 554, 336), "sw_horizon": (_R, 602, 336), "sw_horizon2": (_R, 650, 336),
    "sw_comp": (_R, 515, 460),
    "sw_ap_m1": (_R, 488, 536), "sw_ap_m2": (_R, 534, 536), "sw_ap_m3": (_R, 582, 536), "sw_ap_m4": (_R, 630, 536),
    # WIPERS
    "wiper_L": (_R, 610, 690), "park_L": (_R, 530, 690), "wiper_R": (_R, 810, 690), "park_R": (_R, 720, 690),
    # PRESS & AIR COND
    "sw_air_l": (_R, 795, 235), "sw_air_r": (_R, 905, 235), "sw_cab_auto": (_R, 760, 370),
    "cab_climb": (_R, 855, 390), "lt_valve": (_R, 905, 385),
    "sw_temp_auto": (_R, 740, 540), "temp_incdec": (_R, 815, 545),
}


def _roof(key):
    (ox, oy), X, Y = ROOF_XY[key][:3]
    a, b = roof_ab(ox + X, oy + Y)
    # the forward rows moved a little up the panel, so their legends clear its edge and the
    # dimmer box (the user: hard to read)
    if b < -0.29:
        b += 0.035
    elif b < -0.2:
        b += 0.015
    return a, b + ROOF_NUDGE.get(key, 0.0)


# Small moves from the photograph's measure so that no legend is under another item (the user;
# tools/check_legends.py): the GEN FAIL and BUS LOW VOLTS lamps up, clear of the ammeters; the
# SCREEN HEAT lamps apart (PWR FAIL's legend over it); the intake valve indicators down, clear
# of the ENG switches' legends.
ROOF_NUDGE = {"lt_gen1": 0.015, "lt_gen2": 0.015, "lt_volts": 0.013, "lt_altr": 0.021, "lt_scr_l": 0.009,
              "lt_scr_r": 0.014, "mi_valve1": -0.018, "mi_valve2": -0.018,
              "lt_inv1": -0.008, "lt_ess": -0.008, "lt_inv2": -0.008}


def _apply_roof():
    global START_SEL, START_BTN, WS_POWER, CAB_CLIMB, ICE_IND, WIPER_SW, WIPER_FR, TEMP_INCDEC, AMPS_35
    for d in DIALS:
        if d["id"] in ROOF_XY:
            d["fr"] = ROOF
            d["a"], d["b"] = _roof(d["id"])
            d["r"] = ROOF_XY[d["id"]][3] / 1.1
    for k, t in enumerate(LAMPS):
        if t[0] in ROOF_XY:
            a, b = _roof(t[0])
            LAMPS[k] = (t[0], ROOF, a, b) + tuple(t[4:])
    for k, t in enumerate(SWITCHES):
        if t[0] in ROOF_XY:
            a, b = _roof(t[0])
            SWITCHES[k] = (t[0], ROOF, a, b) + tuple(t[4:])
    START_SEL = (START_SEL[0], ROOF) + _roof("sw_eng_sel") + tuple(START_SEL[4:])
    START_BTN = (START_BTN[0], ROOF) + _roof("sw_start") + tuple(START_BTN[4:])
    for k, t in enumerate(ROOF_TESTS):
        ROOF_TESTS[k] = (t[0],) + _roof(t[0]) + tuple(t[3:])
    WS_POWER = _roof("ws_power")
    CAB_CLIMB = _roof("cab_climb")
    ICE_IND = _roof("ice_ind")
    WIPER_FR = ROOF
    WIPER_SW = [_roof("wiper_L") + (0, "L"), _roof("wiper_R") + (1, "R")]
    TEMP_INCDEC = _roof("temp_incdec")
    AMPS_35 = _roof("amps_35")


TEMP_FR = AMPS_FR = ROOF
# rotary dimmers under the dimmer box, left to right (PN Pt V key 39; overhead photograph):
# CHART (1st pilot's), Instruments RED, Instruments WHITE, ROOF, CONTROLLERS, CHART (co-pilot's).
# Each works its lamps (FLOODS) through Dominie_systems.lua
DIMMERS = [(roof_ab(680, 1115)[0], "CHART", "hs125/sw/dimmer[0]", "CHART lamps dimmer, 1st pilot"),
           (roof_ab(765, 1115)[0], "Red", "hs125/sw/instr_dim", "Instruments RED lamps dimmer"),
           (roof_ab(906, 1115)[0], "White", "hs125/sw/dimmer[1]", "Instruments WHITE lamps dimmer"),
           (roof_ab(1215, 1115)[0], "ROOF", "hs125/sw/dimmer[2]", "ROOF lamps dimmer: roof, CAGS and pedestal pillar lamps"),
           (roof_ab(1315, 1115)[0], "CONTROLLERS", "hs125/sw/dimmer[3]", "Radio CONTROLLERS lamps dimmer"),
           (roof_ab(1470, 1115)[0], "CHART", "hs125/sw/dimmer[4]", "CHART lamp dimmer, co-pilot")]
_apply_roof()
# ICE PROTECTION engine intake valve magnetic indicators, under the Eng 1 and Eng 2 switches
# (overhead photograph): striped shut, OPEN with the intake heat on
for _e in (0, 1):
    AP_MIS.append(("mi_valve%d" % (_e + 1),) + _roof("mi_valve%d" % (_e + 1)) +
                  ("sim/cockpit2/ice/ice_inlet_heat_on_per_engine[%d]" % _e, "", [(0, "///"), (1, "OPEN")], ROOF))
# the anti-collision lights' three-position switches (overhead photograph): WHITE up (strobes),
# OFF, RED down (beacon)
ACOLL = [("acoll_up", _roof("acoll_up"), 0, "Upper"), ("acoll_low", _roof("acoll_low"), 1, "Lower")]
# The controls once on an invented aft roof panel, where PN Pt V puts them: the generator
# overheat lights on the roof panel under the GEN switches (Fig H items 5 and 15, where XS709 has
# them blanked), the zero reader switch beside the COMPASS switch (Fig H item 27), the rudder bias
# override switch on the pedestal (Fig G item 23), the FAN ON switches on the consoles (Fig E
# item 10, Fig F item 1) and the INLET DUCT gauge on the starboard console (Fig F item 2).  The
# PANEL lights switch is not on the aircraft (the radio controllers' dimmer is on the roof lip),
# and EMERG AIR is at the student navigator's console (PN Pt I Ch 10 para 2), outside the cockpit.
_MOVED = {"sw_zr": (ROOF,) + roof_ab(_R[0] + 578, _R[1] + 460),
          "sw_rud_bias": (PED, -0.20, top_b(0.62)),
          "sw_fan_l": (PORTF, 0.11, -0.06), "sw_fan_r": (SIDEF,) + SIDEF_FAN,
          # Fig E items 10-13 on the small sloping panel at the port console's front (the user)
          "sw_crash_iso": (PORTF, -0.11, -0.06), "lt_int_start": (PORTF, 0.11, 0.055),
          "lt_crash": (PORTF, -0.11, 0.055),
          "lt_gen_hot1": (ROOF,) + roof_ab(_L[0] + 344, _L[1] + 364),
          "lt_gen_hot2": (ROOF,) + roof_ab(_L[0] + 690, _L[1] + 356)}
SWITCHES[:] = [((t[0],) + _MOVED[t[0]] + (t[4], "", ("", "")) if _MOVED[t[0]][0] in (BATL, PORTF, SIDEF) else
                (t[0],) + _MOVED[t[0]] + tuple(t[4:])) if t[0] in _MOVED else t for t in SWITCHES
               if t[0] not in ("sw_panel_lts", "sw_emerg_air")]
# (the moulding's panel and the console's front panel carry their own legends: paint_battery)
LAMPS[:] = [(t[0],) + _MOVED[t[0]] + tuple(t[4:-1]) + ("O/HT" if "gen_hot" in t[0] else "",) if t[0] in _MOVED else t
            for t in LAMPS]
for _d in DIALS:
    if _d["id"] == "duct_temp":
        _d["fr"], (_d["a"], _d["b"]) = SIDEF, SIDEF_DUCT          # Fig F item 2


def paint_roof(P, small):
    """Section legends and the cream dividing lines, as on the photographed panel."""
    for t in LAMPS:
        if t[0] in INV_LAMP_TEXT:
            P.text(ROOF.px(t[2] + 0.034, t[3] - 0.022), INV_LAMP_TEXT[t[0]], small * 0.4, mixed=True)
    def pt(side, X, Y):
        o = _L if side == "L" else _R
        return ROOF.px(*roof_ab(o[0] + X, o[1] + Y))
    for side, X, Y, txt, k in (("L", 150, 105, "LIGHTS", 0.6), ("L", 490, 103, "ELECTRICAL POWER", 0.7),
                               ("L", 560, 568, "AC SUPPLIES", 0.5), ("R", 40, 93, "ENG START", 0.6),
                               ("R", 60, 470, "SCREEN HEAT", 0.5), ("R", 325, 93, "ICE PROTECTION", 0.6),
                               ("R", 625, 90, "TEST", 0.6), ("R", 570, 255, "INSTRUMENTS", 0.5),
                               ("R", 555, 570, "AUTO-PILOT", 0.45), ("R", 560, 608, "WIPERS", 0.45),
                               ("R", 760, 608, "WIPERS", 0.45), ("R", 880, 95, "PRESS & AIR COND", 0.5),
                               ("R", 805, 320, "CABIN ALT", 0.42), ("R", 790, 485, "CABIN TEMP", 0.42),
                               ("R", 300, 455, "ABOVE 92%", 0.38), ("R", 300, 545, "VALVES", 0.4)):
        P.text(pt(side, X, Y), txt, small * k)
    cream = (222, 210, 170)
    for (s0, x0, y0), (s1, x1, y1) in ((("L", 250, 85), ("L", 370, 730)), (("L", 720, 75), ("L", 765, 730)),
                                       (("R", 165, 80), ("R", 165, 640)), (("R", 485, 70), ("R", 440, 730)),
                                       (("R", 770, 70), ("R", 645, 600))):
        P.line([pt(s0, x0, y0), pt(s1, x1, y1)], cream, 4, lit=False)
    for a, label, _d, _t in DIMMERS:                    # on the dimmer box's upright face
        P.text(DIMF.px(a, 0.0), label, small * 0.42)


# ------------------------------------------------------------------ baked ambient occlusion
# (the user; design guide 2d).  The build exports the scene (bake_scene); tools/bake_ao.py bakes
# it in Blender: the panel faces into the atlas's own frame areas (applied to the paint by
# ao_panels), and the structure (shell, glareshield, linings, consoles, floor, seats) on a unique
# layout of its own, drawn as a darkening overlay (ao_overlay, cockpit_ao.obj).  A bake made from
# other geometry is stale: the overlay is left out, and the build says so.
ROOT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")
BAKE_SCENE = os.path.join(ROOT_DIR, ".cache", "bake", "scene.bin")
BAKED = os.path.join(ROOT_DIR, "src", "baked")
AO_STRENGTH = 0.85                 # of the baked occlusion, on the structure overlay
AO_PANEL = 0.7                     # and on the panel paint (softer: halos round switches read as stains)
STRUCT_SWATCHES = ("wall", "floor", "coaming", "glassfibre", "seat", "seatmetal", "panel", "alu", "face")
TAG_OCCLUDER, TAG_PANEL, TAG_STRUCT, TAG_PANEL_FRONT = 0, 1, 2, 3
_BAKE_HASH = {}


def _bake_classes():
    boxes = [fr.box() for fr in paint_frames()]
    tiles = []
    for name, (tx, ty, _ft, _a) in TILES.items():
        px = TILE_SIZE.get(name, TILE_PX) + (TILE_PAD.get(name) or 0)
        tiles.append((tx, ty, tx + px, ty + px))
    sws = {round((40 + SW_ORDER.index(n) * 80) * ATLAS_K) for n in STRUCT_SWATCHES}
    return boxes, tiles, sws


def bake_scene(root, path):
    """Every drawn triangle of the cockpit in place (static offsets applied; moving parts at rest,
    rotations ignored), tagged: 1 a static panel face in a frame's atlas area, 2 static structure
    (tiles and plain structure swatches), 0 an occluder only.  15 floats a triangle (xyz x3, uv x3,
    feet) and the tag; the hashes of the panel and structure sets are kept for ao_check."""
    import array
    import hashlib
    boxes, tiles, sws = _bake_classes()
    inside = lambda x, y, bx: bx[0] <= x <= bx[2] and bx[1] <= y <= bx[3]
    data, tags = array.array("f"), array.array("b")
    hs = {TAG_PANEL: hashlib.sha1(), TAG_STRUCT: hashlib.sha1()}

    def walk(node, off, moving):
        for a in node.anim:
            if a[0] == "trans" and a[1] == a[2]:
                off = add(off, a[1])
            elif a[0] == "trans":
                off, moving = add(off, a[1]), True
            else:
                moving = True
        m = node.mesh
        if m is not None and m.t and not node.invisible and not node.name.endswith("_halo"):   # (halo discs: overlays)
            for tri in m.t:
                vs = [m.v[i] for i in tri]
                pts = [add(v[0], off) for v in vs]
                px = [(v[2][0] * TEX, (1.0 - v[2][1]) * TEX) for v in vs]
                tag = TAG_OCCLUDER
                if not moving:
                    # a panel face maps its own area of a frame at PPF (faces that only borrow a
                    # frame's edge pixels for the paint colour are structure)
                    a3 = 0.5 * math.sqrt(dot(*(lambda c: (c, c))(cross(sub(pts[1], pts[0]), sub(pts[2], pts[0])))))
                    a2 = 0.5 * abs((px[1][0] - px[0][0]) * (px[2][1] - px[0][1]) - (px[2][0] - px[0][0]) * (px[1][1] - px[0][1]))
                    own = a3 > 0 and 0.5 < a2 / (a3 * PPF * PPF) < 2.0
                    if any(all(inside(x, y, bx) for x, y in px) for bx in boxes):
                        tag = TAG_PANEL if own else TAG_STRUCT
                    elif any(all(inside(x, y, bx) for x, y in px) for bx in tiles) or \
                            all(round(x) in sws and abs(y - WORN_Y[0]) < 0.5 for x, y in px):
                        tag = TAG_STRUCT
                for q in pts:
                    data.extend(q)
                for v in vs:
                    data.extend(v[2])
                tags.append(tag)
                if tag in hs:                      # (front panel faces are tagged after the walk)
                    hs[tag].update(("%.4f %.4f %.4f " * 3 % tuple(c for q in pts for c in q)).encode())
        for ch in node.children:
            walk(ch, off, moving)

    walk(root, (0.0, 0.0, 0.0), False)
    _front_layer(data, tags)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as f:
        data.tofile(f)
    with open(path.replace(".bin", "_tags.bin"), "wb") as f:
        tags.tofile(f)
    import json
    _BAKE_HASH.clear()
    _BAKE_HASH.update({"panel": hs[TAG_PANEL].hexdigest(), "struct": hs[TAG_STRUCT].hexdigest()})
    with open(path.replace(".bin", ".json"), "w") as f:
        json.dump(dict(_BAKE_HASH, tris=len(tags), boxes=[list(map(int, b)) for b in _bake_classes()[0]]), f)


def _front_layer(data, tags):
    """Panel faces lying a little in front of another panel face that shares their atlas pixels (a
    raised plate showing the panel's paint) are baked after it (tag 3), so the hidden face's
    black does not overwrite them."""
    idx = [k for k, t in enumerate(tags) if t == TAG_PANEL]
    info = {}
    for k in idx:
        f = data[15 * k:15 * k + 15]
        p = [tuple(f[3 * i:3 * i + 3]) for i in range(3)]
        n = cross(sub(p[1], p[0]), sub(p[2], p[0]))
        if dot(n, n) < 1e-14:
            continue
        n = norm(n)
        us, vs = f[9:15:2], f[10:15:2]
        info[k] = (p, n, (min(us), min(vs), max(us), max(vs)))
    for k, (p, n, bb) in info.items():
        c = mul(add(add(p[0], p[1]), p[2]), 1 / 3)
        for j, (q, m, cc) in info.items():
            if j == k or dot(n, m) < 0.995:
                continue
            if bb[2] <= cc[0] or cc[2] <= bb[0] or bb[3] <= cc[1] or cc[3] <= bb[1]:
                continue
            if 1e-5 < dot(sub(c, q[0]), m) < 0.05:          # this face in front of j's plane
                tags[k] = TAG_PANEL_FRONT
                break


def _atlas_size(im):
    """A baked atlas-space map (baked at 4096: it is soft) at the atlas's own size."""
    return im if im.size[0] == TEX else im.resize((TEX, TEX), Image.BILINEAR)


def _baked_meta():
    import json
    p = os.path.join(BAKED, "ao.json")
    if not os.path.exists(p):
        return None
    with open(p) as f:
        return json.load(f)


def ao_panels(P):
    """Multiply the painted panel frames by the baked occlusion (AO_STRENGTH of it)."""
    p = os.path.join(BAKED, "ao_panels.png")
    if not os.path.exists(p):
        return False
    from PIL import ImageChops
    ao = _atlas_size(Image.open(p).convert("L")).point(lambda v: int(round(255 - AO_PANEL * (255 - v))))
    for fr in paint_frames():
        bx = [int(v) for v in fr.box()]
        bx[2], bx[3] = min(bx[2], TEX), min(bx[3], TEX)
        a = ao.crop(bx)
        rgb = P.im.crop(bx).convert("RGB")
        rgb = ImageChops.multiply(rgb, Image.merge("RGB", (a, a, a)))
        P.im.paste(Image.merge("RGBA", rgb.split() + (P.im.crop(bx).split()[3],)), bx[:2])
    weather_panels(P, ao)
    P.d = ScaledDraw(P.im)
    return True


GRIME = (74, 67, 56)               # dust and dirt: a brown-grey
EDGE_W = 7 * ATLAS_K               # px (about 3 mm): the band along a plate's edge that hands and
                                   # sleeves rub through
GRIME_K = 0.35                     # the most grime blends this far towards GRIME


def weather_panels(P, ao):
    """Edge wear and grime on the painted panels (the user; design guide 2d), from the bake:
    - edges: a band just inside each plate's outline (the faces' footprint, edge_panels.png),
      broken up by noise, rubbed through to the older coat, here and there to primer and bare
      alloy (metallic, glossier), a step down in height;
    - grime: dirt gathered in crevices (cav_panels.png: round switch bases, bezels, the panel's
      feet) and, more lightly, wherever the AO is deep; mottled; matt."""
    import random
    from PIL import ImageChops, ImageFilter
    fp_p, cav_p = os.path.join(BAKED, "edge_panels.png"), os.path.join(BAKED, "cav_panels.png")
    if not (os.path.exists(fp_p) and os.path.exists(cav_p)):
        return
    fp = _atlas_size(Image.open(fp_p).convert("L")).point(lambda v: 255 if v > 127 else 0)
    cav = _atlas_size(Image.open(cav_p).convert("L"))
    for k, fr in enumerate(paint_frames()):
        bx = [int(v) for v in fr.box()]
        bx[2], bx[3] = min(bx[2], TEX), min(bx[3], TEX)
        x0, y0, x1, y1 = bx
        w, h = x1 - x0, y1 - y0
        if w <= 2 * EDGE_W or h <= 2 * EDGE_W:
            continue
        rng = random.Random(PAINT_SEED * 31 + k)
        f = fp.crop(bx)
        inner = f
        for _ in range(EDGE_W):
            inner = inner.filter(ImageFilter.MinFilter(3))
        band = ImageChops.subtract(f, inner).filter(ImageFilter.GaussianBlur(EDGE_W * 0.6))
        brk = _fbm(rng, w, h, (60, 18, 5))
        edge = _cover(ImageChops.multiply(band, brk), 0.012)               # the rubbed-through spots
        deep = ImageChops.multiply(edge, _cover(ImageChops.multiply(band, _fbm(rng, w, h, (20, 6))), 0.004))
        g = ImageChops.invert(cav.crop(bx)).point(lambda v: v ** 3 // 65025)   # crevices, tight to them
        g = ImageChops.add(g, ImageChops.invert(ao.crop(bx)).point(lambda v: v // 6), 1.0, 0)
        g = ImageChops.multiply(g, _noise(rng, w, h, 40).point(lambda v: 150 + v * 105 // 255))
        g = g.point(lambda v: int(min(255, v) * GRIME_K))
        rgb = P.im.crop(bx).convert("RGB")
        pr = (116, 120, 124)
        old = Image.new("RGB", (w, h), tuple(int(v * c) for v, c in zip(pr, (0.93, 0.95, 0.97))))
        rgb = Image.composite(old, rgb, edge)
        rgb = Image.composite(Image.new("RGB", (w, h), (150, 152, 150)), rgb, deep)
        rgb = Image.composite(Image.new("RGB", (w, h), GRIME), rgb, g)
        P.im.paste(Image.merge("RGBA", rgb.split() + (P.im.crop(bx).split()[3],)), bx[:2])
        gl = P.gloss.crop(bx)
        gl = ImageChops.add(gl, edge.point(lambda v: v * 15 // 255), 1.0, 0)
        gl.paste(125, mask=deep)
        gl = ImageChops.subtract(gl, g.point(lambda v: v * 14 // 115), 1.0, 0)
        P.gloss.paste(gl, bx[:2])
        fz = P.f0.crop(bx)
        fz.paste(PBR["alu"][0], mask=deep)
        P.f0.paste(fz, bx[:2])
        hg = P.height.crop(bx)
        hg = ImageChops.subtract(hg, edge.point(lambda v: v * 7 // 255), 1.0, 0)
        P.height.paste(hg, bx[:2])


def ao_check():
    """Say if the bake is missing or was made from other geometry."""
    meta = _baked_meta()
    if meta is None:
        print("ao:       no bake (run: blender -b -P tools/bake_ao.py)")
        return
    for k in ("panel", "struct"):
        if meta.get(k) != _BAKE_HASH.get(k):
            print("ao:       %s bake is STALE (geometry changed): run blender -b -P tools/bake_ao.py%s"
                  % (k, ", overlay left out" if k == "struct" else ""))


def weather_overlay(ao):
    """The structure overlay's RGBA: layers composited "over", as X-Plane blends it: the AO
    (black), grime in the crevices (GRIME, cav_struct.png) and scuffed edges (lighter, where
    edge_struct.png finds an edge, broken up by noise; on the vinyl, the paint and the glass-fibre
    alike)."""
    import random
    from PIL import ImageChops, ImageFilter
    W, H = ao.size
    a_ao = ao.point(lambda v: int(round(AO_STRENGTH * (255 - v))))
    layers = [((0, 0, 0), a_ao)]
    rng = random.Random(PAINT_SEED * 77)
    cp, ep = os.path.join(BAKED, "cav_struct.png"), os.path.join(BAKED, "edge_struct.png")
    if os.path.exists(cp):
        g = ImageChops.invert(Image.open(cp).convert("L")).point(lambda v: v * v // 255)
        g = ImageChops.multiply(g, _noise(rng, W, H, 120).point(lambda v: 140 + v * 115 // 255))
        layers.append((GRIME, g.point(lambda v: int(v * 0.35))))
    if os.path.exists(ep):
        e = ImageChops.invert(Image.open(ep).convert("L")).point(lambda v: min(255, v * 2))
        e = ImageChops.multiply(e, _fbm(rng, W, H, (40, 12, 4)))
        e = _cover(e, 0.01).filter(ImageFilter.GaussianBlur(0.6))
        layers.append(((150, 150, 146), e.point(lambda v: int(v * 0.45))))
    # "over", bottom first: the premultiplied colour composites, alpha screens; then unpremultiply
    from PIL import ImageMath
    Cp = Image.new("RGB", (W, H), (0, 0, 0))
    A = Image.new("L", (W, H), 0)
    for col, al in layers:
        Cp = Image.composite(Image.new("RGB", (W, H), col), Cp, al)
        A = ImageChops.screen(A, al)
    out = [ImageMath.eval("convert(float(c) * 255.0 / (float(a) + 0.01), 'L')", c=ch, a=A) for ch in Cp.split()]
    return Image.merge("RGBA", out + [A])


AO_SKIN_GAP = 0.1      # ft: no AO overlay this close to the outer skin (the user saw it from outside)


def _skin_gap(p):
    """Distance in feet inside the outer skin's round section (negative outside)."""
    yt, yb, hw = section_at(p[2])
    hh = (yt - yb) / 2
    return inside_skin(p, 1.0) * min(hw, hh)


def ao_overlay(out_dir):
    """cockpit_ao.obj: the structure's triangles again, on their baked unique layout, black with
    the occlusion as alpha, drawn over the structure (polygon offset) to darken it.  Left out
    (returns False) when there is no bake or it is stale."""
    meta = _baked_meta()
    src = os.path.join(BAKED, "ao_struct.bin")
    if meta is None or meta.get("struct") != _BAKE_HASH.get("struct") or not os.path.exists(src):
        return False
    import array
    a = array.array("f")
    with open(src, "rb") as f:
        a.frombytes(f.read())
    ao = Image.open(os.path.join(BAKED, "ao_struct.png")).convert("L")
    weather_overlay(ao).save(os.path.join(out_dir, "cockpit_ao.png"))
    m = Mesh()
    for k in range(0, len(a), 15):
        t = a[k:k + 15]
        pts = [tuple(t[3 * i:3 * i + 3]) for i in range(3)]
        uvs = [tuple(t[9 + 2 * i:11 + 2 * i]) for i in range(3)]
        n = norm(cross(sub(pts[1], pts[0]), sub(pts[2], pts[0])))
        c = mul(add(add(pts[0], pts[1]), pts[2]), 1 / 3)
        if _skin_gap(c) < AO_SKIN_GAP:
            continue            # its polygon offset would show it through the exterior's paint
        ids = [m.vert(q, n, uv) for q, uv in zip(pts, uvs)]
        m.tri(*ids)
    o = Obj("cockpit_ao.png")
    o.header = ["GLOBAL_specular 0.0"]
    node = Node("ao_overlay", m)
    node.attrs = ["ATTR_poly_os 2", "ATTR_no_shadow"]
    # not drawn in outside views: there its polygon offset let the shading win over the exterior
    # paint at grazing angles (dark marks round the flight deck, the user)
    node.hide(0.5, 1.5, "sim/graphics/view/view_is_external")
    o.root.add(node)
    o.write(os.path.join(out_dir, "cockpit_ao.obj"))
    return True


# ------------------------------------------------------------------ cockpit flood lamps
# PN Pt I Ch 8 App A, placed with the user: every lamp is a small fixture with a lens that glows
# with its group, and an X-Plane 12 spill light (LIGHT_PARAM airplane_inst_sp, as Laminar's own
# cockpits) that lights whatever is in its cone, moving parts included.  Each group's brightness
# is sim/cockpit2/switches/instrument_brightness_ratio[INDEX], set by Dominie_systems.lua from its
# dimmer (design guide 2a).
FLOOD_DREF = "sim/cockpit2/switches/instrument_brightness_ratio[%d]"
FLOOD_GROUPS = {                  # index, colour (r, g, b), lens swatch
    "white":  (1, (1.0, 0.86, 0.66), "lamp_white"),    # Instruments WHITE dimmer
    "red":    (2, (1.0, 0.14, 0.07), "red"),           # Instruments RED dimmer
    "roof":   (3, (1.0, 0.88, 0.70), "lamp_white"),    # ROOF dimmer: roof, CAGS and pedestal pillar lamps
    "chart1": (4, (1.0, 0.90, 0.74), "lamp_white"),    # CHART dimmer, 1st pilot's lamps
    "chart2": (5, (1.0, 0.90, 0.74), "lamp_white"),    # CHART dimmer, co-pilot's lamp
    "ctrl":   (6, (1.0, 0.88, 0.70), "lamp_white"),    # CONTROLLERS dimmer
    "emerg":  (7, (1.0, 0.86, 0.66), "lamp_white"),    # EMERGENCY LIGHTS (No 2 battery)
    "storm":  (8, (1.0, 0.97, 0.92), "lamp_white"),    # STORM: high-intensity anti-dazzle lamps
}


def _flood_table():
    """(name, group, lamp position, aim point, reach m, cone half-angle deg, kind) in feet."""
    t = []
    # 1. red and white lamps: for the centre panel under the CAGS panel, aimed at its middle;
    # for each pilot's panel in the oval on the wall moulding beside it (the user), aimed across
    # the panel's middle
    y = FIRE_TOP - 0.26                                                  # (below the EXT FIRED legends)
    for dx, g in ((-0.045, "red"), (0.045, "white")):
        t.append(("coaming_%s_+0.0" % g, g, (dx, y, PANEL_Z + 0.2), (dx, 0.55, PANEL_Z), 1.35, 72, "coaming"))
    for side in (-1, 1):
        for g, pos in wall_lamp_points(side).items():
            t.append(("wall_%s_%+d" % (g, side), g, pos, (side * 1.45, 0.35, PANEL_Z), 1.6, 75, "oval"))
    # 8. three emergency lamps under the port coaming
    for k, x in enumerate((-2.1, -1.3, -0.85)):
        y = lip_y(x) + PANEL_DY - 0.07
        t.append(("emerg_%d" % k, "emerg", (x, y, PANEL_Z + 0.2), (x, 0.2, PANEL_Z), 1.1, 65, "coaming"))
    # 2. the cockpit roof lamp, on the roof tunnel aft of the roof panel, aimed at it
    z0, z1, wf, wb, depth = TUNNEL
    zr = min(z1 - 0.4, 8.7)
    t.append(("roof", "roof", (0.0, _roof_y(0.0, zr) - depth - 0.02, zr), ROOF.p(0.0, 0.0), 1.6, 70, "roof"))
    # the fire-warning pillar lamp on the CAGS panel (the user's photograph: under the No 2 guard),
    # washing up across the panel's face
    t.append(("pillar_cags", "roof", FIREP.p(0.24, FIREP.b0 - 0.03, 0.05), FIREP.p(-0.1, 0.06, 0.0), 0.7, 80, "pillar"))
    # the pedestal pillar lamps, at the front corners of its shelf, aimed aft along the quadrant
    for sx in (-1, 1):
        base = (sx * (RC_W - 0.08), PED_TOP, PED_Z0 + 0.06)
        t.append(("pillar_ped_%+d" % sx, "roof", add(base, (0.0, 0.09, 0.0)), (sx * 0.15, PED_TOP - 0.1, PED_Z0 + 0.6), 0.85, 80, "pillar"))
    # 3. chart lamps, high on the rear bulkhead outboard of each pilot, aimed at his lap
    for name, g, x, y, lap in (("chart_1a", "chart1", -2.1, 1.85, -1.15), ("chart_1b", "chart1", -1.8, 2.1, -1.15),
                               ("chart_2", "chart2", 2.25, 0.9, 1.15)):
        t.append((name, g, (x, y, 10.93), (lap, -0.35, 8.75), 1.8, 38, "bulkhead"))
    # 5. radio controllers lamps, on the walls under the glareshield's outboard ends, aimed down
    # at the console and station box
    for sx in (-1, 1):
        p = skin_at_zy(7.55, 0.45, sx)
        t.append(("ctrl_%+d" % sx, "ctrl", add(p, (-sx * 0.05, 0.0, 0.0)), (sx * 2.15, -0.85, 7.95), 1.4, 65, "wall"))
    # 6. high-intensity anti-dazzle lamps (STORM): on the bulkhead behind the co-pilot, and at
    # each outboard edge of the pilots' instrument panels
    t.append(("storm_bh", "storm", (1.6, 2.3, 10.93), (0.0, 0.4, PANEL_Z), 3.4, 45, "bulkhead"))
    for sx in (-1, 1):
        t.append(("storm_%+d" % sx, "storm", (sx * 2.30, lip_y(2.30) + PANEL_DY - 0.08, PANEL_Z + 0.16),   # (clear of the wall moulding)
                  (sx * 1.3, 0.25, PANEL_Z), 1.35, 65, "coaming"))
    return t


FLOODS = None


def _lamp_fixture(m, lens, pos, aim, kind):
    """A small cylindrical lamp housing at pos pointing at aim, a hood over its top; pillar lamps
    on a short post, bulkhead and wall lamps on a bracket back to the surface.  Returns the lens's
    mesh (it glows with the group)."""
    d = norm(sub(aim, pos))
    if kind == "oval":                          # in the wall moulding's oval: only the lens shows
        d = norm(sub(aim, pos))
        ln = Mesh()
        ln.cylinder(sub(pos, mul(d, 0.004)), add(pos, mul(d, 0.002)), 0.024, 0.024, sw(lens), segs=12)
        return ln
    r, L = {"pillar": (0.018, 0.05), "coaming": (0.025, 0.06), "roof": (0.05, 0.08)}.get(kind, (0.07, 0.13))
    back, front = sub(pos, mul(d, L)), pos
    m.cylinder(back, front, r * 1.15, r * 1.15, sw("coaming"), segs=12)
    # the hood: a half sleeve past the lens on the side away from the light's target
    up = norm(cross(d, cross((0.0, 1.0, 0.0) if abs(d[1]) < 0.9 else (1.0, 0.0, 0.0), d)))
    if dot(up, (0.0, 1.0, 0.0)) < 0:
        up = mul(up, -1)
    side = norm(cross(d, up))
    hood = [add(add(front, mul(side, r * 1.2 * math.cos(math.pi * k / 6))), mul(up, r * 1.2 * math.sin(math.pi * k / 6)))
            for k in range(7)]
    m.grid([hood, [add(q, mul(d, r * 1.1)) for q in hood]], lambda i, j, p: sw("coaming"), out_hint=lambda c: sub(c, front))
    if kind == "pillar":
        m.cylinder(add(back, (0.0, -0.09, 0.0)), back, 0.007, 0.007, sw("coaming"), segs=8)
    elif kind in ("bulkhead", "wall"):
        m.cylinder(sub(back, mul(d, 0.05)), back, 0.014, 0.014, sw("coaming"), segs=8)
    ln = Mesh()
    ln.cylinder(sub(front, mul(d, 0.004)), add(front, mul(d, 0.002)), r * 0.9, r * 0.9, sw(lens), segs=12)
    return ln


def floods(root, o):
    """The flood lamps (FLOODS), their spill lights in o.lights, and the dimmer box's end caps."""
    global FLOODS
    FLOODS = _flood_table()
    body = Mesh()
    for name, g, pos, aim, reach, half, kind in FLOODS:
        idx, col, lens = FLOOD_GROUPS[g]
        ln = _lamp_fixture(body, lens, pos, aim, kind)
        n = Node("flood_" + name, ln)
        n.light = (0, 1, FLOOD_DREF % idx)
        root.add(n)
        d = norm(sub(aim, pos))
        p = add(pos, mul(d, 0.01))
        o.lights.append("LIGHT_PARAM airplane_inst_sp %.4f %.4f %.4f %.3f %.3f %.3f %d %.2f %.4f %.4f %.4f %.4f" % (
            p[0] * FT, p[1] * FT, p[2] * FT, col[0], col[1], col[2], idx, reach, d[0], d[1], d[2],
            math.cos(math.radians(half))))
    root.add(Node("flood_fixtures", body))
    # the dimmer box's ends
    m = Mesh()
    for a, sgn in ((DIM_A[0], -1), (DIM_A[1], 1)):
        q = [DIMF.p(a, DIMF.b1), DIMF.p(a, DIMF.b0), ROOFE.p(a, -0.045), add(DIMF.p(a, DIMF.b1), (0.0, 0.0, -0.09))]
        if dot(cross(sub(q[1], q[0]), sub(q[2], q[0])), (sgn, 0.0, 0.0)) < 0:
            q = q[::-1]
        m.poly(q, [sw("panel")] * 4, (sgn, 0.0, 0.0))
    root.add(Node("dimmer_box_ends", m))
