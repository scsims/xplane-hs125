"""The wing sections: our own analytic aerofoil model, written as X-Plane .afl files to the
aircraft's airfoils/ folder.

X-Plane reads a section as tables of lift, drag and pitching moment against angle of attack.
They are generated here from a dozen parameters, region by region:

- **Attached flow** (to the stall angle): lift linear in alpha from CL0 with slope A, rounding
  off towards the stall as K * (alpha - A1)^2; drag CD0 + CDK * alpha^2; moment CM0 + CMA * alpha (CMAN below zero).
- **The stall** (over DW degrees): lift falls smoothly to the plateau value CLP.
- **Post-stall** (to 45 deg): lift rises linearly from the plateau to the flat plate's at 45;
  drag (from the stall) and moment (from the plateau) blend linearly into the flat plate's.
- **Flat plate** (beyond 45 deg, and all reversed flow): lift CPS * sin 2a, drag
  CD90 * |sin a|^Q, and the moment of the normal force at mid-chord (-0.25 * normal force).

The parameters were set so that the stall falls where flight test 4 put it.  At the first
setting, a clean 1 g stall came at 89 kt IAS and AoA 19, where the book's clean stall is about
95 kt (PN Pt III Ch 2 fig 3), so maximum lift was taken down about 6 % (Cl max 1.41 root,
1.46 tip).  The flight tests in docs/flight-test-1.md were flown on these sections.
"""
import math

# per section; alpha in degrees
SECTIONS = {
    "Dominie Root.afl": dict(
        thickness=0.12, mach_crit=0.83,
        A=0.100, CL0=0.150, A1P=8.6, KP=0.0061, A1N=-10.4, KN=0.0077,
        ASP=16.0, ASN=-16.0, DW=4.0, CLPP=1.046, CLPN=-0.82, CPS=1.142,
        CD0=0.0060, CDK=4.2e-5, CD90=1.28, Q=0.94, CM0=-0.0105, CMA=-0.00288, CMAN=-0.00204),
    "Dominie Tip.afl": dict(
        thickness=0.085, mach_crit=0.87,
        A=0.102, CL0=0.149, A1P=8.9, KP=0.0063, A1N=-10.8, KN=0.0084,
        ASP=16.0, ASN=-16.0, DW=4.0, CLPP=1.127, CLPN=-0.91, CPS=1.170,
        CD0=0.0058, CDK=4.4e-5, CD90=1.28, Q=0.96, CM0=-0.0087, CMA=-0.00216, CMAN=-0.00188),
}


def _plate(a, p):
    """Flat plate: (cl, cd, cm); moment from the normal force at mid-chord."""
    r = math.radians(a)
    cl = p["CPS"] * math.sin(2 * r)
    cd = max(p["CD90"] * abs(math.sin(r)) ** p["Q"], p["CD0"] * 5)
    return cl, cd, -0.25 * (cl * math.cos(r) + cd * math.sin(r))


def coefficients(a, p):
    """(cl, cd, cm) at alpha a (degrees, -180..180)."""
    # attached flow
    cl_att = p["CL0"] + p["A"] * a
    if a > p["A1P"]:
        cl_att -= p["KP"] * (a - p["A1P"]) ** 2
    if a < p["A1N"]:
        cl_att += p["KN"] * (a - p["A1N"]) ** 2
    cd_att = p["CD0"] + p["CDK"] * a * a
    cm_att = p["CM0"] + (p["CMA"] if a > 0 else p["CMAN"]) * a
    if p["ASN"] <= a <= p["ASP"]:
        return cl_att, cd_att, cm_att
    pos = a > 0
    a_s = p["ASP"] if pos else p["ASN"]
    s = 1 if pos else -1
    x = abs(a - a_s)                        # degrees past the stall
    span = 45.0 - abs(a_s)
    if abs(a) > 45.0:
        return _plate(a, p)
    # the stall break, then the post-stall plateau rising to the plate at 45 deg
    clp = p["CLPP"] if pos else p["CLPN"]
    plate_cl, plate_cd, plate_cm = _plate(s * 45.0, p)
    g = x / span                            # 0 at the stall, 1 at 45 deg
    if x < p["DW"]:
        # the fall from the attached curve to the plateau, slow at first
        w = (x / p["DW"]) ** 2
        cl = cl_att * (1 - w) + clp * w
        cm = cm_att
    else:
        h = (x - p["DW"]) / (span - p["DW"])
        cl = clp + (plate_cl - clp) * h
        a_d = a_s + s * p["DW"]
        cm_d = p["CM0"] + (p["CMA"] if pos else p["CMAN"]) * a_d
        cm = cm_d + (plate_cm - cm_d) * h
    # drag blends into the plate's from the stall to 45 deg
    _, cd_pl, _ = _plate(a, p)
    cd = cd_att * (1 - g) + cd_pl * g
    return cl, cd, cm


def alphas():
    """The table's rows: 1 deg steps, 0.1 deg from -20 to +20 (as X-Plane's own files)."""
    out = [float(a) for a in range(-180, -20)]
    out += [round(-20 + 0.1 * i, 1) for i in range(401)]
    out += [float(a) for a in range(21, 181)]
    return out


# the section outline X-Plane draws in its airfoil viewer (a plain 12 % shape)
_OUTLINE = [(-0.25, 0.0), (-0.22, 0.2), (-0.15, 0.4), (0.0, 0.5), (0.2, 0.5), (0.75, 0.0),
            (0.75, 0.0), (0.75, 0.0), (0.75, 0.0), (0.2, -0.5), (0.0, -0.5), (-0.15, -0.4),
            (-0.22, -0.2), (-0.25, 0.0)]


def write(name, path):
    """Write one section's .afl.  Returns its peak Cl (0..25 deg), for the build log."""
    p = SECTIONS[name]
    rows, peak = [], 0.0
    for a in alphas():
        cl, cd, cm = coefficients(a, p)
        if 0 <= a <= 25:
            peak = max(peak, cl)
        rows.append("%6.1f %8.5f %8.5f %8.5f" % (a, cl, cd, cm))
    # header: format, version, device code, thickness, critical Mach, outline, one Reynolds
    # number, then the design-parameter line Airfoil Maker shows (ours: slope, Cl0, stall angles,
    # Cl max, Cd min, Cm0; X-Plane flies the table)
    params = [3.0, p["A"], p["CL0"], p["ASN"], p["ASP"], 10.0, peak, abs(p["CLPN"]), 0.0, 2.1, 0.4,
              p["CD0"], p["CL0"], 0.01, 2.2, 0.0, 0.0, 0.0, 0.0, -2.0, 15.0,
              abs(p["CMA"]) * 10, p["CM0"], p["CM0"] * 5, p["CM0"] * 6]
    head = ["I", "1110 Version", "1234 device type code", "%.6f" % p["thickness"], "%.6f" % p["mach_crit"]]
    head += ["%8.5f %8.5f" % xy for xy in _OUTLINE]
    head += ["1", " ".join("%.5f" % v for v in params), "alpha cl cd cm:"]
    with open(path, "w", newline="") as f:
        f.write("\n".join(head + rows) + "\n")
    return peak
