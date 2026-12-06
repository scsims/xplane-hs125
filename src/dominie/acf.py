"""Build the Dominie T.1 flight model (.acf) for X-Plane 12.

X-Plane's .acf is a flat text list of "P <key> <value>" lines.  Plane Maker has
no command line, so the list of keys comes from a stock X-Plane twin jet (the
"carrier", read from the builder's own X-Plane).  Only its key names are used:
every value is reset (Acf.reset), then written from this project, the general
settings from acf_settings.py and the aeroplane itself here: mass, engines,
wings, bodies, gear, limits, objects.  So the built file holds no value of the
carrier's, and may be shared.
"""
import math
import re

from . import spec as S
from .acf_settings import SETTINGS


class Acf:
    def __init__(self, path):
        with open(path, "r", encoding="latin-1", newline="") as f:
            text = f.read()
        self.eol = "\r\n" if "\r\n" in text else "\n"
        lines = text.split(self.eol)
        b = lines.index("PROPERTIES_BEGIN")
        e = lines.index("PROPERTIES_END")
        self.head = lines[:b + 1]
        self.tail = lines[e:]
        self.p = {}
        for ln in lines[b + 1:e]:
            if not ln.startswith("P "):
                continue
            parts = ln.split(" ", 2)
            self.p[parts[1]] = parts[2] if len(parts) > 2 else ""

    # keys that give the file's own shape (array sizes), kept through a reset
    STRUCTURE = re.compile(r"(/count|_count|_dim|/_is_right_mult)$")

    def reset(self):
        """Every value to zero (or empty for text), except the array sizes."""
        for k, v in self.p.items():
            if self.STRUCTURE.search(k):
                continue
            try:
                float(v)
                self.p[k] = "0"
            except ValueError:
                self.p[k] = ""

    # -- access
    @staticmethod
    def fmt(v):
        if isinstance(v, bool):
            return "1" if v else "0"
        if isinstance(v, int):
            return str(v)
        if isinstance(v, float):
            return "%.9f" % v
        return str(v)

    def set(self, key, v, must_exist=True):
        if must_exist and key not in self.p:
            raise KeyError("acf key not in base file: " + key)
        self.p[key] = self.fmt(v)

    def get(self, key):
        return self.p[key]

    def getf(self, key):
        return float(self.p[key])

    def keys(self, pattern):
        r = re.compile(pattern)
        return [k for k in self.p if r.match(k)]

    def delete(self, pattern):
        for k in self.keys(pattern):
            del self.p[k]

    def scale(self, key, f):
        self.set(key, self.getf(key) * f)

    def write(self, path):
        out = list(self.head)
        for k in sorted(self.p):
            v = self.p[k]
            out.append("P %s %s" % (k, v) if v != "" else "P %s " % k)
        out += self.tail
        with open(path, "w", encoding="latin-1", newline="") as f:
            f.write(self.eol.join(out))


# per-element flags.  The _inc_* ones make the whole surface change incidence with a control
# (the carrier aircraft has a trimming tailplane); the Dominie's surfaces are all fixed.
CTL_ARRAYS = ["_ailn1", "_ailn2", "_elev1", "_elev2", "_flap1", "_flap2", "_rudd1", "_rudd2",
              "_sbrk1", "_sbrk2", "_slat1", "_slat2", "_spoi1", "_spoi2", "_yawbr",
              "_inc_ailn1", "_inc_ailn2", "_inc_elev1", "_inc_elev2", "_inc_rudd1", "_inc_rudd2",
              "_inc_trim", "_inc_vect"]



# the wing's own sections (generated into airfoils/ by build.py, airfoil.py); the tail surfaces
# and pylons use X-Plane's stock symmetrical section, found in X-Plane's own Airfoils folder
ROOT_AFL, TIP_AFL = "Dominie Root.afl", "Dominie Tip.afl"

def clear_wing(a, i):
    w = "_wing/%d/" % i
    a.set(w + "_semilen_SEG", 0.0)
    for arr in CTL_ARRAYS:
        for k in a.keys(re.escape(w + arr) + r"/\d+$"):
            a.set(k, 0)


