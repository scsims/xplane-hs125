"""Geometry and limits for the Hawker Siddeley Dominie T Mk 1 (HS125 Series 2).

Axes follow X-Plane: x = right, y = up, z = aft.  Units are FEET and POUNDS
unless stated.  Origin: nose tip station (z = 0), fuselage centreline (y = 0).

Sources
  PN   = AP 4941A-PN Pilot's Notes Dominie T Mk 1 (June 1966, AL3)
  3V   = "Main Dimensions" three-view in PN Leading Particulars, measured from
         the scan (side view 29.95 px/ft, plan 28.05 px/ft long, 27.55 px/ft lat)
  EST  = estimate, to be tuned against PN Part III performance figures
"""
import math

FT = 0.3048  # metres per foot

# ---------------------------------------------------------------- overall (PN)
LENGTH = 47.42          # 47 ft 5 in
SPAN = 47.0
HEIGHT = 16.0
FUSELAGE_DIA = 6.33     # 6 ft 4 in
WHEELBASE = 18.775      # 18 ft 9.3 in
TRACK = 9.17            # 9 ft 2 in
TAIL_SPAN = 20.0
AXIS_HEIGHT = 6.18      # fuselage centreline above ground, static (3V)

# ---------------------------------------------------------------- weights (PN Pt II Ch 2)
MTOW = 20500.0
MAX_RAMP = 20800.0
MAX_LANDING = 17500.0
MZFW = 12500.0
EMPTY = 11000.0         # EST: basic weight, no crew
FUEL_MAX = 8200.0       # PN Pt I Ch 2: 1,026 imp gal usable, ~8,208 lb AVTUR

# CG (PN Pt II Ch 2 fig 1): limits relative to CG datum, datum placed assuming
# aft limit +0.75 ft == 0.330 SMC with SMC = S/b = 7.51 ft at mid semi-span.  EST
CG_Z = 24.0             # EST, aft of mid range: 23.6 and 23.8 both needed trim from -0.73
                        # (cruise) to the nose-up stop (landing flap, 106 kt) in tests 1-4
CG_Z_FWD = 23.3
CG_Z_AFT = 24.25
CG_Y = -0.6

# ---------------------------------------------------------------- limits (PN Pt II)
VMO = 297.0
MMO = 0.735
V_FLAP_TO = 210.0       # 15 deg
V_FLAP_APP = 160.0      # 25 deg
V_FLAP_LAND = 145.0     # 50 deg
V_GEAR = 210.0
FLAP_DETENTS = [0.0, 15.0, 25.0, 50.0]
G_LIMIT = 2.0

# ---------------------------------------------------------------- engines: Viper Mk 301 (PN)
THRUST = 3000.0         # lb static sea level
RPM_100 = 13760.0
IDLE_PCT = 40.5         # ground idle 40-41 %
JPT_MAX = 690.0         # 5 min
JPT_INTERMEDIATE = 665.0
JPT_MAX_CONT = 630.0
JPT_IDLE = 610.0
JPT_START = 800.0        # PN Pt III Ch 1 para 2(b)
RPM_MAX_CONT = 96.0
OIL_T_MAX = 125.0
OIL_P_NORMAL = (27.0, 38.0)
ENGINE_X = 4.6          # nacelle centreline lateral (3V)
ENGINE_Y = 0.1
NACELLE_Z0 = 26.3       # intake lip
NACELLE_Z1 = 37.0       # jet pipe end
NACELLE_R = 1.37

# ---------------------------------------------------------------- wing (3V)
# Trapezoid extended to the centreline reproduces the quoted 353 sq ft exactly.
WING_ROOT_CHORD = 11.5      # at centreline
WING_TIP_CHORD = 3.53
WING_LE_Z0 = 16.54          # LE at centreline
WING_LE_SWEEP = 24.1        # deg
WING_Y0 = -2.7              # chord plane at centreline
WING_DIHEDRAL = 4.0         # of the chord plane: PN p12's front view (upper surface ~2.5 deg, mid-plane ~4)
WING_ROOT_X = 2.0           # where the flight-model wing panel starts
WING_BREAK_X = 9.0          # inner/outer panel split (modelling convenience)
FLAP_OUTER_X = 11.9
AILERON_OUTER_X = 21.9


def wing_chord(x):
    return WING_ROOT_CHORD - (WING_ROOT_CHORD - WING_TIP_CHORD) * abs(x) / (SPAN / 2)


def wing_le_z(x):
    return WING_LE_Z0 + abs(x) * math.tan(math.radians(WING_LE_SWEEP))


def wing_y(x):
    return WING_Y0 + abs(x) * math.tan(math.radians(WING_DIHEDRAL))


# ---------------------------------------------------------------- tailplane (3V)
HSTAB_Y = 7.45
HSTAB_ROOT_CHORD = 6.24
HSTAB_TIP_CHORD = 3.67
HSTAB_LE_Z0 = 39.5
HSTAB_LE_Z_TIP = 43.75
HSTAB_SEMISPAN = 10.0

# ---------------------------------------------------------------- fin (3V)
FIN_ROOT_Y = 2.1
FIN_TIP_Y = 9.6
FIN_ROOT_CHORD = 9.5
FIN_TIP_CHORD = 3.84
FIN_ROOT_LE_Z = 32.7
FIN_TIP_LE_Z = 43.2

