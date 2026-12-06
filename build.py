#!/usr/bin/env python3
"""Build the Dominie T.1 aircraft folder for X-Plane 12.

    python3 build.py [--xplane "<X-Plane 12 folder>"] [--install]

Output goes to build/HS125 Dominie T1/.  With --install it is also copied into
<X-Plane>/Aircraft/HS125 Dominie T1/.
"""
import argparse
import os
import shutil
import subprocess
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(ROOT, "src"))

from dominie import rainglass, acf, airfoil, exterior, cockpit, cabin, kneecards  # noqa: E402

XP_DEFAULT = "/mnt/c/Program Files (x86)/Steam/steamapps/common/X-Plane 12"
NAME = "HS125 Dominie T1"
ACF = "Dominie_T1"
# carrier file for default keys and the XLua plugin binaries (both ship with X-Plane)
BASE = "Aircraft/Laminar Research/Cessna Citation X"




def cockpit_outside(src, dst):
    """cockpit.obj rewritten for outside views: everything inside an ANIM_hide on
    view_is_external = 0, its manipulators and LIGHT_PARAMs left out."""
    head, body = [], []
    for ln in open(src):
        w = ln.split(None, 1)
        key = w[0] if w else ""
        if key.startswith("ATTR_manip") or key == "LIGHT_PARAM":
            continue
        (body if body or key in ("TRIS", "ANIM_begin") or key.startswith("ATTR_") else head).append(ln)
    # it casts no shadows: parts an inch or two inside the skin (bulkhead edges, consoles)
    # shadowed the sunlit skin through X-Plane's shadow-map bias (marks on the paint, the user)
    k = max(i for i, ln in enumerate(head) if ln.startswith(("TEXTURE", "GLOBAL", "NORMAL"))) + 1
    head.insert(k, "GLOBAL_no_shadow\n")
    with open(dst, "w") as f:
        f.writelines(head)
        f.write("ANIM_begin\n\tANIM_hide -1 0.5 sim/graphics/view/view_is_external\n")
        f.writelines(body)
        f.write("ANIM_end\n")

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--xplane", default=os.environ.get("XPLANE_ROOT", XP_DEFAULT))
    ap.add_argument("--install", action="store_true")
    args = ap.parse_args()

    out = os.path.join(ROOT, "build", NAME)
    if os.path.isdir(out):
        shutil.rmtree(out)
    os.makedirs(os.path.join(out, "objects"))

    base = os.path.join(args.xplane, BASE)
    v, t = exterior.build(os.path.join(out, "objects", "exterior.obj"),
                          os.path.join(out, "objects", "exterior.png"), "exterior.png")
    print("exterior: %d verts, %d tris" % (v, t))
    print("ao:       exterior %s" % ("applied" if exterior.AO_APPLIED else
                                            "left out (stale or missing: run blender -b -P tools/bake_exterior_ao.py)"))
    print("liveries: %s" % ", ".join(exterior.build_liveries(out)))
    print("icons:    %s" % icons(out))
    # The cockpit is attached like any other object but flagged as the interactive cockpit
    # (same flags as Laminar's Citation X); X-Plane 12 ignored the old <acf>_cockpit.obj name.
    v, t = cockpit.build(os.path.join(out, "objects", "cockpit.obj"), os.path.join(out, "objects"),
                         "cockpit.png", "cockpit_LIT.png")
    print("cockpit:  %d verts, %d tris" % (v, t))
    # the main cabin and vestibule, and its windows' glass (blended)
    v, t = cabin.build(os.path.join(out, "objects", "cabin.obj"), os.path.join(out, "objects"), "cabin.png")
    print("cabin:    %d verts, %d tris" % (v, t))
    cabin.glass(os.path.join(out, "objects", "cabin_glass.obj"))
    cab_ao = cabin.ao_overlay(os.path.join(out, "objects"))
    print("ao:       cabin overlay %s" % ("written" if cab_ao else
                                          "left out (stale or missing: run blender -b -P tools/bake_cabin_ao.py)"))
    # the cockpit as seen from outside, through the flight-deck windows: the same geometry as an
    # ordinary exterior object (drawn in the exterior's pass, so its depth test against the skin
    # is exact), hidden in inside views, without click zones or spill lights; and the zones that
    # work from outside, alone in a cockpit-flagged object
    cockpit_outside(os.path.join(out, "objects", "cockpit.obj"), os.path.join(out, "objects", "cockpit_out.obj"))
    cockpit.outside_clicks(os.path.join(out, "objects", "cockpit_click.obj"))
    # the instruments' and magnetic indicators' glass, blended (the cockpit object is not)
    cockpit.glass(os.path.join(out, "objects", "cockpit_glass.obj"), "cockpit.png")
    # the flight reference cards on their clipboard (src/dominie/kneecards.py; src/cards/ from
    # tools/checklists.py)
    kneecards.texture(os.path.join(out, "objects", "kneecards.png"))
    npages, nfig = kneecards.build(os.path.join(out, "objects", "kneecards.obj"))
    print("cards:    %d pages, %d pencilled figures" % (npages, nfig))
    # baked ambient occlusion over the structure (tools/bake_ao.py), left out if missing or stale
    ao = cockpit.ao_overlay(os.path.join(out, "objects"))
    print("ao:       structure overlay %s" % ("written" if ao else "left out"))
    # rain on the flight-deck glazing, cleared by the wipers (src/dominie/rainglass.py)
    rg, swept = rainglass.build(os.path.join(out, "objects"))
    print("rain:     %d tris of glass, wipers sweep %d and %d texels" % (rg["rain_glass.obj"][1], swept[0], swept[1]))
    # paths are relative to objects/; 2061 = the cockpit, inside views only (as Laminar's).
    # Outside it is cockpit_out.obj with the exterior's flags: a cockpit-flagged copy for outside
    # views (4100, 6157) was drawn over the exterior's paint wherever a part lay within inches of
    # the skin, whatever the sun.  cockpit_click.obj (4100) only carries the outside click zones.
    # 13 = interior, lit by the cockpit lighting (as Laminar's
    # non-interactive cockpit parts); 8194 = Outside Rain Glass, 8195 = Inside Reflector
    a = acf.build(os.path.join(base, "Cessna_CitationX.acf"), os.path.join(out, ACF + ".acf"),
                  [("cockpit.obj", 2061), ("cockpit_out.obj", 24), ("cockpit_click.obj", 4100), ("exterior.obj", 24), ("exterior_glass.obj", 24), ("cabin.obj", 24), ("cockpit_glass.obj", 13), ("kneecards.obj", 13)] +
                  ([("cockpit_ao.obj", 13)] if ao else []) +
                  ([("cabin_ao.obj", 24)] if cab_ao else []) +
                  [("rain_glass.obj", 8194), ("rain_glass_in.obj", 8195), ("cabin_glass.obj", 24)])
    print("acf:      %d properties" % len(a.p))

    # wing sections: our own analytic model (airfoil.py)
    os.makedirs(os.path.join(out, "airfoils"))
    for name in sorted(airfoil.SECTIONS):
        peak = airfoil.write(name, os.path.join(out, "airfoils", name))
        print("airfoil:  %s, peak Cl %.2f" % (name, peak))

    # XLua plugin (binaries from X-Plane, scripts are ours)
    xl = os.path.join(out, "plugins", "xlua")
    for sub in ("win_x64", "lin_x64", "mac_x64"):
        shutil.copytree(os.path.join(base, "plugins", "xlua", sub), os.path.join(xl, sub))
    shutil.copy(os.path.join(base, "plugins", "xlua", "init.lua"), xl)
    shutil.copy(os.path.join(ROOT, "src", "xlua", "LICENSE.txt"), xl)     # XLua's MIT notice
    shutil.copytree(os.path.join(ROOT, "src", "lua"), os.path.join(xl, "scripts"))
    # the cards' script learns how many pages there are
    cl = os.path.join(xl, "scripts", "Dominie_cards", "Dominie_cards.lua")
    with open(cl) as f:
        lua = f.read()
    import re as _re
    with open(cl, "w") as f:
        f.write(_re.sub(r"^NPAGES = \d+", "NPAGES = %d" % npages, lua, count=1, flags=_re.M))

    # FMOD sounds: bank, GUIDs and .snd, made by tools/build_sound.py (needs FMOD Studio 2.02)
    snd = os.path.join(ROOT, "src", "fmod", "out")
    if os.path.isfile(os.path.join(snd, "Master Bank.bank")):
        shutil.copytree(snd, os.path.join(out, "fmod"))
        # the .snd (which datarefs start which events) comes fresh from the table each build, so
        # a new trigger needs no FMOD rebuild; only new events or audio do
        from dominie import sounds
        for f in os.listdir(snd):
            if f.endswith(".snd"):
                with open(os.path.join(out, "fmod", f), "w", newline="\n") as fh:
                    fh.write(sounds.snd_text(f[:-4]))
                with open(os.path.join(snd, f), "w", newline="\n") as fh:
                    fh.write(sounds.snd_text(f[:-4]))
        print("sounds:   %s" % ", ".join(sorted(os.listdir(snd))))
    else:
        print("sounds:   none (run tools/build_sound.py): X-Plane's default sounds")

    if args.install:
        dest = os.path.join(args.xplane, "Aircraft", NAME)
        install(out, dest)
        # the radio script reads X-Plane's navigation data for the NDB idents.  It finds X-Plane's
        # folder from its own path; this file, written only into the installed copy (never the
        # built folder, which may be shared), is the fallback for a working folder elsewhere
        root = args.xplane
        try:
            root = subprocess.check_output(["wslpath", "-w", root], text=True).strip()
        except (OSError, subprocess.CalledProcessError):
            pass
        with open(os.path.join(dest, "plugins", "xlua", "scripts", "Dominie_radio", "xplane_root.lua"), "w") as f:
            f.write("XPLANE_ROOT = [[%s]]\n" % root.replace("\\", "/"))