def set_wing(a, i, root_qc, tip_qc, croot, ctip, els, afl_root, afl_tip,
             incidence=0.0, washout=0.0, flags=None):
    """root_qc / tip_qc are the quarter-chord points (x, y, z).  Plane Maker measures
    semi-length along the swept quarter-chord line and positions the part there."""
    w = "_wing/%d/" % i
    clear_wing(a, i)
    dx, dy, dz = (tip_qc[k] - root_qc[k] for k in range(3))
    semilen = math.sqrt(dx * dx + dy * dy + dz * dz)
    span_proj = math.hypot(dx, dy)
    a.set(w + "_semilen_SEG", semilen)
    a.set(w + "_sweep_design", math.degrees(math.atan2(dz, span_proj)))
    a.set(w + "_dihed_design", math.degrees(math.atan2(dy, abs(dx))))
    a.set(w + "_Croot", croot)
    a.set(w + "_Ctip", ctip)
    a.set(w + "_part_x", root_qc[0])
    a.set(w + "_part_y", root_qc[1])
    a.set(w + "_part_z", root_qc[2])
    a.set(w + "_els", els)
    a.set(w + "_afl_file_1", afl_root)
    a.set(w + "_afl_file_2", afl_tip)
    a.set(w + "_afl_file_3", afl_tip)
    for n in range(10):
        f = min(1.0, (n + 0.5) / els)
        a.set(w + "_incidence/%d" % n, incidence - washout * f)
    for n in range(11):
        f = min(1.0, n / els)
        a.set(w + "_chord_for_RIB/%d" % n, croot + (ctip - croot) * f)
        a.set(w + "_c_off_for_RIB/%d" % n, 0.0)
        a.set(w + "_c_rat_for_RIB/%d" % n, 1.0)
    for arr, elements in (flags or {}).items():
        for n in elements:
            a.set(w + "_%s/%d" % (arr, n), 1)


def section_points(yt, yb, hw):
    """18 points of one fuselage frame: 9 down the right side, 9 back up the left."""
    yc, hh = (yt + yb) / 2.0, (yt - yb) / 2.0
    right = []
    for j in range(9):
        t = math.pi * j / 8.0
        right.append((hw * math.sin(t), yc + hh * math.cos(t)))
    left = [(-x, y) for (x, y) in reversed(right)]
    return right + left


def set_body(a, i, origin, stations, rad, cd=None):
    b = "_body/%d/" % i
    n_i = int(a.get(b + "_geo_xyz/i_count"))
    n_j = int(a.get(b + "_geo_xyz/j_count"))
    assert len(stations) <= n_i and n_j == 18
    a.set(b + "_part_x", origin[0])
    a.set(b + "_part_y", origin[1])
    a.set(b + "_part_z", origin[2])
    a.set(b + "_part_rad", rad)
    a.set(b + "_s_dim", len(stations))
    a.set(b + "_r_dim", 18)
    for k in ("_part_the", "_part_psi", "_part_phi"):
        a.set(b + k, 0.0)
    if cd is not None:
        a.set(b + "_part_cd", cd)
    for si in range(n_i):
        if si < len(stations):
            z, yt, yb, hw = stations[si]
            pts = section_points(yt, yb, hw)
        else:
            z, pts = 0.0, [(0.0, 0.0)] * 18
        for j, (x, y) in enumerate(pts):
            a.set(b + "_geo_xyz/%d,%d,0" % (si, j), x)
            a.set(b + "_geo_xyz/%d,%d,1" % (si, j), y)
            a.set(b + "_geo_xyz/%d,%d,2" % (si, j), z)


def nacelle_stations():
    r, L = S.NACELLE_R, S.NACELLE_Z1 - S.NACELLE_Z0
    prof = [(0.0, 0.62), (0.03, 0.82), (0.12, 0.97), (0.3, 1.0), (0.55, 1.0),
            (0.78, 0.86), (0.92, 0.62), (1.0, 0.45)]
    return [(f * L, r * k, -r * k, r * k) for f, k in prof]


def qc(le_z, chord, x, y):
    return (x, y, le_z + 0.25 * chord)


# where the ground services stand (ft, the .acf's frame: x right, y up, z aft)
GROUND_POWER = (-3.0, -4.0, 9.0)        # the external supply socket, port side of the nose
FUEL_POINT = (8.0, -3.0, 23.3)          # over the starboard wing tank
PUSHBACK = (0.0, -5.5, S.NOSE_GEAR_Z)   # the tug at the nosewheel
# payload stations: name, maximum lb, (x, y, z) ft
STATIONS = [("Pilots", 440.0, (0.0, 0.0, 9.6)),
            ("Navigators and instructor", 1000.0, (0.0, -0.5, 19.0)),
            ("Baggage", 250.0, (0.0, -1.0, 27.0))]
