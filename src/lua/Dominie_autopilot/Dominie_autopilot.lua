-- SEP 2C auto-pilot (PN Part I Chapter 7).
--
-- Controls, as on the aircraft:
--   roof panel      AUTO-PILOT master switches (three gang-linked + one single), 26 VOLT AC
--   radio console   control panel: POWER (pull), DAMPER (pull), A and E channel switches, ENGAGE,
--                   PITCH (spring-loaded, two rates), BANK (turn knob, centre detent),
--                   HEIGHT lock (pull), BEAM (pull), GLIDE (pull); flight control selector
--                   TRUE / MAG / MAG VOR / MAG ILS
--   centre panel    heading selector: compass card, heading pointer, SET HEADING knob,
--                   ALTER HEADING button (hold 2 s)
--   1st pilot       YAW DAMPER and AUTO-PILOT magnetic indicators, remote trim indicator
--   each column     cut-out button (also a command, for a joystick button)
--
-- The servos are modelled by overriding the pitch, roll and yaw axes one at a time and writing
-- the stick and pedal positions; the elevator trim servo moves X-Plane's elevator trim.
-- Gains are scaled with dynamic pressure, as in the automatic test pilot.
--
-- Figures marked EST are not in the Pilot's Notes.

----------------------------------------------------------------------- datarefs
theta      = find_dataref("sim/flightmodel/position/theta")
phi        = find_dataref("sim/flightmodel/position/phi")
psi_true   = find_dataref("sim/flightmodel/position/psi")
psi_mag    = find_dataref("sim/flightmodel/position/mag_psi")
alpha      = find_dataref("sim/flightmodel/position/alpha")
rate_p     = find_dataref("sim/flightmodel/position/P")
rate_q     = find_dataref("sim/flightmodel/position/Q")
rate_r     = find_dataref("sim/flightmodel/position/R")
ias        = find_dataref("sim/flightmodel/position/indicated_airspeed")
tas        = find_dataref("sim/flightmodel/position/true_airspeed")
palt       = find_dataref("sim/flightmodel2/position/pressure_altitude")
vs_fpm     = find_dataref("sim/flightmodel/position/vh_ind_fpm")
g_nrml     = find_dataref("sim/flightmodel/forces/g_nrml")
on_ground  = find_dataref("sim/flightmodel/failures/onground_any")
bus_volts  = find_dataref("sim/cockpit2/electrical/bus_volts")
hdef       = find_dataref("sim/cockpit2/radios/indicators/nav1_hdef_dots_pilot")
vdef       = find_dataref("sim/cockpit2/radios/indicators/nav1_vdef_dots_pilot")
-- X-Plane names these by the needle: the localiser/VOR needle is the vertical one, the glide
-- path the horizontal one (found on the first auto-pilot card in X-Plane)
loc_sig    = find_dataref("sim/cockpit2/radios/indicators/nav1_display_vertical")
gs_sig     = find_dataref("sim/cockpit2/radios/indicators/nav1_display_horizontal")
hdg_bug    = find_dataref("sim/cockpit2/autopilot/heading_dial_deg_mag_pilot")
ov_pitch   = find_dataref("sim/operation/override/override_joystick_pitch")
ov_roll    = find_dataref("sim/operation/override/override_joystick_roll")
ov_yaw     = find_dataref("sim/operation/override/override_joystick_heading")
j_pitch    = find_dataref("sim/joystick/yoke_pitch_ratio")
j_roll     = find_dataref("sim/joystick/yoke_roll_ratio")
j_yaw      = find_dataref("sim/joystick/yoke_heading_ratio")
hw_avail   = find_dataref("sim/joystick/joy_mapped_axis_avail")
hw_value   = find_dataref("sim/joystick/joy_mapped_axis_value")
elv_trim   = find_dataref("sim/cockpit2/controls/elevator_trim")
sw_inv1    = find_dataref("hs125/sw/inv1")
sw_inv2    = find_dataref("hs125/sw/inv2")
auto_active = find_dataref("hs125/auto/active")        -- automatic test pilot (systems script)

