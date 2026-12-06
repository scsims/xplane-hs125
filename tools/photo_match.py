"""Match the model to a photograph: recover the photo's camera from a few marked points, render
the cockpit from that camera and overlay it on the photo, so every misplaced edge shows in one
image.

    .venv/bin/python tools/photo_match.py points                 list the named model points
    .venv/bin/python tools/photo_match.py markpage               write .cache/match/mark_points.html
    .venv/bin/python tools/photo_match.py solve  <photo stem>    fit the camera, print residuals
    .venv/bin/python tools/photo_match.py render <photo stem> [--width 900] [--k1]
                                                                 Blender render + overlay PNG

Marks live in reference/photomatch/<stem>.json:
    {"photo": "reference/hs125_dominie_cockpit.jpg",
     "points": {"main_LL": [140, 470], ...},          pixel x, y of named model points
     "centreline": true,                            optional: camera held on x = 0
     "notes": "..."}
Mark them with the page from `markpage` (open it in a browser, load the photo, pick a point name,
click the photo; Copy JSON) or by hand from a gridded copy.
Use at least six points, spread over the picture and not all on one plane.  Only mark
structure that the model and the photograph share; the later Dominie panels differ from PN
Part V.

The camera is a pinhole with one radial distortion term (k1), principal point at the centre.
`render` undistorts the photograph, renders the OBJ with Blender from the fitted camera
(tools/preview.py, PREVIEW_CAM) and writes .cache/match/<stem>.png:
  - the photo and the render blended;
  - the render's edges in magenta;
  - the marks in green, with their reprojections as red crosses and the error lines between.
"""
import json
import math
import os
import subprocess
import sys

import numpy as np

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
sys.path.insert(0, os.path.join(ROOT, "src"))
FT = 0.3048
MARKS = os.path.join(ROOT, "reference", "photomatch")
K1 = "--k1" in sys.argv
CENTRE = "--centre" in sys.argv            # hold the camera on the centreline (or "centreline": true in the marks)
OUT = os.path.join(ROOT, ".cache", "match")
OBJ = os.path.join(ROOT, "build", "HS125 Dominie T1", "objects", "cockpit.obj")


def model_points():
    """Named points (feet, X-Plane axes) that can be found in the photographs."""
    from dominie import cockpit as C
    P = {}
    for s, x in (("L", -1), ("R", 1)):
        P["main_lower_" + s] = C.MAIN.p(2.6 * x, 0.1)              # instrument panel's outer lower corner
        P["main_upper_" + s] = C.MAIN.p(2.6 * x, 1.95)
        P["glare_lamp_" + s] = (2.38 * x, C.lip_y(2.38 * x) + C.PANEL_DY - 0.01, 7.29)
        P["yoke_hub_" + s] = (1.15 * x, C.YOKE_HUB_Y, C.YOKE_Z + 0.1)
        P["ped_top_" + s] = C.PED.p(0.42 * x, 1.0)                  # top corners of the radio face
        P["ped_shelf_" + s] = C.PED.p(0.42 * x, C.ped_b(0.0))       # front of the quadrant arc
        P["console_fwd_" + s] = (2.3 * x, C.CONSOLE_Y, 8.2)          # side console shelf, inboard edge
        P["console_aft_" + s] = (2.3 * x, C.CONSOLE_Y, 9.6)
    P["centre_post_base"] = (0.0, C.lip_y(0.0) + C.PANEL_DY + 0.25, 6.6)
    P["ped_aft_bottom"] = C.PED.p(0.0, -1.0)
    for dl in C.DIALS:
        P["dial_" + dl["id"]] = C.loc(dl["fr"], dl["b"]).p(dl["a"], dl["b"])
    for hid, a, b, _r, _w in C.HORIZONS:
        P["dial_" + hid] = C.MAIN.p(a, b)
    for cid, a, b, _r, _d in C.COMPASSES:
        P["dial_" + cid] = C.MAIN.p(a, b)
    return {k: tuple(float(v) for v in p) for k, p in P.items()}


def rodrigues(r):
    th = np.linalg.norm(r)
    if th < 1e-12:
        return np.eye(3)
    k = r / th
    K = np.array([[0, -k[2], k[1]], [k[2], 0, -k[0]], [-k[1], k[0], 0]])
    return np.eye(3) + math.sin(th) * K + (1 - math.cos(th)) * K @ K