# the strut springs and dampers (lb, lb/(ft/s)); first scaled from a 36,600 lb twin by weight,
# then flown in the flight tests
STRUTS = {0: (908.955, 5348.83, 1864.59), 1: (1087.32, 7575.59, 2851.22), 2: (1087.32, 7575.59, 2851.22)}
# the electrical services fed from the bus (bit 1 = the first bus)
BUS_SERVICES = """AOA HVAC adc_comp adf1 adf2 ail_trim auto_comp auto_servos avionics_fan bad_fuel bus0 bus1
    bus2 cop_tsi dice_AOA_heat_0 dice_AOA_heat_1 dice_detect dice_pitot_heat_0 dice_pitot_heat_1
    dice_stat_heat_0 dice_stat_heat_1 dice_window_heat dice_window_heat1 dice_window_heat2
    dice_window_heat3 dice_wing_heat_0 dice_wing_heat_1 dme ele_fp0 ele_fp1 elec_gyr0 elec_gyr1
    elv_trim flap_act gear_act gen_esys gp heatIN0 heatIN1 hyd_pump_ele ignitr0 ignitr1 lites_beac
    lites_ins lites_land lites_nav lites_pan lites_strobe lites_taxi marker navcom1 navcom2 pil_tsi
    rud_trim servo_thro stab_aug stall_warn startr0 startr1 xpndr yaw_damp
    efis_1 efis_2 fadec_0 fadec_1 g_AHRS g_gea g_gia1 g_gia2 gps1 gps2 pil_radalt slats""".split()
# (the last row is equipment the Dominie lacks; X-Plane still draws its current, which the
# battery and ammeters were tuned with, so it stays on the bus)