def icons(out):
    """The aircraft picker's pictures (flight configuration): src/icons/<serial>.png, rendered by
    tools/render_icons.py at twice the size, shrunk to <acf>_icon11.png (800 x 450) and cropped to
    <acf>_icon11_thumb.png (174 x 107, the aircraft filling it), in the aircraft's folder for the
    first livery and in each livery's folder for the rest."""
    from PIL import Image
    from dominie import liveries
    done, missing = [], []
    for k, L in enumerate(liveries.LIVERIES):
        src = os.path.join(ROOT, "src", "icons", L["serial"] + ".png")
        if not os.path.exists(src):
            missing.append(L["serial"])
            continue
        dest = out if k == 0 else os.path.join(out, "liveries", L["name"])
        os.makedirs(dest, exist_ok=True)
        im = Image.open(src).convert("RGBA")
        im.resize((800, 450), Image.LANCZOS).save(os.path.join(dest, ACF + "_icon11.png"))
        x0, y0, x1, y1 = im.getchannel("A").point(lambda v: 255 if v > 8 else 0).getbbox()
        w = max(x1 - x0, (y1 - y0) * 174 / 107) * 1.04
        h = w * 107 / 174
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        im.crop((int(cx - w / 2), int(cy - h / 2), int(cx + w / 2), int(cy + h / 2))) \
            .resize((174, 107), Image.LANCZOS).save(os.path.join(dest, ACF + "_icon11_thumb.png"))
        done.append(L["serial"])
    msg = ", ".join(done) or "none"
    if missing:
        msg += "; missing %s (run blender -b -P tools/render_icons.py after a build)" % ", ".join(missing)
    return msg


