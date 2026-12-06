-- Zero reader (flight director), PN Part I Chapter 6 para 17.
--
--   indicator      1st pilot's panel: one vertical (steering) and one horizontal (pitch) pointer,
--                  two OFF flags when unpowered
--   ZR ON/OFF      roof panel
--   control panel  centre panel, by the auto-pilot heading selector (whose pointer it shares):
--                  selector FLT INST / INBOUND / GLIDE PATH, PITCH control, ALT switch
--
-- Fly the aircraft so as to keep both pointers at zero.  The vertical pointer shows the bank
-- needed to turn onto the heading selector (FLT INST) or to hold the localiser (INBOUND,
-- GLIDE PATH); the horizontal pointer the pitch needed to hold the PITCH setting, the
-- height when ALT was switched on, or the glide path.  Heading comes through the flight
-- control selector, TRUE or MAG, as for the auto-pilot.
--
-- Figures marked EST are not in the Pilot's Notes.

theta     = find_dataref("sim/flightmodel/position/theta")
phi       = find_dataref("sim/flightmodel/position/phi")
alpha     = find_dataref("sim/flightmodel/position/alpha")
psi_true  = find_dataref("sim/flightmodel/position/psi")
psi_mag   = find_dataref("sim/flightmodel/position/mag_psi")
palt      = find_dataref("sim/flightmodel2/position/pressure_altitude")
vs_fpm    = find_dataref("sim/flightmodel/position/vh_ind_fpm")
tas       = find_dataref("sim/flightmodel/position/true_airspeed")
bus_volts = find_dataref("sim/cockpit2/electrical/bus_volts")
sw_inv1   = find_dataref("hs125/sw/inv1")
sw_inv2   = find_dataref("hs125/sw/inv2")
hdg_bug   = find_dataref("sim/cockpit2/autopilot/heading_dial_deg_mag_pilot")
comp_hdg  = find_dataref("hs125/ind/comp_hdg")   -- instruments script
fcs       = find_dataref("hs125/ap/fcs")                -- auto-pilot script: 0 TRUE .. 3 MAG ILS
hdef      = find_dataref("sim/cockpit2/radios/indicators/nav1_hdef_dots_pilot")
vdef      = find_dataref("sim/cockpit2/radios/indicators/nav1_vdef_dots_pilot")
loc_sig   = find_dataref("sim/cockpit2/radios/indicators/nav1_display_vertical")
gs_sig    = find_dataref("sim/cockpit2/radios/indicators/nav1_display_horizontal")

local function rw() end
zr_on     = create_dataref("hs125/zr/on", "number", rw)          -- roof ZR ON/OFF
zr_mode   = create_dataref("hs125/zr/mode", "number", rw)        -- 0 FLT INST, 1 INBOUND, 2 GLIDE PATH
zr_pitch  = create_dataref("hs125/zr/pitch", "number", rw)       -- PITCH control, degrees
zr_alt    = create_dataref("hs125/zr/alt", "number", rw)         -- ALT switch
zr_vert   = create_dataref("hs125/zr/vert", "number")            -- pointers, -1..1 (+ = fly right / up)
zr_horiz  = create_dataref("hs125/zr/horiz", "number")
zr_off    = create_dataref("hs125/zr/off", "number")             -- OFF flags in view

local BANK_MAX, LOC_BANK = 25, 20       -- deg (EST, as the auto-pilot)
local BANK_FS, PITCH_FS = 10, 5         -- deg of error for full-scale pointer deflection (EST)
local GS_DEG = 3.0

local function clamp(v, lo, hi) if v < lo then return lo elseif v > hi then return hi else return v end end
local function wrap180(a) return (a + 180) % 360 - 180 end
local function toward(v, goal, step)
    if v < goal then return math.min(goal, v + step) else return math.max(goal, v - step) end
end

local alt_ref, alpha_f, gs_i = 0, 0, 0

local function step_mode(d)
    return function(phase) if phase == 0 then zr_mode = clamp(zr_mode + d, 0, 2) end end
end
create_command("hs125/zr/mode_cw", "Zero reader selector clockwise", step_mode(1))
create_command("hs125/zr/mode_ccw", "Zero reader selector anticlockwise", step_mode(-1))
create_command("hs125/zr/pitch_up", "Zero reader PITCH control: nose up 0.5 deg",
    function(phase) if phase ~= 2 then zr_pitch = clamp(zr_pitch + 0.5, -10, 15) end end)
create_command("hs125/zr/pitch_down", "Zero reader PITCH control: nose down 0.5 deg",
    function(phase) if phase ~= 2 then zr_pitch = clamp(zr_pitch - 0.5, -10, 15) end end)

function before_physics()
    local dt = SIM_PERIOD
    if dt <= 0 then return end
    alpha_f = alpha_f + (alpha - alpha_f) * math.min(1, dt / 5)      -- slow, so the pilot's own pitch changes don't feed back
    local powered = zr_on == 1 and bus_volts[0] > 18 and (sw_inv1 == 1 or sw_inv2 == 1)
    zr_off = powered and 0 or 1
    if not powered then
        zr_vert = toward(zr_vert, 0, 2 * dt); zr_horiz = toward(zr_horiz, 0, 2 * dt)
        alt_ref = palt
        return
    end
    local h = comp_hdg                      -- compass system, TRUE or MAG by the selector
    -- lateral
    local want
    local coupled = zr_mode >= 1 and fcs == 3 and loc_sig == 1
    if coupled then
        local track = hdg_bug + clamp(30 * hdef, -45, 45)
        want = clamp(1.0 * wrap180(track - h), -LOC_BANK, LOC_BANK)
    else
        -- turns through more than 165 degrees need an intermediate selection (PN): the
        -- command simply saturates
        want = clamp(1.0 * wrap180(hdg_bug - h), -BANK_MAX, BANK_MAX)
    end
    local v = clamp((want - phi) / BANK_FS, -1, 1)
    -- vertical
    local th_t
    local glide = zr_mode == 2 and coupled and gs_sig == 1
    local v_fpm = math.max(tas * 196.85, 1)
    if glide then
        zr_alt = 0; zr_pitch = 0                 -- ALT off and PITCH back to zero (PN 17(d)(ii)5)
        gs_i = clamp(gs_i - 0.15 * vdef * dt, -2, 2)          -- trims out a steady offset (EST)
        local gam = -GS_DEG + clamp(-1.5 * vdef, -3, 3) + gs_i
        local d = gam - math.deg(math.atan(vs_fpm / v_fpm))
        th_t = alpha_f + gam + 0.5 * d
    elseif zr_alt == 1 then
        gs_i = 0
        local vs_t = clamp(2 * (alt_ref - palt), -1000, 1000)
        local d = math.deg(math.atan((vs_t - vs_fpm) / v_fpm))
        th_t = alpha_f + math.deg(math.atan(vs_t / v_fpm)) + 0.5 * d
    else
        alt_ref = palt
        th_t = zr_pitch
    end
    local hz = clamp((th_t - theta) / PITCH_FS, -1, 1)
    -- the pointers are damped like the real movements
    zr_vert = zr_vert + (v - zr_vert) * math.min(1, 4 * dt)
    zr_horiz = zr_horiz + (hz - zr_horiz) * math.min(1, 4 * dt)
end

function flight_start()
    zr_on = (bus_volts[0] > 18) and 1 or 0
    zr_mode, zr_pitch, zr_alt = 0, 0, 0
    alt_ref = palt
end