def build(base_path, out_path, objects):
    a = Acf(base_path)
    a.reset()
    for k, v in SETTINGS.items():
        a.set(k, v)
    # no annunciator voice: X-Plane's own call-outs belong to later aircraft
    for k in a.keys(r"acf/_ann_wav_file/\d+$"):
        a.set(k, "mute.wav")
    a.set("acf/_manufacturer", "Hawker Siddeley")
    a.set("acf/_has_ground_pwr", 1)
    a.set("acf/_has_fuel_1", 1)
    a.set("acf/_has_push_back", 1)
    for i in range(3):
        a.set("acf/_ground_pwr/%d" % i, GROUND_POWER[i])
        a.set("acf/_fuel_1/%d" % i, FUEL_POINT[i])
        a.set("acf/_push_back/%d" % i, PUSHBACK[i])
    for n, (name, wmax, xyz) in enumerate(STATIONS):
        a.set("acf/_fixed_name/%d" % n, name)
        a.set("acf/_fixed_max/%d" % n, wmax)
        for i in range(3):
            a.set("acf/_fixed_ref/%d,%d" % (n, i), xyz[i])

    # ------------------------------------------------------------ identity
    a.set("acf/_name", "Hawker Siddeley Dominie T.1")
    a.set("acf/_descrip", "HS125 Series 2 navigation trainer, two Bristol Siddeley Viper 301")
    a.set("acf/_author", "hs125 project")
    a.set("acf/_studio", "hs125 project")
    a.set("acf/_tailnum", "XS709")
    # crew oxygen: X-Plane's bottle stands for the 10-litre LOX pack (PN Pt I Ch 9 para 3), about
    # 860 litres of gas a litre of liquid (EST)
    a.set("acf/_o2_bottle_liter", 8600)
    # two windscreen wipers, 0 to 80 deg (the blades in cockpit.py; the swept area is
    # rainglass.py's gradient texture, driven by hs125/ind/wiper_deg)
    for i in range(4):
        a.set("acf/_wiper_ang1/%d" % i, 0.0)
        a.set("acf/_wiper_ang2/%d" % i, 80.0 if i < 2 else 0.0)
    a.set("acf/_callsign", "Dominie")
    a.set("acf/_ICAO", "H25A")
    a.set("acf/_is_military", 1)
    a.set("acf/_is_general_aviation", 0)

    # ------------------------------------------------------------ mass
    a.set("acf/_m_empty", S.EMPTY)
    a.set("acf/_m_max", S.MTOW)
    a.set("acf/_m_fuel_max_tot", S.FUEL_MAX)
    # no automatic fuel transfer (the Citation template's): fuel moves between the wings only by
    # the X-FEED/TRANSFER lever (Dominie_systems.lua)
    a.set("acf/_m_fuel_xfer_start", 0.0)
    a.set("acf/_m_fuel_xfer_stop", 0.0)
    a.set("acf/_cgY", S.CG_Y)
    a.set("acf/_cgZ", S.CG_Z)
    a.set("acf/_cgZ_fwd", S.CG_Z_FWD)
    a.set("acf/_cgZ_aft", S.CG_Z_AFT)
    a.set("acf/_Jxx_unitmass", 9.0)     # EST radii of gyration, ft (pitch, yaw, roll)
    a.set("acf/_Jyy_unitmass", 7.6)
    a.set("acf/_Jzz_unitmass", 5.0)

    # two integral wing tanks (PN Pt I Ch 2)
    # plain tanks: the carrier marked its tanks as feeder / auxiliary, which left the port
    # engine with no feeder tank on its side
    for k in a.keys(r"acf/_tank_role/\d+$"):
        a.set(k, 0)
    for k in a.keys(r"acf/_tank_psi/\d+$"):
        a.set(k, 10.0)
    n_tanks = int(a.get("acf/_tank_rat/count"))
    tanks = [("Port wing", 0.5, (-8.0, -2.4, 23.3)), ("Starboard wing", 0.5, (8.0, -2.4, 23.3))]
    for t in range(n_tanks):
        name, rat, xyz = tanks[t] if t < len(tanks) else ("unused", 0.0, (0.0, 0.0, 0.0))
        a.set("acf/_tank_rat/%d" % t, rat)
        if "acf/_tank_name/%d" % t in a.p:
            a.set("acf/_tank_name/%d" % t, name)
        for k in range(3):
            for arr in ("_tank_xyz", "_tank_xyz_full"):
                key = "acf/%s/%d,%d" % (arr, t, k)
                if key in a.p:
                    a.set(key, xyz[k])

    # ------------------------------------------------------------ engines
    # X-Plane gave 3,403 lb on the brakes at 100 % with the limit set to the rated 3,000 lb
    # (flight test 2), so the limit is scaled to bring static thrust to the rating.
    thrust_set = S.THRUST * 3000.0 / 3403.0
    for e, sx in ((0, -1), (1, 1)):
        p = "_engn/%d/" % e
        a.set(p + "_type", "JET_1SPOOL")
        a.set(p + "_thrust_max_limit", thrust_set)
        a.set(p + "_part_x", sx * S.ENGINE_X)
        a.set(p + "_part_y", S.ENGINE_Y)
        a.set(p + "_part_z", S.NACELLE_Z0)
        a.set(p + "_part_the", 0.0)
        a.set(p + "_part_psi", 0.0)
        # the "propeller" is where X-Plane applies a jet's thrust and draws its exhaust effects:
        # the jet pipe's exit, thrust along the nacelle axis.  (Left at zero it put both at the
        # nose; before the carrier's values were reset it was the Citation's engine position.)
        b = "_blad/%d/" % e
        a.set(b + "_part_x", sx * S.ENGINE_X)
        a.set(b + "_part_y", S.ENGINE_Y)
        a.set(b + "_part_z", S.NACELLE_Z1)
        a.set(b + "_part_the", 0.0)
        a.set(b + "_part_specs_invis", 1)
    a.set("acf/_thrust_max_limit", thrust_set)
    a.set("acf/_bypass_ratio", 0.0)
    a.set("acf/_jet_SFC_takeoff", 1.00)     # EST: Viper 500-series ~1.0 lb/lb/h static
    a.set("acf/_jet_SFC_climb", 1.04)
    a.set("acf/_jet_SFC_locrz", 1.08)
    a.set("acf/_jet_SFC_hicrz", 1.12)
    a.set("acf/_jet_Mach_hicrz", 0.70)
    a.set("acf/_jet_N1_takeoff", 100.0)
    a.set("acf/_jet_N1_climb", S.RPM_MAX_CONT)
    a.set("acf/_jet_N1_hicrz", 93.0)
    a.set("acf/_jet_N1_locrz", 85.0)
    # X-Plane fails the engine above these; its own exhaust temperature is not a Viper JPT
    # (the gauges show a modelled JPT), so keep its failure point out of the way
    a.set("acf/_max_EGT", 1200.0)
    a.set("acf/_max_ITT", 1200.0)
    a.set("acf/_max_oilT", S.OIL_T_MAX)
    a.set("acf/_rev_thrust_EQ", 0)
    a.set("acf/_reverser_area", 0.0)
    a.set("acf/_starter_is_air_driven", 0)   # electric starter-generators
    # Flight > AI Flies Your Aircraft (the user): X-Plane offers it only with this set, as on
    # Laminar's Citation X, 737 and King Air.  The AI works X-Plane's own controls (stick,
    # throttles, flap, gear), which the systems script reads like the hardware's.
    a.set("acf/_ai_can_fly", 1)
    # ground idle fuel: the carrier's low-idle factor of 0.5 gave a 32 % idle that would not
    # sustain itself; the Viper idles at 40-41 %.  EST, to be trimmed from the start-up trace.
    a.set("acf/_idle_rat/0", 1.0)
    a.set("acf/_idle_rat/1", 1.2)
    a.set("acf/_starter_torque_rat", 0.08)   # as Laminar's electric-start turbines; the carrier's
    a.set("acf/_starter_max_rpm_rat", 0.45)  # air-starter figure only reached 15 % RPM on battery
    a.set("acf/_fuel_intro_time_jet", 12.0)  # fuel is on from the start of the cycle (HP cock open)
    a.set("acf/_starter_engages_fuel", 1)    # the real starting cycle brings in fuel by itself
    # no electronic engine control: follow a non-FADEC single-spool jet for these settings
    a.set("acf/_fadec_parameter", 0)
    for n in range(3):
        a.set("acf/_fadec_target/%d" % n, 0.0)
        a.set("acf/_fadec_tla/%d" % n, 0.0)
    a.set("acf/_lock_n2", 0.0)
    for k in ("_starter_engages_igniter_arm", "_starter_engages_igniter_on", "_starter_engages_ignition"):
        a.set("acf/" + k, 1)
    a.set("acf/_fadec_prevents_overboost", 0)
    a.set("acf/_fadec_prevents_temp_ITT", 0)
    a.set("acf/_spool_time_compressor_jet", 2.5)
    a.set("acf/_has_APU_switch", 0)
    a.set("acf/_has_APU_generator", 0)
    a.set("acf/_has_APU_bleed_air", 0)

    # ------------------------------------------------------------ electrical
    # The carrier aircraft has three buses, three batteries and air starters; its electric
    # services (including the starter circuit) are spread over buses this aircraft never
    # powers.  Until the PE/PS busbars are modelled, put everything on one battery-fed bus.
    a.set("acf/_num_buses", 1)
    a.set("acf/_num_batteries", 1)
    # 4 x the 1000 W.h default (the user): one start no longer visibly pulls the volts down
    a.set("acf/_battery_watt_hr_max", 4000.0)
    a.set("acf/_buses_always_tied", 1)
    # battery, generator and APU feeds name a bus by index (0 = the first bus);
    # the per-service entries below are bit masks instead (1 = the first bus)
    for k in a.keys(r"acf/_bus_(bat|gen)_is_on/\d+$"):
        a.set(k, 0)
    a.set("acf/_bus_apu_is_on", 0)
    for svc in BUS_SERVICES:
        a.set("acf/_esys_bus_bit_add/rel_" + svc, 1)
    for e in (0, 1):
        a.set("acf/_esys_bus_bit_add/rel_startr%d" % e, 1)
        a.set("acf/_esys_bus_bit_add/rel_ignitr%d" % e, 1)
        a.set("acf/_esys_amperage/rel_ignitr%d" % e, 5.0)
        a.set("acf/_max_gen_amp_per_gen/%d" % e, 320.0)     # 9 kW at 28 V (PN Pt I Ch 1)
    a.set("acf/_max_gen_amp_per_gen/2", 0.0)

    # ------------------------------------------------------------ limits
    a.set("acf/_Vne_kts", S.VMO)
    a.set("acf/_Vno_kts", S.VMO)
    a.set("acf/_Mmo", S.MMO)
    a.set("acf/_Vfe1_kts", S.V_FLAP_TO)
    a.set("acf/_Vfem_kts", S.V_FLAP_LAND)
    a.set("acf/_Vle_kts", S.V_GEAR)
    a.set("acf/_Vs_kts", 105.0)             # EST, tune to PN Pt III Ch 2 fig 3
    a.set("acf/_Vso_kts", 85.0)
    a.set("acf/_Vmca_kts", 95.0)
    a.set("acf/_Gpos", 3.0)
    a.set("acf/_Gneg", 1.0)
    a.set("acf/_max_press_diff", 8.25)      # PN leading particulars
    a.set("acf/_max_atc_alt_ft", 41000.0)
    a.set("acf/_min_rwy_len", 4000.0)

    # ------------------------------------------------------------ controls
    a.set("acf/_ailn1_up", 18.0)
    a.set("acf/_ailn1_dn", 14.0)
    a.set("acf/_ailn1_cratR", 0.25)
    a.set("acf/_ailn1_cratT", 0.25)
    a.set("acf/_elev1_up", 30.0)            # EST; 22 and 25 both ran out before the landing-flap stall
    a.set("acf/_elev1_dn", 12.0)
    a.set("acf/_elev1_cratR", 0.38)
    a.set("acf/_elev1_cratT", 0.38)
    a.set("acf/_rudd1_lf", 25.0)
    a.set("acf/_rudd1_rt", 25.0)
    a.set("acf/_rudd1_cratR", 0.32)
    a.set("acf/_rudd1_cratT", 0.32)
    a.set("acf/_rudd2_lf", 0.0)
    a.set("acf/_rudd2_rt", 0.0)
    # fixed tailplane, manual elevator trim tab
    a.set("acf/_stab_trim_up", 0.0)
    a.set("acf/_stab_trim_dn", 0.0)
    a.set("acf/_using_new_v12_flying_stab_trim", 0)
    # flight test 1: at 0.35 the trim was at its nose-up stop from 130 kt with flap down, and
    # needed -0.77 of its range in the cruise.  EST, to bring both well inside the range.
    a.set("acf/_ptch_acft_up_trim_rat", 0.6)
    a.set("acf/_ptch_acft_dn_trim_rat", 0.6)
    a.set("acf/_trim_elev_elec_EQ", 0)
    a.set("acf/_takeoff_trim_11", 0.12)     # same elevator as the carrier's 0.2 at the old trim range
    # double-slotted flaps: UP / TAKE-OFF 15 / APPROACH 25 / LANDING 50
    a.set("acf/_flap_detents", len(S.FLAP_DETENTS) - 1)
    for n in range(int(a.get("acf/_flap1_dn/count"))):
        a.set("acf/_flap1_dn/%d" % n, S.FLAP_DETENTS[n] if n < len(S.FLAP_DETENTS) else 0.0)
        a.set("acf/_slat1_dn/%d" % n, 0.0)
    # The carrier's flap coefficients made landing flap far too clean: flight test 1 held level
    # flight at 116 kt on 81 % RPM, where the book descends the glide path on 80-83 % (PN Pt III
    # Ch 2 para 12), about 800 lb more drag.  Landing flap is a "moderate nose-down" change
    # (para 4(c)), which at -0.30 took more than the whole trim range.  Both EST.
    # Flight test 3: the gear alone gave +0.049 CD; the systems script now takes it down to
    # about 0.020, and the flap takes the difference so the landing configuration keeps the
    # drag that matched the book's approach power.  At -0.22 the trim was on its nose-up stop
    # at 106 kt and the landing-flap stall came at 90 kt on full back stick (book about 81).
    # Flight test 5: landing flap raised the maximum lift coefficient only from about 1.28 to
    # 1.41 (stalls about 104 and 97 kt at 1 g).  The book's 95 and 81 kt need about 1.59 and
    # 2.02, a rise of about 0.43, so the carrier's 0.33 flap lift is about three times too
    # small; a double-slotted flap gives a section lift increment of about 1.  EST.
    # Flight test 6 (cl 1.0, single-slotted type 1 from the carrier): the clean stall came
    # right (93 kt) but landing flap still stalled at 89 kt (book 81), with the stall angle
    # 3 deg earlier eating most of the extra lift; meanwhile the approach attitude fell to
    # +1.7 deg level at 116 kt and the flaps pitched strongly nose-up (trim -0.73 at flap 15,
    # against +0.24 without).  The Dominie's flaps are double-slotted: X-Plane type 3, as its
    # 737, MD-80 and 707 (cl 1.3-1.7, cm -0.3 to -0.66).  All three EST.
    a.set("acf/_flap1_type", 3)
    # test 7 (type 3, cl 0.9, cm -0.40): trims now in range (flap 15 -0.02, landing flap 0.23
    # at 116 kt, 0.45 at 106) but landing flap still stalls at 88 kt at 1 g (CLmax 1.71 against
    # clean 1.60; book 81 kt needs about 2.0).  More lift, and cm to hold the trims.  EST.
    # test 8 (cl 1.2, cm -0.48) stalled no lower (about 90 kt at 1 g): X-Plane brought the
    # stall angle down from 17.9 to 14.5 deg instead, and the approach attitude fell to +1.4.
    # Back to the test 7 values, which gave the best trims and attitude.
    a.set("acf/_flap1_cl", 0.9)
    a.set("acf/_flap1_cd", 0.23)
    a.set("acf/_flap1_cm", -0.40)
    a.set("acf/_flap1_cratR", 0.28)
    a.set("acf/_flap1_cratT", 0.28)
    a.set("acf/_flap_ext_time", 14.0)
    a.set("acf/_flap_ret_time", 14.0)
    a.set("acf/_slat_with_stall_EQ", 0)
    # airbrakes above and below the wing ahead of the flaps
    a.set("acf/_sbrk1_up_flit", 45.0)
    a.set("acf/_sbrk1_up_grnd", 45.0)
    a.set("acf/_sbrk_on_td_EQ", 0)
    a.set("acf/_speedbrake_ext_time", 3.0)
    a.set("acf/_speedbrake_ret_time", 3.0)
    for k in a.keys(r"_sbrk/\d+/_area$"):
        a.set(k, 0.0)

    # ------------------------------------------------------------ wings
    for i in a.keys(r"_wing/\d+/_semilen_SEG$"):
        clear_wing(a, int(i.split("/")[1]))
    ROOT, TIP = ROOT_AFL, TIP_AFL
    SYM = "NACA 0009 (symmetrical).afl"

    def wing_pt(x):
        return qc(S.wing_le_z(x), S.wing_chord(x), x, S.wing_y(x))

    half = S.SPAN / 2
    for side, sx in ((0, -1), (1, 1)):
        def mir(p):
            return (sx * p[0], p[1], p[2])
        # inner panel: flaps full span, airbrakes on the outer two elements
        set_wing(a, 0 + side, mir(wing_pt(S.WING_ROOT_X)), mir(wing_pt(S.WING_BREAK_X)),
                 S.wing_chord(S.WING_ROOT_X), S.wing_chord(S.WING_BREAK_X), 3, ROOT, ROOT,
                 incidence=2.0, washout=0.3, flags={"flap1": [0, 1, 2], "sbrk1": [1, 2]})
        # outer panel: flap on the first element, aileron on elements 2-6
        set_wing(a, 2 + side, mir(wing_pt(S.WING_BREAK_X)), mir(wing_pt(half)),
                 S.wing_chord(S.WING_BREAK_X), S.WING_TIP_CHORD, 7, ROOT, TIP,
                 incidence=1.7, washout=1.7, flags={"flap1": [0], "ailn1": [2, 3, 4, 5, 6]})
        # tailplane
        set_wing(a, 8 + side,
                 mir(qc(S.HSTAB_LE_Z0, S.HSTAB_ROOT_CHORD, 0.0, S.HSTAB_Y)),
                 mir(qc(S.HSTAB_LE_Z_TIP, S.HSTAB_TIP_CHORD, S.HSTAB_SEMISPAN, S.HSTAB_Y)),
                 S.HSTAB_ROOT_CHORD, S.HSTAB_TIP_CHORD, 6, SYM, SYM,
                 incidence=-1.0, flags={"elev1": [0, 1, 2, 3, 4, 5]})
        # engine pylon stub
        set_wing(a, 32 + side, mir((2.9, S.ENGINE_Y, 31.0)), mir((S.ENGINE_X - 1.2, S.ENGINE_Y, 31.0)),
                 6.5, 6.5, 2, SYM, SYM)
    # fin and rudder
    set_wing(a, 10,
             qc(S.FIN_ROOT_LE_Z, S.FIN_ROOT_CHORD, 0.0, S.FIN_ROOT_Y),
             qc(S.FIN_TIP_LE_Z, S.FIN_TIP_CHORD, 0.0, S.FIN_TIP_Y),
             S.FIN_ROOT_CHORD, S.FIN_TIP_CHORD, 6, SYM, SYM, flags={"rudd1": [0, 1, 2, 3, 4, 5]})

    # every wing slot names a section, the unused ones too (the reset left them empty)
    for k in a.keys(r"_(wing|blad)/\d+/_afl_file_\d$"):
        if not a.get(k):
            a.set(k, SYM)

    # ------------------------------------------------------------ bodies
    set_body(a, 0, (0.0, 0.0, 0.0), S.FUSELAGE, rad=4.0)
    for b, sx in ((21, -1), (22, 1)):
        set_body(a, b, (sx * S.ENGINE_X, S.ENGINE_Y, S.NACELLE_Z0), nacelle_stations(), rad=1.8)

    # ------------------------------------------------------------ undercarriage
    gears = [
        (0, 0.0, -2.6, S.NOSE_GEAR_Z, 2.85, S.NOSE_TYRE_R, 0.0, 95.0, 0.0, 0.0),
        (1, -S.TRACK / 2, -2.9, S.MAIN_GEAR_Z, 2.35, S.MAIN_TYRE_R, 0.0, 0.0, 0.0, 85.0),
        (2, S.TRACK / 2, -2.9, S.MAIN_GEAR_Z, 2.35, S.MAIN_TYRE_R, 0.0, 0.0, 0.0, -85.0),
    ]
    for g, x, y, z, leg, r, lonE, lonR, latE, latR in gears:
        p = "_gear/%d/" % g
        a.set(p + "_gear_x", x)
        a.set(p + "_gear_y", y)
        a.set(p + "_gear_z", z)
        a.set(p + "_leg_len", leg)
        a.set(p + "_tire_radius", r)
        a.set(p + "_tire_swidth", 0.22 if g == 0 else 0.27)
        a.set(p + "_lonE", lonE)
        a.set(p + "_lonR", lonR)
        a.set(p + "_latE", latE)
        a.set(p + "_latR", latR)
        a.set(p + "_axiE", 0.0)
        a.set(p + "_axiR", 0.0)
        a.set(p + "_cyc_time", 7.0)
        for k, v in zip(("_damp", "_strut_max_wgt_frc", "_strut_preload_frc"), STRUTS[g]):
            a.set(p + k, v)
        a.set(p + "_tire_psi", 74.0 if g == 0 else 96.0)   # PN leading particulars
    a.set("_gear/0/_steerdeg_lospeed", S.NOSE_STEER_DEG)
    a.set("_gear/0/_steerdeg_hispeed", 5.0)

    # landing lamps under the wings
    for n, sx in ((0, -1), (1, 1)):
        p = "_lite/%d/" % n
        a.set(p + "_v10_att_x_acf_prt_ref", sx * S.LANDING_LAMP_X)
        a.set(p + "_v10_att_y_acf_prt_ref", S.wing_y(S.LANDING_LAMP_X) - 0.2)
        a.set(p + "_v10_att_z_acf_prt_ref", S.wing_le_z(S.LANDING_LAMP_X) + 0.15)
        a.set(p + "_v10_att_psi_ref", 0.0)

    for k in range(3):
        a.set("acf/_pe_xyz/%d" % k, S.PILOT_EYE[k])

    # ------------------------------------------------------------ attached objects
    template = {k.split("/", 2)[2]: "0" for k in a.p if k.startswith("_obja/0/")}
    for k in ("_v10_att_body", "_v10_att_gear", "_v10_att_wing"):
        template[k] = "-1"                  # attached to the aircraft, not to a part
    a.delete(r"_obja/\d+/")
    for n, (fname, flags) in enumerate(objects):
        for k, v in template.items():
            a.p["_obja/%d/%s" % (n, k)] = v
        a.set("_obja/%d/_v10_att_file_stl" % n, fname)
        a.set("_obja/%d/_obj_flags" % n, flags)
        a.set("_obja/%d/_v10_is_internal" % n, 0)
        for k in ("x", "y", "z"):
            a.set("_obja/%d/_v10_att_%s_acf_prt_ref" % (n, k), 0.0)
    a.set("_obja/count", len(objects))

    # ------------------------------------------------------------ panel: none (3D cockpit object only)
    t = a.tail
    b2, e2 = t.index("PANEL_2D_BEGIN"), t.index("PANEL_2D_END")
    b3, e3 = t.index("PANEL_3D_BEGIN"), t.index("PANEL_3D_END")
    a.tail = t[:b2 + 1] + t[e2:b3 + 1] + t[e3:]

    a.write(out_path)
    return a
