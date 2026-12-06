#!/usr/bin/env python3
"""Fly the automatic test pilot through the whole card against a crude flight model.

    <venv>/bin/python tools/test_autopilot.py [--roll-bias 0.03] [--quiet]

This checks the test pilot for script errors, control loops that diverge, and card rows
that never finish.  The aircraft model is deliberately simple (point mass, stick-fixed
pitch, first-order roll), so it says nothing about the real numbers; X-Plane does that.
"""
import argparse
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from xlua_stub import XLua  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LUA = os.path.join(ROOT, "src", "lua")

G, KT, FT = 9.80665, 1.943844, 0.3048
S_WING = 32.8           # m^2
EMPTY_KG = 11000 / 2.20462
FLAPS = [0, 15, 25, 50]


def isa(h_ft):
    t = 288.15 - 0.0019812 * min(h_ft, 36089)
    delta = (t / 288.15) ** 5.2559
    if h_ft > 36089:
        delta *= math.exp(-(h_ft - 36089) / 20806)
    return t, delta, delta / (t / 288.15)


class Model:
    def __init__(self, x, roll_bias):
        self.x, self.roll_bias = x, roll_bias
        self.V, self.h, self.gam, self.th, self.q = 0.0, 0.0, 0.0, 0.0, 0.0
        self.phi, self.p, self.psi = 0.0, 0.0, 90.0
        self.lat, self.lon = 52.2107, 0.1860      # Cambridge (EGSC), runway 23 threshold
        self.n1 = [60.0, 60.0]
        self.flap, self.gear = 15.0, 1.0
        self.ground = True

    def step(self, dt):
        x = self.x
        fuel = x.arr("sim/flightmodel/weight/m_fuel")
        m = EMPTY_KG + fuel[0] + fuel[1] + x.get("sim/flightmodel/weight/m_fixed")
        W = m * G
        t_amb, delta, sigma = isa(self.h / FT)
        rho = 1.225 * sigma
        a = 20.05 * math.sqrt(t_amb)
        M = self.V / a
        qd = 0.5 * rho * self.V ** 2

        # configuration
        fr = x.get("sim/cockpit2/controls/flap_ratio") * 3
        i = min(int(fr), 2)
        goal = FLAPS[i] + (FLAPS[i + 1] - FLAPS[i]) * (fr - i)
        self.flap += max(-dt * 3.6, min(dt * 3.6, goal - self.flap))
        self.gear += max(-dt / 6, min(dt / 6, x.get("sim/cockpit2/controls/gear_handle_down") - self.gear))
        ff = self.flap / 50

        # engines: N1 follows the throttle demand the systems script sets
        thro = x.arr("sim/flightmodel/engine/ENGN_thro_use")
        n1, ffl = x.arr("sim/cockpit2/engine/indicators/N1_percent"), x.arr("sim/cockpit2/engine/indicators/fuel_flow_kg_sec")
        T = 0.0
        burning = x.arr("sim/flightmodel2/engines/engine_is_burning_fuel")
        mix = x.arr("sim/cockpit2/engine/actuators/mixture_ratio")
        for e in (0, 1):
            # crude start: the starter turns the engine while STARTER OPERATING is lit for it,
            # fuel lights it above 8 %, and it runs only while it has fuel
            crank = (x.get("hs125/lt/starter_operating") == 1 and x.get("hs125/sw/eng_start_sel") == e + 1
                     and self.n1[e] < 38)
            if mix[e] < 0.5:
                burning[e] = 0
            elif self.n1[e] > 8:
                burning[e] = 1
            if burning[e]:
                goal = 40.5 + 59.5 * max(0.0, min(1.0, thro[e]))
            else:
                goal = 22.0 if crank else 0.0
            if self.n1[e] < 38 and goal > self.n1[e]:
                # spool-up on the starter, as X-Plane's start traces: lit by 4 s, idle by ~22 s
                self.n1[e] = min(goal, self.n1[e] + 2.5 * dt)
            else:
                self.n1[e] += (goal - self.n1[e]) * min(1, dt / 2.5)
            n1[e] = self.n1[e]
            f = max(0.0, (self.n1[e] - 40) / 60) if burning[e] else 0.0
            T += (600 + 12750 * f ** 1.3) * sigma ** 0.8 * (1 - 0.3 * M)
            ffl[e] = ((0.056 + 0.33 * f ** 1.4) * delta ** 0.8 * min(1.0, (self.n1[e] / 40) ** 2)
                      if burning[e] else 0.0)
            fuel[e] = max(0.0, fuel[e] - ffl[e] * dt)

        # stick-fixed pitch: each elevator setting has a trim angle of attack
        de = max(-1, min(1, x.get("sim/joystick/yoke_pitch_ratio") + x.get("sim/cockpit2/controls/elevator_trim")))
        alpha = self.th - math.degrees(self.gam)      # theta in degrees, gamma in radians
        alpha_e = 1.0 - 2 * ff + 18 * de
        kq = max(0.05, min(6.0, qd / 5000))
        self.q += (4 * kq * (alpha_e - alpha) - 2.5 * math.sqrt(kq) * self.q) * dt
        a0 = -1.5 - 10 * ff
        clmax = 1.5 + 0.7 * ff
        a_stall = clmax / 0.085 + a0
        cl = 0.085 * (alpha - a0)
        if alpha > a_stall:
            cl = clmax - 0.05 * (alpha - a_stall)
        abrk = x.get("sim/cockpit2/controls/speedbrake_ratio")
        cd = 0.022 + 0.055 * cl ** 2 + 0.025 * self.gear + 0.06 * ff + 0.04 * max(0, abrk) + 10 * max(0, M - 0.72) ** 2
        L, D = cl * qd * S_WING, cd * qd * S_WING

        brake = x.get("sim/cockpit2/controls/parking_brake_ratio")
        if self.ground:
            self.gam = 0.0
            self.th = max(0.0, self.th + self.q * dt)
            if self.th == 0.0:
                self.q = max(0.0, self.q)
            acc = 0.0 if brake > 0.5 else (T - D - 0.02 * max(0, W - L)) / m
            self.V = max(0.0, self.V + acc * dt)
            yaw = x.get("sim/joystick/yoke_heading_ratio")
            r = yaw * 15 * min(1, self.V / 30)
            self.psi = (self.psi + r * dt) % 360
            self.p, self.phi = 0.0, 0.0
            if L > W * 1.02:
                self.ground = False
        else:
            n = L / W
            self.th += self.q * dt
            self.gam += (G / self.V) * (n * math.cos(math.radians(self.phi)) - math.cos(self.gam)) * dt
            self.V += ((T - D) / m - G * math.sin(self.gam)) * dt
            da = x.get("sim/joystick/yoke_roll_ratio") + x.get("sim/cockpit2/controls/aileron_trim") + self.roll_bias
            p_ss = 60 * da * math.sqrt(min(kq, 1.0))
            self.p += 5 * (p_ss - self.p) * dt
            self.phi += self.p * dt
            r = math.degrees(G * math.tan(math.radians(self.phi)) / max(self.V, 30))
            self.psi = (self.psi + r * dt) % 360
            if self.h <= 0 and self.gam < 0:
                raise SystemExit("FAIL: flew into the ground at %.0f kt" % (self.V * KT))
        self.h += self.V * math.sin(self.gam) * dt
        dn = self.V * dt * math.cos(math.radians(self.psi)) / 111120
        de_ = self.V * dt * math.sin(math.radians(self.psi)) / (111120 * math.cos(math.radians(self.lat)))
        self.lat += dn
        self.lon += de_

        h_ft = self.h / FT
        eas = self.V * math.sqrt(sigma)
        s = x.set
        s("sim/flightmodel/position/indicated_airspeed", eas * KT)
        s("sim/flightmodel/misc/machno", M)
        s("sim/flightmodel2/position/pressure_altitude", h_ft)
        s("sim/cockpit2/gauges/indicators/altitude_ft_pilot", h_ft)
        s("sim/flightmodel/position/y_agl", self.h)
        s("sim/flightmodel/position/vh_ind_fpm", self.V * math.sin(self.gam) * 196.85)
        s("sim/cockpit2/gauges/indicators/vvi_fpm_pilot", self.V * math.sin(self.gam) * 196.85)
        s("sim/flightmodel/position/true_airspeed", self.V)
        s("sim/flightmodel/position/groundspeed", self.V)
        s("sim/flightmodel/position/theta", self.th)
        s("sim/flightmodel/position/phi", self.phi)
        s("sim/flightmodel/position/psi", self.psi)
        s("sim/flightmodel/position/alpha", self.th - math.degrees(self.gam))
        s("sim/flightmodel/position/P", self.p)
        s("sim/flightmodel/position/Q", self.q)
        s("sim/flightmodel/position/R", r)
        s("sim/flightmodel/position/latitude", self.lat)
        s("sim/flightmodel/position/longitude", self.lon)
        s("sim/flightmodel/failures/onground_any", 1 if self.ground else 0)
        s("sim/cockpit2/annunciators/stall_warning", 1 if (self.th - math.degrees(self.gam)) > a_stall - 2 else 0)
        s("sim/flightmodel/weight/m_total", m)
        s("sim/flightmodel/weight/m_fuel_total", fuel[0] + fuel[1])
        s("sim/cockpit2/temperature/outside_air_temp_degc", t_amb - 273.15)
        x.arr("sim/flightmodel2/wing/flap1_deg")[0] = self.flap
        x.arr("sim/flightmodel2/gear/deploy_ratio")[1] = self.gear
        # the model above works with gamma in radians; keep theta/alpha in degrees
        return M

    @property
    def alpha(self):
        return self.th - math.degrees(self.gam)