local function rw() end
-- set by the automatic test pilot while it lets the auto-pilot fly (its auto-pilot card)
auto_ap_hands = create_dataref("hs125/auto/ap_hands", "number", rw)
-- switches (writable from the cockpit)
ap_master  = create_dataref("hs125/ap/master", "number", rw)     -- the three gang-linked switches
ap_master4 = create_dataref("hs125/ap/master4", "number", rw)    -- the independent fourth switch
ap_ac26    = create_dataref("hs125/ap/ac26", "number", rw)       -- 26 VOLT AC ON
ap_power   = create_dataref("hs125/ap/power", "number", rw)      -- POWER, pull on
ap_damper  = create_dataref("hs125/ap/damper", "number", rw)     -- DAMPER, pull on
ap_a       = create_dataref("hs125/ap/a", "number", rw)          -- A channel switch, 1 = IN
ap_e       = create_dataref("hs125/ap/e", "number", rw)          -- E channel switch, 1 = IN
ap_height  = create_dataref("hs125/ap/height", "number", rw)     -- HEIGHT lock, pull on
ap_beam    = create_dataref("hs125/ap/beam", "number", rw)       -- BEAM, pull on
ap_glide   = create_dataref("hs125/ap/glide", "number", rw)      -- GLIDE, pull on
ap_bank    = create_dataref("hs125/ap/bank", "number", rw)       -- BANK knob, -1 left .. +1 right
ap_fcs     = create_dataref("hs125/ap/fcs", "number", rw)        -- 0 TRUE, 1 MAG, 2 MAG VOR, 3 MAG ILS
-- indications
ap_mi      = create_dataref("hs125/ap/mi_ap", "number")          -- 0 blank, 1 RDY, 2 IN, 3 RDY and IN
ap_mi_yd   = create_dataref("hs125/ap/mi_yd", "number")          -- 0 blank, 1 IN
ap_trim    = create_dataref("hs125/ap/trim_ind", "number")       -- -1 nose heavy .. +1 tail heavy
ap_engaged = create_dataref("hs125/ap/engaged", "number")        -- 1 while A or E is engaged
ap_card    = create_dataref("hs125/ap/card_hdg", "number")       -- heading selector card (deg)
ap_ptr     = create_dataref("hs125/ap/pointer_rel", "number")    -- heading pointer relative to lubber
ap_engage_held = create_dataref("hs125/ap/engage_held", "number")
ap_alter_held  = create_dataref("hs125/ap/alter_held", "number")
ap_pitch_sw    = create_dataref("hs125/ap/pitch_sw", "number")   -- -2..2: switch position, + = UP
ap_mode    = create_dataref("hs125/ap/mode", "number")           -- for the log and the manual's tests

----------------------------------------------------------------------- constants
local READY_DELAY  = 60.0     -- s, POWER to RDY (PN: "approximately 60 seconds", 30-90 in the checks)
local BANK_MAX     = 30.0     -- deg at full BANK knob (EST)
local TURN_BANK    = 25.0     -- deg, pre-selected turn (EST)
local LOC_BANK     = 20.0     -- deg, coupled approach limit (PN 15)
local GLIDE_BANK   = 10.0     -- deg once GLIDE is coupled (PN 15(a)(ix))
local SLOW_RATE    = 0.5      -- deg/s pitch, first pressure (EST)
local FAST_RATE    = 1.5      -- deg/s pitch, second pressure (EST)
local FAST_AFTER   = 1.0      -- s held before a press reaches the second pressure (EST)
local G_CUTOUT     = 0.71     -- g increment (PN 8(c))
local FORCE_CUTOUT = 0.35     -- stick deflection taken as exceeding the torque limit (EST)
local ALTER_HOLD   = 2.0      -- s, ALTER HEADING must be held (PN 13(b)(i))
local GS_DEG       = 3.0      -- glide path angle assumed for the pitch feed-forward