def project(params, X, size):
    """X (n, 3) feet -> pixels.  params: rotvec(3), camera centre (3, ft), f (px), k1."""
    R, C, f, k1 = rodrigues(params[:3]), params[3:6], params[6], params[7]
    Xc = (X - C) @ R.T
    x, y = Xc[:, 0] / Xc[:, 2], Xc[:, 1] / Xc[:, 2]
    r2 = x * x + y * y
    d = 1 + k1 * r2
    return np.stack([size[0] / 2 + f * x * d, size[1] / 2 + f * y * d], 1), Xc[:, 2]


def load(stem):
    with open(os.path.join(MARKS, stem + ".json")) as f:
        m = json.load(f)
    from PIL import Image
    size = Image.open(os.path.join(ROOT, m["photo"])).size
    return m, size


def solve(stem, quiet=False):
    from scipy.optimize import least_squares
    m, size = load(stem)
    P = model_points()
    names = [n for n in m["points"] if n in P]
    X = np.array([P[n] for n in names])
    u = np.array([m["points"][n] for n in names], float)
    best = None
    # camera looking forward (-z), image y down: rows of R are the camera axes in world
    r0 = np.array([math.pi, 0.0, 0.0])
    for cz in (9.0, 10.0, 11.0, 12.5):
        for cy in (0.0, 1.0, 2.0):
            for f in (0.5, 0.8, 1.2):
                p0 = np.concatenate([r0, [0.0, cy, cz], [f * size[0]], [0.0]])

                def res(p):
                    q, z = project(p, X, size)
                    return np.concatenate([(q - u).ravel(), 50 * np.minimum(z - 0.5, 0)])
                kb = 0.3 if K1 else 1e-9                # k1 only with --k1: a wide rectilinear lens has little
                xb = 0.1 if (CENTRE or m.get("centreline")) else 5   # a photo from the centreline: x held near 0
                sol = least_squares(res, p0, bounds=([-10] * 3 + [-xb, -5, 5, 50, -kb], [10] * 3 + [xb, 5, 20, 20000, kb]))
                if best is None or sol.cost < best.cost:
                    best = sol
    p = best.x
    q, _ = project(p, X, size)
    err = np.linalg.norm(q - u, axis=1)
    if not quiet:
        R = rodrigues(p[:3])
        fwd = R[2]
        print("camera at x %.2f y %.2f z %.2f ft, looking (%.2f %.2f %.2f), f %.0f px (%.0f deg wide), k1 %.3f"
              % (p[3], p[4], p[5], *fwd, p[6], 2 * math.degrees(math.atan(size[0] / 2 / p[6])), p[7]))
        print("rms %.1f px over %d points" % (math.sqrt((err ** 2).mean()), len(names)))
        for n, e in sorted(zip(names, err), key=lambda t: -t[1]):
            print("  %-22s %6.1f px" % (n, e))
    return p, size, m, names, X, u


def undistort(img, p):
    """Resample the photograph to a pure pinhole with the same f, removing k1."""
    from PIL import Image
    w, h = img.size
    f, k1 = p[6], p[7]
    ys, xs = np.mgrid[0:h, 0:w].astype(np.float64)
    x, y = (xs - w / 2) / f, (ys - h / 2) / f
    d = 1 + k1 * (x * x + y * y)
    sx, sy = np.clip(w / 2 + f * x * d, 0, w - 1).astype(int), np.clip(h / 2 + f * y * d, 0, h - 1).astype(int)
    a = np.asarray(img.convert("RGB"))
    return Image.fromarray(a[sy, sx])