# ---------------------------------------------------------------- undercarriage (3V, PN)
# Exterior lights (PN Pt I Ch 1 circuit breakers: landing and taxy lights port and starboard,
# rotating beacons, navigation lights; the roof panel's LIGHTS section; photograph
# dominie_view_from_nose_starboard: the landing and taxy lamps side by side in each wing's lower
# leading edge at about half span)
LANDING_LAMP_X, TAXI_LAMP_X = 10.4, 9.8
NOSE_GEAR_Z = 6.84
MAIN_GEAR_Z = NOSE_GEAR_Z + WHEELBASE
NOSE_TYRE_R = 0.73
MAIN_TYRE_R = 0.93
NOSE_STEER_DEG = 45.0

# ---------------------------------------------------------------- crew
PILOT_EYE = (-1.15, 1.85, 9.1)   # eye about 0.4 ft over the glareshield ahead (about 10 deg over the nose)

# ---------------------------------------------------------------- fuselage loft (3V)
# (z, top y, bottom y, half width)
FUSELAGE = [
    (0.00, -1.90, -1.90, 0.00),
    (0.15, -1.55, -2.20, 0.45),
    (0.67, -1.14, -2.57, 1.05),
    (1.40, -0.65, -2.85, 1.55),
    (2.34, -0.23, -3.00, 1.98),
    (3.70, 0.28, -3.12, 2.42),
    (5.18, 0.77, -3.17, 2.80),
    (6.10, 1.60, -3.17, 2.98),
    (7.00, 2.50, -3.17, 3.08),
    (8.30, 2.86, -3.17, 3.15),
    (9.68, 3.04, -3.17, 3.17),
    (12.35, 3.17, -3.17, 3.17),
    (20.00, 3.17, -3.17, 3.17),
    (27.05, 3.17, -3.17, 3.17),
    (30.50, 2.72, -2.55, 2.75),
    (34.06, 2.10, -1.64, 2.20),
    (37.00, 1.55, -1.45, 1.70),
    (39.07, 1.10, -1.20, 1.30),
    (40.60, 0.85, -0.40, 0.80),
    (41.60, 0.55, 0.35, 0.25),
]

# windscreen / window positions for the exterior model (3V side view)
CABIN_WINDOWS_Z = [16.1, 17.96, 19.83, 21.7, 23.6, 25.44]
CABIN_WINDOW_Y = 1.03
# the cabin windows: 15 x 10 in (DH.125 brochure, "Window size"), upright rounded ovals (xs726_8)
CABIN_WINDOW_A = 10 / 24            # half width along z, ft
CABIN_WINDOW_B = 15 / 24            # half height, ft
CABIN_WINDOW_N = 2.6                # superellipse exponent: 2 an ellipse, higher squarer


def cabin_window(phi, grow=0.0):
    """A point on a cabin window's outline at angle phi about its centre: (dz, dy) in feet, the
    outline grown outward by `grow` ft."""
    c, s = math.cos(phi), math.sin(phi)
    e = 2.0 / CABIN_WINDOW_N
    return (math.copysign(abs(c) ** e, c) * (CABIN_WINDOW_A + grow),
            math.copysign(abs(s) ** e, s) * (CABIN_WINDOW_B + grow))
# the entry door (port) and the emergency escape hatch (starboard, opposite it, with a window:
# PN Pt I Chap 8 para 10; its arched outline on XS726, xs726_8)
HATCH_Z = (11.45, 13.35)
HATCH_Y = (0.2, 1.75)
DOOR_Y = (-2.5, 1.3)            # sill and head, projected; 51 in tall along the skin (DH.125)
SEXTANT_Z = 23.0                # the periscopic sextant, in the roof over the walkway (PN p6)
DOOR_R_BOT = 0.5                # its bottom corners' radius, ft; its top is a semicircle (PN p12's
                                # side view, p6's cutaway; the user)


def door_outline(phi, grow=0.0):
    """(dz, dy) on the entry door's outline in the direction phi from its centre (angles scaled
    to the door's half-width and half-height): straight sides, a semicircular top and rounded
    bottom corners (PN p12 side view, p6; dominie_nose_from_port_side, fanakit 33; the user)."""
    a = (DOOR_Z[1] - DOOR_Z[0]) / 2 + grow
    b = (DOOR_Y[1] - DOOR_Y[0]) / 2 + grow
    dz, dy = math.cos(phi) * a, math.sin(phi) * b
    r = a * 0.999 if dy > 0 else DOOR_R_BOT + grow

    def outside(t):             # signed distance of t * (dz, dy) from the rounded rectangle
        qx, qy = abs(t * dz) - (a - r), abs(t * dy) - (b - r)
        return math.hypot(max(qx, 0.0), max(qy, 0.0)) + min(max(qx, qy), 0.0) - r
    lo, hi = 0.0, 1.5
    for _ in range(40):
        mid = (lo + hi) / 2
        if outside(mid) > 0:
            hi = mid
        else:
            lo = mid
    t = (lo + hi) / 2
    return t * dz, t * dy


def cabin_windows():
    """(zc, side) of every cabin window: six a side, and the emergency hatch's to starboard."""
    return [(z, s) for z in CABIN_WINDOWS_Z for s in (-1, 1)] + [((HATCH_Z[0] + HATCH_Z[1]) / 2, 1)]


DOOR_Z = (11.1, 14.0)            # 36 in wide (DH.125 brochure), aft of the cockpit bulkhead at z 11.0
