"""A small XLua look-alike for running the aircraft scripts outside X-Plane (needs `lupa`).

Each script gets its own global environment, as in XLua.  Scalar datarefs bound with
find_dataref/create_dataref behave like XLua's magic globals: reading or writing the global reads
or writes one shared value, so two scripts naming the same dataref see the same number.
Array datarefs are shared Lua tables indexed from 0.  Dataref names under sim/ are checked against
X-Plane's DataRefs.txt so a typo fails the test instead of silently reading zero in the sim.
"""
import os
import re

from lupa import LuaRuntime

XP = os.environ.get("XPLANE_ROOT", "/mnt/c/Program Files (x86)/Steam/steamapps/common/X-Plane 12")
DREFS = os.path.join(XP, "Resources", "plugins", "DataRefs.txt")

LUA_SETUP = r"""
DR, ARR, CMDS, BOUND = {}, {}, {}, {}
local function marker(name) return { __dref = name } end

function _lazy(name) return { __dref = name } end

function _new_array(name, n)
    if ARR[name] == nil then
        local t = {}
        for i = 0, n - 1 do t[i] = 0 end
        ARR[name] = t
    end
    return ARR[name]
end

function _find(name, kind, n)
    if kind == 0 then
        if DR[name] == nil then DR[name] = 0 end
        return marker(name)
    end
    return _new_array(name, n)
end

-- X-Plane's XLua (LuaJIT, Lua 5.1) wraps a bare table assigned to a script global in its namespace
-- object, whose own contents are empty: ipairs, pairs and # (5.1 ignores __ipairs, __pairs and a
-- table's __len) then see nothing, though indexing works.  The stub does the same, so a loop over
-- a global table fails here as it does in the sim (keep such tables local).
local function xlua_wrap(v)
    return setmetatable({}, { __index = v, __newindex = function(_, k, x) v[k] = x end })
end
local function raw_ipairs(t)
    local i = 0
    return function() i = i + 1; local x = rawget(t, i); if x ~= nil then return i, x end end
end
local function raw_pairs(t) return next, t, nil end

function make_env(script)
    local env, map = { ipairs = raw_ipairs, pairs = raw_pairs }, {}
    BOUND[script] = map
    return setmetatable(env, {
        __index = function(_, k)
            local d = map[k]
            if d then
                if ARR[d] then return ARR[d] end    -- bound before its script created it as an array
                return DR[d]
            end
            return _G[k]
        end,
        __newindex = function(_, k, v)
            if type(v) == "table" and v.__dref then map[k] = v.__dref; return end
            local d = map[k]
            if d then DR[d] = v; return end
            if type(v) == "table" and getmetatable(v) == nil then v = xlua_wrap(v) end
            rawset(env, k, v)
        end,
    })
end

function run_script(src, name, env)
    local f, err = load(src, name, "t", env)
    if not f then error(err) end
    f()
end

function find_command(name)
    return {
        name = name,
        start = function(self) local c = CMDS[name]; if c then c(0, 0) end end,
        stop = function(self) local c = CMDS[name]; if c then c(2, 0) end end,
        once = function(self) local c = CMDS[name]; if c then c(0, 0); c(2, 0) end end,
    }
end

function create_command(name, desc, fn) CMDS[name] = fn end
function wrap_command(name, before, after) WRAPS = WRAPS or {}; WRAPS[name] = { before, after } end
function replace_command(name, fn) CMDS[name] = fn end
"""


def dataref_types(path=DREFS):
    types = {}
    with open(path, encoding="latin-1") as f:
        for ln in f:
            w = ln.split("\t")
            if len(w) > 1 and w[0].startswith("sim/"):
                m = re.search(r"\[(\d+)\]", w[1])
                types[w[0]] = int(m.group(1)) if m else 0
    return types


class XLua:
    def __init__(self, quiet=False):
        self.types = dataref_types()
        self.lua = LuaRuntime(unpack_returned_tuples=True)
        self.g = self.lua.globals()
        self.lua.execute(LUA_SETUP)
        self.log = []
        self.quiet = quiet
        self.envs = {}
        self.g.SIM_PERIOD = 0.05

        def lua_print(*args):
            line = " ".join(str(a) for a in args)
            self.log.append(line)
            if not quiet:
                print(line)

        self.g.print = lua_print
        types, find = self.types, self.g._find

        def find_dataref(name):
            base = re.sub(r"\[\d+\]$", "", name)
            if base.startswith("sim/"):
                if base not in types:
                    raise RuntimeError("unknown dataref " + name)
                return find(base, types[base], types[base])
            # custom dataref: bind lazily, as XLua does, since its owner may not have loaded yet
            if self.g.ARR[base] is not None:
                return self.g.ARR[base]
            return self.g._lazy(base)

        def create_dataref(name, kind, handler=None):
            m = re.match(r"array\[(\d+)\]", kind)
            if m:
                return self.g._new_array(name, int(m.group(1)))
            return find(name, 0, 0)

        self.g.find_dataref = find_dataref
        self.g.create_dataref = create_dataref

    def load(self, path, name=None):
        name = name or os.path.basename(path)
        env = self.g.make_env(name)
        with open(path) as f:
            self.g.run_script(f.read(), name, env)
        self.envs[name] = env
        return env

    def call(self, fn):
        for env in self.envs.values():
            f = env[fn]
            if f is not None:
                f()

    def step(self, dt):
        self.g.SIM_PERIOD = dt
        self.call("before_physics")
        self.call("after_physics")

    # dataref access from Python
    def get(self, name):
        return self.g.DR[name]

    def set(self, name, v):
        self.g.DR[name] = v

    def arr(self, name):
        base = re.sub(r"\[\d+\]$", "", name)
        if self.g.ARR[base] is None:
            n = self.types.get(base, 8)
            self.g._new_array(base, n)
        return self.g.ARR[base]

    def command(self, name, phase=0):
        c = self.g.CMDS[name]
        if c is None:
            raise RuntimeError("no command " + name)
        c(phase, 0)

    def once(self, name):
        self.command(name, 0)
        self.command(name, 2)
