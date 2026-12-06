-- Cockpit indicators and controls, first batch (PN Part I):
--
--   Ch 5  trim handwheels and indicators   the wheels and pointers move X-Plane's own elevator,
--                                          aileron and rudder trim, so joystick trim still works
--   Ch 6  stall warning                    stick shaker on the columns; two STALL TEST switches
--   Ch 2  fuel flow indicators             two 0-4 x 1,000 LB/HR dials and the FUEL GONE LB counter
--                                          (No 2 inverter), counter reset by a knob
--   Ch 3  hydraulics                       SUPPLY and BRAKES triple indicator, two FLOW magnetic
--                                          indicators, STBY HYD accumulator low-pressure light
--   Ch 12 engine fire protection           ENG 1/2 FIRE lights, SHOT 1-OFF-SHOT 2 switches, BELL
--                                          ISOLATE switches, EXT FIRED indicators, FIRE WARNING TEST
--
--   second batch:
--   Ch 1  INT START AVAILABLE light        (the battery selector lever itself is in the systems script)
--   Ch 2  FUEL TRANSFER magnetic indicator (the X-FEED/TRANSFER lever is in the systems script)
--   Ch 10 pressurisation                   CABIN HEIGHT, CABIN PRES (differential) and CABIN RATE OF
--                                          CLIMB indicators, CABIN PRES CONTROLLER, CABIN ALT
--                                          AUTO/MANUAL and CLIMB/DESCEND switches, VALVE CLOSED and
--                                          CABIN ALT lights, DUMP VALVE lever; worked through
--                                          X-Plane's own pressurisation model
--
--   third batch:
--   Ch 5  handbrake lever NORMAL / STANDBY / PARK, SBY BRAKE L and R magnetic indicators,
--         EMERG UC handle and auxiliary hydraulic handpump
--   Ch 9  oxygen: COCKPIT valve, a regulator at each pilot's station (ON/OFF, NORMAL/100%,
--         pressure gauge), OXY FLOW magnetic indicators
--   Ch 11 windscreen heating (alternator on No 2 engine), WING and TAIL fluid de-icing with its
--         contents gauge, ICE DET switch and ICE WARN light
--
--   fourth batch (changes the flying):
--   Ch 5  rudder bias: a pneumatic strut, fed from both engines' bleed, moves the rudder against
--         asymmetric thrust; RUDDER BIAS ON/OFF switch (guarded ON).  Modelled as a yaw moment
--         opposing a fraction of the thrust asymmetry
--   Ch 5  airbrake DUMP: with LANDING flap, lifting the airbrake lever past OPEN lowers the flaps
--         from 50 to 73 deg for the landing run.  Modelled as extra drag and lost lift, and the
--         flap indicator shows the extra travel
--
--   fifth batch:
--   Ch 10 air conditioning: AIR VALVES L and R (they also gate the bleed to the pressurisation),
--         AIR VALVE magnetic indicators, CABIN TEMP AUTO/MANUAL and INCREASE/DECREASE, the cabin
--         temperature selector (16-27 C), CABIN TEMP and INLET AIR indicators, IN DUCT HOT light,
--         punkah FAN switches
--
--   sixth batch:
--   Ch 11 windscreen heating as fitted: W/SCREEN HEAT POWER SUPPLY ON/-/OFF (spring-loaded; the
--         alternator on No 2 engine latches on), L and R screen switches, POWER FAIL light and a
--         SCREEN OVERHEAT light for each panel; the methanol handpump on the port console
--   Ch 12 TURB HOT lights (turbine rear bearing overheat) and R/BAY HOT (rear equipment bay),
--         both press-to-test and repeated by the CAGS
--   Ch 1  crash services: inertia switches at 3 g trip both generators and the windscreen
--         alternator and light the CRASH SERVICES warning; an isolation switch restores them
--   Ch 10 W/S DEMIST / FOOT WARM knob, EMERG AIR PULL handle (ram air when unpressurised; it
--         can only be locked again on the ground)
--   seventh batch:
--   Ch 11 windscreen wipers: a WIPERS FAST/OFF/SLOW switch for each panel and a spring-loaded PARK
--         switch beside it (blades animated; X-Plane's rain on the glass is not affected);
--         hot-rod ice detector: a vane below the port windscreen with a heater and a lamp, and the
--         ICE IND LIGHT/off/HEAT switch (HEAT spring-loaded); ice builds on the vane in icing
--   tenth batch:
--   Ch 2  FUEL TEMP indicator, FILTER ICE lights (press to test) and the FUEL DE-ICE AUTO/OFF/MANUAL
--         switch: fuel cools in flight, water in it ices the LP filters, methanol clears them
--   ninth batch:
--   Ch 9  LOX contents: X-Plane's crew bottle stands for the 10-litre LOX pack; remote OXYGEN
--         CONTENTS gauge on the port console; the regulators lose pressure when it is empty.
--         Portable oxygen set (Mk 4, 150 litres at 450 psi) on the rear bulkhead: CYL PRESS gauge,
--         supply selector NORMAL / 30,000 / 42,000 / EMER, and the 1st pilot's mask plugged in
--   Ch 12 hand fire extinguisher beside it: held on, it puts out X-Plane's smoke-in-cockpit failure
--   Failures for an instructor to set (DataRefEditor or a plugin): hs125/fail/turb_hot[2],
--   hs125/fail/rbay_hot, hs125/fail/screen[2] (1 regulator fault: the light cycles, 2 the
--   overheat relay stays open); hs125/fail/gen_hot[2] is in the systems script
--
-- Figures marked EST are not in the Pilot's Notes.

----------------------------------------------------------------------- datarefs
bus_volts   = find_dataref("sim/cockpit2/electrical/bus_volts")
sw_inv1     = find_dataref("hs125/sw/inv1")
sw_inv2     = find_dataref("hs125/sw/inv2")
sw_hp1      = find_dataref("hs125/sw/hp_cock1")
sw_hp2      = find_dataref("hs125/sw/hp_cock2")
n1          = find_dataref("sim/cockpit2/engine/indicators/N1_percent")
ff_kgs      = find_dataref("sim/cockpit2/engine/indicators/fuel_flow_kg_sec")
thrust_k    = find_dataref("hs125/eng/thrust_k")      -- systems script: extra fuel burnt at height
stall_warn  = find_dataref("sim/cockpit2/annunciators/stall_warning")
on_ground   = find_dataref("sim/flightmodel/failures/onground_any")
brake_l     = find_dataref("sim/cockpit2/controls/left_brake_ratio")
brake_r     = find_dataref("sim/cockpit2/controls/right_brake_ratio")
park_brake  = find_dataref("sim/cockpit2/controls/parking_brake_ratio")
eng_fire    = find_dataref("sim/cockpit2/annunciators/engine_fires")
extinguish  = find_dataref("sim/cockpit2/engine/actuators/fire_extinguisher_on")
gear_handle = find_dataref("sim/cockpit2/controls/gear_handle_down")
flap_ratio  = find_dataref("sim/cockpit2/controls/flap_ratio")
abrk_ratio  = find_dataref("sim/cockpit2/controls/speedbrake_ratio")
sw_battery  = find_dataref("hs125/sw/battery")
bat_sel     = find_dataref("hs125/sw/bat_sel")            -- systems script
xfeed       = find_dataref("hs125/sw/xfeed")
cab_set     = find_dataref("sim/cockpit2/pressurization/actuators/cabin_altitude_ft")
cab_vvi_set = find_dataref("sim/cockpit2/pressurization/actuators/cabin_vvi_fpm")
cab_dump    = find_dataref("sim/cockpit2/pressurization/actuators/dump_all_on")
bleed_mode  = find_dataref("sim/cockpit2/pressurization/actuators/bleed_air_mode")
cab_alt     = find_dataref("sim/cockpit2/pressurization/indicators/cabin_altitude_ft")
cab_vvi     = find_dataref("sim/cockpit2/pressurization/indicators/cabin_vvi_fpm")
cab_diff    = find_dataref("sim/cockpit2/pressurization/indicators/pressure_diffential_psi")
outflow     = find_dataref("sim/cockpit2/pressurization/indicators/outflow_valve")
o2_valve    = find_dataref("sim/cockpit2/oxygen/actuators/o2_valve_on")
o2_demand   = find_dataref("sim/cockpit2/oxygen/actuators/demand_flow_setting")
ws_heat     = find_dataref("sim/cockpit2/ice/ice_window_heat_on")
surf_heat   = find_dataref("sim/cockpit2/ice/ice_surfce_heat_on")
ice_ann     = find_dataref("sim/cockpit2/annunciators/ice")
gear_deploy = find_dataref("sim/flightmodel2/gear/deploy_ratio")
point_thrust = find_dataref("sim/flightmodel/engine/POINT_thrust")
n_plug      = find_dataref("sim/flightmodel/forces/N_plug_acf")
faxil_plug  = find_dataref("sim/flightmodel/forces/faxil_plug_acf")
fnrml_plug  = find_dataref("sim/flightmodel/forces/fnrml_plug_acf")
flap_deg    = find_dataref("sim/flightmodel2/wing/flap1_deg")
ias_kt      = find_dataref("sim/flightmodel/position/indicated_airspeed")

local function rw() end
-- switches
stall_test   = create_dataref("hs125/sw/stall_test", "array[2]")        -- spring-loaded, held = 1
fire_test    = create_dataref("hs125/sw/fire_test", "array[2]")
mach_test    = create_dataref("hs125/sw/mach_test", "number")           -- MACH/ASI TEST held (roof)
lt_door_open = create_dataref("hs125/lt/door_open", "number")           -- pressure DOOR OPEN light
pressn_oride = create_dataref("hs125/sw/pressn_oride", "number", function() end)   -- PRESSN O'RIDE lever, 1 down
door_ratio_p = find_dataref("hs125/door/ratio")                         -- entry door (cabin script)
fire_shot    = create_dataref("hs125/sw/fire_shot", "array[2]", rw)      -- 0 SHOT 1, 1 OFF, 2 SHOT 2
fire_guard   = create_dataref("hs125/ui/fire_guard", "array[2]", rw)    -- striped guard over each SHOT selector: 1 lifted
yoke_hide    = create_dataref("hs125/ui/yoke_hide", "array[2]", rw)      -- 1: that control column hidden (click its boot)
uc_override  = create_dataref("hs125/sw/uc_override", "number", rw)    -- undercarriage override lever, 1 down (override)
-- roof panel LIGHTS (overhead photograph): anti-collision Upper and Lower, WHITE / OFF / RED;
-- taxi and landing lights left and right
acoll        = create_dataref("hs125/sw/acoll", "array[2]", rw)       -- 0 WHITE, 1 OFF, 2 RED: that beacon's colour
sw_taxi      = create_dataref("hs125/sw/taxi", "array[2]", rw)
sw_landing   = create_dataref("hs125/sw/landing", "array[2]", rw)
sw_cab_stby  = create_dataref("hs125/sw/cabin_stby", "number", rw)
sw_wing_lt   = create_dataref("hs125/sw/wing_light", "number", rw)
sw_masts     = create_dataref("hs125/sw/pitot_masts", "number", rw)
vent_open    = create_dataref("hs125/ui/vent_open", "array[2]", rw)   -- glareshield punkah louvres, 1 open
vent_aim     = create_dataref("hs125/ui/vent_aim", "array[2]", rw)    -- their swivel, -1..1
gear_lock    = create_dataref("hs125/ui/gear_lock", "number", rw)    -- undercarriage indicator locking knob
x_beacon     = find_dataref("sim/cockpit2/switches/beacon_on")
x_strobe     = find_dataref("sim/cockpit2/switches/strobe_lights_on")
x_taxi       = find_dataref("sim/cockpit2/switches/taxi_light_on")
x_landing    = find_dataref("sim/cockpit2/switches/landing_lights_on")
x_land_sw    = find_dataref("sim/cockpit2/switches/landing_lights_switch")
x_generic    = find_dataref("sim/cockpit2/switches/generic_lights_switch")     -- [0] the WING light
ts_sw        = find_dataref("hs125/sw/ts")
hor_sw       = find_dataref("hs125/sw/horizon")
for k = 0, 1 do
    create_command("hs125/lights/acoll" .. k .. "_up", "Anti-collision switch up (towards WHITE)",
        function(phase) if phase == 0 then acoll[k] = math.max(0, acoll[k] - 1) end end)
    create_command("hs125/lights/acoll" .. k .. "_down", "Anti-collision switch down (towards RED)",
        function(phase) if phase == 0 then acoll[k] = math.min(2, acoll[k] + 1) end end)
end
gang_prev = { ts = -1, hor = -1 }

-- each anti-collision beacon shows the colour its own selector is set to (the user): the
-- exterior's generic lights [1] [2] (Upper red, white) and [3] [4] (Lower), flashed here as a
-- rotating beacon, about 45 a minute, the two out of step
TAXI_GEN = { [0] = 5, [1] = 6 }     -- generic_lights_switch of the left and right taxy lamps
ACOLL_GEN = { [0] = { 1, 2 }, [1] = { 3, 4 } }
acoll_t = 0

function roof_lights()
    acoll_t = acoll_t + SIM_PERIOD
    for k = 0, 1 do
        local c = math.cos(2 * math.pi * (0.75 * acoll_t + 0.37 * k))
        local b = c > 0 and c ^ 6 or 0
        x_generic[ACOLL_GEN[k][1]] = acoll[k] == 2 and b or 0
        x_generic[ACOLL_GEN[k][2]] = acoll[k] == 0 and b or 0
    end
    -- X-Plane's own switches (for ATC and anything else that reads them): beacon on when
    -- either is lit; there are no separate strobes
    x_beacon = (acoll[0] ~= 1 or acoll[1] ~= 1) and 1 or 0
    x_strobe = 0
    x_taxi = (sw_taxi[0] == 1 or sw_taxi[1] == 1) and 1 or 0
    -- each lamp on its own switch: landing lamps are landing_lights_switch[0, 1] (not
    -- landing_lights_on, which X-Plane ties to the first lamp); X-Plane has a single taxi
    -- switch, so the taxy lamps are generic lights [TAXI_GEN]
    x_land_sw[0] = sw_landing[0]; x_land_sw[1] = sw_landing[1]
    x_generic[TAXI_GEN[0]] = sw_taxi[0]; x_generic[TAXI_GEN[1]] = sw_taxi[1]
    x_generic[0] = sw_wing_lt
    -- the INSTRUMENTS gang bar: the T & S and HORIZON switches move together
    if gang_prev.ts >= 0 then
        if ts_sw ~= gang_prev.ts then hor_sw = ts_sw elseif hor_sw ~= gang_prev.hor then ts_sw = hor_sw end
    end
    gang_prev.ts, gang_prev.hor = ts_sw, hor_sw
end
bell_isolate = create_dataref("hs125/sw/bell_isolate", "array[2]", rw)   -- 1 = ISOLATE
-- indications
shaker       = create_dataref("hs125/ind/shaker", "number")             -- column shake, degrees
fuel_flow    = create_dataref("hs125/ind/fuel_flow", "array[2]")        -- lb/h as indicated
fuel_gone_d  = create_dataref("hs125/ind/fuel_gone_digits", "array[3]") -- hundreds, tens, units of 10 lb
hyd_press    = create_dataref("hs125/ind/hyd_psi", "array[3]")          -- SUPPLY, brakes port, brakes stbd
hyd_flow     = create_dataref("hs125/ind/hyd_flow", "array[2]")         -- 0 striped (no power), 1 NORM, 2 FAIL
lt_stby_hyd  = create_dataref("hs125/lt/stby_hyd_lp", "number")
lt_fire      = create_dataref("hs125/lt/fire", "array[2]")
ext_fired    = create_dataref("hs125/ind/ext_fired", "array[2]")        -- per bottle, 1 = fired (amber)
lt_int_start = create_dataref("hs125/lt/int_start", "number")
fuel_xfer    = create_dataref("hs125/ind/fuel_transfer", "number")      -- 0 striped, 1 SHUT, 2 OPEN
cab_ctrl     = create_dataref("hs125/sw/cabin_set", "number", rw)       -- CABIN PRES CONTROLLER, ft
cab_auto     = create_dataref("hs125/sw/cabin_auto", "number", rw)      -- 1 AUTO, 0 MANUAL
cab_climb    = create_dataref("hs125/sw/cabin_climb", "number")         -- spring: -1 DESCEND, 0, +1 CLIMB
dump_lever   = create_dataref("hs125/sw/dump_valve", "number", rw)      -- 1 = OPEN (normally wire-locked SHUT)
lt_valve     = create_dataref("hs125/lt/valve_closed", "number")
lt_cabin_alt = create_dataref("hs125/lt/cabin_alt", "number")
cab_ind      = create_dataref("hs125/ind/cabin", "array[3]")            -- height ft, diff psi, rate ft/min
handbrake    = create_dataref("hs125/sw/handbrake", "number", rw)       -- 0 NORMAL, 1 STANDBY, 2 PARK
sby_brake    = create_dataref("hs125/ind/sby_brake", "array[2]")        -- 0 blank, 1 ON
emerg_uc     = create_dataref("hs125/sw/emerg_uc", "number", rw)        -- EMERG UC handle pulled
handpump     = create_dataref("hs125/ind/handpump", "number")           -- handle angle for the animation
oxy_cockpit  = create_dataref("hs125/sw/oxy_cockpit", "number", rw)     -- OXYGEN COCKPIT valve
oxy_reg      = create_dataref("hs125/sw/oxy_reg", "array[2]", rw)       -- regulator ON/OFF, pilot and co-pilot
oxy_100      = create_dataref("hs125/sw/oxy_100", "array[2]", rw)       -- 1 = 100% OXYGEN
oxy_press    = create_dataref("hs125/ind/oxy_press", "array[2]")        -- regulator pressure, psi
oxy_flow     = create_dataref("hs125/ind/oxy_flow", "array[2]")         -- 0 black, 1 white (inhaling)
ws_side      = create_dataref("hs125/sw/ws_side", "array[2]", rw)       -- W/SCREEN HEAT L, R: 1 ON
ws_power     = create_dataref("hs125/sw/ws_power", "number")            -- POWER SUPPLY: spring, +1 ON, -1 OFF held
lt_screen    = create_dataref("hs125/lt/screen_overheat", "array[2]")
meth_pump    = create_dataref("hs125/ind/methanol_pump", "number")      -- plunger travel, for the animation
fail_turb    = create_dataref("hs125/fail/turb_hot", "array[2]", rw)
fail_rbay    = create_dataref("hs125/fail/rbay_hot", "number", rw)
fail_screen  = create_dataref("hs125/fail/screen", "array[2]", rw)
turb_test    = create_dataref("hs125/sw/turb_test", "array[2]")         -- press-to-test, held
rbay_test    = create_dataref("hs125/sw/rbay_test", "number")
lt_turb_hot  = create_dataref("hs125/lt/turb_hot", "array[2]")
lt_rbay_hot  = create_dataref("hs125/lt/rbay_hot", "number")
crash_trip   = create_dataref("hs125/elec/crash_trip", "number")        -- latched by the inertia switches
crash_iso    = create_dataref("hs125/sw/crash_isolate", "number", rw)
lt_crash     = create_dataref("hs125/lt/crash", "number")
demist       = create_dataref("hs125/sw/demist", "number", rw)          -- 0 W/S DEMIST, 1 FOOT WARM
emerg_air    = create_dataref("hs125/sw/emerg_air", "number", rw)       -- EMERG AIR PULL handle, 1 pulled
wiper_sw     = create_dataref("hs125/sw/wiper", "array[2]", rw)         -- L, R: 1 FAST, 0 OFF, -1 SLOW
wiper_park   = create_dataref("hs125/sw/wiper_park", "array[2]")        -- spring-loaded PARK, held
wiper_deg    = create_dataref("hs125/ind/wiper_deg", "array[2]")        -- blade angle from parked
rod_sw       = create_dataref("hs125/sw/ice_rod", "number")             -- 1 LIGHT, 0 off, -1 HEAT (spring)
rod_ice      = create_dataref("hs125/ind/rod_ice", "number")            -- ice on the vane, 0..1
lt_rod       = create_dataref("hs125/lt/ice_rod", "number")             -- vane lamp
lox_rem      = find_dataref("sim/cockpit2/oxygen/indicators/o2_bottle_rem_liter")
lox_cap      = find_dataref("sim/aircraft/overflow/acf_o2_bottle_cap_liters")
smoke        = find_dataref("sim/operation/failures/rel_smoke_cpit")
lox_ind      = create_dataref("hs125/ind/lox", "number")                 -- OXYGEN CONTENTS, 0..1 (FULL)
port_sel     = create_dataref("hs125/sw/port_o2_sel", "number", rw)      -- 0 NORMAL, 1 30,000, 2 42,000, 3 EMER
port_use     = create_dataref("hs125/sw/port_o2_use", "number", rw)      -- 1st pilot's mask on the portable set
port_psi     = create_dataref("hs125/ind/port_o2_psi", "number")         -- CYL PRESS
ext_use      = create_dataref("hs125/sw/extinguisher", "number")         -- hand extinguisher held on
ext_left     = create_dataref("hs125/ind/extinguisher", "number")        -- contents left, 0..1
g_nrml       = find_dataref("sim/flightmodel/forces/g_nrml")
crashed      = find_dataref("sim/flightmodel2/misc/has_crashed")
window_ice   = find_dataref("sim/flightmodel/failures/window_ice")
sw_deice     = create_dataref("hs125/sw/wing_tail", "number", rw)
deice_prime  = create_dataref("hs125/sw/deice_prime", "number", rw)  -- AIRFRAME DE-ICE time switch: minutes left, 0-8
sw_ice_det   = create_dataref("hs125/sw/ice_det", "number", rw)
deice_fluid  = create_dataref("hs125/ind/deice_fluid", "number")        -- gallons
lt_altr      = create_dataref("hs125/lt/altr_fail", "number")
lt_ice       = create_dataref("hs125/lt/ice_warn", "number")
air_valve    = create_dataref("hs125/sw/air_valve", "array[2]", rw)     -- AIR VALVES L, R: 1 OPEN
air_valve_mi = create_dataref("hs125/ind/air_valve", "array[2]")        -- 0 striped, 1 SHUT, 2 OPEN
temp_auto    = create_dataref("hs125/sw/temp_auto", "number", rw)       -- CABIN TEMP 1 AUTO, 0 MANUAL
temp_incdec  = create_dataref("hs125/sw/temp_incdec", "number")         -- spring: -1 DECREASE, +1 INCREASE
temp_sel     = create_dataref("hs125/sw/temp_sel", "number", rw)        -- selector, deg C (16-27)
fans         = create_dataref("hs125/sw/fan", "array[2]", rw)
cabin_temp   = create_dataref("hs125/ind/cabin_temp", "number")
duct_temp    = create_dataref("hs125/ind/duct_temp", "number")
lt_duct_hot  = create_dataref("hs125/lt/duct_hot", "number")
-- sound triggers for the FMOD bank (src/fmod): one dataref per sound, so the .snd file needs no logic
snd_bell     = create_dataref("hs125/snd/fire_bell", "number")
snd_horn     = create_dataref("hs125/snd/horn", "number")
snd_shaker   = create_dataref("hs125/snd/shaker", "number")
snd_gear_mov = create_dataref("hs125/snd/gear_moving", "number")
snd_flap_mov = create_dataref("hs125/snd/flap_moving", "number")
snd_roll_kt  = create_dataref("hs125/snd/roll_kt", "number")      -- ground speed while on the wheels
gs_ms        = find_dataref("sim/flightmodel/position/groundspeed")
mach_no      = find_dataref("sim/flightmodel/misc/machno")
stall_warn2  = find_dataref("sim/cockpit2/annunciators/stall_warning")
sw_rud_bias  = create_dataref("hs125/sw/rudder_bias", "number", rw)     -- 1 ON (guarded)
rud_bias_guard = create_dataref("hs125/ui/rud_bias_guard", "number", rw)   -- its red guard: 1 lifted
rud_bias_n   = create_dataref("hs125/ind/rudder_bias_nm", "number")     -- yaw moment applied, N m
sw_dump      = create_dataref("hs125/sw/dump", "number", rw)            -- airbrake lever lifted to DUMP
dump_deg     = create_dataref("hs125/ind/dump_deg", "number")           -- extra flap, 0..23
flap_ind     = create_dataref("hs125/ind/flap_deg", "number")           -- flap indicator, 0..73
-- tenth batch: fuel temperature and fuel filter de-icing (PN Pt I Ch 2 paras 4, 12-14)
sw_fuel_deice = create_dataref("hs125/sw/fuel_deice", "number", rw)     -- 0 MANUAL, 1 OFF, 2 AUTO
fuel_temp     = create_dataref("hs125/ind/fuel_temp", "number")         -- FUEL TEMP pointer, deg C
lt_filter_ice1 = create_dataref("hs125/lt/filter_ice1", "number")
lt_filter_ice2 = create_dataref("hs125/lt/filter_ice2", "number")
filter_ice    = create_dataref("hs125/ind/filter_ice", "array[2]")      -- 0..1 of each LP filter blocked
meth_qty      = create_dataref("hs125/ind/methanol_gal", "number")      -- fluid left in the methanol tank
deice_pump    = create_dataref("hs125/ind/fuel_deice_pump", "number")   -- 1 while a methanol pump runs
on_ground_any = find_dataref("sim/flightmodel/failures/onground_any")

local function clamp(v, lo, hi) if v < lo then return lo elseif v > hi then return hi else return v end end
local function b(x) if x then return 1 else return 0 end end
local function toward(v, goal, step)
    if v < goal then return math.min(goal, v + step) else return math.max(goal, v - step) end
end

----------------------------------------------------------------------- state
local HYD_MAX, HYD_CUTIN = 3000, 2475          -- psi, cut-out and cut-in (PN Pt I Ch 3 para 4(b))
local BRAKE_MAX = 1300                          -- psi applied at full pedal (EST)
local FLOW_RPM = 30                             -- % below which a pump's flow is too low (EST)
local fuel_gone, clock = 0, 0
local supply, stby_acc = 0, 0
local bottle_full = { true, true }
local shot_prev = { 1, 1 }
local prev = {}

----------------------------------------------------------------------- commands
local function hold(arr, i)
    return function(phase) arr[i] = (phase ~= 2) and 1 or 0 end
end
create_command("hs125/stall/test1", "STALL warning TEST 1 (hold)", hold(stall_test, 0))
create_command("hs125/stall/test2", "STALL warning TEST 2 (hold)", hold(stall_test, 1))
create_command("hs125/fire/test1", "FIRE WARNING 1 TEST (hold)", hold(fire_test, 0))
create_command("hs125/test/mach_asi", "MACH/ASI TEST: sounds the overspeed horn (hold)",
    function(phase) mach_test = (phase ~= 2) and 1 or 0 end)
local horn_isolated = false
horn_iso_held = create_dataref("hs125/cab/horn_iso_held", "number")    -- 1 while HORN ISOLATE is pressed (its travel and click)
create_command("hs125/cab/horn_isolate", "HORN ISOLATE: silence the cabin altitude horn",
    function(phase)
        if phase == 0 then horn_isolated = true end
        horn_iso_held = (phase ~= 2) and 1 or 0
    end)
create_command("hs125/fire/test2", "FIRE WARNING 2 TEST (hold)", hold(fire_test, 1))
create_command("hs125/fuel/gone_reset", "FUEL GONE counter: reset to zero",
    function(phase) if phase == 0 then fuel_gone = 0 end end)
create_command("hs125/brake/handbrake_aft", "Handbrake lever aft a notch (STANDBY, then PARK)",
    function(phase) if phase == 0 then handbrake = clamp(handbrake + 1, 0, 2) end end)
create_command("hs125/brake/handbrake_fwd", "Handbrake lever forward a notch",
    function(phase) if phase == 0 then handbrake = clamp(handbrake - 1, 0, 2) end end)
create_command("hs125/gear/handpump", "Auxiliary hydraulic handpump: one stroke",
    function(phase) if phase == 0 then pump_strokes_pending = pump_strokes_pending + 1 end end)
create_command("hs125/brake/dump", "Airbrake lever: lift to DUMP (or back to OPEN)",
    function(phase) if phase == 0 then sw_dump = 1 - sw_dump end end)
create_command("hs125/temp/increase", "CABIN TEMP INCREASE (manual, hold)",
    function(phase) temp_incdec = (phase ~= 2) and 1 or 0 end)
create_command("hs125/temp/decrease", "CABIN TEMP DECREASE (manual, hold)",
    function(phase) temp_incdec = (phase ~= 2) and -1 or 0 end)
create_command("hs125/temp/sel_up", "Cabin temperature selector towards HOT",
    function(phase) if phase ~= 2 then temp_sel = math.min(27, temp_sel + 0.5) end end)
create_command("hs125/temp/sel_down", "Cabin temperature selector towards COOL",
    function(phase) if phase ~= 2 then temp_sel = math.max(16, temp_sel - 0.5) end end)
create_command("hs125/cabin/set_up", "CABIN PRES CONTROLLER: cabin height +500 ft",
    function(phase) if phase == 0 then cab_ctrl = clamp(cab_ctrl + 500, -1000, 10000) end end)
create_command("hs125/cabin/set_down", "CABIN PRES CONTROLLER: cabin height -500 ft",
    function(phase) if phase == 0 then cab_ctrl = clamp(cab_ctrl - 500, -1000, 10000) end end)
create_command("hs125/ws/power_on", "W/SCREEN HEAT POWER SUPPLY: hold ON (spring-loaded)",
    function(phase) ws_power = (phase ~= 2) and 1 or 0 end)
create_command("hs125/ws/power_off", "W/SCREEN HEAT POWER SUPPLY: hold OFF (spring-loaded)",
    function(phase) ws_power = (phase ~= 2) and -1 or 0 end)
local filter_test = { 0, 0 }
create_command("hs125/test/filter_ice1", "FILTER ICE 1 light: press to test", hold(filter_test, 1))
create_command("hs125/test/filter_ice2", "FILTER ICE 2 light: press to test", hold(filter_test, 2))
create_command("hs125/fuel/deice_up", "FUEL DE-ICE switch towards AUTO",
    function(phase) if phase == 0 then sw_fuel_deice = math.min(2, sw_fuel_deice + 1) end end)
create_command("hs125/fuel/deice_down", "FUEL DE-ICE switch towards MANUAL",
    function(phase) if phase == 0 then sw_fuel_deice = math.max(0, sw_fuel_deice - 1) end end)
create_command("hs125/ws/methanol", "Windscreen methanol de-icing handpump: one stroke",
    function(phase) if phase == 0 then meth_strokes = meth_strokes + 1 end end)
create_command("hs125/test/turb1", "TURB 1 HOT light: press to test", hold(turb_test, 0))
create_command("hs125/test/turb2", "TURB 2 HOT light: press to test", hold(turb_test, 1))
create_command("hs125/test/rbay", "R/BAY HOT light: press to test",
    function(phase) rbay_test = (phase ~= 2) and 1 or 0 end)
for w = 0, 1 do
    local side = (w == 0) and "L" or "R"
    create_command("hs125/wiper/" .. side:lower() .. "_up", "WIPERS " .. side .. ": towards FAST",
        function(phase) if phase == 0 then wiper_sw[w] = clamp(wiper_sw[w] + 1, -1, 1) end end)
    create_command("hs125/wiper/" .. side:lower() .. "_down", "WIPERS " .. side .. ": towards SLOW",
        function(phase) if phase == 0 then wiper_sw[w] = clamp(wiper_sw[w] - 1, -1, 1) end end)
    create_command("hs125/wiper/" .. side:lower() .. "_park", "WIPERS " .. side .. " PARK (hold, with the switch OFF)",
        hold(wiper_park, w))
end
create_command("hs125/icerod/light", "Ice detector ICE IND: LIGHT on / off",
    function(phase) if phase == 0 then rod_sw = (rod_sw == 1) and 0 or 1 end end)
create_command("hs125/icerod/heat", "Ice detector ICE IND: hold to HEAT (sheds the ice)",
    function(phase) if phase ~= 2 then rod_sw = -1 elseif rod_sw == -1 then rod_sw = 0 end end)
create_command("hs125/o2/port_sel_right", "Portable oxygen set selector clockwise (NORMAL, 30,000, 42,000, EMER)",
    function(phase) if phase == 0 then port_sel = clamp(port_sel + 1, 0, 3) end end)
create_command("hs125/o2/port_sel_left", "Portable oxygen set selector anticlockwise",
    function(phase) if phase == 0 then port_sel = clamp(port_sel - 1, 0, 3) end end)
create_command("hs125/o2/port_use", "1st pilot's mask: plug into the portable oxygen set, or back into the regulator",
    function(phase) if phase == 0 then port_use = 1 - port_use end end)
create_command("hs125/fire/hand_ext", "Hand fire extinguisher: hold to operate",
    function(phase) ext_use = (phase ~= 2) and 1 or 0 end)
create_command("hs125/deice/prime_up", "AIRFRAME DE-ICE time switch: a minute more (0-8)",
    function(phase) if phase == 0 then deice_prime = math.min(8, math.floor(deice_prime + 1)) end end)
create_command("hs125/deice/prime_down", "AIRFRAME DE-ICE time switch: a minute less",
    function(phase) if phase == 0 then deice_prime = math.max(0, math.ceil(deice_prime - 1)) end end)
create_command("hs125/cabin/climb", "CABIN ALT CLIMB (manual, hold)", function(phase) cab_climb = (phase ~= 2) and 1 or 0 end)
create_command("hs125/cabin/descend", "CABIN ALT DESCEND (manual, hold)", function(phase) cab_climb = (phase ~= 2) and -1 or 0 end)
for e = 0, 1 do
    create_command("hs125/fire/shot" .. (e + 1) .. "_up", "Engine " .. (e + 1) .. " SHOT selector towards SHOT 2",
        function(phase) if phase == 0 and fire_guard[e] > 0.5 then fire_shot[e] = clamp(fire_shot[e] + 1, 0, 2) end end)
    create_command("hs125/fire/shot" .. (e + 1) .. "_down", "Engine " .. (e + 1) .. " SHOT selector towards SHOT 1",
        function(phase) if phase == 0 and fire_guard[e] > 0.5 then fire_shot[e] = clamp(fire_shot[e] - 1, 0, 2) end end)
    -- the guard must be lifted before the selector can be moved; it drops back only with the selector at OFF
    create_command("hs125/fire/guard" .. (e + 1), "Engine " .. (e + 1) .. " extinguisher guard: lift or close",
        function(phase) if phase == 0 and (fire_guard[e] < 0.5 or fire_shot[e] == 1) then fire_guard[e] = 1 - fire_guard[e] end end)
end

local MANUAL_RATE = 500          -- ft/min of cabin height while CLIMB or DESCEND is held (EST)
local CABIN_WARN = 9300          -- ft, CABIN ALT light and horn (PN Pt I Ch 10 para 12: 9,300 +- 300 ft)
local manual_target, was_manual = 0, false
pump_strokes_pending = 0
local aux_fluid = 1.0             -- auxiliary system: one gear extension and one flap selection
local pump_anim = 0
local breath = 0
local ice_hold = 0
local tcv = 0.4                    -- temperature control valve, 0 full cold .. 1 full hot
oat_c = find_dataref("sim/cockpit2/temperature/outside_air_temp_degc")
local ENGINE_ARM = 4.6 * 0.3048    -- m, nacelle centreline from the aircraft centreline
local BIAS_FRAC = 0.7              -- share of the thrust-asymmetry yaw the bias cancels (EST)
local DUMP_EXTRA = 23              -- deg, 50 to 73 (PN Pt I Ch 5 para 6(b))
local DUMP_RATE = 23 / 4           -- deg/s (EST)
local DUMP_DCD, DUMP_DCL = 0.08, -0.35   -- at full DUMP, on the wing area (EST)
local S_WING = 32.8                -- m2
local FLUID_GAL = 2.75            -- de-icing tank (PN Pt I Ch 11 para 5): about an hour
meth_strokes = 0
local METH_GAL = 1.0               -- fuel filter / windscreen methanol tank (PN Pt I Ch 2 para 4(c))
local METH_STROKE = 0.01           -- gal a stroke (EST)
local meth_fluid, meth_anim = METH_GAL, 0
local altr_on = false              -- windscreen alternator latched on
local screen_t = { 15, 15 }        -- windscreen panel temperature, deg C
local relay_open = { false, false }
local turb_heat = { 0, 0 }         -- 0..1, bearing cooling air over its limit
local rbay_heat = 0
local g_avg = 1
local PORT_L = 150                 -- portable set, litres at 450 psi (PN Pt I Ch 9 para 8)
local port_l = PORT_L
local EXT_S = 12                    -- hand extinguisher, seconds of discharge (EST)
local smoke_out = 0
local WIPE_DEG = 150               -- blade sweep (the user; cockpit.WIPER_SWEEP)
local WIPE_HZ = { [1] = 1.0, [-1] = 0.6 }    -- FAST and SLOW, sweeps there and back a second (EST)
local wipe_phase = { 0, 0 }

local function pressurisation(dt, dc)
    -- engine bleed into the cabin from whichever engines are running
    local run1, run2 = n1[0] > 35 and air_valve[0] == 1, n1[1] > 35 and air_valve[1] == 1
    bleed_mode = (run1 and run2) and 2 or (run1 and 1 or (run2 and 3 or 0))
    local auto = cab_auto == 1 and dc
    if auto then
        cab_set = cab_ctrl
        was_manual = false
    else
        -- MANUAL (or no power to the controller): the discharge valve is moved by hand,
        -- starting from wherever the cabin is
        if not was_manual then manual_target = cab_alt; was_manual = true end
        manual_target = manual_target + cab_climb * MANUAL_RATE / 60 * dt
        cab_set = manual_target
    end
    cab_vvi_set = 500
    -- PRESSN O'RIDE (para 9(b)): lever down disconnects the actuator and a spring strut shuts the
    -- discharge valve, whatever the controller asks
    if pressn_oride == 1 then cab_set = -2000; cab_vvi_set = 2000 end
    cab_dump = dump_lever
    lt_valve = b(dc and outflow < 0.02)
    lt_cabin_alt = b(dc and cab_alt > CABIN_WARN)
    if cab_alt < CABIN_WARN - 300 then horn_isolated = false end      -- ready to sound again
    -- pressure DOOR OPEN (Fig C item 23): the entry door not shut
    local dr = door_ratio_p
    lt_door_open = b(dc and type(dr) == "number" and dr > 0.01)
    cab_ind[0], cab_ind[1], cab_ind[2] = cab_alt, cab_diff, cab_vvi
end

local last_gear, last_flap = 0, 0
function sounds(dt, dc)
    -- fire bell (PN Pt I Ch 12 para 2): with either FIRE light, unless that engine's bell is isolated
    snd_bell = b(dc and ((lt_fire[0] == 1 and bell_isolate[0] == 0) or (lt_fire[1] == 1 and bell_isolate[1] == 0)))
    -- warning horn (PN Pt I Ch 5 para 10(c), Ch 6 para 7): APPROACH or LANDING flap without all
    -- three legs locked down, or over about 300 kt / M0.735
    local gear_down = gear_deploy[0] > 0.99 and gear_deploy[1] > 0.99 and gear_deploy[2] > 0.99
    local horn = (flap_ratio > 0.5 and not gear_down) or ias_kt > 300 or mach_no > 0.735 or mach_test == 1
        or (lt_cabin_alt == 1 and not horn_isolated)    -- cabin altitude (Ch 10 para 12), until HORN ISOLATE
    snd_horn = b(dc and horn)
    snd_shaker = b(dc and (stall_warn2 == 1 or stall_test[0] == 1 or stall_test[1] == 1))
    -- motors running while the legs or flaps are moving
    local g = gear_deploy[0] + gear_deploy[1] + gear_deploy[2]
    snd_gear_mov = b(math.abs(g - last_gear) > 0.0005 * dt * 60)
    last_gear = g
    snd_flap_mov = b(math.abs(flap_deg[0] - last_flap) > 0.01)
    last_flap = flap_deg[0]
    snd_roll_kt = (on_ground == 1) and gs_ms * 1.943844 or 0
end

function fifth_batch(dt, dc)
    -- air conditioning (PN Pt I Ch 10 paras 3-5): bleed through the AIR VALVES; the temperature
    -- control valve mixes hot by-pass air with air from the heat exchanger and cold air unit.
    -- AUTO holds the selected cabin temperature with the duct between 5 and 80 C; MANUAL moves
    -- the valve directly and has no limit, so the duct can overheat (IN DUCT HOT above 95 C)
    local flow = 0
    for e = 0, 1 do
        air_valve_mi[e] = dc and ((air_valve[e] == 1) and 2 or 1) or 0
        if air_valve[e] == 1 and n1[e] > 35 then flow = flow + 0.5 end
    end
    local hot, cold = 180, 2                                 -- deg C at the two ends of the valve (EST)
    if temp_auto == 1 and dc then
        local want = clamp(temp_sel + 3 * (temp_sel - cabin_temp), 5, 80)
        tcv = toward(tcv, (want - cold) / (hot - cold), 0.02 * dt)
    elseif dc then
        tcv = clamp(tcv + temp_incdec * 0.03 * dt, 0, 1)
    end
    local supply = (flow > 0) and (cold + (hot - cold) * tcv) or cabin_temp
    duct_temp = duct_temp + (supply - duct_temp) * math.min(1, dt / 20)
    cabin_temp = cabin_temp + ((duct_temp - cabin_temp) * flow / 300 + (oat_c - cabin_temp) / 1800) * dt
    lt_duct_hot = b(dc and duct_temp > 95)
end

function fourth_batch(dt, dc)
    -- rudder bias: needs the busbar for the solenoid valve to stay shut (switch ON) and bleed
    -- from either engine; the strut's push follows the difference in engine thrust
    local t1, t2 = point_thrust[0] * thrust_k, point_thrust[1] * thrust_k
    local bleed = n1[0] > 35 or n1[1] > 35
    if sw_rud_bias == 1 and dc and bleed then
        rud_bias_n = -BIAS_FRAC * (t1 - t2) * ENGINE_ARM     -- No 1 (port) stronger yaws right: push left
    else
        rud_bias_n = 0
    end
    n_plug = n_plug + rud_bias_n
    -- DUMP: only with the airbrake lever fully aft and LANDING flap selected
    local can_dump = sw_dump == 1 and abrk_ratio > 0.95 and flap_deg[0] > 49
    if sw_dump == 1 and abrk_ratio < 0.9 then sw_dump = 0 end              -- lever forward again
    dump_deg = toward(dump_deg, can_dump and DUMP_EXTRA or 0, DUMP_RATE * dt)
    flap_ind = flap_deg[0] + dump_deg
    local k = dump_deg / DUMP_EXTRA
    if k > 0 then
        local q = 0.5 * 1.225 * (ias_kt * 0.514444) ^ 2
        faxil_plug = faxil_plug + DUMP_DCD * k * q * S_WING
        fnrml_plug = fnrml_plug + DUMP_DCL * k * q * S_WING
    end
end

function sixth_batch(dt, dc)
    local ac = dc and (sw_inv1 == 1 or sw_inv2 == 1)
    -- crash services (PN Pt I Ch 1 para 19): the inertia switches operate at 3 g (filtered over
    -- a tenth of a second, so a single bounce does not trip them), as does a crash; both
    -- supplies trip, taking both generators (systems script) and the windscreen alternator off line
    g_avg = g_avg + (g_nrml - g_avg) * math.min(1, dt / 0.1)
    if g_avg > 3 or crashed == 1 then crash_trip = 1 end
    local crash_cut = crash_trip == 1 and crash_iso == 0
    lt_crash = b(crash_trip == 1)
    -- windscreen heating (PN Pt I Ch 11 paras 8, 13, 17-19): the alternator on No 2 engine is
    -- latched on by holding POWER SUPPLY to ON and off by holding OFF; POWER FAIL whenever it
    -- gives no output.  L and R switches feed each panel through a regulator (on AC) and an
    -- overheat relay; on the ground the control unit allows a third of full heat.
    if ws_power == 1 and n1[1] > 35 and dc and not crash_cut then altr_on = true end
    if ws_power == -1 or n1[1] < 35 or crash_cut then altr_on = false end
    lt_altr = b(dc and not altr_on)
    local any = false
    for s = 0, 1 do
        local k = s + 1
        local fed = altr_on and ws_side[s] == 1 and not relay_open[k]
        local regulated = ac and fail_screen[s] == 0
        if fed and regulated then
            local goal = (on_ground == 1) and 25 or 35                       -- deg C (EST)
            screen_t[k] = toward(screen_t[k], goal, 0.2 * dt)
        elseif fed then
            screen_t[k] = screen_t[k] + 0.5 * dt                             -- regulator failed: runaway
        else
            screen_t[k] = toward(screen_t[k], oat_c, 0.25 * dt)                -- glass cools (EST)
        end
        if screen_t[k] > 60 or fail_screen[s] == 2 then relay_open[k] = true
        elseif screen_t[k] < 45 then relay_open[k] = false end
        lt_screen[s] = b(dc and relay_open[k])
        if fed and regulated then any = true end
    end
    ws_heat = b(any)
    -- methanol handpump (PN Pt I Ch 11 para 9): each stroke sprays fluid on the windscreen
    if meth_strokes > 0 then
        meth_strokes = meth_strokes - 1
        meth_anim = 1
        if meth_fluid > 0 then
            meth_fluid = math.max(0, meth_fluid - METH_STROKE)
            window_ice = math.max(0, window_ice - 0.08)
        end
    end
    meth_anim = toward(meth_anim, 0, 4 * dt)
    meth_pump = meth_anim
    -- TURB HOT (PN Pt I Ch 12 para 12) and R/BAY HOT (para 14): a failure heats them; the
    -- bearing cools once the engine is shut down, the bay once both AIR VALVES are closed
    for e = 0, 1 do
        local k = e + 1
        if fail_turb[e] == 1 and n1[e] > 10 then turb_heat[k] = math.min(1, turb_heat[k] + dt / 5)
        elseif n1[e] < 10 then turb_heat[k] = math.max(0, turb_heat[k] - dt / 60) end
        lt_turb_hot[e] = b(dc and (turb_test[e] == 1 or turb_heat[k] > 0.5))
    end
    local valves = air_valve[0] == 1 or air_valve[1] == 1
    if fail_rbay == 1 and valves then rbay_heat = math.min(1, rbay_heat + dt / 10)
    elseif not valves then rbay_heat = math.max(0, rbay_heat - dt / 90) end
    lt_rbay_hot = b(dc and (rbay_test == 1 or rbay_heat > 0.5))
    -- EMERG AIR (PN Pt I Ch 10 para 6(a)(iii)): once pulled it can only be locked again on the
    -- ground; with the cabin unpressurised, ram air ventilates it
    roof_lights()
    -- undercarriage ground lock (PN Pt V Fig C item 18): on the ground the lever stays down
    -- unless the override lever is down
    if on_ground == 1 and uc_override == 0 and gear_handle < 0.5 then gear_handle = 1 end
    if prev.emerg_air == 1 and emerg_air == 0 and on_ground == 0 then emerg_air = 1 end
    prev.emerg_air = emerg_air
    if emerg_air == 1 and on_ground == 0 and cab_diff < 0.3 then
        cabin_temp = cabin_temp + (oat_c - cabin_temp) / 120 * dt
    end
end

function seventh_batch(dt, dc)
    -- windscreen wipers (PN Pt I Ch 11 para 10): each on its own busbar (port PE, starboard PS;
    -- both are the one X-Plane bus here).  OFF stops the blade where it is; holding PARK with the
    -- switch OFF runs it back to the parked position
    for w = 0, 1 do
        local k = w + 1
        local rate = 0
        if dc and wiper_sw[w] ~= 0 then rate = WIPE_HZ[wiper_sw[w]]
        elseif dc and wiper_park[w] == 1 and wipe_phase[k] % 1 > 0.002 then rate = WIPE_HZ[-1] end
        local before = wipe_phase[k]
        wipe_phase[k] = wipe_phase[k] + rate * dt
        if wiper_sw[w] == 0 and math.floor(wipe_phase[k]) > math.floor(before) then
            wipe_phase[k] = math.floor(wipe_phase[k])                -- parking: stop on reaching park
        end
        wiper_deg[w] = WIPE_DEG * (1 - math.cos(2 * math.pi * wipe_phase[k])) / 2
    end
    -- hot-rod ice detector (PN Pt I Ch 11 para 4): ice builds on the vane in icing conditions;
    -- HEAT sheds it; LIGHT lights the vane at night.  With LIGHT or off the heater is off
    if ice_ann == 1 then rod_ice = math.min(1, rod_ice + dt / 300) end      -- full in 5 min (EST)
    if rod_sw == -1 and dc then rod_ice = math.max(0, rod_ice - dt / 8) end
    lt_rod = b(dc and rod_sw == 1)
end

-- Fuel temperature and filter icing (PN Pt I Ch 2 paras 12-14).  The fuel in the wing tanks
-- soaks toward the total air temperature in flight and the outside air on the ground (EST time
-- constants).  Below 0 C the water in the fuel freezes on each engine's LP filter, faster the
-- colder the fuel and the higher the flow (EST: about 30 minutes to the warning at -20 C and
-- cruise flow).  The filter's pressure switch closes at 2-2.8 psi across it: FILTER ICE lights
-- at 60% blocked and goes out below 30%.  FUEL DE-ICE AUTO runs the automatic pump while either
-- switch is closed or a light is pressed to test; MANUAL runs the other pump continuously.
-- Methanol clears the ice; the 1-gallon tank is shared with the windscreen handpump.  A fully
-- blocked filter bypasses (EST: the Pilot's Notes give no effect on the engine).
local FUEL_TAU_AIR, FUEL_TAU_GND = 2400, 5400     -- s (EST)
local ICE_RATE = 1 / 3000                         -- of the filter a second at -20 C, full flow (EST)
local CLEAR_RATE = 1 / 300                        -- methanol clears a blocked filter in 5 minutes (EST)
-- gal/s with a pump running (EST): MANUAL empties the tank in 25 minutes; on AUTO, with the
-- pump running about a ninth of the time in steady icing, it lasts the PN's 3-4 hours
local METH_FLOW = 1.0 / 1500
local FULL_FLOW = 0.17                            -- kg/s each engine at cruise (EST)
local fuel_t, ice_sw = 15, { false, false }
function tenth_batch(dt, dc)
    local tat = (oat_c + 273.15) * (1 + 0.2 * mach_no * mach_no) - 273.15
    local soak = (on_ground_any == 1) and oat_c or tat
    fuel_t = fuel_t + (soak - fuel_t) * dt / ((on_ground_any == 1) and FUEL_TAU_GND or FUEL_TAU_AIR)
    -- the gauge needs the busbar; unpowered, its pointer lies at the bottom stop
    fuel_temp = toward(fuel_temp, dc and fuel_t or -70, 40 * dt)
    local tested = false
    for e = 0, 1 do
        local k = e + 1
        local flow = clamp(ff_kgs[e] / FULL_FLOW, 0, 1.5)
        if fuel_t < 0 then
            filter_ice[e] = math.min(1, filter_ice[e] + ICE_RATE * clamp(-fuel_t / 20, 0, 2) * flow * dt)
        end
        if filter_ice[e] > 0.6 then ice_sw[k] = true elseif filter_ice[e] < 0.3 then ice_sw[k] = false end
        if filter_test[k] == 1 then tested = true end
    end
    local auto = dc and sw_fuel_deice == 2 and (ice_sw[1] or ice_sw[2] or tested)
    local manual = dc and sw_fuel_deice == 0
    local running = (auto or manual) and meth_fluid > 0
    deice_pump = b(running)
    if running then
        meth_fluid = math.max(0, meth_fluid - METH_FLOW * dt * ((auto and manual) and 2 or 1))
        for e = 0, 1 do filter_ice[e] = math.max(0, filter_ice[e] - CLEAR_RATE * dt) end
    end
    meth_qty = meth_fluid
    lt_filter_ice1 = b(dc and (ice_sw[1] or filter_test[1] == 1))
    lt_filter_ice2 = b(dc and (ice_sw[2] or filter_test[2] == 1))
end

function ninth_batch(dt, dc)
    -- LOX (PN Pt I Ch 9 paras 3, 6): X-Plane's crew bottle is the pack; the remote contents
    -- gauge needs the busbar; an empty pack leaves the regulators without pressure
    local lox_ok = lox_rem > 1
    lox_ind = dc and clamp(lox_rem / math.max(lox_cap, 1), 0, 1) or 0
    local main = oxy_cockpit == 1 and oxy_reg[0] == 1 and lox_ok
    -- portable set (para 8): 150 litres, 20-35 minutes; the higher selections and height use it
    -- faster (EST: NORMAL at sea level 35 min, EMER or 42,000 ft 20 min)
    local on_port = port_use == 1 and port_l > 0
    if on_port then
        local h = clamp(cab_alt / 30000, 0, 1)
        local rate = PORT_L / 60 / (35 - 15 * math.max(h, port_sel / 3))    -- litres a second
        port_l = math.max(0, port_l - rate * dt)
    end
    port_psi = 450 * port_l / PORT_L
    if port_use == 1 then
        o2_valve = b(on_port)
        o2_demand = on_port and ((port_sel == 0) and 2 or 1) or 0
    else
        o2_valve = b(main)
        o2_demand = main and ((oxy_100[0] == 1) and 1 or 2) or 0
    end
    -- hand extinguisher (PN Pt I Ch 12 para 13): about 5 s of discharge puts out the fire behind
    -- X-Plane's smoke-in-cockpit failure
    if ext_use == 1 and ext_left > 0 then
        ext_left = math.max(0, ext_left - dt / EXT_S)
        if smoke == 6 then
            smoke_out = smoke_out + dt
            if smoke_out > 5 then smoke = 0; smoke_out = 0 end
        end
    end
end

function third_batch(dt, dc)
    local ac = dc and (sw_inv1 == 1 or sw_inv2 == 1)
    -- handbrake (PN Pt I Ch 5 para 13): PARK applies the brakes from the standby accumulator;
    -- STANDBY routes the pedals to the standby accumulator (no Maxarets); each application
    -- draws on it.  SBY BRAKE indicators show ON at 1,000 psi in the standby lines.
    -- X-Plane's own parking-brake commands (and the automatic test pilot) move the lever too
    if prev.park_written ~= nil and math.abs(park_brake - prev.park_written) > 0.01 then
        handbrake = (park_brake > 0.5) and 2 or 0
    end
    park_brake = (handbrake == 2 and stby_acc > 500) and 1 or 0
    prev.park_written = park_brake
    local pedal = math.max(brake_l, brake_r)
    if handbrake == 1 and pedal > 0.05 and (prev.pedal or 0) <= 0.05 then
        stby_acc = math.max(0, stby_acc - 60)                    -- about 15 applications from 2,300 (EST)
    end
    prev.pedal = pedal
    for e = 0, 1 do
        local applied = 0
        if handbrake == 2 then applied = math.min(stby_acc, BRAKE_MAX)
        elseif handbrake == 1 then applied = math.min(stby_acc, BRAKE_MAX * ((e == 0) and brake_l or brake_r)) end
        sby_brake[e] = b(dc and applied >= 1000)
    end
    -- emergency undercarriage (PN Pt I Ch 5 para 15): EMERG UC handle out, then the handpump.
    -- About 40 strokes lower the gear, and a further 20 take the flaps to LAND (EST); the
    -- auxiliary system cannot raise anything, and holds the selector down once used.
    if pump_strokes_pending > 0 then
        pump_strokes_pending = pump_strokes_pending - 1
        pump_anim = 1
        if emerg_uc == 1 and aux_fluid > 0 then
            aux_fluid = math.max(0, aux_fluid - 1 / 60)
            if aux_fluid < 1 - 40 / 60 + 1e-6 then gear_handle = 1 end
            if aux_fluid <= 1e-6 then flap_ratio = 1 end
        end
    end
    pump_anim = toward(pump_anim, 0, 3 * dt)
    handpump = pump_anim
    if emerg_uc == 1 and aux_fluid < 1 - 40 / 60 + 1e-6 then gear_handle = 1 end
    -- oxygen (PN Pt I Ch 9): COCKPIT valve and a regulator at each station; the regulator
    -- gauge reads 150-210 psi and the OXY FLOW indicator goes white as the pilot breathes in
    breath = breath + dt
    local inhale = (breath % 4) < 1.6                                -- 15 breaths a minute
    for p = 0, 1 do
        local on = oxy_cockpit == 1 and oxy_reg[p] == 1 and lox_rem > 1          -- LOX not exhausted
        oxy_press[p] = toward(oxy_press[p], on and 185 or 0, 60 * dt)
        local breathing = on and not (p == 0 and port_use == 1)                  -- 1st pilot on the portable set
        oxy_flow[p] = b(dc and breathing and inhale)
    end
    -- (X-Plane's oxygen valve and demand: ninth_batch, which knows about the LOX and portable set)
    -- (windscreen heating: sixth_batch)
    -- airframe fluid de-icing: X-Plane's surface de-icing while fluid lasts
    -- the time switch on the starboard console runs the pump to prime it (PN Pt I Ch 11), winding down
    if deice_prime > 0 then deice_prime = math.max(0, deice_prime - dt / 60) end
    local pumping = dc and (sw_deice == 1 or deice_prime > 0) and deice_fluid > 0
    if pumping then deice_fluid = math.max(0, deice_fluid - FLUID_GAL / 3600 * dt) end
    surf_heat = b(pumping)
    -- rotary ice detector: on with the ICE DET switch, or automatically once airborne; the
    -- warning holds for 30 s after the ice stops forming
    local det = ac and (sw_ice_det == 1 or on_ground == 0)
    if det and ice_ann == 1 then ice_hold = 30 elseif ice_hold > 0 then ice_hold = ice_hold - dt end
    lt_ice = b(dc and det and ice_hold > 0)
end

----------------------------------------------------------------------- the loop
function before_physics()
    local dt = SIM_PERIOD
    if dt <= 0 then return end
    clock = clock + dt
    local dc = bus_volts[0] > 18
    local ac2 = dc and sw_inv2 == 1

    -- stick shaker (PN Ch 6 para 6): either stall detector or either TEST switch
    local shake = dc and (stall_warn == 1 or stall_test[0] == 1 or stall_test[1] == 1)
    shaker = shake and 1.2 * math.sin(clock * 2 * math.pi * 14) or 0

    -- fuel flow and FUEL GONE (PN Ch 2 para 9), on No 2 inverter
    local total = 0
    for e = 0, 1 do
        local lbh = ff_kgs[e] * 2.20462 * 3600 * thrust_k
        total = total + lbh
        local shown = ac2 and lbh or 0
        fuel_flow[e] = toward(fuel_flow[e], shown, 1500 * dt)     -- the pointers lag a little
    end
    if ac2 then fuel_gone = fuel_gone + total / 3600 * dt end
    local tens = math.floor(fuel_gone / 10) % 1000
    fuel_gone_d[0] = math.floor(tens / 100); fuel_gone_d[1] = math.floor(tens / 10) % 10; fuel_gone_d[2] = tens % 10

    -- hydraulics (PN Ch 3): an engine-driven pump on each engine, fed only with its HP cock open;
    -- the cut-out holds 2,475-3,000 psi.  Each new selection of gear, flap, airbrake or brakes
    -- draws on the accumulator.
    local pumping = { n1[0] > FLOW_RPM and sw_hp1 == 1, n1[1] > FLOW_RPM and sw_hp2 == 1 }
    local use = 0
    for k, v in pairs({ g = gear_handle, f = flap_ratio, a = abrk_ratio, p = park_brake }) do
        if prev[k] ~= nil and math.abs(v - prev[k]) > 0.01 then use = use + 15 * math.abs(v - prev[k]) end
        prev[k] = v
    end
    supply = math.max(0, supply - use - 2 * dt)                  -- small leak with no pump (EST)
    if pumping[1] or pumping[2] then
        local rate = (pumping[1] and pumping[2]) and 600 or 350  -- psi/s recharge (EST)
        if supply < HYD_CUTIN or prev.charging then
            supply = math.min(HYD_MAX, supply + rate * dt)
            prev.charging = supply < HYD_MAX
        end
    end
    if supply > stby_acc then stby_acc = supply end              -- non-return valve
    stby_acc = math.max(0, stby_acc - 0.2 * dt)
    hyd_press[0] = supply
    local brake_src = math.max(supply, stby_acc)
    local pb = park_brake
    hyd_press[1] = math.min(brake_src, BRAKE_MAX * math.max(brake_l, pb))
    hyd_press[2] = math.min(brake_src, BRAKE_MAX * math.max(brake_r, pb))
    for e = 0, 1 do hyd_flow[e] = dc and (pumping[e + 1] and 1 or 2) or 0 end
    lt_stby_hyd = b(dc and stby_acc < 2300)

    -- engine fire (PN Ch 12): firewire warning or TEST lights the ENG FIRE light (and the CAGS,
    -- in the systems script).  Moving a SHOT selector to SHOT 1 or SHOT 2 fires the next full
    -- bottle into that engine; its EXT FIRED indicator turns amber.
    for e = 0, 1 do
        lt_fire[e] = b(dc and (eng_fire[e] == 1 or fire_test[e] == 1))
        local s = fire_shot[e]
        if s ~= shot_prev[e + 1] and s ~= 1 and dc then
            for k = 1, 2 do
                if bottle_full[k] then
                    bottle_full[k] = false
                    ext_fired[k - 1] = 1
                    extinguish[e] = 1
                    break
                end
            end
        end
        shot_prev[e + 1] = s
    end

    third_batch(dt, dc)
    fourth_batch(dt, dc)
    fifth_batch(dt, dc)
    sixth_batch(dt, dc)
    seventh_batch(dt, dc)
    ninth_batch(dt, dc)
    tenth_batch(dt, dc)
    sounds(dt, dc)

    -- second batch
    lt_int_start = b(sw_battery == 1 and bat_sel == 0)
    fuel_xfer = dc and ((xfeed == 2) and 2 or 1) or 0
    pressurisation(dt, dc)
end

-- The default view ('w', sim/view/default_view) looks a little down, so the lower instruments (turn
-- and slip, climb and descent) are in view and only the lowest edge of the roof shows at the top
head_pitch  = find_dataref("sim/graphics/view/pilots_head_the")
VIEW_PITCH  = -12.0                 -- deg
function default_view_after(phase, duration)
    if phase == 0 then head_pitch = VIEW_PITCH end
end
wrap_command("sim/view/default_view", function(phase, duration) end, default_view_after)

function flight_start()
    head_pitch = VIEW_PITCH
    acoll[0], acoll[1] = 1, 1
    gang_prev.ts = -1
    handbrake = (park_brake > 0.5) and 2 or 0
    emerg_uc, aux_fluid, pump_strokes_pending = 0, 1.0, 0
    oxy_cockpit = 1; oxy_reg[0] = 0; oxy_reg[1] = 0; oxy_100[0] = 0; oxy_100[1] = 0
    sw_deice, sw_ice_det, deice_prime = 0, 0, 0
    ws_side[0], ws_side[1], ws_power = 0, 0, 0
    altr_on, relay_open, screen_t = false, { false, false }, { oat_c, oat_c }
    if n1[1] > 35 then altr_on = true; ws_side[0] = 1; ws_side[1] = 1 end      -- loaded running
    meth_strokes, meth_fluid, meth_anim = 0, METH_GAL, 0
    sw_fuel_deice = 2                                   -- AUTO, as for flight
    fuel_t = oat_c; fuel_temp = oat_c
    filter_ice[0], filter_ice[1], ice_sw, filter_test[1], filter_test[2] = 0, 0, { false, false }, 0, 0
    turb_heat, rbay_heat, turb_test[0], turb_test[1], rbay_test = { 0, 0 }, 0, 0, 0, 0
    crash_trip, crash_iso, g_avg = 0, 0, 1
    demist, emerg_air = 0, 0
    for w = 0, 1 do wiper_sw[w] = 0; wiper_park[w] = 0; wiper_deg[w] = 0 end
    wipe_phase = { 0, 0 }
    rod_sw, rod_ice = 0, 0
    port_sel, port_use, port_l, ext_use, ext_left, smoke_out = 0, 0, PORT_L, 0, 1, 0
    sw_rud_bias, sw_dump, dump_deg = 1, 0, 0
    pressn_oride, mach_test = 0, 0
    local running = n1[0] > 35 or n1[1] > 35
    air_valve[0] = running and 1 or 0; air_valve[1] = running and 1 or 0
    temp_auto, temp_sel, temp_incdec = 1, 20, 0
    fans[0], fans[1] = 0, 0
    cabin_temp = running and 20 or oat_c
    duct_temp = cabin_temp
    tcv = 0.1
    deice_fluid = FLUID_GAL
    cab_ctrl, cab_auto, cab_climb, dump_lever = 0, 1, 0, 0
    manual_target = 0
    fuel_gone, supply = 0, 0
    bottle_full = { true, true }
    for e = 0, 1 do
        fire_shot[e] = 1; fire_guard[e] = 0; shot_prev[e + 1] = 1; bell_isolate[e] = 0; ext_fired[e] = 0
        stall_test[e] = 0; fire_test[e] = 0; extinguish[e] = 0
    end
    -- loaded with the engines running: hydraulics already up
    if n1[0] > FLOW_RPM or n1[1] > FLOW_RPM then supply = HYD_MAX end
    stby_acc = supply
    prev = {}
end
