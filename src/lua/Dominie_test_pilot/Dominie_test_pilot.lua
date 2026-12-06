-- Automatic test pilot.  Flies flight test 1 (docs/flight-test-1.md) by itself so the numbers
-- come from steady, repeatable test points rather than hand flying.
--
--   hs125/test/auto_start   engage: on the runway (engines running, or shut down: it then does the
--                           before-start checks and starts them by the Pilot's Notes), or in the air
--   hs125/test/auto_stop    disengage and hand the controls back
--   hs125/test/auto_skip    abandon the current test point and go on to the next
--   hs125/test/auto_start_ap  the auto-pilot card instead (docs/flight-test-1.md): take-off, then
--                           a circuit with the SEP 2C's modes tested on the downwind leg and a
--                           coupled ILS approach to the departure runway (tune NAV 1 to its ILS)
--   hs125/test/auto_start_zr  the zero reader card: the same circuit flown by hand, by the zero
--                           reader's pointers alone, ending with an INBOUND / GLIDE PATH ILS
--
-- It takes the stick, rudder, trim, flap, gear, airbrake and the throttles (through
-- hs125/auto/lever, which the systems script uses in place of the hardware levers).  Every
-- test point is written to Log.txt as an "HS125 auto point" line followed by a recorder MARK.
--
-- Control laws are deliberately simple: an attitude loop with rate damping and auto-trim,
-- speed-on-pitch for climbs and descents, a flight-path loop for height holding, a PI
-- autothrottle, and bank-to-heading with a yaw damper.  Gains are scaled with dynamic pressure.

----------------------------------------------------------------------- datarefs
ias       = find_dataref("sim/flightmodel/position/indicated_airspeed")
mach      = find_dataref("sim/flightmodel/misc/machno")
palt      = find_dataref("sim/flightmodel2/position/pressure_altitude")
agl       = find_dataref("sim/flightmodel/position/y_agl")
vs        = find_dataref("sim/flightmodel/position/vh_ind_fpm")
tas       = find_dataref("sim/flightmodel/position/true_airspeed")
theta     = find_dataref("sim/flightmodel/position/theta")
phi       = find_dataref("sim/flightmodel/position/phi")
psi       = find_dataref("sim/flightmodel/position/psi")
alpha     = find_dataref("sim/flightmodel/position/alpha")
rate_p    = find_dataref("sim/flightmodel/position/P")
rate_q    = find_dataref("sim/flightmodel/position/Q")
rate_r    = find_dataref("sim/flightmodel/position/R")
lat       = find_dataref("sim/flightmodel/position/latitude")
lon       = find_dataref("sim/flightmodel/position/longitude")
ground    = find_dataref("sim/flightmodel/failures/onground_any")
n1        = find_dataref("sim/cockpit2/engine/indicators/N1_percent")
stallw    = find_dataref("sim/cockpit2/annunciators/stall_warning")
ov_joy    = find_dataref("sim/operation/override/override_joystick")
j_pitch   = find_dataref("sim/joystick/yoke_pitch_ratio")
j_roll    = find_dataref("sim/joystick/yoke_roll_ratio")
j_yaw     = find_dataref("sim/joystick/yoke_heading_ratio")
elv_trim  = find_dataref("sim/cockpit2/controls/elevator_trim")
ail_trim  = find_dataref("sim/cockpit2/controls/aileron_trim")
rud_trim  = find_dataref("sim/cockpit2/controls/rudder_trim")
flap_h    = find_dataref("sim/cockpit2/controls/flap_ratio")
gear_h    = find_dataref("sim/cockpit2/controls/gear_handle_down")
abrk_h    = find_dataref("sim/cockpit2/controls/speedbrake_ratio")
pbrake    = find_dataref("sim/cockpit2/controls/parking_brake_ratio")
m_fuel    = find_dataref("sim/flightmodel/weight/m_fuel")
m_fixed   = find_dataref("sim/flightmodel/weight/m_fixed")
flap_deg  = find_dataref("sim/flightmodel2/wing/flap1_deg")
bus_volts   = find_dataref("sim/cockpit2/electrical/bus_volts")
burning     = find_dataref("sim/flightmodel2/engines/engine_is_burning_fuel")
-- the cockpit's own switches and lights (created by the systems script), so an automatic
-- start goes through the same systems as a start by hand
sw_battery  = find_dataref("hs125/sw/battery")
sw_inv1     = find_dataref("hs125/sw/inv1")
sw_inv2     = find_dataref("hs125/sw/inv2")
sw_lp_cock1 = find_dataref("hs125/sw/lp_cock1")
sw_lp_cock2 = find_dataref("hs125/sw/lp_cock2")
sw_lp_pump1 = find_dataref("hs125/sw/lp_pump1")
sw_lp_pump2 = find_dataref("hs125/sw/lp_pump2")
sw_hp_cock1 = find_dataref("hs125/sw/hp_cock1")
sw_hp_cock2 = find_dataref("hs125/sw/hp_cock2")
sw_gen1     = find_dataref("hs125/sw/gen1")
sw_gen2     = find_dataref("hs125/sw/gen2")
sw_relight1 = find_dataref("hs125/sw/relight1")
sw_relight2 = find_dataref("hs125/sw/relight2")
sw_eng_sel  = find_dataref("hs125/sw/eng_start_sel")
lt_start_op = find_dataref("hs125/lt/starter_operating")
lt_gen1_fail = find_dataref("hs125/lt/gen1_fail")
lt_gen2_fail = find_dataref("hs125/lt/gen2_fail")
jpt         = find_dataref("hs125/ind/jpt")
auto_active = find_dataref("hs125/auto/active")     -- created by the systems script
mag_psi     = find_dataref("sim/flightmodel/position/mag_psi")
loc_sig     = find_dataref("sim/cockpit2/radios/indicators/nav1_display_vertical")    -- vertical needle
gs_sig      = find_dataref("sim/cockpit2/radios/indicators/nav1_display_horizontal")  -- horizontal needle
hdef        = find_dataref("sim/cockpit2/radios/indicators/nav1_hdef_dots_pilot")
vdef        = find_dataref("sim/cockpit2/radios/indicators/nav1_vdef_dots_pilot")
apx_bug     = find_dataref("sim/cockpit2/autopilot/heading_dial_deg_mag_pilot")
-- the SEP 2C's switches and indications (created by the auto-pilot script)
apx_hands   = find_dataref("hs125/auto/ap_hands")
apx_master  = find_dataref("hs125/ap/master")
apx_master4 = find_dataref("hs125/ap/master4")
apx_ac26    = find_dataref("hs125/ap/ac26")
apx_power   = find_dataref("hs125/ap/power")
apx_damper  = find_dataref("hs125/ap/damper")
apx_a       = find_dataref("hs125/ap/a")
apx_e       = find_dataref("hs125/ap/e")
apx_height  = find_dataref("hs125/ap/height")
apx_beam    = find_dataref("hs125/ap/beam")
apx_glide   = find_dataref("hs125/ap/glide")
apx_fcs     = find_dataref("hs125/ap/fcs")
apx_bank    = find_dataref("hs125/ap/bank")
apx_mi      = find_dataref("hs125/ap/mi_ap")
apx_mi_yd   = find_dataref("hs125/ap/mi_yd")
apx_engaged = find_dataref("hs125/ap/engaged")
-- radio switches (radio script)
rad_nav_pwr = find_dataref("hs125/rad/nav_pwr")
rad_ic      = find_dataref("hs125/rad/ic")
rad_adf1    = find_dataref("hs125/rad/adf1_pwr")
rad_adf2    = find_dataref("hs125/rad/adf2_pwr")
rad_marker  = find_dataref("hs125/rad/marker")
-- tuning (X-Plane's radios) and the station box (radio script)
nav1_freq   = find_dataref("sim/cockpit2/radios/actuators/nav1_frequency_hz")
adf1_freq   = find_dataref("sim/cockpit2/radios/actuators/adf1_frequency_hz")
adf2_freq   = find_dataref("sim/cockpit2/radios/actuators/adf2_frequency_hz")
com1_freq   = find_dataref("sim/cockpit2/radios/actuators/com1_frequency_hz_833")
com1_stby   = find_dataref("sim/cockpit2/radios/actuators/com1_standby_frequency_hz_833")
nav1_id     = find_dataref("sim/cockpit2/radios/indicators/nav1_nav_id")
adf1_brg    = find_dataref("sim/cockpit2/radios/indicators/adf1_relative_bearing_deg")
adf2_brg    = find_dataref("sim/cockpit2/radios/indicators/adf2_relative_bearing_deg")
rad_rms1    = find_dataref("hs125/rad/rms_single")
rad_rms2    = find_dataref("hs125/rad/rms_double")
aud_sel     = find_dataref("hs125/audio/sel")
iff_master  = find_dataref("hs125/iff/master")
iff_left    = find_dataref("hs125/iff/left")
iff_mode3   = find_dataref("hs125/iff/mode3")
sw_bat_sel  = find_dataref("hs125/sw/bat_sel")          -- 0 INT START, 1 NORMAL, 2 EMERG
sw_rud_bias = find_dataref("hs125/sw/rudder_bias")      -- panel script
sw_comp     = find_dataref("hs125/sw/comp")             -- instruments script
sw_horizon  = find_dataref("hs125/sw/horizon")
sw_ts       = find_dataref("hs125/sw/ts")
sw_slaved   = find_dataref("hs125/sw/slaved")
comp_sync   = find_dataref("hs125/ind/comp_sync")
air_valves  = find_dataref("hs125/sw/air_valve")
ws_side     = find_dataref("hs125/sw/ws_side")          -- panel script: W/SCREEN HEAT L, R
lt_ws_fail  = find_dataref("hs125/lt/altr_fail")        -- W/SCREEN HEAT POWER FAIL
rud_bias_nm = find_dataref("hs125/ind/rudder_bias_nm")
sw_dump     = find_dataref("hs125/sw/dump")
dump_deg    = find_dataref("hs125/ind/dump_deg")
beta        = find_dataref("sim/flightmodel/position/beta")
auto_lever  = find_dataref("hs125/auto/lever")
-- the zero reader (its own script)
zrx_on      = find_dataref("hs125/zr/on")
zrx_mode    = find_dataref("hs125/zr/mode")         -- 0 FLT INST, 1 INBOUND, 2 GLIDE PATH
zrx_pitch   = find_dataref("hs125/zr/pitch")
zrx_alt     = find_dataref("hs125/zr/alt")
zrx_vert    = find_dataref("hs125/zr/vert")         -- -1..1, + = fly right
zrx_horiz   = find_dataref("hs125/zr/horiz")        -- -1..1, + = fly up
zrx_off     = find_dataref("hs125/zr/off")

auto_phase = create_dataref("hs125/auto/phase", "number")   -- current card row, 0 = off
auto_fast  = create_dataref("hs125/auto/fast", "number")    -- 1 = recorder logs every second

----------------------------------------------------------------------- helpers
local KT = 1.943844                      -- m/s to knots
local atan2 = math.atan2 or math.atan    -- LuaJIT has atan2; Lua 5.4 has two-argument atan

local function clamp(v, lo, hi) if v < lo then return lo elseif v > hi then return hi else return v end end
local function wrap180(a) return (a + 180) % 360 - 180 end
local function toward(v, goal, step)
    if v < goal then return math.min(goal, v + step) else return math.max(goal, v - step) end
end

local function bearing(lat1, lon1, lat2, lon2)
    local p1, p2, dl = math.rad(lat1), math.rad(lat2), math.rad(lon2 - lon1)
    local y = math.sin(dl) * math.cos(p2)
    local x = math.cos(p1) * math.sin(p2) - math.sin(p1) * math.cos(p2) * math.cos(dl)
    return math.deg(atan2(y, x)) % 360
end

local mark_cmd = nil
disengage_later = nil       -- set by a row to stop the test pilot at the end of this frame
local points = 0

----------------------------------------------------------------------- controller state
local S = {}

local function reset_state()
    S = {
        on = false, row = 0, t = 0, clock = 0,
        -- longitudinal: "ground", "pitch", "ias", "mach", "alt"
        lon = "pitch", th_t = 0, th_cmd = 0, th_i = 0, ias_t = 200, ias_cmd = 200, ias_rate = 1.5,
        mach_t = 0.6, alt_t = 0, vs_max = 1500, alt_i = 0,
        pmin = -10, pmax = 15, ymax = 0.7, autotrim = true,
        -- throttle: "fixed", "rpm", "ias", "mach"
        thr = "fixed", lever = 0, lev_t = 0, lev_i = 0, rpm_t = 100,
        -- lateral
        hdg_t = 0, bank_max = 20, wings_level = false, hands_off = false, ail_i = 0,
        -- filtered signals
        ias_dot = 0, ias_prev = nil, alpha_f = 0,
        hist = {}, hist_t = 0,
        home_lat = 0, home_lon = 0, brake_rel = -1, upsets = 0,
    }
end
reset_state()

local function avg_n1() return (n1[0] + n1[1]) / 2 end

-- record of the last two minutes, one sample a second, for steadiness tests
local function sample(dt)
    S.hist_t = S.hist_t + dt
    if S.hist_t >= 1 then
        S.hist_t = 0
        S.hist[#S.hist + 1] = { ias = ias, alt = palt, mach = mach }
        if #S.hist > 130 then table.remove(S.hist, 1) end
    end
end

local function steady(win, d_ias, d_alt)
    local n = #S.hist
    if n <= win then return false end
    local a, z = S.hist[n - win], S.hist[n]
    return math.abs(z.ias - a.ias) < d_ias and math.abs(z.alt - a.alt) < d_alt
        and math.abs(j_pitch) < 0.06
end

local function point(label)
    points = points + 1
    print(string.format("HS125 auto point %d %s: ias=%.1f mach=%.3f alt=%.0f vs=%.0f pitch=%.1f aoa=%.1f "
        .. "lever=%.3f rpm=%.1f/%.1f trim=%.3f yoke=%.2f ail_needed=%.3f rud=%.2f roll=%.1f",
        points, label, ias, mach, palt, vs, theta, alpha, S.lever, n1[0], n1[1], elv_trim, j_pitch,
        S.ail_i, j_yaw, phi))
    if mark_cmd == nil then mark_cmd = find_command("hs125/test/mark") end
    mark_cmd:once()
end

local function say(msg) print("HS125 auto: " .. msg) end

-- mode setters, bumpless: integrators start from where the aircraft is now
local function set_lon(mode, a)
    if mode ~= S.lon then S.th_i = theta; S.alt_i = 0; S.ias_cmd = ias; S.th_cmd = theta end
    S.lon = mode
    if mode == "ias" then S.ias_t = a elseif mode == "mach" then S.mach_t = a
    elseif mode == "alt" then S.alt_t = a elseif mode == "pitch" then S.th_t = a end
end

local function set_thr(mode, a)
    if mode ~= S.thr then S.lev_i = S.lever end
    S.thr = mode
    if mode == "fixed" then S.lev_t = a elseif mode == "rpm" then S.rpm_t = a
    elseif mode == "ias" then S.ias_t = a; S.ias_cmd = ias elseif mode == "mach" then S.mach_t = a end
end

local function home_heading() return bearing(lat, lon, S.home_lat, S.home_lon) end
local function home_nm()
    local dn = (S.home_lat - lat) * 60
    local de = (S.home_lon - lon) * 60 * math.cos(math.rad(lat))
    return math.sqrt(dn * dn + de * de)
end

----------------------------------------------------------------------- control laws
-- the zero reader's full-scale pointer deflections (Dominie_zero_reader.lua's BANK_FS, PITCH_FS):
-- the card's pilot flies the change the pointer shows, as a pilot keeping it at zero would
local ZR_BANK_FS, ZR_PITCH_FS = 10, 5

local function q_scale() return clamp((150 / math.max(ias, 60)) ^ 2, 0.25, 2.0) end

-- speed error in knots (positive = too fast) for the current speed target
local function speed_error(mode)
    if mode == "mach" then
        return (mach - S.mach_t) * ias / math.max(mach, 0.05)
    end
    return ias - S.ias_cmd
end

local function longitudinal(dt)
    local sc = q_scale()
    if S.lon == "ground" then
        j_pitch = 0
        return
    end
    local th_t
    if S.lon == "pitch" then
        S.th_cmd = toward(S.th_cmd, S.th_t, 2.5 * dt)
        th_t = S.th_cmd
    elseif S.lon == "zr" then
        -- the zero reader's horizontal pointer: the pitch change it asks for (full scale ZR_PITCH_FS)
        th_t = theta + ZR_PITCH_FS * zrx_horiz
    elseif S.lon == "ias" or S.lon == "mach" then
        local e = speed_error(S.lon)
        S.th_i = clamp(S.th_i + 0.03 * e * dt, S.pmin, S.pmax)
        th_t = S.th_i + 0.4 * e + 4.0 * S.ias_dot
    else -- "alt": fly a flight path toward the height, then hold it
        local vs_t = clamp(3 * (S.alt_t - palt), -S.vs_max, S.vs_max)
        -- work in flight-path angle so the loop gain does not grow with true airspeed
        -- (a fixed deg-per-ft/min gain hunted +/-1,000 ft/min at 425 kt TAS)
        local v_fpm = math.max(tas * 196.85, 1)
        local gamma = math.deg(math.atan(vs_t / v_fpm))
        local dgam = math.deg(math.atan((vs_t - vs) / v_fpm))
        -- (gains 1.0/0.7 hunted +/-1,000 ft/min with landing flap in test 4; these match the
        -- old law at approach speed, where it was steady)
        S.alt_i = clamp(S.alt_i + 0.4 * dgam * dt, -6, 6)
        th_t = S.alpha_f + gamma + S.alt_i + 0.6 * dgam
    end
    th_t = clamp(th_t, S.pmin, S.pmax)
    local y = clamp(sc * (0.08 * (th_t - theta) - 0.10 * rate_q), -S.ymax, S.ymax)
    j_pitch = y
    -- auto-trim bleeds the steady stick force into the trim, as a pilot would
    if S.autotrim and ground == 0 then
        elv_trim = clamp(elv_trim + 0.12 * y * dt, -1, 1)
    end
end

local function throttle(dt)
    local lv = S.lever
    if S.thr == "fixed" then
        lv = toward(lv, S.lev_t, 0.25 * dt)
    elseif S.thr == "rpm" then
        local e = S.rpm_t - avg_n1()
        S.lev_i = clamp(S.lev_i + 0.004 * e * dt, 0, 1)
        lv = S.lev_i + 0.015 * e
    else
        local e = -speed_error(S.thr)
        S.lev_i = clamp(S.lev_i + 0.004 * e * dt, 0, 1)
        lv = S.lev_i + 0.03 * e - 0.15 * S.ias_dot
    end
    S.lever = clamp(lv, 0, 1)
    auto_lever[0] = S.asym and 0 or S.lever          -- asymmetric test: No 1 at idle
    auto_lever[1] = S.lever
end

local function lateral(dt)
    local sc = q_scale()
    local herr = wrap180(S.hdg_t - psi)
    if ground == 1 then
        -- nosewheel steering through the rudder pedals; wings level
        j_yaw = clamp(0.08 * herr - 0.15 * rate_r, -1, 1)
        j_roll = clamp(0.05 * (0 - phi) - 0.03 * rate_p, -1, 1)
        return
    end
    if S.hands_off then
        j_roll = 0
        j_yaw = 0
        return
    end
    if S.fix_roll then                  -- lateral card: stick and rudder held where it puts them
        j_roll = S.fix_roll
        j_yaw = S.fix_yaw or 0
        return
    end
    local phi_t = S.wings_level and 0 or clamp(1.2 * herr, -S.bank_max, S.bank_max)
    if S.zr_lat then
        -- the zero reader's vertical pointer: the bank change it asks for (full scale ZR_BANK_FS)
        phi_t = clamp(phi + ZR_BANK_FS * zrx_vert, -30, 30)
    end
    local be = phi_t - phi
    -- the integrator learns the aileron needed for wings level; only while flying straight
    if math.abs(phi_t) < 2 and (math.abs(be) < 5 or S.rud_hold) then   -- a steady sideslip may need more
        S.ail_i = clamp(S.ail_i + 0.01 * sc * be * dt, -0.4, 0.4)
    end
    j_roll = clamp(S.ail_i + sc * (0.03 * be - 0.04 * rate_p), -1, 1)
    local v = math.max(tas, 30)
    local r_turn = math.deg(9.81 * math.tan(math.rad(phi)) / v)
    j_yaw = clamp(-0.15 * sc * (rate_r - r_turn), -1, 1)
    if S.rud_hold then j_yaw = S.rud_hold end      -- lateral card: steady sideslip
end

----------------------------------------------------------------------- the card
-- Each row: name, enter(), run(dt) -> true when done.  S.t is time in the row.
-- two cards: the handling and performance survey ("main") and the auto-pilot card ("ap")
local cards = { main = {}, ap = {}, lat = {}, zr = {} }
local rows = cards.main          -- the card being flown
local building = cards.main      -- the card being written below
local function row(name, enter, run) building[#building + 1] = { name = name, enter = enter, run = run } end

local function level_point(label, min_t, enter)
    row(label, function()
        enter()
    end, function(dt)
        if S.t > min_t and steady(60, 0.8, 60) then point(label); return true end
        if S.t > 600 then point(label .. " (not steady)"); return true end
        return false
    end)
end

local function crossing(alts, label)
    -- marks each height in alts once as it is passed in the current direction
    for k, a in ipairs(alts) do
        if not S.crossed[a] and ((S.climbing and palt >= a) or (not S.climbing and palt <= a)) then
            S.crossed[a] = true
            point(label .. " " .. a .. " ft")
        end
    end
end

local stall_min
local function stall_rows(label, entry_ias, flap)
    row(label .. " entry", function()
        set_lon("alt", S.alt_t); set_thr("ias", entry_ias); flap_h = flap
    end, function(dt)
        if S.t > 60 and steady(30, 0.8, 60) then point(label .. " entry, trimmed"); return true end
        return S.t > 300
    end)
    row(label, function()
        S.autotrim = false; set_thr("fixed", 0)
        set_lon("ias", 30); S.ias_cmd = ias; S.ias_rate = 1.0
        S.pmax = 30; S.ymax = 1.0; S.wings_level = true; S.warned = false
        stall_min = 999; auto_fast = 1
    end, function(dt)
        stall_min = math.min(stall_min, ias)
        if stallw == 1 and not S.warned then S.warned = true; point(label .. " warning") end
        local why = nil
        if rate_q < -4 and j_pitch > 0.4 then why = "nose drop" end
        if math.abs(phi) > 20 then why = "wing drop" end
        if j_pitch > 0.97 then S.full_t = (S.full_t or 0) + dt else S.full_t = 0 end
        if S.full_t > 2 then why = "full back stick" end
        if S.ias_cmd < ias - 10 and S.t > 20 then why = "no further deceleration" end
        if why then point(label .. " (" .. why .. ") min ias " .. string.format("%.0f", stall_min)); return true end
        return S.t > 180
    end)
    row(label .. " recovery", function()
        S.autotrim = true; S.ias_rate = 1.5; S.pmax = 15; S.ymax = 0.7
        set_lon("pitch", -2); set_thr("fixed", 1)
    end, function(dt)
        if ias > 1.45 * stall_min and math.abs(phi) < 5 then
            S.wings_level = false; auto_fast = 0
            return true
        end
        return false
    end)
end

local function roll_check(label)
    row(label, function()
        S.hands_off = true; S.phi0 = phi; S.ail_trim0 = ail_trim
    end, function(dt)
        if S.t > 20 or math.abs(phi - S.phi0) > 20 then
            S.hands_off = false
            print(string.format("HS125 auto rollcheck %s: hands off %.0f s, bank %.1f -> %.1f, "
                .. "%.2f deg/s; aileron for wings level %.3f; aileron trim %.3f; ias %.0f",
                label, S.t, S.phi0, phi, (phi - S.phi0) / S.t, S.ail_i, S.ail_trim0, ias))
            return true
        end
        return false
    end)
end

-- 2: full power on the brakes
----------------------------------------------------------------------- engine start
-- PN Pt II Ch 1 (docs/pilots-manual.md 5.1-5.3): before-start checks, No 2 first, then No 1.
-- Rows for an engine that is already running finish at once.
local function running(e) return n1[e - 1] >= 38 and burning[e - 1] == 1 end
local function all_running() return running(1) and running(2) end

local function set_hp(e, v) if e == 1 then sw_hp_cock1 = v else sw_hp_cock2 = v end end
local function set_gen(e, v) if e == 1 then sw_gen1 = v else sw_gen2 = v end end
local function gen_fail(e) if e == 1 then return lt_gen1_fail == 1 else return lt_gen2_fail == 1 end end
local start_cmd = nil

----------------------------------------------------------------------- auto-pilot helpers
local ap_cmds = {}
local function ap_cmd(name)
    if ap_cmds[name] == nil then ap_cmds[name] = find_command("hs125/ap/" .. name) end
    return ap_cmds[name]
end

-- masters, 26 V AC and POWER on, selector MAG, channels out (PN Pt I Ch 7 para 12)
local function ap_power_on()
    apx_master = 1; apx_master4 = 1; apx_ac26 = 1
    if apx_power ~= 1 then apx_power = 1 end
    apx_fcs = 1; apx_a = 0; apx_e = 0
end

-- hand the stick, rudder and trim to the auto-pilot (the test pilot keeps the throttles)
local function ap_take(on)
    S.ap_hands = on
    apx_hands = on and 1 or 0
    if not on then S.hdg_t = psi end
end

local function ap_cutout()
    ap_cmd("cutout"):once()
    ap_take(false)
end

-- a point nm nautical miles from (la, lo) on true bearing brg
local function offset(la, lo, brg, nm)
    local b = math.rad(brg)
    return la + nm * math.cos(b) / 60, lo + nm * math.sin(b) / (60 * math.cos(math.rad(la)))
end
local function nm_to(la, lo)
    local dn = (la - lat) * 60
    local de = (lo - lon) * 60 * math.cos(math.rad(lat))
    return math.sqrt(dn * dn + de * de)
end

local function ap_power_rows()
    row("auto-pilot power-up", function()
        if apx_power ~= 1 then ap_power_on() end
    end, function(dt)
        if apx_power ~= 1 then ap_power_on() end
        if S.ap_power_clock == nil then S.ap_power_clock = S.clock end
        if apx_mi == 1 then
            if S.ap_rdy_clock == nil then S.ap_rdy_clock = S.clock end
            point(string.format("auto-pilot RDY %.0f s after POWER", S.ap_rdy_clock - S.ap_power_clock))
            return true
        end
        if S.t > 150 then disengage_later = "auto-pilot never showed RDY"; return false end
        return false
    end)
end

-- Radio presets for departure airfields (frequencies from X-Plane 12's own nav and airport
-- data).  Within 5 nm of one, the robot tunes them before start.
local PRESETS = {
    { icao = "EGSC", name = "Cambridge", lat = 52.205, lon = 0.175,
      nav1 = 11130, nav1_id = "ICMG", nav1_txt = "ILS 23 (ICMG) 111.30",
      adf1 = 332, adf1_txt = "CAM NDB 332", adf2 = 345, adf2_txt = "LUT NDB 345 (Luton)",
      com1 = 125905, com1_txt = "Cambridge Tower 125.905", com1_stby = 120965 },
}

local function nav_ident()
    -- X-Plane's navaid ident: a string in XLua, a byte array in the offline harness
    local ok, s = pcall(function()
        local v = nav1_id
        if type(v) == "string" then return v end
        local t = {}
        for i = 0, 7 do
            local c = v[i]
            if not c or c == 0 then break end
            t[#t + 1] = string.char(c)
        end
        return table.concat(t)
    end)
    return ok and s or "?"
end

local function tune_departure()
    for _, p in ipairs(PRESETS) do
        if nm_to(p.lat, p.lon) < 5 then
            nav1_freq = p.nav1; adf1_freq = p.adf1; adf2_freq = p.adf2
            com1_freq = p.com1; com1_stby = p.com1_stby
            rad_rms1 = 1; rad_rms2 = 1                                   -- RMI: ADF 1 single, ADF 2 double
            -- station box: VHF, VOR (ILS ident), ADF 1, ADF 2 and MKR selected
            aud_sel[1] = 1; aud_sel[3] = 1; aud_sel[4] = 1; aud_sel[5] = 1; aud_sel[6] = 1
            say(string.format("radios tuned for %s (%s): NAV 1 %s, ADF 1 %s, ADF 2 %s, COM 1 %s",
                p.name, p.icao, p.nav1_txt, p.adf1_txt, p.adf2_txt, p.com1_txt))
            return p
        end
    end
    return nil
end

local function departure_rows(with_ap)
    row("before start", function()
        S.lon = "ground"; set_thr("fixed", 0); S.lever = 0; S.lev_t = 0
        pbrake = 1; gear_h = 1; flap_h = 0; abrk_h = 0
        sw_battery = 1; sw_inv1 = 1; sw_inv2 = 1
        if not (running(1) and running(2)) then sw_bat_sel = 0 end     -- INT START for the starts
        sw_comp = 1; sw_horizon = 1; sw_ts = 1; sw_slaved = 1           -- flight instruments on
        air_valves[0] = 1; air_valves[1] = 1                            -- bleed for the cabin
        -- radios on (PN Pt I Ch 14): VOR/ILS, both ADFs, marker LO, IFF on Mode 3
        rad_ic = 1; rad_nav_pwr = 1; rad_adf1 = 1; rad_adf2 = 1; rad_marker = 0
        iff_master = 1; iff_left = 2; iff_mode3 = 1
        S.preset = tune_departure()
        if with_ap then ap_power_on() end       -- RDY while the engines start
        sw_lp_cock1 = 1; sw_lp_cock2 = 1; sw_lp_pump1 = 1; sw_lp_pump2 = 1
        sw_relight1 = 0; sw_relight2 = 0; sw_eng_sel = 0
        if not running(1) then sw_hp_cock1 = 0; sw_gen1 = 0 end
        if not running(2) then sw_hp_cock2 = 0; sw_gen2 = 0 end
    end, function(dt)
        -- POWER drops out unless the busbar is already live, so pull it again once it is
        if with_ap and S.t > 1 and bus_volts[0] > 18 and apx_power ~= 1 then ap_power_on() end
        if with_ap and S.ap_power_clock == nil and apx_power == 1 then S.ap_power_clock = S.clock end
        if S.t < 5 then return false end
        if bus_volts[0] < 18 then
            disengage_later = "no electrical power (bus " .. string.format("%.0f", bus_volts[0]) .. " V)"
            return false
        end
        say(string.format("before-start checks done; bus %.1f V", bus_volts[0]))
        return true
    end)

    local function start_row(e)
        row("start engine " .. e, function()
            S.lon = "ground"; set_thr("fixed", 0)
            S.st = running(e) and "done" or "select"
            S.tries = S.tries or 0
            S.jpt_max, S.st_t = 0, 0
        end, function(dt)
            S.st_t = S.st_t + dt
            local t, j = S.st_t, jpt[e - 1]
            if S.st == "done" then return true
            elseif S.st == "select" then
                sw_eng_sel = e                                  -- STARTER SELECTED on
                if t > 2 then set_hp(e, 1); S.st = "cock"; S.st_t = 0 end
            elseif S.st == "cock" then
                if t > 1 then
                    if start_cmd == nil then start_cmd = find_command("hs125/start/press") end
                    start_cmd:once()
                    S.tries = S.tries + 1
                    say(string.format("engine %d: START pressed (attempt %d), bus %.1f V", e, S.tries, bus_volts[0]))
                    S.st = "cycle"; S.st_t = 0
                end
            elseif S.st == "cycle" then
                S.jpt_max = math.max(S.jpt_max, j)
                local why = nil
                if j > 800 then why = string.format("JPT %.0f, hot start", j)
                elseif t > 15 and burning[e - 1] == 0 then why = "not lit within 15 s"
                elseif t > 30 and lt_start_op == 1 then why = "STARTER OPERATING still on at 30 s"
                elseif t > 90 then why = string.format("not at idle after 90 s (%.1f%%)", n1[e - 1]) end
                if why then
                    set_hp(e, 0); sw_eng_sel = 0
                    say("engine " .. e .. " start abandoned: " .. why .. "; HP cock shut")
                    if S.tries >= 2 then disengage_later = "engine " .. e .. " would not start"; S.st = "failed"
                    else S.st = "wait"; S.st_t = 0 end
                elseif n1[e - 1] >= 39 and lt_start_op == 0 then
                    set_gen(e, 1)
                    S.st = "gen"; S.st_t = 0
                    point(string.format("engine %d at idle, %.0f s after START, peak JPT %.0f", e, t, S.jpt_max))
                end
            elseif S.st == "wait" then                         -- one minute before another try
                if t > 60 then S.st = "select"; S.st_t = 0 end
            elseif S.st == "gen" then                           -- 15 s after STARTER OPERATING out
                if t > 15 then
                    say(string.format("engine %d: GEN %s, bus %.1f V", e, gen_fail(e) and "FAIL still on" or "on line",
                        bus_volts[0]))
                    S.st = "done"; S.tries = 0
                end
            end
            return false
        end)
    end
    start_row(2)
    start_row(1)

    row("after start", function()
        sw_eng_sel = 0; sw_gen1 = 1; sw_gen2 = 1; sw_bat_sel = 1      -- battery selector back to NORMAL
        S.sync_cmd = nil
        -- windscreen heating (PN Pt I Ch 11 para 12(c)): hold POWER SUPPLY ON until POWER FAIL goes out
        ws_side[0] = 1; ws_side[1] = 1
        find_command("hs125/ws/power_on"):start(); S.ws_held = true
    end, function(dt)
        if S.ws_held and (lt_ws_fail == 0 or S.t > 5) then
            find_command("hs125/ws/power_on"):stop(); S.ws_held = false
        end
        -- synchronise the compass: hold L or R until the pointer centres (PN 14(h))
        local want = (comp_sync > 0.02) and "hs125/comp/sync_l" or ((comp_sync < -0.02) and "hs125/comp/sync_r" or nil)
        if want ~= S.sync_cmd then
            if S.sync_cmd then find_command(S.sync_cmd):stop() end
            if want then find_command(want):start() end
            S.sync_cmd = want
        end
        if S.t < 10 or (S.sync_cmd and S.t < 60) then return false end
        if S.sync_cmd then find_command(S.sync_cmd):stop(); S.sync_cmd = nil end
        say(string.format("after start: rpm %.1f/%.1f, JPT %.0f/%.0f, bus %.1f V, GEN FAIL %d/%d, W/S POWER FAIL %d",
            n1[0], n1[1], jpt[0], jpt[1], bus_volts[0], lt_gen1_fail, lt_gen2_fail, lt_ws_fail))
        return true
    end)
    if with_ap then ap_power_rows() end

    row("line-up", function()
        auto_fast = 1
        flap_h = 1 / 3; gear_h = 1; abrk_h = 0; pbrake = 1
        S.lon = "ground"; set_thr("fixed", 1); S.hdg_t = psi
        S.rwy_true, S.rwy_mag, S.rwy_lat, S.rwy_lon, S.rwy_alt = psi, mag_psi, lat, lon, palt
        S.loc_seen = loc_sig == 1
        -- what the receivers are picking up (the ADFs have no ident dataref: their bearings)
        local id = nav_ident()
        say(string.format("receiving: NAV 1 ident '%s'%s, localiser %s; ADF 1 bearing %.0f, ADF 2 bearing %.0f",
            id, (S.preset and id ~= S.preset.nav1_id) and (" (expected " .. S.preset.nav1_id .. ")") or "",
            S.loc_seen and "yes" or "no", adf1_brg, adf2_brg))
    end, function(dt)
        -- keep looking: a card started straight into the line-up enters it before the receiver's
        -- first reading
        if loc_sig == 1 and not S.loc_seen then S.loc_seen = true; say("localiser now received") end
        if S.t < 5 then     -- still on the brakes: the runway as the instruments now read it
            S.rwy_true, S.rwy_mag, S.rwy_lat, S.rwy_lon, S.rwy_alt = psi, mag_psi, lat, lon, palt
        end
        if S.t > 10 and avg_n1() > 98 then point("full power on the brakes"); return true end
        return S.t > 60
    end)

    -- 3/4: take-off, rotate at VR 106, V2 111, clean up at 150 kt
    row("take-off", function()
        pbrake = 0; S.brake_rel = S.clock; S.rotated = false
    end, function(dt)
        if not S.rotated and ias >= 106 then
            S.rotated = true; point("rotate")
            S.pmin = 0; S.pmax = 15; set_lon("pitch", 10)
        end
        if S.rotated and ground == 0 and agl > 15 then return true end
        return false
    end)

    row("initial climb", function()
        set_lon("ias", 115); S.ias_cmd = ias; S.ias_rate = 1.0; S.pmin = 3
    end, function(dt)
        if vs > 300 and agl > 15 then gear_h = 0 end
        if agl > 120 then S.ias_t = 150 end
        if ias > 145 and gear_h == 0 then flap_h = 0 end
        return flap_h == 0 and flap_deg[0] < 1 and ias > 145
    end)
end
departure_rows(false)

-- 5/6: climb at 230 kt / M0.56; 100% for 5 minutes then 96%
row("climb", function()
    auto_fast = 0
    S.climbing = true; S.ias_rate = 1.5
    set_lon("ias", 230); set_thr("rpm", 100); S.low_vs_t = 0
end, function(dt)
    if S.brake_rel >= 0 and S.clock - S.brake_rel > 300 then S.rpm_t = 96 end
    crossing({ 5000, 10000, 20000 }, "climb")
    if S.lon == "ias" and mach >= 0.56 then set_lon("mach", 0.56); point("changeover to M0.56") end
    if vs < 300 and palt > 15000 then S.low_vs_t = S.low_vs_t + dt else S.low_vs_t = 0 end
    if S.low_vs_t > 60 then S.alt_t = math.floor(palt / 500) * 500; point("climb ceiling"); return true end
    if palt >= 29700 then S.alt_t = 30000; return true end
    return false
end)

-- 7: level at 30,000 ft, 93.5% RPM, hands-off trim
level_point("cruise 93.5% RPM", 120, function()
    S.climbing = false; set_lon("alt", S.alt_t); set_thr("rpm", 93.5)
end)
roll_check("cruise")

-- 8: Mach 0.65, turning for home on the way
row("turn for home", function()
    S.hdg_t = home_heading(); set_thr("mach", 0.65)
end, function(dt)
    S.hdg_t = home_heading()
    return math.abs(wrap180(S.hdg_t - psi)) < 3 and math.abs(phi) < 3
end)
level_point("cruise M0.65", 120, function() set_thr("mach", 0.65) end)

-- 9: descent, throttles closed, M0.67 / 240 kt
row("descent", function()
    S.climbing = false; set_thr("fixed", 0); abrk_h = 0
    set_lon("mach", 0.67); auto_fast = 0
end, function(dt)
    S.hdg_t = home_heading()
    if S.lon == "mach" and ias >= 240 then set_lon("ias", 240) end
    crossing({ 25000, 20000 }, "descent")
    if palt < 18600 then S.alt_t = 18000; return true end
    return false
end)

-- 10/11: clean stall at 18,000 ft
stall_rows("clean stall", 150, 0)

-- 12: hold at 10,000 ft, 175 kt
row("descend to 10,000 ft", function()
    S.alt_t = 10000; set_lon("ias", 230); set_thr("fixed", 0); S.climbing = false
end, function(dt)
    S.hdg_t = home_heading()
    return palt < 10600
end)
level_point("hold 175 kt", 150, function()
    set_lon("alt", 10000); set_thr("ias", 175); S.ias_rate = 1.0
end)
roll_check("hold")

-- 13-15: approach configurations, flown at height
row("descend to 6,000 ft", function()
    set_lon("ias", 200); set_thr("fixed", 0.15)
end, function(dt)
    S.hdg_t = home_heading()
    return palt < 6500 or agl * 3.28 < 3000
end)
-- drag build-up at one speed, so gear and flap drag can be told apart
-- rudder bias (PN Pt I Ch 5 para 4(c)): No 1 at idle and No 2 holding 160 kt, wings held level
-- by the test pilot; sideslip and aileron with the bias ON and then OFF
local function asym_row(label, bias)
    row(label, function()
        S.alt_t = math.max(6000, math.floor(palt / 500) * 500)
        set_lon("alt", S.alt_t); set_thr("ias", 160); S.asym = true; S.wings_level = true
        sw_rud_bias = bias
        S.bsum, S.asum, S.n = 0, 0, 0
    end, function(dt)
        if S.t > 40 then S.bsum = S.bsum + beta; S.asum = S.asum + S.ail_i; S.n = S.n + 1 end
        if S.t >= 70 then
            point(string.format("%s: sideslip %.1f deg, aileron %.3f, bias moment %.0f N m, rpm %.0f/%.0f", label,
                S.bsum / S.n, S.asum / S.n, rud_bias_nm, n1[0], n1[1]))
            return true
        end
        return false
    end)
end
asym_row("asymmetric thrust, rudder bias ON", 1)
asym_row("asymmetric thrust, rudder bias OFF", 0)
row("asymmetric: both engines", function()
    sw_rud_bias = 1; S.asym = false; S.wings_level = false
end, function(dt) return S.t > 20 end)

level_point("drag: clean, 160 kt", 90, function()
    S.alt_t = math.max(6000, math.floor(palt / 500) * 500)
    set_lon("alt", S.alt_t); set_thr("ias", 160); flap_h = 0; gear_h = 0
end)
level_point("drag: gear down, 160 kt", 90, function() gear_h = 1 end)
level_point("drag: gear down, flap 15, 160 kt", 90, function() flap_h = 1 / 3 end)
level_point("flap 15, gear down, 150 kt", 90, function()
    set_lon("alt", S.alt_t); set_thr("ias", 150); flap_h = 1 / 3; gear_h = 1
end)
level_point("flap 25, 130 kt", 90, function() flap_h = 2 / 3; set_thr("ias", 130) end)
level_point("flap 50, approach 116 kt", 90, function() flap_h = 1; set_thr("ias", 116) end)
level_point("flap 50, threshold 106 kt", 90, function() set_thr("ias", 106) end)
-- airbrake DUMP (PN Pt I Ch 5 para 6(b)): a short look at its drag and lift loss in the air,
-- throttles and attitude fixed, before the landing-flap stall
row("airbrake DUMP", function()
    S.th_hold = theta; set_lon("pitch", theta); S.th_t = theta
    set_thr("fixed", S.lever)
    abrk_h = 1; S.v0, S.dumped = ias, false
end, function(dt)
    if S.t > 3 and not S.dumped then sw_dump = 1; S.dumped = true; S.t_dump, S.v_dump = S.t, ias end
    if S.dumped and S.t > S.t_dump + 12 then
        point(string.format("airbrake DUMP: flaps +%.0f deg, %.1f kt/s and %.0f ft/min in 12 s", dump_deg,
            (ias - S.v_dump) / 12, vs))
        sw_dump = 0; abrk_h = 0
        return true
    end
    return false
end)
stall_rows("landing-flap stall", 106, 1)

-- go-around and clean up, then wait to hand back
row("go-around", function()
    set_lon("alt", S.alt_t); set_thr("fixed", 1)
end, function(dt)
    if ias > 120 then flap_h = 2 / 3 end
    if vs > 0 then gear_h = 0 end
    if ias > 135 then flap_h = 1 / 3 end
    if ias > 150 then flap_h = 0 end
    return ias > 160 and flap_deg[0] < 1
end)
local function hand_back_row()
    row("hand back", function()
        set_lon("alt", S.alt_t); set_thr("ias", 200)
        S.hdg_t = home_heading()
        say("test card complete; holding " .. S.alt_t .. " ft and 200 kt for home")
    end, function(dt)
        -- head for the field; within 5 nm hold the heading and fly straight over it, and only
        -- turn back once 10 nm out, rather than orbiting a point inside the turning circle
        local d = home_nm()
        if d < 5 then S.overhead = true elseif d > 10 then S.overhead = false end
        if not S.overhead then S.hdg_t = home_heading() end
        if S.t > 60 and not S.told then
            S.told = true
            say(string.format("ready to hand back: set both throttles to about %.0f%% of their travel, "
                .. "then use hs125/test/auto_stop", S.lever * 100))
        end
        return false
    end)
end
hand_back_row()

----------------------------------------------------------------------- the auto-pilot card
-- PN Pt I Ch 7 paras 13-15, flown with the auto-pilot's own controls while the test pilot keeps
-- the throttles.  Every check is an "HS125 auto point" line; the coupled approach also writes
-- "HS125 auto ils" lines every 5 s.
building = cards.ap
departure_rows(true)

-- Flown as a circuit to the departure runway: climb to 4,000 ft turning onto a left-hand
-- downwind leg 5 nm abeam, test the modes along the downwind leg, then base and a coupled ILS.
local AP_ALT_AGL = 4000
local SPACING = 5            -- nm, downwind leg abeam the runway
local function rwy_point(along, left)       -- nm along the take-off direction from the start, nm left
    local la, lo = offset(S.rwy_lat, S.rwy_lon, S.rwy_true, along)
    return offset(la, lo, (S.rwy_true - 90) % 360, left)
end
local function rwy_along()                   -- nm along the take-off direction from the start point
    local dn = (lat - S.rwy_lat) * 60
    local de = (lon - S.rwy_lon) * 60 * math.cos(math.rad(lat))
    local c = math.rad(S.rwy_true)
    return dn * math.cos(c) + de * math.sin(c)
end
local function downwind_true() return (S.rwy_true + 180) % 360 end

-- the climb onto the downwind leg and a steady hand-flown point on it (both circuit cards)
local function circuit_rows(with_ap)
    row("climb to downwind", function()
        if with_ap and apx_power ~= 1 then ap_power_on() end
        S.circuit = S.rwy_lat ~= nil
        S.ap_alt = math.floor(((S.rwy_alt or 0) + AP_ALT_AGL) / 100) * 100
        S.alt_t = S.ap_alt
        set_lon("ias", 200); set_thr("rpm", 100); S.climbing = true; S.crossed = {}
        if S.circuit then S.d0 = { rwy_point(4, SPACING) } end
        S.bank_max = 25
    end, function(dt)
        if S.lon == "ias" and palt >= S.ap_alt - 300 then set_lon("alt", S.ap_alt); set_thr("ias", 180) end
        if not S.circuit then return S.lon == "alt" end
        if agl * 3.28084 > 1000 then
            if S.d0 then
                S.hdg_t = bearing(lat, lon, S.d0[1], S.d0[2])
                if nm_to(S.d0[1], S.d0[2]) < 1.5 then S.d0 = nil end
            else
                S.hdg_t = downwind_true()
            end
        end
        return S.d0 == nil and S.lon == "alt" and math.abs(wrap180(psi - downwind_true())) < 5
    end)
    level_point("downwind, hand flown", 20, function()
        set_lon("alt", S.ap_alt); set_thr("ias", 180)
        if S.circuit then S.hdg_t = downwind_true() end
    end)
end
circuit_rows(true)

row("AP engage, attitude hold", function()
    apx_a = 1; apx_e = 1
    ap_take(true)                   -- hand over first: the auto-pilot won't engage under the robot
    ap_cmd("engage"):once()
    apx_damper = 1
    S.ap0 = { th = theta, hdg = mag_psi, alt = palt }
end, function(dt)
    if S.t > 2 and apx_engaged ~= 1 then
        point(string.format("AP did not engage (indicator %d)", apx_mi)); ap_take(false)
        disengage_later = "auto-pilot would not engage"; return false
    end
    if S.t >= 30 then
        point(string.format("AP attitude hold 30 s: pitch %.1f -> %.1f, heading %.0f -> %.0f, height %+.0f ft, "
            .. "indicators AP %d YD %d", S.ap0.th, theta, S.ap0.hdg, mag_psi, palt - S.ap0.alt, apx_mi, apx_mi_yd))
        return true
    end
    return false
end)

row("AP height lock", function()
    apx_height = 1
    S.h0, S.hmin, S.hmax = palt, palt, palt
end, function(dt)
    if S.t > 15 then S.hmin = math.min(S.hmin, palt); S.hmax = math.max(S.hmax, palt) end
    if S.t >= 45 then
        point(string.format("AP height lock 45 s: selected at %.0f ft, then %+.0f / %+.0f ft", S.h0,
            S.hmin - S.h0, S.hmax - S.h0))
        return true
    end
    return false
end)

row("AP pitch control", function()
    ap_cmd("pitch_down"):start()
    S.held, S.h0, S.lock_out, S.repull = true, palt, nil, nil
end, function(dt)
    if S.held and S.t >= 2.5 then ap_cmd("pitch_down"):stop(); S.held = false end
    if S.lock_out == nil and S.t >= 3 then S.lock_out = apx_height == 0 end
    if S.repull == nil and S.t >= 8 then apx_height = 1; S.repull = palt end
    if S.t >= 45 then
        point(string.format("AP pitch control: fast rate %s the height lock; %.0f ft lost before re-selecting, "
            .. "levelled %+.0f ft from there, vs %.0f", S.lock_out and "released" or "did NOT release",
            S.h0 - S.repull, palt - S.repull, vs))
        return true
    end
    return false
end)

-- a turn off the downwind heading on the BANK knob, then ALTER HEADING back onto it
row("AP bank knob", function()
    for _ = 1, 4 do ap_cmd("bank_left"):once() end
    S.bsum, S.bn, S.centred, S.h1 = 0, 0, false, nil
end, function(dt)
    if S.t > 8 and S.t <= 15 then S.bsum = S.bsum + phi; S.bn = S.bn + 1 end
    if not S.centred and S.t >= 15 then
        for _ = 1, 4 do ap_cmd("bank_right"):once() end
        S.centred = true
    end
    if S.h1 == nil and S.t >= 30 then S.h1 = mag_psi end
    if S.t >= 45 then
        point(string.format("AP bank knob, 4 clicks left: bank %.1f; centred: bank %.1f, heading %.0f -> %.0f "
            .. "over 15 s", S.bsum / math.max(S.bn, 1), phi, S.h1, mag_psi))
        return true
    end
    return false
end)

row("AP alter heading", function()
    if S.circuit then apx_bug = (S.rwy_mag + 180) % 360 else apx_bug = (mag_psi + 40) % 360 end
    S.turn = wrap180(apx_bug - mag_psi)
    ap_cmd("alter_heading"):start()
    S.held, S.maxbank, S.on_t = true, 0, nil
end, function(dt)
    if S.held and S.t >= 2.5 then ap_cmd("alter_heading"):stop(); S.held = false end
    S.maxbank = math.max(S.maxbank, math.abs(phi))
    local err = wrap180(mag_psi - apx_bug)
    if S.on_t == nil and S.t > 8 and math.abs(err) < 2 and math.abs(phi) < 2 then S.on_t = S.t end
    if (S.on_t and S.t > S.on_t + 10) or S.t > 120 then
        point(string.format("AP alter heading %+.0f: heading %.0f against %.0f set, %s, max bank %.0f", S.turn,
            mag_psi, apx_bug, S.on_t and string.format("steady after %.0f s", S.on_t) or "NOT steady after 120 s",
            S.maxbank))
        return true
    end
    return false
end)

-- cut out, then by hand along the downwind leg to the base turn: 12 nm before the start point
-- (or 3 nm on if already past it), down to about 2,500 ft above the field, approach flap
row("AP cut-out, to base", function()
    ap_cutout()
    S.cut_logged = false
    if not S.loc_seen or not S.circuit then
        say("no localiser on NAV 1 at the line-up: skipping the coupled approach")
        S.skip_ils = true
        return
    end
    S.app_alt = math.floor((S.rwy_alt + 2500) / 100) * 100
    S.alt_t = S.app_alt; S.vs_max = 1500
    local along = math.min(-12, rwy_along() - 3)
    S.b0 = { rwy_point(along, SPACING) }
    set_lon("alt", S.app_alt); set_thr("ias", 160)
end, function(dt)
    if not S.cut_logged and S.t > 1 then
        S.cut_logged = true
        point(string.format("AP cut-out button: %s", apx_engaged == 0 and "disengaged" or "still ENGAGED"))
    end
    if S.skip_ils then return S.cut_logged end
    S.hdg_t = bearing(lat, lon, S.b0[1], S.b0[2])
    if ias < 170 then flap_h = 1 / 3 end
    if ias < 150 and flap_deg[0] > 14 then flap_h = 2 / 3; set_thr("ias", 130) end
    return nm_to(S.b0[1], S.b0[2]) < 1.0 and S.cut_logged
end)

row("ILS set-up", function()
    if S.skip_ils then return end
    S.hdg_t = (S.rwy_true + 90) % 360           -- base leg, across the localiser
    flap_h = 2 / 3; set_thr("ias", 130)
end, function(dt)
    if S.skip_ils then return true end
    if S.t > 20 and math.abs(wrap180(psi - S.hdg_t)) < 5 then
        apx_bug = S.rwy_mag
        apx_fcs = 3
        apx_a = 1; apx_e = 1
        ap_take(true)
        ap_cmd("engage"):once()
        apx_damper = 1; apx_height = 1; apx_beam = 1
        point(string.format("BEAM pulled: heading %.0f, localiser %.2f dots, glide path %.2f dots, %.1f nm from "
            .. "the threshold", mag_psi, hdef, vdef, nm_to(S.rwy_lat, S.rwy_lon)))
        return true
    end
    return false
end)

row("coupled approach", function()
    if S.skip_ils then return end
    auto_fast = 1
    S.loc_t, S.gs_t, S.log_t, S.worst = nil, nil, 0, 0
end, function(dt)
    if S.skip_ils then return true end
    local agl_ft = agl * 3.28084
    if S.t >= S.log_t then
        S.log_t = S.t + 5
        print(string.format("HS125 auto ils t=%.0f d=%.1f hdef=%.2f vdef=%.2f loc=%d gs=%d hdg=%.0f bank=%.0f "
            .. "alt=%.0f agl=%.0f ias=%.0f vs=%.0f beam=%d glide=%d height=%d engaged=%d", S.t,
            nm_to(S.rwy_lat, S.rwy_lon), hdef, vdef, loc_sig, gs_sig, mag_psi, phi, palt, agl_ft, ias, vs,
            apx_beam, apx_glide, apx_height, apx_engaged))
    end
    local function abandon(why)
        point("coupled approach abandoned: " .. why)
        ap_cutout()
        return true
    end
    if apx_engaged ~= 1 then return abandon("auto-pilot disengaged itself") end
    -- the needles travel rather than jump, so a reading only counts once it has held a while
    if loc_sig == 1 and math.abs(hdef) < 0.3 then S.loc_in = (S.loc_in or 0) + dt else S.loc_in = 0 end
    if gs_sig == 1 and math.abs(vdef) < 0.3 then S.gs_in = (S.gs_in or 0) + dt else S.gs_in = 0 end
    if S.loc_t == nil then
        if S.loc_in > 5 then
            S.loc_t = S.t
            point(string.format("localiser captured %.0f s after BEAM, %.1f nm out", S.t, nm_to(S.rwy_lat, S.rwy_lon)))
        elseif S.t > 300 then
            return abandon(string.format("localiser not captured after 5 min (%.2f dots)", hdef))
        elseif S.t > 60 and loc_sig == 0 then
            return abandon("flew out of the localiser's coverage before capturing it")
        end
    else
        S.worst = math.max(S.worst, math.abs(hdef))
        if math.abs(hdef) > 2.0 then return abandon(string.format("localiser diverging (%.2f dots)", hdef)) end
        if S.gs_t == nil then
            if S.gs_in > 3 then
                apx_glide = 1; flap_h = 1; gear_h = 1; set_thr("ias", 120)
                S.gs_t = S.t
                point(string.format("GLIDE pulled at %.0f ft, %.1f nm out", palt, nm_to(S.rwy_lat, S.rwy_lon)))
            elseif S.t > 900 then
                return abandon("glide path not reached after 15 min")
            end
        elseif S.t > S.gs_t + 30 and math.abs(vdef) > 1.5 then
            return abandon(string.format("glide path diverging (%.2f dots)", vdef))
        end
    end
    if agl_ft < 400 then
        if S.gs_t then
            point(string.format("break-off at 400 ft: localiser %.2f dots (worst %.2f since capture), glide path "
                .. "%.2f dots, ias %.0f, vs %.0f", hdef, S.worst, vdef, ias, vs))
            ap_cutout()
            return true
        end
        return abandon("below 400 ft without the glide path")
    end
    return false
end)

-- go-around from either approach, clean up and climb back to the approach height
local function go_around_row()
    row("go-around", function()
        if S.ap_hands then ap_cutout() end
        apx_damper = 0; apx_beam = 0; apx_glide = 0
        auto_fast = 0
        S.alt_t = S.app_alt or math.max(3000, math.floor(palt / 500) * 500)
        set_lon("ias", 135); S.ias_cmd = ias; set_thr("fixed", 1)
    end, function(dt)
        if vs > 300 then gear_h = 0 end
        if ias > 130 then flap_h = 1 / 3 end
        if gear_h == 0 and flap_deg[0] < 16 and S.ias_t < 170 then S.ias_t = 170 end
        if ias > 155 and gear_h == 0 then flap_h = 0 end
        if flap_deg[0] < 1 and ias > 160 then set_lon("alt", S.alt_t); return true end
        return false
    end)
end
go_around_row()
hand_back_row()

----------------------------------------------------------------------- the zero reader card
-- PN Pt I Ch 6 para 17: the same circuit as the auto-pilot card, flown by hand (the test pilot's
-- own control laws) but with the pilot doing only what the zero reader's pointers say: a bank
-- change of ZR_BANK_FS for a full-scale vertical pointer, a pitch change of ZR_PITCH_FS for a
-- full-scale horizontal one.  On the downwind leg: the PITCH setting, ALT, and a turn onto the
-- heading selector and back (FLT INST); then INBOUND and GLIDE PATH down the departure
-- runway's ILS to 400 ft.  The approach writes "HS125 auto zr" lines every 5 s.
building = cards.zr
departure_rows(false)
circuit_rows(false)

local function zr_fly(on)
    S.zr_lat = on
    if on then set_lon("zr") else S.hdg_t = psi end
end

-- the pointers' mean size over a row, for its point line
local function zr_track(dt)
    S.zr_n = (S.zr_n or 0) + 1
    S.zr_v = (S.zr_v or 0) + math.abs(zrx_vert)
    S.zr_h = (S.zr_h or 0) + math.abs(zrx_horiz)
end
local function zr_mean()
    local n = math.max(S.zr_n or 0, 1)
    local v, h = (S.zr_v or 0) / n, (S.zr_h or 0) / n
    S.zr_n, S.zr_v, S.zr_h = 0, 0, 0
    return v, h
end

row("ZR on, PITCH setting", function()
    zrx_on = 1; zrx_mode = 0; zrx_alt = 0
    apx_fcs = 1                                -- MAG: the zero reader's heading reference
    apx_bug = math.floor(mag_psi + 0.5) % 360  -- the heading selector on the present heading
    S.p0 = math.floor(theta * 2 + 0.5) / 2
    zrx_pitch = S.p0 + 1.5                     -- 1.5 deg nose up on the PITCH control
    zr_fly(true)
    S.psum, S.pn = 0, 0
end, function(dt)
    if S.t < 2 then return false end
    if zrx_off == 1 then
        point("zero reader OFF flags in view: not powered"); disengage_later = "zero reader not powered"
        return false
    end
    if S.t > 10 then S.psum = S.psum + theta; S.pn = S.pn + 1; zr_track(dt) end
    if S.t >= 30 then
        local v, h = zr_mean()
        point(string.format("ZR PITCH %.1f set (was %.1f): pitch %.1f over the last 20 s, heading %.0f against %.0f set; "
            .. "pointers mean %.2f / %.2f of full scale", zrx_pitch, S.p0, S.psum / S.pn, mag_psi, apx_bug, v, h))
        return true
    end
    return false
end)

row("ZR ALT", function()
    zrx_alt = 1
    S.h0, S.hmin, S.hmax = palt, palt, palt
end, function(dt)
    if S.t > 15 then S.hmin = math.min(S.hmin, palt); S.hmax = math.max(S.hmax, palt); zr_track(dt) end
    if S.t >= 60 then
        local v, h = zr_mean()
        point(string.format("ZR ALT 60 s: selected at %.0f ft, then %+.0f / %+.0f ft (from 15 s), vs %.0f; "
            .. "pointers mean %.2f / %.2f", S.h0, S.hmin - S.h0, S.hmax - S.h0, vs, v, h))
        return true
    end
    return false
end)

-- FLT INST: the heading selector 30 deg off the downwind heading, then back onto it
local function zr_turn_row(label, d)
    row(label, function()
        S.hdg0 = S.hdg0 or apx_bug
        apx_bug = (S.hdg0 + d) % 360
        S.turn = wrap180(apx_bug - mag_psi)
        S.maxbank, S.on_t, S.over = 0, nil, 0
    end, function(dt)
        S.maxbank = math.max(S.maxbank, math.abs(phi))
        local err = wrap180(mag_psi - apx_bug)
        if S.t > 5 and err * S.turn > 0 then S.over = math.max(S.over, math.abs(err)) end
        if S.on_t == nil and S.t > 5 and math.abs(err) < 2 and math.abs(phi) < 2 then S.on_t = S.t end
        if S.on_t then zr_track(dt) end
        if (S.on_t and S.t > S.on_t + 15) or S.t > 120 then
            local v, h = zr_mean()
            point(string.format("ZR FLT INST turn %+.0f: heading %.0f against %.0f set, %s, max bank %.0f, overshoot %.1f; "
                .. "pointers then %.2f / %.2f", S.turn, mag_psi, apx_bug,
                S.on_t and string.format("steady after %.0f s", S.on_t) or "NOT steady after 120 s", S.maxbank, S.over, v, h))
            return true
        end
        return false
    end)
end
zr_turn_row("ZR heading 30 left", -30)
zr_turn_row("ZR heading back", 0)

-- by the test pilot's own laws to the base turn, as the auto-pilot card
row("ZR to base", function()
    zr_fly(false); zrx_alt = 0
    if not S.loc_seen or not S.circuit then
        say("no localiser on NAV 1 at the line-up: skipping the zero reader approach")
        S.skip_ils = true
        return
    end
    S.app_alt = math.floor((S.rwy_alt + 2500) / 100) * 100
    S.alt_t = S.app_alt; S.vs_max = 1500
    local along = math.min(-12, rwy_along() - 3)
    S.b0 = { rwy_point(along, SPACING) }
    set_lon("alt", S.app_alt); set_thr("ias", 160)
end, function(dt)
    if S.skip_ils then return true end
    S.hdg_t = bearing(lat, lon, S.b0[1], S.b0[2])
    if ias < 170 then flap_h = 1 / 3 end
    if ias < 150 and flap_deg[0] > 14 then flap_h = 2 / 3; set_thr("ias", 130) end
    return nm_to(S.b0[1], S.b0[2]) < 1.0
end)

row("ZR ILS set-up", function()
    if S.skip_ils then return end
    S.hdg_t = (S.rwy_true + 90) % 360           -- base leg, across the localiser
    flap_h = 2 / 3; set_thr("ias", 130)
end, function(dt)
    if S.skip_ils then return true end
    if S.t > 20 and math.abs(wrap180(psi - S.hdg_t)) < 5 then
        -- PN 17(d)(ii): MAG ILS on the flight control selector, the heading selector on the
        -- localiser's QDM, INBOUND; ALT on until the glide path
        apx_bug = S.rwy_mag
        apx_fcs = 3
        zrx_mode = 1; zrx_alt = 1
        zr_fly(true)
        point(string.format("ZR INBOUND: heading %.0f, localiser %.2f dots, glide path %.2f dots, %.1f nm from "
            .. "the threshold", mag_psi, hdef, vdef, nm_to(S.rwy_lat, S.rwy_lon)))
        return true
    end
    return false
end)

row("ZR approach", function()
    if S.skip_ils then return end
    auto_fast = 1
    S.loc_t, S.gs_t, S.log_t, S.worst, S.worst_gs = nil, nil, 0, 0, 0
    S.zr_n, S.zr_v, S.zr_h = 0, 0, 0
end, function(dt)
    if S.skip_ils then return true end
    local agl_ft = agl * 3.28084
    if S.t >= S.log_t then
        S.log_t = S.t + 5
        print(string.format("HS125 auto zr t=%.0f d=%.1f hdef=%.2f vdef=%.2f loc=%d gs=%d hdg=%.0f bank=%.0f "
            .. "pitch=%.1f alt=%.0f agl=%.0f ias=%.0f vs=%.0f mode=%d alt_sw=%d vert=%.2f horiz=%.2f", S.t,
            nm_to(S.rwy_lat, S.rwy_lon), hdef, vdef, loc_sig, gs_sig, mag_psi, phi, theta, palt, agl_ft, ias, vs,
            zrx_mode, zrx_alt, zrx_vert, zrx_horiz))
    end
    local function abandon(why)
        point("zero reader approach abandoned: " .. why)
        zr_fly(false)
        return true
    end
    if loc_sig == 1 and math.abs(hdef) < 0.3 then S.loc_in = (S.loc_in or 0) + dt else S.loc_in = 0 end
    if gs_sig == 1 and math.abs(vdef) < 0.3 then S.gs_in = (S.gs_in or 0) + dt else S.gs_in = 0 end
    if S.loc_t == nil then
        if S.loc_in > 5 then
            S.loc_t = S.t
            point(string.format("ZR localiser captured %.0f s after INBOUND, %.1f nm out", S.t, nm_to(S.rwy_lat, S.rwy_lon)))
        elseif S.t > 300 then
            return abandon(string.format("localiser not captured after 5 min (%.2f dots)", hdef))
        elseif S.t > 60 and loc_sig == 0 then
            return abandon("flew out of the localiser's coverage before capturing it")
        end
    else
        S.worst = math.max(S.worst, math.abs(hdef))
        if math.abs(hdef) > 2.0 then return abandon(string.format("localiser diverging (%.2f dots)", hdef)) end
        if S.gs_t == nil then
            if S.gs_in > 3 then
                zrx_mode = 2                        -- GLIDE PATH (the zero reader takes ALT off itself)
                flap_h = 1; gear_h = 1; set_thr("ias", 120)
                S.gs_t = S.t
                point(string.format("ZR GLIDE PATH at %.0f ft, %.1f nm out", palt, nm_to(S.rwy_lat, S.rwy_lon)))
            elseif S.t > 900 then
                return abandon("glide path not reached after 15 min")
            end
        else
            if S.t > S.gs_t + 30 then
                S.worst_gs = math.max(S.worst_gs, math.abs(vdef)); zr_track(dt)
                if math.abs(vdef) > 1.5 then return abandon(string.format("glide path diverging (%.2f dots)", vdef)) end
            end
        end
    end
    if agl_ft < 400 then
        if S.gs_t then
            local v, h = zr_mean()
            point(string.format("ZR break-off at 400 ft: localiser %.2f dots (worst %.2f since capture), glide path "
                .. "%.2f dots (worst %.2f from 30 s after GLIDE PATH), ias %.0f, vs %.0f; pointers mean %.2f / %.2f",
                hdef, S.worst, vdef, S.worst_gs, ias, vs, v, h))
            zr_fly(false)
            return true
        end
        return abandon("below 400 ft without the glide path")
    end
    return false
end)
go_around_row()
hand_back_row()

----------------------------------------------------------------------- the lateral card
-- Lateral and directional stability (the user, after the wing dihedral went from 2 to 4 deg),
-- yaw damper off, at two conditions: clean at 10,000 ft and 200 kt, and gear down, flap 15 at
-- 5,000 ft and 140 kt.  At each: a trimmed point; a steady sideslip with the rudder held and
-- the wings held level (the aileron needed per degree of sideslip is the dihedral effect); a
-- rudder doublet with the stick and rudder then held at trim (the Dutch roll); a 15 deg bank
-- let go with the stick at trim (spiral stability); and a half-aileron step (roll rate).
-- Every disturbance is written every 0.25 s as "HS125 auto lat" lines, and summarised in an
-- "HS125 auto point" line.  Started with hs125/test/auto_start_lat, on the runway or in the air.
building = cards.lat
departure_rows(false)

local function lat_log(label)
    S.lat_t = (S.lat_t or 0)
    if S.t - S.lat_t >= 0.25 or S.t < S.lat_t then
        S.lat_t = S.t
        print(string.format("HS125 auto lat %s: t=%.2f beta=%.2f phi=%.2f p=%.2f r=%.2f psi=%.1f ias=%.1f ail=%.3f rud=%.3f",
            label, S.t, beta, phi, rate_p, rate_r, psi, ias, j_roll, j_yaw))
    end
end

-- peaks of a signal's swings (sign changes of its slope) for the period and damping
local function swings(series)
    local pk = {}
    for k = 2, #series - 1 do
        local a, b, c = series[k - 1], series[k], series[k + 1]
        if (b.v > a.v and b.v >= c.v) or (b.v < a.v and b.v <= c.v) then
            if #pk == 0 or b.t - pk[#pk].t > 0.6 then pk[#pk + 1] = b end
        end
    end
    -- from the largest swing on, down to a tenth of it: below that the spiral's slow drift and
    -- the fixed stick's trim error swamp the oscillation
    local big, k0 = 0, 1
    for k, x in ipairs(pk) do if math.abs(x.v) > big then big, k0 = math.abs(x.v), k end end
    local out = {}
    for k = k0, #pk do if math.abs(pk[k].v) > 0.1 * big then out[#out + 1] = pk[k] end end
    return out
end

local function lat_rows(tag, alt, kt, flap, gear)
    row(tag .. ": set up", function()
        S.alt_t = alt; set_lon("alt", alt); set_thr("ias", kt)
        S.climbing = palt < alt; S.wings_level = false; S.fix_roll = nil
    end, function(dt)
        if ias < 170 then flap_h = flap; gear_h = gear end
        return math.abs(palt - alt) < 300 and math.abs(ias - kt) < 5 and (flap == 0 or flap_deg[0] > 5)
    end)
    level_point(tag .. ": trimmed", 90, function()
        set_lon("alt", alt); set_thr("ias", kt); S.wings_level = true
    end)
    for _, rud in ipairs({ 0.25, -0.25 }) do
        local label = string.format("%s: steady sideslip, rudder %+.2f", tag, rud)
        row(label, function()
            S.wings_level = true; S.rud_hold = rud
            if rud > 0 then S.ail0 = S.ail_i end          -- the aileron for wings level with no sideslip
            S.bsum, S.asum, S.rsum, S.n = 0, 0, 0, 0
        end, function(dt)
            lat_log(label)
            if S.t > 25 then
                S.bsum = S.bsum + beta; S.asum = S.asum + j_roll; S.rsum = S.rsum + rate_r; S.n = S.n + 1
            end
            if S.t >= 45 then
                local b, a = S.bsum / S.n, S.asum / S.n
                point(string.format("%s: sideslip %.2f deg, aileron for wings level %.3f (%.4f per deg of "
                    .. "sideslip), yaw rate %.2f deg/s", label, b, a, (a - S.ail0) / (b ~= 0 and b or 1), S.rsum / S.n))
                S.rud_hold = nil
                return true
            end
            return false
        end)
        row(tag .. ": settle", function() S.wings_level = true end, function(dt) return S.t > 15 end)
    end
    row(tag .. ": Dutch roll", function()
        S.wings_level = true; S.autotrim = true; S.series = {}
    end, function(dt)
        if S.t < 8 then return false end                       -- wings level, aileron learnt
        if not S.fix_roll then S.fix_roll = S.ail_i; S.t0 = S.t; S.autotrim = false; auto_fast = 1 end
        local tt = S.t - S.t0
        S.fix_yaw = (tt < 1) and 0.5 or ((tt < 2) and -0.5 or 0)
        lat_log(tag .. " dutch")
        if tt > 1 then S.series[#S.series + 1] = { t = tt, v = beta } end      -- the sideslip's swings
        if tt > 32 or math.abs(phi) > 30 then
            local pk = swings(S.series)
            local per, ratio = 0, 0
            if #pk >= 3 then
                per = 2 * (pk[#pk].t - pk[1].t) / (#pk - 1)
                ratio = math.abs(pk[#pk].v / pk[1].v) ^ (2 / (#pk - 1))
            end
            local zeta = (ratio > 0 and ratio < 1) and
                (-math.log(ratio) / math.sqrt(4 * math.pi ^ 2 + math.log(ratio) ^ 2)) or 0
            point(string.format("%s: Dutch roll, %d swings, period %.2f s, amplitude ratio per cycle %.2f, damping "
                .. "ratio %.3f, bank %.1f", tag, #pk, per, ratio, zeta, phi))
            S.fix_roll, S.fix_yaw = nil, nil; S.autotrim = true; auto_fast = 0
            return true
        end
        return false
    end)
    row(tag .. ": settle", function() S.wings_level = true end, function(dt) return S.t > 20 and math.abs(phi) < 2 end)
    for _, side in ipairs({ 1, -1 }) do
        local label = string.format("%s: spiral, %+d deg bank let go", tag, 15 * side)
        row(label, function()
            S.wings_level = false; S.hdg_t = psi; S.phase = "bank"; S.ail_trim_l = S.ail_i; S.bank_max = 15
        end, function(dt)
            if S.phase == "bank" then
                -- roll to the bank on the ordinary law (heading set well round), then let go
                S.hdg_t = psi + 60 * side
                if math.abs(phi - 15 * side) < 1.5 and math.abs(rate_p) < 1 then
                    S.phase = "free"; S.fix_roll = S.ail_trim_l; S.fix_yaw = 0; S.t0 = S.t; S.phi0 = phi
                    S.bank_max = 20
                    S.autotrim = false; auto_fast = 1
                end
                return S.t > 60
            end
            local tt = S.t - S.t0
            lat_log(label)
            if tt > 30 or math.abs(phi) > 45 or math.abs(phi) < 2 then
                point(string.format("%s: bank %.1f -> %.1f in %.0f s (%.2f deg/s)%s", label, S.phi0, phi, tt,
                    (phi - S.phi0) / math.max(tt, 0.1), math.abs(phi) > math.abs(S.phi0) and ", diverging" or ", converging"))
                S.fix_roll, S.fix_yaw = nil, nil; S.autotrim = true; auto_fast = 0
                S.wings_level = true
                return true
            end
            return false
        end)
        row(tag .. ": settle", function() S.wings_level = true end, function(dt) return S.t > 20 and math.abs(phi) < 2 end)
    end
    for _, side in ipairs({ 1, -1 }) do
        local label = string.format("%s: roll rate, aileron %+.1f", tag, 0.5 * side)
        row(label, function()
            S.wings_level = true; S.pmax_p = 0
        end, function(dt)
            if S.t < 6 then return false end
            if not S.fix_roll then S.fix_roll = S.ail_i + 0.5 * side; S.fix_yaw = 0; S.t0 = S.t; S.phi0 = phi; auto_fast = 1 end
            lat_log(label)
            S.pmax_p = math.max(S.pmax_p, math.abs(rate_p))
            if math.abs(phi - S.phi0) > 30 or S.t - S.t0 > 4 then
                point(string.format("%s: peak roll rate %.1f deg/s, %.0f deg in %.1f s", label, S.pmax_p,
                    math.abs(phi - S.phi0), S.t - S.t0))
                S.fix_roll, S.fix_yaw = nil, nil; auto_fast = 0
                return true
            end
            return false
        end)
        row(tag .. ": settle", function() S.wings_level = true end, function(dt) return S.t > 20 and math.abs(phi) < 2 end)
    end
end

row("climb", function()
    S.climbing = true; S.ias_rate = 1.5; S.alt_t = 10000
    set_lon("ias", 230); set_thr("rpm", 100)
end, function(dt)
    return palt > 9500
end)
lat_rows("clean 10,000 ft 200 kt", 10000, 200, 0, 0)
lat_rows("flap 15 gear down 5,000 ft 140 kt", 5000, 140, 1 / 3, 1)
row("clean up", function()
    S.wings_level = false; set_lon("alt", 5000); set_thr("ias", 180)
end, function(dt)
    if ias > 150 then flap_h = 0; gear_h = 0 end
    return flap_deg[0] < 1 and ias > 170
end)
hand_back_row()

building = cards.main
----------------------------------------------------------------------- engage / disengage
local function enter_row(i)
    S.row, S.t = i, 0
    auto_phase = i
    -- every row starts from the normal envelope; rows that need more set it in enter()
    S.pmin, S.pmax, S.ymax, S.crossed = -10, 15, 0.7, {}
    -- short card: after the take-off, straight on to the rudder bias rows (and the rest of the
    -- low-level card after them)
    if S.short and rows[i] and rows[i].name == "climb" then
        for k, r in ipairs(rows) do
            if r.name == "asymmetric thrust, rudder bias ON" then i = k; S.row = k; auto_phase = k; break end
        end
    end
    if rows[i] then
        say("row " .. i .. ": " .. rows[i].name)
        rows[i].enter()
    end
end

local function disengage(why)
    if S.on then say("disengaged" .. (why and (": " .. why) or "")) end
    if S.ap_hands then ap_cutout() end
    apx_hands = 0
    S.on = false
    ov_joy = 0
    auto_active = 0
    auto_phase = 0
    auto_fast = 0
end

local function start_card(name, short)
    if S.on then return end
    rows = cards[name]
    if ground == 0 and (n1[0] < 38 or n1[1] < 38) then say("in the air with an engine stopped: not engaging"); return end
    local keep_lat, keep_lon = S.home_lat, S.home_lon
    reset_state()
    S.on = true
    S.short = short
    S.hdg_t = psi
    S.lever = (auto_lever[0] or 0)
    say(string.format("engaged; aileron trim was %.3f, rudder trim %.3f (now centred)", ail_trim, rud_trim))
    ail_trim = 0; rud_trim = 0
    ov_joy = 1
    auto_active = 1
    if ground == 1 then
        S.home_lat, S.home_lon = lat, lon
        -- standard loading for the card: 6,000 lb fuel split evenly, 800 lb payload
        m_fuel[0] = 1360.8; m_fuel[1] = 1360.8
        m_fixed = 362.9
        -- shut down: start from the before-start checks; running: straight to the line-up
        local first = (name == "ap") and "auto-pilot power-up" or "line-up"     -- (the zr card: line-up)
        if not all_running() then first = "before start" end
        for i, r in ipairs(rows) do if r.name == first then enter_row(i); break end end
    else
        -- engaged in the air: carry on from the climb
        S.home_lat, S.home_lon = keep_lat ~= 0 and keep_lat or lat, keep_lon ~= 0 and keep_lon or lon
        flap_h = 0; gear_h = 0
        local first = (name == "ap" or name == "zr") and "climb to downwind" or "climb"
        for i, r in ipairs(rows) do if r.name == first then enter_row(i) end end
    end
end

function cmd_start(phase, duration) if phase == 0 then start_card("main") end end
function cmd_start_ap(phase, duration) if phase == 0 then start_card("ap") end end
function cmd_start_short(phase, duration) if phase == 0 then start_card("main", true) end end
function cmd_start_lat(phase, duration) if phase == 0 then start_card("lat") end end
function cmd_start_zr(phase, duration) if phase == 0 then start_card("zr") end end

function cmd_stop(phase, duration)
    if phase == 0 then disengage("by the pilot") end
end

function cmd_skip(phase, duration)
    if phase == 0 and S.on then
        say("skipping " .. (rows[S.row] and rows[S.row].name or "?"))
        S.hands_off = false; S.wings_level = false; S.autotrim = true; S.asym = false
        S.pmax = 15; S.ymax = 0.7; auto_fast = 0; S.fix_roll, S.fix_yaw, S.rud_hold = nil, nil, nil
        sw_dump = 0
        enter_row(S.row + 1)
    end
end

create_command("hs125/test/auto_start", "Flight test: automatic test pilot ON", cmd_start)
create_command("hs125/test/auto_stop", "Flight test: automatic test pilot OFF", cmd_stop)
create_command("hs125/test/auto_skip", "Flight test: skip the current test point", cmd_skip)
create_command("hs125/test/auto_start_short", "Flight test: automatic test pilot ON, low-level part of the main card only",
    cmd_start_short)
create_command("hs125/test/auto_start_ap", "Flight test: automatic test pilot ON, auto-pilot card", cmd_start_ap)
create_command("hs125/test/auto_start_lat", "Flight test: automatic test pilot ON, lateral stability card", cmd_start_lat)
create_command("hs125/test/auto_start_zr", "Flight test: automatic test pilot ON, zero reader card", cmd_start_zr)

----------------------------------------------------------------------- the loop
local function upset()
    return math.abs(phi) > 60 or theta > 35 or theta < -25 or ias > 310
end

function before_physics()
    if not S.on then return end
    local dt = SIM_PERIOD
    if dt <= 0 then return end
    S.t = S.t + dt
    S.clock = S.clock + dt
    -- filtered speed trend (kt/s) and angle of attack
    if S.ias_prev then
        local d = (ias - S.ias_prev) / dt
        S.ias_dot = S.ias_dot + (d - S.ias_dot) * math.min(1, dt / 2)
    end
    S.ias_prev = ias
    S.alpha_f = S.alpha_f + (alpha - S.alpha_f) * math.min(1, dt / 1)
    S.ias_cmd = toward(S.ias_cmd, S.ias_t, S.ias_rate * dt)
    sample(dt)
    if S.ap_power_clock and not S.ap_rdy_clock and apx_mi == 1 then S.ap_rdy_clock = S.clock end

    if ground == 0 and upset() then
        S.upsets = S.upsets + 1
        say(string.format("upset (bank %.0f, pitch %.0f, ias %.0f): recovering", phi, theta, ias))
        if S.upsets > 3 then disengage("too many upsets"); return end
        if S.ap_hands then ap_cutout(); say("auto-pilot cut out for the recovery") end
        S.hands_off = false; S.wings_level = true; S.autotrim = true; S.pmax = 15; S.ymax = 0.7
        S.fix_roll, S.fix_yaw, S.rud_hold = nil, nil, nil
        set_lon("pitch", 2); set_thr("fixed", ias > 250 and 0 or 0.8)
        S.recovering = true
    end
    if S.recovering then
        if math.abs(phi) < 5 and math.abs(theta - 2) < 3 and ias > 140 and ias < 280 then
            S.recovering = false; S.wings_level = false; S.ias_rate = 1.5; auto_fast = 0
            local name = rows[S.row] and rows[S.row].name or ""
            if name:sub(-5) == "stall" then
                say("recovered from the stall; going on")
                enter_row(S.row + 2)            -- past this stall's own recovery row
            else
                say("recovered; repeating row " .. S.row)
                enter_row(S.row)
            end
        end
    else
        local r = rows[S.row]
        if r == nil then disengage("card finished"); return end
        if disengage_later then local why = disengage_later; disengage_later = nil; disengage(why); return end
        if r.run(dt) then enter_row(S.row + 1) end
    end

    if S.ap_hands then
        ov_joy = 0                  -- stick, rudder and trim are the auto-pilot's
        throttle(dt)
    else
        ov_joy = 1
        longitudinal(dt)
        throttle(dt)
        lateral(dt)
    end
end

function flight_start()
    disengage()
end

function aircraft_unload()
    disengage()
end