def render(stem, width):
    from PIL import Image, ImageDraw, ImageFilter, ImageChops
    p, size, m, names, X, u = solve(stem)
    os.makedirs(OUT, exist_ok=True)
    s = width / size[0]
    w, h = width, int(round(size[1] * s))
    R, C = rodrigues(p[:3]), p[3:6]
    conv = lambda v: [v[0], -v[2], v[1]]                    # X-Plane -> Blender
    cam = {"loc": [c * FT for c in conv(C)],
           # Blender camera axes in world: x = cv x, y = -cv y, z = -cv z
           "cols": [conv(R[0]), conv(-R[1]), conv(-R[2])],
           "lens": 36.0 * p[6] / size[0], "w": w, "h": h}
    cam_path = os.path.join(OUT, stem + "_cam.json")
    with open(cam_path, "w") as f:
        json.dump(cam, f)
    rpath = os.path.join(OUT, stem + "_render.png")
    env = dict(os.environ, PREVIEW_CAM=cam_path)
    subprocess.run(["blender", "-b", "-P", os.path.join(ROOT, "tools", "preview.py"), "--", OBJ, rpath, "iso", str(w)],
                   env=env, check=True, capture_output=True)
    photo = undistort(Image.open(os.path.join(ROOT, m["photo"])), p).resize((w, h), Image.LANCZOS)
    rend = Image.open(rpath).convert("RGB").resize((w, h))
    out = Image.blend(photo, rend, 0.45)
    edges = rend.convert("L").filter(ImageFilter.FIND_EDGES).point(lambda v: 255 if v > 40 else 0)
    out.paste(Image.new("RGB", (w, h), (255, 0, 255)), (0, 0), edges)
    d = ImageDraw.Draw(out)
    q, _ = project(np.concatenate([p[:7], [0.0]]), X, size)     # on the undistorted photo
    pu = project(p, X, size)[0]
    # the marks, moved onto the undistorted photo: undistorted position of each mark ~ q + (u - pu)
    for n, a, b in zip(names, q, q + (u - pu)):
        a, b = a * s, b * s
        d.ellipse([b[0] - 4, b[1] - 4, b[0] + 4, b[1] + 4], outline=(0, 255, 0), width=2)
        d.line([a[0] - 5, a[1], a[0] + 5, a[1]], fill=(255, 0, 0), width=2)
        d.line([a[0], a[1] - 5, a[0], a[1] + 5], fill=(255, 0, 0), width=2)
        d.line([tuple(a), tuple(b)], fill=(255, 255, 0), width=1)
    path = os.path.join(OUT, stem + ".png")
    out.save(path)
    print(path, w, "x", h)


PAGE = """<!doctype html><html><head><meta charset="utf-8"><title>Mark points</title>
<style>body{font:14px sans-serif;margin:12px;background:#222;color:#eee}#wrap{position:relative;display:inline-block}
canvas{max-width:100%;cursor:crosshair}select,button,input{font-size:14px;margin:4px}
textarea{width:100%;height:140px;background:#111;color:#cfc}</style></head><body>
<p>1. Load a photo from reference/. 2. Pick a point. 3. Click it on the photo (click again to move it).
4. Copy the JSON into reference/photomatch/&lt;photo name&gt;.json.  Mark six or more points, spread out,
only on structure you are sure of.</p>
<input type="file" id="file" accept="image/*"> <select id="name"></select>
<button id="undo">Remove point</button> <button id="copy">Copy JSON</button><br>
<canvas id="c"></canvas><textarea id="out"></textarea>
<script>
const NAMES = __NAMES__;
const sel = document.getElementById('name'), cv = document.getElementById('c'), ctx = cv.getContext('2d');
NAMES.forEach(n => { const o = document.createElement('option'); o.textContent = n; sel.appendChild(o); });
let img = null, photo = '', pts = {};
function draw() { if (!img) return; ctx.drawImage(img, 0, 0);
  for (const [n, [x, y]] of Object.entries(pts)) { ctx.strokeStyle = '#0f0'; ctx.lineWidth = 2;
    ctx.beginPath(); ctx.arc(x, y, 6, 0, 7); ctx.stroke(); ctx.fillStyle = '#ff0'; ctx.font = '13px sans-serif'; ctx.fillText(n, x + 8, y - 8); }
  document.getElementById('out').value = JSON.stringify({photo: 'reference/' + photo, points: pts}, null, 1); }
document.getElementById('file').onchange = e => { const f = e.target.files[0]; photo = f.name;
  const r = new FileReader(); r.onload = () => { img = new Image(); img.onload = () => { cv.width = img.width; cv.height = img.height; draw(); }; img.src = r.result; }; r.readAsDataURL(f); };
cv.onclick = e => { const b = cv.getBoundingClientRect(), k = cv.width / b.width;
  pts[sel.value] = [Math.round((e.clientX - b.left) * k), Math.round((e.clientY - b.top) * k)];
  if (sel.selectedIndex < NAMES.length - 1) sel.selectedIndex++; draw(); };
document.getElementById('undo').onclick = () => { delete pts[sel.value]; draw(); };
document.getElementById('copy').onclick = () => { const t = document.getElementById('out'); t.select(); navigator.clipboard.writeText(t.value); };
</script></body></html>"""


if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "markpage":
        os.makedirs(OUT, exist_ok=True)
        path = os.path.join(OUT, "mark_points.html")
        with open(path, "w") as f:
            f.write(PAGE.replace("__NAMES__", json.dumps(list(model_points()))))
        print(path)
    if cmd == "points":
        for k, v in model_points().items():
            print("%-22s %7.3f %7.3f %7.3f" % (k, *v))
    elif cmd == "solve":
        solve(sys.argv[2])
    elif cmd == "render":
        wd = int(sys.argv[sys.argv.index("--width") + 1]) if "--width" in sys.argv else 900
        render(sys.argv[2], wd)