local function clamp(v, lo, hi) if v < lo then return lo elseif v > hi then return hi else return v end end
local function wrap180(a) return (a + 180) % 360 - 180 end
local function b(x) if x then return 1 else return 0 end end
local function toward(v, goal, step)
    if v < goal then return math.min(goal, v + step) else return math.max(goal, v - step) end
end

----------------------------------------------------------------------- state
local S = {}
local function reset()
    S = {
        t_power = 0, ready = false, on = false,           -- on: ENGAGE has been pressed
        th_ref = 0, hdg_ref = nil, alt_ref = 0, alt_i = 0, alpha_f = 0,
        alter = false, alter_t = 0, engage_t = -1,
        pitch_hold_t = 0, pitch_dir = 0, cut_held = false,
        lat_mode = "", lon_mode = "", last_mode = "",
    }
end
reset()

local function say(msg) print("HS125 ap: " .. msg) end

-- heading from the Mk 7A compass system (instruments script), already TRUE or MAG by the
-- flight control selector (PN Pt I Ch 6 para 14(k)(iii))
comp_hdg = find_dataref("hs125/ind/comp_hdg")
local function heading() return comp_hdg end

-- the automatic test pilot owns the controls while it is engaged, unless it has handed them over
local function robot_owns() return auto_active == 1 and auto_ap_hands ~= 1 end

local function q_scale() return clamp((150 / math.max(ias, 60)) ^ 2, 0.25, 2.0) end

local function release_axes()
    ov_pitch = 0; ov_roll = 0; ov_yaw = 0
end

local function disengage(why)
    if S.on then say("disengaged: " .. why) end
    S.on = false
    S.alter = false
    ap_height = 0; ap_glide = 0           -- magnetic hold-on releases
end

----------------------------------------------------------------------- commands
local function cmd_engage(phase, duration)
    if phase == 0 then
        ap_engage_held = 1
        if S.ready and (ap_a == 1 or ap_e == 1) and not robot_owns() then
            S.on = true
            S.th_ref = theta
            S.hdg_ref = (math.abs(phi) < 5) and heading() or nil
            S.alpha_f = alpha
            say(string.format("engaged: A %s, E %s, pitch %.1f, heading %s", ap_a == 1 and "in" or "out",
                ap_e == 1 and "in" or "out", theta, S.hdg_ref and string.format("%.0f", S.hdg_ref) or "after roll-out"))
        end
    elseif phase == 2 then
        ap_engage_held = 0
    end
end

local function cmd_cutout(phase, duration)
    if phase == 0 then disengage("cut-out button") end
    S.cut_held = phase ~= 2
end

local function cmd_alter(phase, duration)
    ap_alter_held = (phase ~= 2) and 1 or 0
    if phase == 0 then S.alter_t = 0 end
end

local function pitch_cmd(dir, fast)
    return function(phase, duration)
        if phase == 0 then S.pitch_dir, S.pitch_hold_t, S.pitch_fast = dir, 0, fast
        elseif phase == 2 then S.pitch_dir, S.pitch_fast = 0, false end
    end
end

local function step_bank(d)
    return function(phase, duration)
        if phase == 0 then
            local v = math.floor(ap_bank * 6 + 0.5) + d         -- 5-degree clicks
            ap_bank = clamp(v, -6, 6) / 6
        end
    end
end

local function step_fcs(d)
    return function(phase, duration)
        if phase == 0 then ap_fcs = clamp(ap_fcs + d, 0, 3) end
    end
end

local function step_hdg(d)
    return function(phase, duration)
        if phase == 0 then hdg_bug = (hdg_bug + d) % 360 end
    end
end

