#!/usr/bin/env python3
"""Check the flight reference cards' script (src/lua/Dominie_cards) against stubbed datarefs.

    <venv>/bin/python tools/test_cards.py

Page turning and stowing; the pencilled speeds for the weight and flap (the manual's worked
example, 18,300 lb with flaps 15: VR 107, V2 112), against card 10's tables in tools/checklists.py;
and the strip's fields in the order the cards were drawn with.
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from xlua_stub import XLua  # noqa: E402
import checklists  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LUA = os.path.join(ROOT, "src", "lua")
FAILS = []


def check(cond, what):
    print(("  ok    " if cond else "  FAIL  ") + what)
    if not cond:
        FAILS.append(what)


def table(title):
    for name, blocks in checklists.CARDS:
        for b in blocks:
            if b[0] == "table" and b[1].startswith(title):
                return [[int(c.replace(",", "").rstrip("-")) for c in row] for row in b[3]]
    raise KeyError(title)


def main():
    x = XLua(quiet=True)
    env = x.load(os.path.join(LUA, "Dominie_cards", "Dominie_cards.lua"))
    g, s = x.get, x.set
    dig = x.arr("hs125/card/digits")
    meta = json.load(open(os.path.join(ROOT, "src", "cards", "fields.json")))
    F = env["card_fields"]()
    lua_fields = [(F[i + 1][1], int(F[i + 1][2])) for i in range(len(meta["order"]))]
    check([f for f, _ in lua_fields] == meta["order"] and all(meta["digits"][f] == n for f, n in lua_fields),
          "the script's fields are the strip's, in order")
    check(sum(n for _, n in lua_fields) == 28, "28 pencilled digits")

    def read():
        out, i = {}, 0
        for name, n in lua_fields:
            v = "".join("" if dig[i + k] == 10 else str(int(dig[i + k])) for k in range(n))
            out[name] = int(v) if v else None
            i += n
        return out

    s("sim/flightmodel/weight/m_total", 18300 / 2.20462)
    s("sim/cockpit2/controls/flap_ratio", 0.3)
    x.call("flight_start")
    x.step(0.05)
    v = read()
    check(v["weight"] == 18300 and v["flap"] == 15, "weight 18,300 lb, flap 15 written")
    check(v["vr"] == 107 and v["v2"] == 112, "VR 107, V2 112 at 18,300 lb flaps 15 (the manual's example): %s %s" % (v["vr"], v["v2"]))
    to, ap, cl = table("Take-off"), table("Approach"), table("En-route")
    for w in (14000, 17000, 20000):
        s("sim/flightmodel/weight/m_total", w / 2.20462)
        for fr in (0.3, 0.0):
            s("sim/cockpit2/controls/flap_ratio", fr)
            x.step(0.05)
            v = read()
            row = next(r for r in to if r[0] == w)
            check(v["flap"] == 15 and v["vr"] == row[1] and v["v2"] == row[2],
                  "take-off speeds at %d lb are card 10's flap 15 ones, flap lever at %.1f" % (w, fr))
        f0 = env["speeds"](w, False)
        check(round(f0["vr"]) == row[3] and round(f0["v2"]) == row[4], "flap 0 column at %d lb matches card 10" % w)
        row = next(r for r in ap if r[0] == w) if any(r[0] == w for r in ap) else None
        if row:
            check([v["app"], v["tgt"], v["max"]] == row[1:], "approach and threshold speeds at %d lb match card 10" % w)
    s("sim/flightmodel/weight/m_total", 19000 / 2.20462)
    x.step(0.05)
    row = next(r for r in cl if r[0] == 19000)
    check([read()["cl2"], read()["cl1"]] == row[1:], "en-route climb speeds at 19,000 lb match card 10")
    s("sim/flightmodel/weight/m_total", 9900 / 2.20462)
    x.step(0.05)
    check(dig[0] == 10 and dig[1] == 9, "weight under 10,000 lb written without a leading zero")
    # pages
    check(g("hs125/card/page") == 0, "starts at the cover")
    x.command("hs125/card/prev", 0)
    check(g("hs125/card/page") == 0, "no page before the cover")
    for _ in range(40):
        x.command("hs125/card/next", 0)
    check(g("hs125/card/page") == env["NPAGES"] - 1, "stops at the last page")
    x.command("hs125/card/stow", 0)
    check(g("hs125/card/stowed") == 1, "the clip stows the board")
    x.command("hs125/card/stow", 0)
    check(g("hs125/card/stowed") == 0, "and takes it out again")
    check(env["NPAGES"] == meta["pages"], "NPAGES in the script matches the cards (%d)" % meta["pages"])
    print("%d failures" % len(FAILS))
    sys.exit(1 if FAILS else 0)


if __name__ == "__main__":
    main()
