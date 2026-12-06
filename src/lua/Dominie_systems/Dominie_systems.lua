-- Dominie T.1 systems, first cut.  References are to AP 4941A-PN (Pilot's Notes).
--
-- The cockpit drives the hs125/sw/* datarefs; this script turns them into X-Plane
-- state and produces the hs125/lt/* lamp and hs125/ind/* indicator datarefs.
-- XLua note: datarefs must be globals for the scalar read/write magic to work.

----------------------------------------------------------------------- X-Plane datarefs
bus_volts       = find_dataref("sim/cockpit2/electrical/bus_volts")
battery_on      = find_dataref("sim/cockpit2/electrical/battery_on")
frame_period    = find_dataref("sim/operation/misc/frame_rate_period")   -- s per frame, for the start trace
generator_on    = find_dataref("sim/cockpit2/electrical/generator_on")
inverter_on     = find_dataref("sim/cockpit2/electrical/inverter_on")
gen_amps        = find_dataref("sim/cockpit2/electrical/generator_amps")
n1              = find_dataref("sim/cockpit2/engine/indicators/N1_percent")
oil_psi         = find_dataref("sim/cockpit2/engine/indicators/oil_pressure_psi")
igniter_on      = find_dataref("sim/cockpit2/engine/actuators/igniter_on")
mixture         = find_dataref("sim/cockpit2/engine/actuators/mixture_ratio")
fuel_pump_on    = find_dataref("sim/cockpit2/engine/actuators/fuel_pump_on")
tank_pump_on    = find_dataref("sim/cockpit2/fuel/fuel_tank_pump_on")
sel_left        = find_dataref("sim/cockpit2/fuel/fuel_tank_selector_left")
sel_right       = find_dataref("sim/cockpit2/fuel/fuel_tank_selector_right")
fadec_on        = find_dataref("sim/cockpit2/engine/actuators/fadec_on")
-- read only, for the start-up trace written to Log.txt
dbg_ff          = find_dataref("sim/cockpit2/engine/indicators/fuel_flow_kg_sec")
dbg_fuelp       = find_dataref("sim/cockpit2/engine/indicators/fuel_pressure_psi")
dbg_spark       = find_dataref("sim/cockpit2/engine/indicators/igniter_sparking")
dbg_torque      = find_dataref("sim/flightmodel2/engines/starter_making_torque")
start_ff        = find_dataref("sim/cockpit2/engine/actuators/starter_fuel_flow_ratio")
dbg_egt         = find_dataref("sim/cockpit2/engine/indicators/EGT_deg_C")
dbg_running     = find_dataref("sim/flightmodel/engine/ENGN_running")
dbg_tank        = find_dataref("sim/cockpit2/fuel/fuel_quantity")
dbg_before      = find_dataref("sim/flightmodel2/engines/has_fuel_flow_before_mixture")
dbg_after       = find_dataref("sim/flightmodel2/engines/has_fuel_flow_after_mixture")
dbg_burning     = find_dataref("sim/flightmodel2/engines/engine_is_burning_fuel")
dbg_n2          = find_dataref("sim/cockpit2/engine/indicators/N2_percent")
dbg_spin        = find_dataref("sim/flightmodel2/engines/fuel_pump_spinning")
dbg_fw_l        = find_dataref("sim/cockpit2/fuel/firewall_closed_left")
dbg_fw_r        = find_dataref("sim/cockpit2/fuel/firewall_closed_right")
gear_deploy     = find_dataref("sim/flightmodel2/gear/deploy_ratio")
throttle_lever  = find_dataref("sim/cockpit2/engine/actuators/throttle_ratio")
thro_use        = find_dataref("sim/flightmodel/engine/ENGN_thro_use")
override_thro   = find_dataref("sim/operation/override/override_throttles")
oat             = find_dataref("sim/cockpit2/temperature/outside_air_temp_degc")
on_ground       = find_dataref("sim/flightmodel/failures/onground_any")
press_alt       = find_dataref("sim/flightmodel2/position/pressure_altitude")
ias_kt          = find_dataref("sim/flightmodel/position/indicated_airspeed")
faxil_prop      = find_dataref("sim/flightmodel/forces/faxil_prop")
faxil_plug      = find_dataref("sim/flightmodel/forces/faxil_plug_acf")
tank_kg         = find_dataref("sim/flightmodel/weight/m_fuel")
lt_fire         = find_dataref("hs125/lt/fire")          -- panel script: ENG 1 / ENG 2 FIRE
lt_cabin_alt    = find_dataref("hs125/lt/cabin_alt")     -- panel script: CABIN ALT
lt_altr         = find_dataref("hs125/lt/altr_fail")     -- panel script: windscreen alternator
lt_ice          = find_dataref("hs125/lt/ice_warn")
lt_duct_hot     = find_dataref("hs125/lt/duct_hot")
lt_turb_hot     = find_dataref("hs125/lt/turb_hot")       -- panel script (sixth batch)
lt_rbay_hot     = find_dataref("hs125/lt/rbay_hot")
crash_trip      = find_dataref("hs125/elec/crash_trip")
crash_iso       = find_dataref("hs125/sw/crash_isolate")
gpu_on          = find_dataref("sim/cockpit/electrical/gpu_on")
local function rw2() end
sw_bat_sel      = create_dataref("hs125/sw/bat_sel", "number", rw2)      -- 0 INT START, 1 NORMAL, 2 EMERG
bat_anim_pos    = create_dataref("hs125/anim/bat_sel_pos", "number")     -- the lever's swing, 0..2
bat_anim_lift   = create_dataref("hs125/anim/bat_sel_lift", "number")    -- 0 in its gate, 0.5 pulled out, 1 also turned 90 deg
bat_anim_out    = create_dataref("hs125/anim/bat_sel_out", "number")     -- the two halves of that, each 0..1
bat_anim_turn   = create_dataref("hs125/anim/bat_sel_turn", "number")
sw_gen_batt     = create_dataref("hs125/sw/gen_batt", "number", rw2)     -- ammeters: 0 GEN, 1 BATT
amps_sens       = create_dataref("hs125/sw/amps_35", "number")           -- 0-35 AMPS button held
sw_instr_dim    = create_dataref("hs125/sw/instr_dim", "number", rw2)    -- Instruments RED dimmer 0..1
sw_dimmers      = create_dataref("hs125/sw/dimmer", "array[5]", rw2)     -- dimmers: CHART (1st pilot), WHITE, ROOF, CONTROLLERS, CHART (co-pilot)
fail_gen_hot    = create_dataref("hs125/fail/gen_hot", "array[2]", rw2)  -- instructor: generator overheating
gen_hot_test    = create_dataref("hs125/sw/gen_hot_test", "array[2]")    -- press-to-test, held
lt_gen_hot      = create_dataref("hs125/lt/gen_hot", "array[2]")
gen_temp        = create_dataref("hs125/ind/gen_temp", "array[2]")        -- deg C (not on a gauge)
sw_storm        = create_dataref("hs125/sw/storm", "number", rw2)
sw_emerg_lts    = create_dataref("hs125/sw/emerg_lights", "number", rw2)
lt_bus_tie      = create_dataref("hs125/lt/bus_not_tied", "number")
lt_dark         = create_dataref("hs125/lt/dark", "number")              -- always 0: what never glows (cockpit.LIGHTS)
battery_amps    = find_dataref("sim/cockpit2/electrical/battery_amps")
sw_xfeed        = create_dataref("hs125/sw/xfeed", "number", rw2)        -- 0 off, 1 X-FEED, 2 TRANSFER
pitch_pilot     = find_dataref("sim/cockpit2/gauges/indicators/pitch_electric_deg_pilot")
pitch_copilot   = find_dataref("sim/cockpit2/gauges/indicators/pitch_electric_deg_copilot")
inst_bright     = find_dataref("sim/cockpit2/switches/instrument_brightness_ratio")
startup_running = find_dataref("sim/operation/prefs/startup_running")
com1_freq       = find_dataref("sim/cockpit2/radios/actuators/com1_frequency_hz")
nav1_freq       = find_dataref("sim/cockpit2/radios/actuators/nav1_frequency_hz")
adf1_freq       = find_dataref("sim/cockpit2/radios/actuators/adf1_frequency_hz")
nav1_obs        = find_dataref("sim/cockpit2/radios/actuators/nav1_obs_deg_mag_pilot")

----------------------------------------------------------------------- cockpit controls
local function rw() end     -- a write handler makes a custom dataref writable from the cockpit
local function b(x) if x then return 1 else return 0 end end
local function clamp(v, lo, hi) if v < lo then return lo elseif v > hi then return hi else return v end end

-- automatic test pilot (Dominie_test_pilot.lua): while active, its levers replace the hardware throttles
auto_active  = create_dataref("hs125/auto/active", "number", rw)
auto_lever   = create_dataref("hs125/auto/lever", "array[2]", rw)
thrust_k     = create_dataref("hs125/eng/thrust_k", "number")   -- altitude thrust factor, below
gear_relief  = create_dataref("hs125/aero/gear_relief_n", "number")   -- gear drag taken off, N

sw_battery   = create_dataref("hs125/sw/battery", "number", rw)
sw_gen1      = create_dataref("hs125/sw/gen1", "number", rw)
sw_gen2      = create_dataref("hs125/sw/gen2", "number", rw)
sw_inv1      = create_dataref("hs125/sw/inv1", "number", rw)
sw_inv2      = create_dataref("hs125/sw/inv2", "number", rw)
sw_relight1  = create_dataref("hs125/sw/relight1", "number", rw)
sw_relight2  = create_dataref("hs125/sw/relight2", "number", rw)
sw_hp_cock1  = create_dataref("hs125/sw/hp_cock1", "number", rw)
sw_hp_cock2  = create_dataref("hs125/sw/hp_cock2", "number", rw)
sw_lp_cock1  = create_dataref("hs125/sw/lp_cock1", "number", rw)
sw_lp_cock2  = create_dataref("hs125/sw/lp_cock2", "number", rw)
sw_lp_pump1  = create_dataref("hs125/sw/lp_pump1", "number", rw)
sw_lp_pump2  = create_dataref("hs125/sw/lp_pump2", "number", rw)
sw_panel_lts = create_dataref("hs125/sw/panel_lights", "number", rw)
sw_eng_sel   = create_dataref("hs125/sw/eng_start_sel", "number", rw)   -- 0 off, 1 ENG 1, 2 ENG 2
sw_start_held = create_dataref("hs125/sw/start_held", "number")
none_action = create_dataref("hs125/none", "number", rw)   -- lets display-only items carry hover text

----------------------------------------------------------------------- lamps and indicators
lt_starter_selected  = create_dataref("hs125/lt/starter_selected", "number")
lt_starter_operating = create_dataref("hs125/lt/starter_operating", "number")
lt_gen1_fail   = create_dataref("hs125/lt/gen1_fail", "number")
lt_gen2_fail   = create_dataref("hs125/lt/gen2_fail", "number")
lt_bus_low     = create_dataref("hs125/lt/bus_low_volts", "number")
lt_fuel_lp1    = create_dataref("hs125/lt/fuel_lp1", "number")
lt_fuel_lp2    = create_dataref("hs125/lt/fuel_lp2", "number")
lt_oil_lp1     = create_dataref("hs125/lt/oil_lp1", "number")
lt_oil_lp2     = create_dataref("hs125/lt/oil_lp2", "number")
lt_cags        = create_dataref("hs125/lt/cags", "number")
-- INV 1, ESS and INV 2 failure lights (PN Pt I Ch 1 paras 21-22), amber, on busbar PE
lt_inv1        = create_dataref("hs125/lt/inv1", "number")
lt_ess         = create_dataref("hs125/lt/ess", "number")
lt_inv2        = create_dataref("hs125/lt/inv2", "number")
fail_inv1      = find_dataref("sim/operation/failures/rel_invert0")    -- (globals: XLua binds datarefs only there)
fail_inv2      = find_dataref("sim/operation/failures/rel_invert1")
lt_gear_red    = create_dataref("hs125/lt/gear_red", "array[3]")
lt_gear_green  = create_dataref("hs125/lt/gear_green", "array[3]")
ind_pitch_pilot   = create_dataref("hs125/ind/pitch_pilot", "number")
ind_amps1 = create_dataref("hs125/ind/amps1", "number")
ind_amps2 = create_dataref("hs125/ind/amps2", "number")
ind_jpt   = create_dataref("hs125/ind/jpt", "array[2]")        -- jet pipe temperature, deg C
ind_pitch_copilot = create_dataref("hs125/ind/pitch_copilot", "number")
-- counter digits of the radio controller: COMM 0-4, VOR/ILS 5-9, ADF 10-13, COURSE 14-16
radio_digits = create_dataref("hs125/radio/digits", "array[17]")

----------------------------------------------------------------------- state
local START_CYCLE   = 25.0   -- s, time-delay switch (PN Pt I Ch 4 para 3)
local START_ASSIST  = 40.0   -- s, the starter and igniters stay available this long in case the
                             -- untuned engine model has not yet reached self-sustaining speed
local START_LIGHT   = 0.5    -- s, STARTER OPERATING light comes on
local START_IGNITE  = 2.0    -- s, igniters and primer energised when START is released
local STARTER_CUT   = 38.0   -- % RPM, overspeed relay disconnects the starter (value estimated)
local LOW_VOLTS     = 25.0

local start_t, start_eng, starter_latched_out = -1, 0, false
local trace_next, trace_t = 0, -1
local amps_held = { 0, 0 }
local power_t = 0
-- X-Plane holds engine fuel flow at zero until its "starter fuel flow ratio" has been run up.
-- The trace showed it never moved by itself with our controls, so the script runs it:
-- fuel comes in over a few seconds once the engine is turning with the HP cock open.
local fuel_on = { 0, 0 }
local fuel_gate = { false, false }
local gate_grace = 0               -- s after loading during which a running engine keeps its fuel
local FUEL_ON_RPM, FUEL_ON_TIME = 8.0, 10.0

-- X-Plane's starters are driven by holding its own commands down, as Laminar's jets do;
-- writing the starter datarefs directly has no effect on a jet.
local starter_cmd = { find_command("sim/starters/engage_starter_1"), find_command("sim/starters/engage_starter_2") }
local starter_held = { false, false }

local function drive_starter(e, want)           -- e is 1 or 2
    if want and not starter_held[e] then
        starter_cmd[e]:start()
        starter_held[e] = true
    elseif not want and starter_held[e] then
        starter_cmd[e]:stop()
        starter_held[e] = false
    end
end
local cags_seen, cags_flash, clock = 0, false, 0

----------------------------------------------------------------------- fuel control unit
-- The Viper's fuel control unit governs ground idle at 40-41 % (PN Pt II Ch 1).  X-Plane's own
-- idle settled at 31 % and stayed there, hot.  The script takes over the throttles: the pilot's
-- lever still sets the demand, and an idle governor trims a small fuel floor under it until the
-- engine idles at IDLE_RPM.  The floor it learns is kept, so later idles need no re-trimming.
-- 40-41 % is the GROUND idle.  In flight the fuel control's minimum-flow stop holds the engine
-- faster as the air thins.  Holding 40.5 % at height left the engines a net drag and the
-- throttles-closed descent at 0.67M/240 kt came out at 3,700 ft/min against the 2,000-2,500 of
-- PN Pt III Ch 2 para 10.  The slope below is EST, set to bring that descent into the book band.
local IDLE_RPM = 40.5
local IDLE_PER_FT = 0.001          -- flight idle rise, % RPM per foot (EST; 0.0008 in test 2 gave 2,700 ft/min)
local IDLE_RPM_MAX = 66.0
local IDLE_GAIN = 0.004            -- floor change per second per % RPM error
local idle_floor = { 0.08, 0.08 }
local function idle_target()
    if on_ground == 1 then return IDLE_RPM end
    return math.min(IDLE_RPM_MAX, IDLE_RPM + IDLE_PER_FT * math.max(0, press_alt))
end

----------------------------------------------------------------------- jet pipe temperature
-- X-Plane's exhaust temperature is not calibrated for a Viper (about 750 C at idle and 800 C at
-- 67 % in testing), so the JPT gauges show a modelled value instead.  Temperature rise follows
-- the fuel/air ratio: fuel flow over an airflow that varies roughly as RPM^1.9.  Calibrated so
-- that 100 % RPM at full rated fuel flow gives about 690 C (PN Pt II Ch 1, maximum rating);
-- the idle reading comes out of the same formula and is checked against the 610 C idle limit.
--
-- Two calibration points fix the constant and the exponent:
--   ground idle: 40.5 % RPM at the 0.056 kg/s X-Plane burns there (measured)  -> 520 C
--   full power:  the RPM and fuel flow X-Plane actually reaches, learned on the ground -> 690 C
-- The full-power point starts at the value measured in X-Plane (below) and is
-- re-learned whenever the engine sits at full throttle on the ground, so the redline is met
-- whatever X-Plane's fuel flow turns out to be.
local IDLE_N, IDLE_FF, IDLE_RISE = 0.405, 0.056, 505.0
local FULL_RISE = 675.0
-- measured in X-Plane 12.1.4 on the ground at ISA sea level: 100 % RPM on 0.440 kg/s
local full_n, full_ff = { 1.0, 1.0 }, { 0.440, 0.440 }
local steady_t = { 0, 0 }
local last_n = { 0, 0 }
local function jpt_coeffs(i)
    local p = math.log((IDLE_RISE / FULL_RISE) * (full_ff[i] / IDLE_FF)) / math.log(full_n[i] / IDLE_N)
    p = clamp(p, 0.5, 3.0)
    local k = FULL_RISE * full_n[i] ^ p / full_ff[i]
    return k, p
end
local JPT_TAU_HOT, JPT_TAU_COOL = 1.5, 25.0
local jpt = { nil, nil }


-- write `count` decimal digits of `value` into radio_digits starting at `first`
local function set_digits(first, count, value)
    local v = math.floor(value + 0.5)
    for i = count - 1, 0, -1 do
        radio_digits[first + i] = v % 10
        v = math.floor(v / 10)
    end
end

----------------------------------------------------------------------- commands
function cmd_start(phase, duration)
    if phase == 0 then
        sw_start_held = 1
        -- a click stands in for the two-second hold called for in the Notes
        if sw_eng_sel ~= 0 and start_t < 0 and bus_volts[0] > 18 then
            start_t, start_eng, starter_latched_out = 0, sw_eng_sel - 1, false
            trace_next, trace_t = 0, 0
        end
    elseif phase == 2 then
        sw_start_held = 0
    end
end

function cmd_sel_left(phase, duration)
    if phase == 0 then
        if sw_eng_sel == 0 then sw_eng_sel = 1 elseif sw_eng_sel == 2 then sw_eng_sel = 0 end
    end
end

function cmd_sel_right(phase, duration)
    if phase == 0 then
        if sw_eng_sel == 0 then sw_eng_sel = 2 elseif sw_eng_sel == 1 then sw_eng_sel = 0 end
    end
end

function cmd_cags_cancel(phase, duration)
    if phase == 0 then cags_flash = false end
end

create_command("hs125/elec/amps_35", "Ammeter 0-35 AMPS sensitivity button (hold)",
    function(phase) amps_sens = (phase ~= 2) and 1 or 0 end)
create_command("hs125/lights/dim_up", "INSTRUMENTS dimmer brighter",
    function(phase) if phase ~= 2 then sw_instr_dim = math.min(1, sw_instr_dim + 0.1) end end)
create_command("hs125/lights/dim_down", "INSTRUMENTS dimmer dimmer",
    function(phase) if phase ~= 2 then sw_instr_dim = math.max(0, sw_instr_dim - 0.1) end end)
create_command("hs125/elec/batsel_up", "Battery selector towards INT START",
    function(phase) if phase == 0 then sw_bat_sel = math.max(0, sw_bat_sel - 1) end end)
create_command("hs125/elec/batsel_down", "Battery selector towards EMERG",
    function(phase) if phase == 0 then sw_bat_sel = math.min(2, sw_bat_sel + 1) end end)
create_command("hs125/fuel/xfeed_down", "X-FEED/TRANSFER lever down a gate",
    function(phase) if phase == 0 then sw_xfeed = math.min(2, sw_xfeed + 1) end end)
create_command("hs125/fuel/xfeed_up", "X-FEED/TRANSFER lever up a gate",
    function(phase) if phase == 0 then sw_xfeed = math.max(0, sw_xfeed - 1) end end)
create_command("hs125/start/press", "Engine START switch", cmd_start)
create_command("hs125/start/sel_left", "Engine start selector towards ENG 1", cmd_sel_left)
create_command("hs125/start/sel_right", "Engine start selector towards ENG 2", cmd_sel_right)
for g = 0, 1 do
    create_command("hs125/test/gen_hot" .. (g + 1), "GEN " .. (g + 1) .. " HOT light: press to test",
        function(phase) gen_hot_test[g] = (phase ~= 2) and 1 or 0 end)
end
create_command("hs125/cags/cancel", "Cancel central attention-getting lights", cmd_cags_cancel)

----------------------------------------------------------------------- start-up state
function flight_start()
    -- also treat the aircraft as running if its engines are turning, e.g. after
    -- "Reload the Current Aircraft" with engines running
    local on = b(startup_running == 1 or n1[0] > 30 or n1[1] > 30)
    sw_battery, sw_gen1, sw_gen2, sw_inv1, sw_inv2 = on, on, on, on, on
    sw_hp_cock1, sw_hp_cock2, sw_lp_cock1, sw_lp_cock2 = on, on, on, on
    sw_lp_pump1, sw_lp_pump2 = on, on
    sw_relight1, sw_relight2, sw_eng_sel = 0, 0, 0
    sw_bat_sel, sw_xfeed = 1, 0
    bat_anim_pos, bat_anim_lift = 1, 0
    for g = 0, 1 do
        gen_temp[g] = oat + ((on == 1) and 70 or 0); gen_hot_test[g] = 0
    end
    sw_gen_batt, amps_sens, sw_instr_dim, sw_storm, sw_emerg_lts = 0, 0, 0.8, 0, 0
    sw_dimmers[1], sw_dimmers[2], sw_dimmers[3] = 0.5, 0.5, 0.5
    -- the fuel load split equally between the wings (the user: X-Plane keeps the last load,
    -- which can leave a wing empty); the total is X-Plane's
    local fuel = tank_kg[0] + tank_kg[1]
    tank_kg[0], tank_kg[1] = fuel / 2, fuel / 2
    sw_panel_lts = 1
    start_t, cags_flash, cags_seen = -1, false, 0
    fuel_on = { on, on }
    fuel_gate = { on == 1, on == 1 }
    gate_grace = 5
    drive_starter(1, false)
    drive_starter(2, false)
end

----------------------------------------------------------------------- per frame
-- The battery selector (design guide 2c): to move it, the lever is pulled out of its gate and
-- turned 90 deg, swung to the new position, turned back and let into the gate.  The selection
-- (sw_bat_sel) takes effect at once; this is only the lever's movement.
BAT_LIFT_S, BAT_SWING_S = 0.35, 0.25          -- s to pull out and turn; s a position
function bat_lever(dt)
    if math.abs(bat_anim_pos - sw_bat_sel) > 0.001 then
        if bat_anim_lift < 1 then
            bat_anim_lift = math.min(1, bat_anim_lift + dt / BAT_LIFT_S)
        else
            local d = sw_bat_sel - bat_anim_pos
            local s = dt / BAT_SWING_S
            bat_anim_pos = (math.abs(d) <= s) and sw_bat_sel or bat_anim_pos + (d > 0 and s or -s)
        end
    else
        bat_anim_pos = sw_bat_sel
        bat_anim_lift = math.max(0, bat_anim_lift - dt / BAT_LIFT_S)
    end
    bat_anim_out = math.min(1, bat_anim_lift * 2)
    bat_anim_turn = math.max(0, bat_anim_lift * 2 - 1)
end

-- the first compressor stage seen in each intake (exterior.nacelle): turns with N1, its shown speed
-- following the real one (13,800 rpm at 100 %) while slow and capped where it would strobe
fan_deg = create_dataref("hs125/eng/fan_deg", "array[2]")
FAN_RPS_100 = 230.0
FAN_RPS_SHOWN = 6.0
function fan_spin(dt)
    for e = 0, 1 do
        local rps = math.min(n1[e] / 100 * FAN_RPS_100, FAN_RPS_SHOWN + n1[e] * 0.04)
        fan_deg[e] = (fan_deg[e] + rps * 360 * dt) % 360
    end
end

function before_physics()
    local dt = SIM_PERIOD
    bat_lever(dt)
    fan_spin(dt)
    clock = clock + dt

    -- DC generation (PN Pt I Ch 1): battery switch, generator CLOSE/TRIP, inverters
    battery_on[0]   = sw_battery
    generator_on[0] = sw_gen1
    generator_on[1] = sw_gen2
    -- crash services (PN Pt I Ch 1 para 19, panel script): tripped and not isolated, both
    -- generators are held off line
    if crash_trip == 1 and crash_iso == 0 then generator_on[0] = 0; generator_on[1] = 0 end
    inverter_on[0]  = sw_inv1
    inverter_on[1]  = sw_inv2
    local volts   = bus_volts[0]
    local powered = volts > 18

    -- fuel (PN Pt I Ch 2): LP cock and HP cock in series, booster pump per side
    -- Fuel reaches the burners only when the engine is already burning, or is being turned by
    -- the starting cycle or a relight with ignition available.  Opening the HP cock on a
    -- stopped (or running-down) engine must not light it: X-Plane will light a turbine that is
    -- given fuel at any RPM, so the cut-off is held shut until one of those conditions is met.
    local cock = { sw_hp_cock1 == 1 and sw_lp_cock1 == 1, sw_hp_cock2 == 1 and sw_lp_cock2 == 1 }
    local relight = { sw_relight1 == 1, sw_relight2 == 1 }
    if gate_grace > 0 then gate_grace = gate_grace - dt end
    for i = 1, 2 do
        local e = i - 1
        local starting = start_t >= 0 and start_eng == e
        if not cock[i] then
            fuel_gate[i] = false
        elseif dbg_burning[e] == 1 then
            fuel_gate[i] = true
        elseif (starting or relight[i]) and powered and n1[e] > FUEL_ON_RPM then
            fuel_gate[i] = true
        elseif gate_grace <= 0 then
            fuel_gate[i] = false
        end
        mixture[e] = b(fuel_gate[i])
    end
    fuel_pump_on[0] = b(sw_lp_pump1 == 1 and powered)
    fuel_pump_on[1] = b(sw_lp_pump2 == 1 and powered)
    tank_pump_on[0] = fuel_pump_on[0]
    tank_pump_on[1] = fuel_pump_on[1]
    -- each engine draws from its own wing: X-Plane's selectors are 0 none, 1 left, 3 right.
    -- X-FEED/TRANSFER lever (PN Pt I Ch 2 para 8): the first gate opens the cross-feed cock, so
    -- either working booster pump can feed both engines (X-Plane's "all"); the bottom gate also
    -- opens the transfer cock, and with only one booster pump running fuel is drawn from the
    -- other wing into the tank with the running pump.
    if sw_xfeed >= 1 then
        sel_left  = sw_lp_cock1 * 4
        sel_right = sw_lp_cock2 * 4
    else
        sel_left  = sw_lp_cock1 * 1
        sel_right = sw_lp_cock2 * 3
    end
    if sw_xfeed == 2 and fuel_pump_on[0] ~= fuel_pump_on[1] then
        local to = (fuel_pump_on[0] == 1) and 0 or 1
        local from = 1 - to
        local kg = math.min(tank_kg[from], 1000 / 2.20462 / 3600 * dt)     -- about 1,000 lb/h (EST)
        tank_kg[from] = tank_kg[from] - kg
        tank_kg[to] = tank_kg[to] + kg
    end
    dbg_fw_l, dbg_fw_r = 0, 0       -- firewall valves open

    -- automatic starting cycle (PN Pt I Ch 4 para 3)
    local ign = { sw_relight1 == 1 and powered, sw_relight2 == 1 and powered }
    local operating = false
    local crank = { false, false }
    if start_t >= 0 then
        start_t = start_t + dt
        local e = start_eng
        if n1[e] > STARTER_CUT then starter_latched_out = true end
        if start_t >= START_LIGHT and start_t < START_CYCLE then operating = true end
        -- the starter needs the batteries in series (battery selector at INT START) or a ground
        -- power unit (PN Pt I Ch 1 paras 5 and 8); one generator cannot help start the other
        local start_supply = (sw_bat_sel == 0 and sw_battery == 1) or gpu_on == 1
        if start_t >= START_LIGHT and not starter_latched_out and powered and start_supply then crank[e + 1] = true end
        if start_t >= START_IGNITE and powered then ign[e + 1] = true end
        if start_t >= START_ASSIST or (start_t >= START_CYCLE and starter_latched_out) then start_t = -1 end
    end
    drive_starter(1, crank[1])
    drive_starter(2, crank[2])
    -- "The output of one generator cannot be used directly to assist starting of the remaining
    -- engine" (PN Pt I Ch 4 para 3a).  With one modelled busbar the running generator does in
    -- fact feed the starter, so the ammeters hold their pre-start reading while one is cranking
    -- rather than showing a load the real generator would never see.
    for i = 0, 1 do
        if not (crank[1] or crank[2]) then amps_held[i + 1] = gen_amps[i] end
    end
    -- GEN/BATT selector: the ammeters read the two generators or the batteries' charge (each
    -- battery shown as half of X-Plane's one); the 0-35 AMPS button expands the scale (PN Pt I Ch 1 para 10)
    local a1, a2 = amps_held[1], amps_held[2]
    if sw_gen_batt == 1 then a1, a2 = battery_amps[0] / 2, battery_amps[0] / 2 end
    if amps_sens == 1 then a1, a2 = a1 * 300 / 35, a2 * 300 / 35 end
    ind_amps1 = clamp(a1, -20, 310)
    ind_amps2 = clamp(a2, -20, 310)

    -- power trace to Log.txt while either throttle is open
    if trace_t < 0 and (throttle_lever[0] > 0.3 or throttle_lever[1] > 0.3) then
        power_t = power_t + dt
        if power_t >= 2 then
            power_t = 0
            for i = 1, 2 do
                local k, p = jpt_coeffs(i)
                print(string.format("HS125 power eng %d lever=%.2f rpm=%5.1f ff=%.4f jpt=%4.0f k=%.0f p=%.2f full_n=%.3f full_ff=%.4f",
                    i, throttle_lever[i - 1], n1[i - 1], dbg_ff[i - 1], ind_jpt[i - 1], k, p, full_n[i], full_ff[i]))
            end
        end
    end

    -- start-up trace to Log.txt: every 2 s for the first 30 s, then every 5 s up to 90 s
    if trace_t >= 0 then
        trace_t = trace_t + dt
        if trace_t >= trace_next then
            trace_next = trace_next + (trace_t < 30 and 2 or 5)
            local e = start_eng
            print(string.format("HS125 start eng %d t=%4.1f rpm=%5.1f jpt=%4.0f volts=%4.1f torque=%d spark=%d mix=%.0f "
                .. "ff=%.4f fuelp=%4.1f startff=%.2f before=%d burning=%d | pumpsw=%d/%d cocksw=%d/%d hp=%d/%d "
                .. "pump_on=%d/%d spin=%.0f/%.0f tankpump=%d/%d oilp=%.0f | xp_egt=%4.0f floor=%.3f lever=%.2f fps=%.0f"
                .. " | tank_kg=%.0f/%.0f sel=%d/%d",
                e + 1, trace_t, n1[e], ind_jpt[e], volts, dbg_torque[e], dbg_spark[e], mixture[e], dbg_ff[e],
                dbg_fuelp[e], start_ff[e], dbg_before[e], dbg_burning[e], sw_lp_pump1, sw_lp_pump2, sw_lp_cock1,
                sw_lp_cock2, sw_hp_cock1, sw_hp_cock2, fuel_pump_on[0], fuel_pump_on[1], dbg_spin[0], dbg_spin[1],
                tank_pump_on[0], tank_pump_on[1], oil_psi[e], dbg_egt[e], idle_floor[e + 1], throttle_lever[e],
                frame_period > 0 and 1 / frame_period or 0, tank_kg[0], tank_kg[1], sel_left, sel_right))
        end
        if trace_t > 90 then trace_t = -1 end
    end
    for i = 1, 2 do
        if mixture[i - 1] < 0.5 then
            fuel_on[i] = 0
        elseif n1[i - 1] > FUEL_ON_RPM then
            fuel_on[i] = math.min(1, fuel_on[i] + dt / FUEL_ON_TIME)
        end
        start_ff[i - 1] = fuel_on[i]
    end
    igniter_on[0] = b(ign[1])
    igniter_on[1] = b(ign[2])

    -- fuel control unit: idle governor under the pilot's throttle lever
    override_thro = 1
    for i = 1, 2 do
        local e = i - 1
        if auto_active == 1 then throttle_lever[e] = auto_lever[e] end   -- test pilot has the throttles
        local lever = clamp(throttle_lever[e], 0, 1)
        local cranking = crank[i]
        if dbg_burning[e] == 1 and not cranking and lever < 0.05 and n1[e] > 25 then
            idle_floor[i] = clamp(idle_floor[i] + IDLE_GAIN * (idle_target() - n1[e]) * dt, 0, 0.6)
        end
        thro_use[e] = idle_floor[i] + (1 - idle_floor[i]) * lever
    end

    -- thrust at height.  X-Plane's turbojet loses thrust with height faster than the Viper:
    -- flight test 2 measured 800 lb an engine at 30,000 ft and 93.5 %, where the Dominie's
    -- 410 kt cruise at 25,000 ft needs about 1,130.  A real engine at a given mechanical RPM
    -- runs at a higher corrected speed in the cold air aloft and gives more thrust than the
    -- same RPM at sea level.  Make up the difference with an extra force that scales X-Plane's
    -- own engine thrust by theta^-1.4 (ISA temperature ratio; 1.0 at sea level, 1.38 at
    -- 30,000 ft), and burn the matching extra fuel.  Exponent EST, set from flight test 2.
    local h = math.min(math.max(press_alt, 0), 36089)
    local theta = (288.15 - 0.0019812 * h) / 288.15
    thrust_k = theta ^ -1.4
    faxil_plug = faxil_plug + faxil_prop * (thrust_k - 1)
    for e = 0, 1 do
        if dbg_burning[e] == 1 and tank_kg[e] > 0 then
            tank_kg[e] = math.max(0, tank_kg[e] - dbg_ff[e] * (thrust_k - 1) * dt)
        end
    end

    -- gear drag.  X-Plane works the drag of the gear out from the legs and tyres, and there
    -- is no setting for it.  Flight test 3 measured the gear adding about 0.049 to the drag
    -- coefficient (1,311 lb at 160 kt, a drag area of 1.40 m2), about 2.5 times what a small
    -- jet's gear gives.  Take off enough to leave about 0.020 (0.57 m2).  EST.
    local q = 0.5 * 1.225 * (ias_kt * 0.514444) ^ 2
    gear_relief = 0.83 * q * gear_deploy[1]
    faxil_plug = faxil_plug - gear_relief

    -- modelled jet pipe temperature
    local amb = oat
    for i = 1, 2 do
        local e = i - 1
        if jpt[i] == nil then jpt[i] = amb end
        local target, tau = amb, JPT_TAU_COOL
        -- learn the full-power point: full throttle on the ground, RPM steady for 3 s
        local dn = math.abs(n1[e] - last_n[i]) / math.max(dt, 1e-3)
        last_n[i] = n1[e]
        if dbg_burning[e] == 1 and throttle_lever[e] > 0.97 and n1[e] > 80 and on_ground == 1 and dn < 0.3 then
            steady_t[i] = steady_t[i] + dt
            if steady_t[i] > 3 then
                local f = math.min(1, dt / 5)
                full_n[i] = full_n[i] + (n1[e] / 100 - full_n[i]) * f
                full_ff[i] = full_ff[i] + (dbg_ff[e] - full_ff[i]) * f
            end
        else
            steady_t[i] = 0
        end
        if dbg_burning[e] == 1 then
            local k, p = jpt_coeffs(i)
            local n = math.max(n1[e], 5) / 100
            target = amb + k * dbg_ff[e] / (n ^ p)
            tau = JPT_TAU_HOT
        end
        jpt[i] = jpt[i] + (target - jpt[i]) * math.min(1, dt / tau)
        ind_jpt[e] = jpt[i]
    end

    -- lamps need a live busbar
    local p = b(powered)
    lt_starter_selected  = p * b(sw_eng_sel ~= 0)
    lt_starter_operating = p * b(operating or sw_relight1 == 1 or sw_relight2 == 1)
    local crash_cut = crash_trip == 1 and crash_iso == 0
    lt_gen1_fail = p * b(sw_gen1 == 0 or n1[0] < 35 or crash_cut)
    lt_gen2_fail = p * b(sw_gen2 == 0 or n1[1] < 35 or crash_cut)
    -- generator overheat (PN Pt I Ch 1 para 14): a temperature switch in each generator lights
    -- its GEN HOT light at 200 C.  The temperature follows the load (EST: about 160 C over the
    -- air at the 300 A red line, a few minutes to settle); a failure keeps heating it
    for g = 0, 1 do
        local turning = n1[g] > 10
        local goal = oat + (turning and (25 + 0.45 * math.abs(gen_amps[g])) or 0)
        gen_temp[g] = gen_temp[g] + (goal - gen_temp[g]) * math.min(1, dt / 240)
        if fail_gen_hot[g] == 1 and turning then gen_temp[g] = gen_temp[g] + 1.5 * dt end
        lt_gen_hot[g] = p * b(gen_temp[g] >= 200 or gen_hot_test[g] == 1)
    end
    lt_bus_low   = p * b(volts < LOW_VOLTS)
    -- inverters: each runs with its switch ON, the busbar live and no failure in X-Plane.  No 1
    -- feeds the essential AC busbars; with INV 1 switched OFF No 2 takes them over (ESS out,
    -- INV 1 stays on)
    local inv1_run = sw_inv1 == 1 and volts > 18 and fail_inv1 ~= 6
    local inv2_run = sw_inv2 == 1 and volts > 18 and fail_inv2 ~= 6
    local ess_live = inv1_run or (sw_inv1 == 0 and inv2_run)
    lt_inv1 = p * b(not inv1_run)
    lt_inv2 = p * b(not inv2_run)
    lt_ess  = p * b(not ess_live)
    lt_fuel_lp1  = p * b(sw_lp_pump1 == 0 or sw_lp_cock1 == 0)
    lt_fuel_lp2  = p * b(sw_lp_pump2 == 0 or sw_lp_cock2 == 0)
    lt_oil_lp1   = p * b(oil_psi[0] < 10)
    lt_oil_lp2   = p * b(oil_psi[1] < 10)
    for i = 0, 2 do
        local d = gear_deploy[i]
        lt_gear_green[i] = p * b(d > 0.99)
        lt_gear_red[i]   = p * b(d > 0.01 and d <= 0.99)
    end

    -- central attention-getting system: any new warning starts the red lights flashing
    local warnings = lt_gen1_fail + lt_gen2_fail + lt_bus_low + lt_fuel_lp1 + lt_fuel_lp2 + lt_oil_lp1 + lt_oil_lp2
        + lt_fire[0] + lt_fire[1] + lt_cabin_alt + lt_altr + lt_ice + lt_duct_hot
        + lt_gen_hot[0] + lt_gen_hot[1] + lt_turb_hot[0] + lt_turb_hot[1] + lt_rbay_hot + lt_ess
    if warnings > cags_seen then cags_flash = true end
    if warnings == 0 then cags_flash = false end
    cags_seen = warnings
    lt_cags = p * b(cags_flash and (clock % 0.5) < 0.25)

    -- instrument lighting and the clamped pitch that drives the horizon cards
    -- cockpit lighting (PN Pt I Ch 8 App A): PANEL lights on the INSTRUMENTS dimmer, STORM gives
    -- full brightness; with the busbar dead the EMERGENCY LIGHTS switch, on No 2 battery, gives a
    -- little light
    -- the flood lamps (cockpit.FLOODS), each group on instrument_brightness_ratio[n] for its spill
    -- lights and lenses: 1 WHITE, 2 RED (coaming), 3 ROOF (roof, CAGS and pedestal pillar lamps),
    -- 4 and 5 CHART (1st pilot, co-pilot), 6 CONTROLLERS, 7 EMERGENCY (No 2 battery), 8 STORM
    local white, red = p * sw_dimmers[1], p * sw_instr_dim
    local emerg = (sw_emerg_lts == 1 and sw_battery == 1) and 1 or 0
    inst_bright[1], inst_bright[2], inst_bright[3] = white, red, p * sw_dimmers[2]
    inst_bright[4], inst_bright[5], inst_bright[6] = p * sw_dimmers[0], p * sw_dimmers[4], p * sw_dimmers[3]
    inst_bright[7], inst_bright[8] = emerg, p * sw_storm
    -- the fluorescent legends and the lamps' jewels (LIT texture): as bright as the instrument floods
    local lit = math.max(white, red, p * sw_storm, 0.35 * emerg)
    inst_bright[0] = lit
    lt_bus_tie = p * b((sw_gen1 == 0 or n1[0] < 35) and (sw_gen2 == 0 or n1[1] < 35) or sw_bat_sel ~= 1)
    ind_pitch_pilot   = clamp(pitch_pilot, -40, 40)
    ind_pitch_copilot = clamp(pitch_copilot, -40, 40)

    -- radio controller counters (frequencies arrive in units of 10 kHz, ADF in kHz)
    set_digits(0, 5, com1_freq)
    set_digits(5, 5, nav1_freq)
    set_digits(10, 4, adf1_freq)
    set_digits(14, 3, nav1_obs % 360)
end