class ILS:
    """A localiser and glide path for the departure runway: course along the take-off heading,
    localiser 2,000 m and glide-path aerial 300 m beyond the start point, 3 degrees.  Deviations
    follow X-Plane's, as found on the auto-pilot test card: positive hdef when left of the course
    (fly right), negative vdef when below the glide path (fly up)."""

    def __init__(self, x, m, reverse=None):
        self.x, self.m, self.k_loc, self.k_gs = x, m, -1 if reverse == "loc" else 1, -1 if reverse == "gs" else 1
        self.lat0, self.lon0, self.crs = m.lat, m.lon, m.psi

    def _ne(self, lat, lon):
        return ((lat - self.lat0) * 111120, (lon - self.lon0) * 111120 * math.cos(math.radians(self.lat0)))

    def update(self):
        x, m = self.x, self.m
        n, e = self._ne(m.lat, m.lon)
        c = math.radians(self.crs)
        along = n * math.cos(c) + e * math.sin(c)          # metres along the course from the start
        right = -n * math.sin(c) + e * math.cos(c)         # metres right of the centreline
        d_loc = 2000 - along
        d_gs = 300 - along
        loc_ang = math.degrees(math.atan2(-right, max(d_loc, 1)))
        live = d_loc > 0 and d_loc < 46000 and abs(loc_ang) < 35
        x.set("sim/cockpit2/radios/indicators/nav1_display_vertical", 1 if live else 0)
        x.set("sim/cockpit2/radios/indicators/nav1_hdef_dots_pilot", max(-2.5, min(2.5, self.k_loc * loc_ang / 1.0)) if live else 0)
        el = math.degrees(math.atan2(m.h, max(d_gs, 1)))
        gs_live = live and 0 < d_gs < 28000 and abs(loc_ang) < 10
        x.set("sim/cockpit2/radios/indicators/nav1_display_horizontal", 1 if gs_live else 0)
        x.set("sim/cockpit2/radios/indicators/nav1_vdef_dots_pilot", max(-2.5, min(2.5, self.k_gs * (el - 3.0) / 0.28)) if gs_live else 0)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--roll-bias", type=float, default=0.02, help="built-in aileron out of trim")
    ap.add_argument("--quiet", action="store_true")
    ap.add_argument("--dt", type=float, default=0.1)
    ap.add_argument("--cold", action="store_true", help="engines shut down: the test pilot starts them")
    ap.add_argument("--ap", action="store_true", help="fly the auto-pilot card, with a synthetic ILS")
    ap.add_argument("--short", action="store_true", help="fly the short (low-level) main card")
    ap.add_argument("--lat", action="store_true", help="fly the lateral stability card")
    ap.add_argument("--zr", action="store_true", help="fly the zero reader card, with a synthetic ILS")
    ap.add_argument("--reverse", choices=("loc", "gs"), help="reverse one ILS signal, to check the robot abandons")
    args = ap.parse_args()

    x = XLua(quiet=True)
    for d in ("Dominie_autopilot", "Dominie_flight_test", "Dominie_instruments", "Dominie_panel", "Dominie_radio", "Dominie_systems", "Dominie_test_pilot", "Dominie_zero_reader"):
        x.load(os.path.join(LUA, d, d + ".lua"))
    model = Model(x, args.roll_bias)
    burning = x.arr("sim/flightmodel2/engines/engine_is_burning_fuel")
    x.arr("sim/cockpit2/electrical/bus_volts")[0] = 28      # the stub has no electrical model
    if args.cold:
        # cold and dark: every switch off, engines stopped
        model.n1 = [0.0, 0.0]
        x.call("flight_start")
    else:
        # engines already running, as after a normal start
        x.set("sim/operation/prefs/startup_running", 1)
        x.arr("sim/cockpit2/engine/indicators/N1_percent")[0] = 60
        x.arr("sim/cockpit2/engine/indicators/N1_percent")[1] = 60
        burning[0] = burning[1] = 1
        mix = x.arr("sim/cockpit2/engine/actuators/mixture_ratio")
        mix[0] = mix[1] = 1
        x.call("flight_start")
        for k in ("battery", "lp_cock1", "lp_cock2", "lp_pump1", "lp_pump2", "hp_cock1", "hp_cock2", "gen1", "gen2"):
            x.set("hs125/sw/" + k, 1)

    model.step(args.dt)
    ils = ILS(x, model, args.reverse) if (args.ap or args.zr) else None
    x.once("hs125/test/auto_start_ap" if args.ap else ("hs125/test/auto_start_zr" if args.zr else
           ("hs125/test/auto_start_lat" if args.lat else
            ("hs125/test/auto_start_short" if args.short else "hs125/test/auto_start"))))

    # the model writes gamma into theta/alpha consistently only if gamma is radians: patch
    t, last_row, row_t = 0.0, None, 0.0
    worst = {"bank": 0.0}
    while t < 4 * 3600:
        model.step(args.dt)
        x.set("sim/flightmodel/position/mag_psi", model.psi)
        x.set("sim/flightmodel/forces/g_nrml", 1.0 + math.radians(model.q) * model.V / G)
        if ils:
            ils.update()
        x.step(args.dt)
        t += args.dt
        row = x.get("hs125/auto/phase")
        if row != last_row:
            last_row, row_t = row, t
        if not model.ground:
            worst["bank"] = max(worst["bank"], abs(model.phi))
        if t - row_t > 1500:
            print("FAIL: stuck in row %d for 25 minutes" % row)
            break
        if any("ready to hand back" in ln for ln in x.log[-3:]):
            break
        if row == 0 and t > 5:
            print("FAIL: test pilot disengaged")
            break

    for ln in x.log:
        if ln.startswith("HS125 auto") and (not args.quiet or "point" in ln or "rollcheck" in ln or "upset" in ln):
            print(ln)
    print("flight time %.0f min, max bank %.0f deg, final alt %.0f ft, ias %.0f kt" % (
        t / 60, worst["bank"], model.h / FT, x.get("sim/flightmodel/position/indicated_airspeed")))
    ok = any("ready to hand back" in ln for ln in x.log)
    print("ok" if ok else "FAIL")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