create_command("hs125/ap/engage", "Auto-pilot ENGAGE", cmd_engage)
create_command("hs125/ap/cutout", "Auto-pilot cut-out (control column button)", cmd_cutout)
create_command("hs125/ap/alter_heading", "Auto-pilot ALTER HEADING (hold 2 s)", cmd_alter)
create_command("hs125/ap/pitch_up", "Auto-pilot PITCH up (hold: slow, then fast)", pitch_cmd(1, false))
create_command("hs125/ap/pitch_down", "Auto-pilot PITCH down (hold: slow, then fast)", pitch_cmd(-1, false))
create_command("hs125/ap/pitch_up_fast", "Auto-pilot PITCH up, fast rate", pitch_cmd(1, true))
create_command("hs125/ap/pitch_down_fast", "Auto-pilot PITCH down, fast rate", pitch_cmd(-1, true))
create_command("hs125/ap/bank_left", "Auto-pilot BANK knob left", step_bank(-1))
create_command("hs125/ap/bank_right", "Auto-pilot BANK knob right", step_bank(1))
create_command("hs125/ap/fcs_left", "Flight control selector anticlockwise", step_fcs(-1))
create_command("hs125/ap/fcs_right", "Flight control selector clockwise", step_fcs(1))
create_command("hs125/ap/hdg_up", "Heading selector: set heading +1", step_hdg(1))
create_command("hs125/ap/hdg_down", "Heading selector: set heading -1", step_hdg(-1))

----------------------------------------------------------------------- control laws
-- lateral: returns the bank angle wanted (deg), or nil to hold wings level
local function lateral_target(dt)
    local h = heading()
    local knob = math.abs(ap_bank) > 0.04
    local beam_ok = ap_beam == 1 and ap_fcs >= 2 and loc_sig == 1 and not S.alter
    -- ALTER HEADING: held for 2 s, with the BANK knob at its detent
    if ap_alter_held == 1 and not knob then
        S.alter_t = S.alter_t + dt
        if S.alter_t >= ALTER_HOLD and not S.alter then S.alter = true; say("turning onto " .. math.floor(hdg_bug + 0.5)) end
    end
    if knob and not beam_ok then
        S.alter = false; S.hdg_ref = nil
        S.lat_mode = "bank"
        return ap_bank * BANK_MAX
    end
    if S.alter then
        local err = wrap180(hdg_bug - h)
        if math.abs(err) < 1 and math.abs(phi) < 3 then S.alter = false; S.hdg_ref = hdg_bug end
        S.lat_mode = "alter"
        return clamp(1.0 * err, -TURN_BANK, TURN_BANK)
    end
    if beam_ok then
        -- fly the heading selector's track, turned towards the beam in proportion to the needle
        -- (proportional only, so a wrong drift allowance leaves it on an adjacent radial, PN 14(b))
        local ils = ap_fcs == 3
        local k = ils and 30.0 or 12.0                       -- deg of heading per dot (EST)
        local want = hdg_bug + clamp(k * hdef, -45, 45)
        local lim = ils and ((ap_glide == 1 and gs_sig == 1) and GLIDE_BANK or LOC_BANK) or TURN_BANK
        S.hdg_ref = nil
        S.lat_mode = ils and "localiser" or "VOR"
        return clamp(1.0 * wrap180(want - h), -lim, lim)
    end
    -- heading hold: after a turn, level the wings first and take the heading below 5 deg of bank
    if S.hdg_ref == nil then
        S.lat_mode = "level"
        if math.abs(phi) < 5 and math.abs(rate_r) < 1 then S.hdg_ref = h end
        return 0
    end
    S.lat_mode = "heading"
    return clamp(1.0 * wrap180(S.hdg_ref - h), -10, 10)
end