def install(src, dest):
    """Mirror the built folder into X-Plane.  Files are overwritten in place rather than the
    folder being deleted first, because X-Plane keeps the plugin binaries locked while the
    aircraft is loaded."""
    wanted, locked = set(), []
    for root, _dirs, files in os.walk(src):
        rel = os.path.relpath(root, src)
        os.makedirs(os.path.join(dest, rel), exist_ok=True)
        for f in files:
            wanted.add(os.path.normpath(os.path.join(rel, f)))
            try:
                shutil.copyfile(os.path.join(root, f), os.path.join(dest, rel, f))
            except OSError:
                locked.append(os.path.join(rel, f))
    for root, _dirs, files in os.walk(dest):
        rel = os.path.relpath(root, dest)
        for f in files:
            # X-Plane's own files in the aircraft folder (its saved settings for the aircraft,
            # <acf>_prefs.txt): the user's, never removed (the user)
            if f.endswith("_prefs.txt") or f == "uhf_channels.txt":    # (and the UHF presets the radio script keeps)
                continue
            if os.path.normpath(os.path.join(rel, f)) not in wanted:
                try:
                    os.remove(os.path.join(root, f))
                except OSError:
                    locked.append(os.path.join(rel, f))
    print("installed to", dest)
    if locked:
        print("in use by X-Plane, left as they were:", ", ".join(sorted(set(locked))))


if __name__ == "__main__":
    main()
