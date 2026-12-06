-- X-Plane's own start-up commands, done on the Dominie's switches (the user):
--   Flight > Prep Electrical System for Boarding   sim/operation/auto_board
--   Flight > Start Engines to Running              sim/operation/auto_start  (real time)
--   quick start                                    sim/operation/quick_start (at once)
-- X-Plane's versions work its default systems, which the Dominie's scripts override, so they are
-- replaced here (as Laminar's A330 does) and work the cockpit's controls instead.  The engine
-- start is the Pilot's Notes' (PN Pt II Ch 1; docs/pilots-manual.md 5.1-5.3), as the automatic
-- test pilot does it: battery selector INT START, No 2 first, then No 1, each with STARTER
-- SELECTED, the HP cock, START, and its generator on line once STARTER OPERATING goes out.
-- While either runs, sim/flightmodel2/misc/auto_board_in_progress / auto_start_in_progress is 1.

board_ip = find_dataref("sim/flightmodel2/misc/auto_board_in_progress")
start_ip = find_dataref("sim/flightmodel2/misc/auto_start_in_progress")
pbrake   = find_dataref("sim/cockpit2/controls/parking_brake_ratio")
n1       = find_dataref("sim/cockpit2/engine/indicators/N1_percent")
burning  = find_dataref("sim/flightmodel2/engines/engine_is_burning_fuel")
bus_volts = find_dataref("sim/cockpit2/electrical/bus_volts")
on_ground = find_dataref("sim/flightmodel/failures/onground_any")
thr_all  = find_dataref("sim/cockpit2/engine/actuators/throttle_ratio_all")

-- The cockpit's datarefs are created by the other scripts, some loaded after this one: found at
-- the first flight start.
local found = false
local function find_all()
    if found then return end
    sw_battery  = find_dataref("hs125/sw/battery")
    sw_bat_sel  = find_dataref("hs125/sw/bat_sel")            -- 0 INT START, 1 NORMAL, 2 EMERG
    sw_inv1     = find_dataref("hs125/sw/inv1")
    sw_inv2     = find_dataref("hs125/sw/inv2")
    sw_gen1     = find_dataref("hs125/sw/gen1")
    sw_gen2     = find_dataref("hs125/sw/gen2")
    sw_hp_cock1 = find_dataref("hs125/sw/hp_cock1")
    sw_hp_cock2 = find_dataref("hs125/sw/hp_cock2")
    sw_lp_cock1 = find_dataref("hs125/sw/lp_cock1")
    sw_lp_cock2 = find_dataref("hs125/sw/lp_cock2")
    sw_lp_pump1 = find_dataref("hs125/sw/lp_pump1")
    sw_lp_pump2 = find_dataref("hs125/sw/lp_pump2")
    sw_relight1 = find_dataref("hs125/sw/relight1")
    sw_relight2 = find_dataref("hs125/sw/relight2")
    sw_eng_sel  = find_dataref("hs125/sw/eng_start_sel")
    sw_panel_lts = find_dataref("hs125/sw/panel_lights")
    sw_cab_stby = find_dataref("hs125/sw/cabin_stby")
    acoll       = find_dataref("hs125/sw/acoll")              -- 0 WHITE, 1 OFF, 2 RED
    sw_comp     = find_dataref("hs125/sw/comp")
    sw_horizon  = find_dataref("hs125/sw/horizon")
    sw_ts       = find_dataref("hs125/sw/ts")
    sw_slaved   = find_dataref("hs125/sw/slaved")
    rad_ic      = find_dataref("hs125/rad/ic")               -- radio switch panel I/C master
    cab_dim     = find_dataref("hs125/cab/cabin_dim")
    door_ratio  = find_dataref("hs125/door/ratio")
    lt_start_op = find_dataref("hs125/lt/starter_operating")
    jpt         = find_dataref("hs125/ind/jpt")
    start_cmd   = find_command("hs125/start/press")
    door_open_cmd  = find_command("hs125/door/open")
    door_shut_cmd  = find_command("hs125/door/shut")
    found = true
end

local function running(e) return n1[e - 1] >= 38 and burning[e - 1] == 1 end
local function set_hp(e, v) if e == 1 then sw_hp_cock1 = v else sw_hp_cock2 = v end end
local function set_gen(e, v) if e == 1 then sw_gen1 = v else sw_gen2 = v end end
local function say(s) print("HS125 start-up: " .. s) end

----------------------------------------------------------------------- the sequences
-- A sequence is a list of steps, each a function(t) of the seconds since the step began that
-- returns true when the step is done (or "abort" with a reason).
local seq, seq_name, step, step_t = nil, nil, 0, 0    -- (local: XLua wraps a global table, # sees nothing)

-- electrical power for boarding: one switch a second, as a pilot would
local function board_steps(open_door)
    local s = {
        function(t) pbrake = 1; return t > 0.5 end,
        function(t) sw_bat_sel = 1; sw_battery = 1; return t > 1.0 end,          -- battery ON, NORMAL
        function(t) sw_inv1 = 1; sw_inv2 = 1; rad_ic = 1; return t > 1.0 end,     -- inverters, I/C master
        function(t) sw_panel_lts = 1; sw_cab_stby = 1; return t > 1.0 end,        -- panel and cabin lights
        function(t) if cab_dim < 0.5 then cab_dim = 0.8 end; return t > 0.5 end,
        function(t) sw_comp = 1; sw_horizon = 1; sw_ts = 1; sw_slaved = 1; return t > 1.0 end,
        function(t) acoll[0] = 1; acoll[1] = 1; return t > 0.3 end,               -- beacons off on the stand
    }
    if open_door then
        s[#s + 1] = function(t)
            if t < 0.05 and door_ratio < 0.5 and on_ground == 1 then door_open_cmd:once() end
            return door_ratio > 0.999 or on_ground == 0 or t > 8
        end
    end
    return s
end

local function start_engine_steps(e)
    local S = { st = "select", tries = 0, t0 = 0 }
    return {
        function(t)
            -- already running when the sequence reaches it: nothing to do.  (Not tested later:
            -- the engine reaches idle while its starting cycle is still timing, and the next
            -- engine's START is ignored until that cycle ends.)
            if S.first == nil then
                S.first = false
                if running(e) and lt_start_op == 0 then return true end
            end
            local dt = t - S.t0
            if S.st == "select" then
                sw_eng_sel = e                                             -- STARTER SELECTED
                if dt > 2 then set_hp(e, 1); S.st = "cock"; S.t0 = t end   -- HP cock ON
            elseif S.st == "cock" then
                if dt > 1 then
                    start_cmd:once()                                       -- START
                    S.tries = S.tries + 1
                    say(string.format("engine %d START (attempt %d), bus %.1f V", e, S.tries, bus_volts[0]))
                    S.st = "cycle"; S.t0 = t
                end
            elseif S.st == "cycle" then
                local why = nil
                if jpt[e - 1] > 800 then why = "hot start"
                elseif dt > 15 and burning[e - 1] == 0 then why = "no light-up in 15 s"
                elseif dt > 90 then why = "not at idle in 90 s" end
                if why then
                    set_hp(e, 0); sw_eng_sel = 0
                    say("engine " .. e .. " start abandoned: " .. why .. "; HP cock shut")
                    if S.tries >= 2 then return "abort" end
                    S.st = "wait"; S.t0 = t
                elseif n1[e - 1] >= 39 and lt_start_op == 0 then
                    S.st = "gen"; S.t0 = t
                end
            elseif S.st == "wait" then                                     -- a minute between attempts
                if dt > 60 then S.st = "select"; S.t0 = t end
            elseif S.st == "gen" then                                      -- GEN on line
                set_gen(e, 1)
                if dt > 3 then sw_eng_sel = 0; return true end
            end
            return false
        end,
    }
end

local function start_steps()
    local s = board_steps(false)
    s[#s + 1] = function(t)                                                -- door shut for the start
        if t < 0.05 and door_ratio > 0.001 then door_shut_cmd:once() end
        return door_ratio < 0.001 or t > 8
    end
    s[#s + 1] = function(t)                                                -- before start
        if bus_volts[0] < 18 then return "abort" end
        thr_all = 0
        sw_lp_cock1 = 1; sw_lp_cock2 = 1; sw_lp_pump1 = 1; sw_lp_pump2 = 1
        sw_relight1 = 0; sw_relight2 = 0; sw_eng_sel = 0
        if not running(1) then sw_hp_cock1 = 0; sw_gen1 = 0 end
        if not running(2) then sw_hp_cock2 = 0; sw_gen2 = 0 end
        if not (running(1) and running(2)) then sw_bat_sel = 0 end        -- INT START
        acoll[0] = 2; acoll[1] = 2                                         -- beacons RED
        return t > 2
    end
    for _, f in ipairs(start_engine_steps(2)) do s[#s + 1] = f end
    for _, f in ipairs(start_engine_steps(1)) do s[#s + 1] = f end
    s[#s + 1] = function(t)                                                -- after start
        sw_eng_sel = 0; sw_gen1 = 1; sw_gen2 = 1; sw_bat_sel = 1
        return t > 1
    end
    return s
end

local function finish(why)
    if why then say(seq_name .. " stopped: " .. why) else say(seq_name .. " done") end
    seq, seq_name = nil, nil
    board_ip, start_ip = 0, 0
end

local function begin(name, steps)
    find_all()
    if seq then finish("cancelled"); return end                            -- pressed again: stop
    seq, seq_name, step, step_t = steps, name, 1, 0
    if name == "boarding" then board_ip = 1 else start_ip = 1 end
    say(name .. " begun")
end

function cmd_board(phase, duration) if phase == 0 then begin("boarding", board_steps(true)) end end
function cmd_autostart(phase, duration) if phase == 0 then begin("engine start", start_steps()) end end

-- quick start: the switches set as for running engines before X-Plane starts them
function quick_before(phase, duration)
    if phase ~= 0 then return end
    find_all()
    if seq then finish("superseded by quick start") end
    sw_battery, sw_bat_sel, sw_inv1, sw_inv2, sw_gen1, sw_gen2 = 1, 1, 1, 1, 1, 1
    sw_lp_cock1, sw_lp_cock2, sw_lp_pump1, sw_lp_pump2, sw_hp_cock1, sw_hp_cock2 = 1, 1, 1, 1, 1, 1
    sw_relight1, sw_relight2, sw_eng_sel = 0, 0, 0
    sw_panel_lts, sw_comp, sw_horizon, sw_ts, sw_slaved = 1, 1, 1, 1, 1
    acoll[0], acoll[1] = 2, 2
    if door_ratio > 0.001 then door_shut_cmd:once() end
end
function quick_after(phase, duration) end

replace_command("sim/operation/auto_board", cmd_board)
replace_command("sim/operation/auto_start", cmd_autostart)
wrap_command("sim/operation/quick_start", quick_before, quick_after)

function after_physics()
    if not seq then return end
    step_t = step_t + SIM_PERIOD
    local r = seq[step](step_t)
    if r == "abort" then finish("could not complete (see the messages above)")
    elseif r then
        step, step_t = step + 1, 0
        if step > #seq then finish(nil) end
    end
end

function flight_start()
    find_all()
    seq, seq_name = nil, nil
    board_ip, start_ip = 0, 0
end