-- pitch: returns the pitch attitude wanted (deg)
local function longitudinal_target(dt)
    local glide_ok = ap_glide == 1 and ap_fcs == 3 and ap_beam == 1 and gs_sig == 1
    -- PITCH switch: first pressure slow, held past FAST_AFTER (or the fast command) second pressure
    local rate = 0
    if S.pitch_dir ~= 0 then
        S.pitch_hold_t = S.pitch_hold_t + dt
        local fast = S.pitch_fast or S.pitch_hold_t > FAST_AFTER
        ap_pitch_sw = S.pitch_dir * (fast and 2 or 1)
        if not glide_ok then
            if fast then
                rate = FAST_RATE * S.pitch_dir
                if ap_height == 1 then ap_height = 0; say("HEIGHT lock off (pitch control, fast rate)") end
            elseif ap_height == 0 then
                rate = SLOW_RATE * S.pitch_dir
            end
        end
    else
        ap_pitch_sw = 0
    end
    if glide_ok then
        if ap_height == 1 then ap_height = 0 end
        -- descend at the glide path angle, corrected towards the beam.  X-Plane's vdef is
        -- negative below the glide path (seen on the auto-pilot test card), so fly up on -vdef
        local v_fpm = math.max(tas * 196.85, 1)
        local gam = -GS_DEG + clamp(-1.5 * vdef, -3, 3)
        local d = gam - math.deg(math.atan(vs_fpm / v_fpm))
        S.alt_i = clamp(S.alt_i + 0.3 * d * dt, -5, 5)
        S.th_ref = S.alpha_f + gam + S.alt_i + 0.6 * d
        S.lon_mode = "glide"
    elseif ap_height == 1 then
        if S.lon_mode ~= "height" then S.alt_ref, S.alt_i = palt, 0 end
        local v_fpm = math.max(tas * 196.85, 1)
        local vs_t = clamp(3 * (S.alt_ref - palt), -1500, 1500)
        local gam = math.deg(math.atan(vs_t / v_fpm))
        local d = math.deg(math.atan((vs_t - vs_fpm) / v_fpm))
        S.alt_i = clamp(S.alt_i + 0.4 * d * dt, -6, 6)
        S.th_ref = S.alpha_f + gam + S.alt_i + 0.6 * d
        S.lon_mode = "height"
    else
        if S.lon_mode ~= "attitude" then S.alt_i = 0 end
        S.th_ref = clamp(S.th_ref + rate * dt, -15, 20)
        S.lon_mode = "attitude"
    end
    return clamp(S.th_ref, -15, 20)
end

----------------------------------------------------------------------- the loop
function before_physics()
    local dt = SIM_PERIOD
    if dt <= 0 then return end
    local h = heading()
    ap_card = h
    ap_ptr = (hdg_bug - h) % 360          -- the pointer is set in the same reference as the card
    S.alpha_f = S.alpha_f + (alpha - S.alpha_f) * math.min(1, dt / 1)

    -- supplies: masters on (the gang bar takes the single switch off with it), DC busbar live,
    -- AC from an inverter.  POWER is pull-on and drops out without them.
    if ap_master == 0 then ap_master4 = 0 end
    local supplies = ap_master == 1 and ap_master4 == 1 and bus_volts[0] > 18 and (sw_inv1 == 1 or sw_inv2 == 1)
    if not supplies then ap_power = 0 end
    if ap_power == 1 then S.t_power = S.t_power + dt else S.t_power = 0 end
    S.ready = ap_power == 1 and S.t_power >= READY_DELAY
    if not S.ready then
        if S.on then disengage("power") end
        ap_damper = 0; ap_beam = 0
    end

    -- the automatic test pilot owns the controls while it is engaged
    if robot_owns() then
        if S.on then disengage("automatic test pilot engaged") end
        ap_damper = 0
    end

    -- channel switches: one out frees that control; both out ends the engagement
    if S.on and ap_a == 0 and ap_e == 0 then disengage("both channels out") end
    if ap_e == 0 then ap_height = 0 end          -- PN 5(g)
    -- automatic cut-outs: g switch and torque limit (pilot overpowering the servos)
    if S.on then
        if math.abs(g_nrml - 1) > G_CUTOUT then disengage(string.format("g switch (%.2f g)", g_nrml)) end
    end
    local a_in = S.on and ap_a == 1
    local e_in = S.on and ap_e == 1
    if a_in and hw_avail[2] == 1 and math.abs(hw_value[2]) > FORCE_CUTOUT then
        disengage("aileron torque limit"); a_in, e_in = false, false
    end
    if e_in and hw_avail[1] == 1 and math.abs(hw_value[1]) > FORCE_CUTOUT then
        disengage("elevator torque limit"); a_in, e_in = false, false
    end
    if S.cut_held then a_in, e_in = false, false end

    local sc = q_scale()
    -- aileron channel
    if a_in then
        local want = lateral_target(dt)
        local be = clamp(want - phi, -12, 12)
        ov_roll = 1
        j_roll = clamp(sc * (0.03 * be - 0.04 * rate_p), -1, 1)
    else
        ov_roll = 0
        S.lat_mode = ""
        if S.alter then S.alter = false end
    end
    -- elevator channel, with the trim servo bleeding sustained load into the trim tab
    local load = 0
    if e_in then
        local th_t = longitudinal_target(dt)
        local y = clamp(sc * (0.08 * (th_t - theta) - 0.10 * rate_q), -0.7, 0.7)
        ov_pitch = 1
        j_pitch = y
        elv_trim = clamp(elv_trim + 0.12 * y * dt, -1, 1)
        load = y
    else
        ov_pitch = 0
        S.lon_mode = ""
        S.th_ref = theta
        -- the switch itself moves whenever it is held, engaged or not (it is spring-loaded to
        -- the centre; the user found it would not move with the elevator channel out)
        if S.pitch_dir ~= 0 then
            S.pitch_hold_t = S.pitch_hold_t + dt
            ap_pitch_sw = S.pitch_dir * ((S.pitch_fast or S.pitch_hold_t > FAST_AFTER) and 2 or 1)
        else
            ap_pitch_sw = 0
        end
    end
    ap_trim = toward(ap_trim, clamp(load * 4, -1, 1), 2 * dt)
    -- yaw damper: rudder against yaw rate beyond that of a balanced turn; the pilot's pedals
    -- still act through the slipping clutch
    if ap_damper == 1 and S.ready and not robot_owns() then
        ov_yaw = 1
        local v = math.max(tas, 30)
        local r_turn = math.deg(9.81 * math.tan(math.rad(phi)) / v)
        local pilot = (hw_avail[3] == 1) and hw_value[3] or 0
        j_yaw = clamp(pilot - 0.15 * sc * (rate_r - r_turn), -1, 1)
    elseif not robot_owns() then
        ov_yaw = 0
    end

    -- indicators
    ap_engaged = b(a_in or e_in)
    if not S.ready then ap_mi = 0
    elseif a_in and e_in then ap_mi = 2
    elseif a_in or e_in then ap_mi = 3
    else ap_mi = 1 end
    ap_mi_yd = b(ap_damper == 1 and S.ready)

    local mode = (a_in or e_in) and (S.lat_mode .. "/" .. S.lon_mode) or "off"
    if mode ~= S.last_mode then
        S.last_mode = mode
        ap_mode = (a_in or e_in) and 1 or 0
        if a_in or e_in then say("mode " .. mode) end
    end
end

function flight_start()
    reset()
    ap_master, ap_master4, ap_ac26, ap_power, ap_damper = 0, 0, 0, 0, 0
    ap_a, ap_e, ap_height, ap_beam, ap_glide, ap_bank, ap_fcs = 0, 0, 0, 0, 0, 0, 1
    ap_mi, ap_mi_yd, ap_trim, ap_engaged = 0, 0, 0, 0
    auto_ap_hands = 0
    release_axes()
end

function aircraft_unload()
    release_axes()
end
