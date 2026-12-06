-- Flight instruments (PN Part I Chapter 6):
--
--   para 14  Mk 7A gyro-magnetic compass: COMP ON/OFF, SLAVED/DG, synchronisation panel (pointer,
--            L and R pushbuttons), the 1st pilot's heading repeater with its DG flag and TRUE/MAG
--            mode indicator.  Its heading feeds the auto-pilot and zero reader.
--   para 13  horizon gyro unit (1st pilot's horizon): HORIZON ON, OFF flag, erection after
--            switch-on, fast-erection knob
--   para 15  E2B standby compass
--   para 18  turn-and-slip indicators: T & S ON, OFF flag
--   para 19  accelerometer, -2 to +5 g, with maximum and minimum pointers and PUSH TO SET
--   para 20  outside air temperature (read directly by the gauge)
--   para 21  Mk 5A elapsed-time clock
--
-- On the real aircraft the SLAVED/DG switch is on the navigators' latitude controller; it is on
-- the 1st pilot's port console here.  Figures marked EST are not in the Pilot's Notes.

psi_mag   = find_dataref("sim/flightmodel/position/mag_psi")
psi_true  = find_dataref("sim/flightmodel/position/psi")
theta     = find_dataref("sim/flightmodel/position/theta")
phi       = find_dataref("sim/flightmodel/position/phi")
lat       = find_dataref("sim/flightmodel/position/latitude")
g_nrml    = find_dataref("sim/flightmodel/forces/g_nrml")
turn_rate = find_dataref("sim/cockpit2/gauges/indicators/turn_rate_heading_deg_pilot")
local_sec = find_dataref("sim/time/local_time_sec")
bus_volts = find_dataref("sim/cockpit2/electrical/bus_volts")
sw_inv1   = find_dataref("hs125/sw/inv1")
sw_inv2   = find_dataref("hs125/sw/inv2")
fcs       = find_dataref("hs125/ap/fcs")                -- flight control selector, 0 = TRUE

local function rw() end
sw_comp    = create_dataref("hs125/sw/comp", "number", rw)
sw_slaved  = create_dataref("hs125/sw/slaved", "number", rw)    -- 1 SLAVED, 0 DG
sw_horizon = create_dataref("hs125/sw/horizon", "number", rw)
sw_ts      = create_dataref("hs125/sw/ts", "number", rw)        -- the two ganged T & S switches
comp_hdg   = create_dataref("hs125/ind/comp_hdg", "number")     -- heading repeater (and AP, ZR feed)
comp_sync  = create_dataref("hs125/ind/comp_sync", "number")    -- synchronisation pointer, -1..1
dg_flag    = create_dataref("hs125/ind/dg_flag", "number")
mode_ind   = create_dataref("hs125/ind/comp_mode", "number")    -- 0 striped, 1 TRUE, 2 MAG
hgu_pitch  = create_dataref("hs125/ind/hgu_pitch", "number")
hgu_roll   = create_dataref("hs125/ind/hgu_roll", "number")
n1_pct     = find_dataref("sim/cockpit2/engine/indicators/N1_percent")
power_loss = create_dataref("hs125/ind/power_loss", "array[2]")  -- POWER LOSS indicators: jet-pipe pressure, 0-10
alt_ft     = find_dataref("sim/cockpit2/gauges/indicators/altitude_ft_pilot")
alt_drum   = create_dataref("hs125/ind/alt_drum", "array[3]")    -- 1st pilot's altimeter drums: 10,000s, 1,000s, 100s
-- the altimeters' pressure setting (the user: QFE could not be set): 1 mb a click on each
-- altimeter's knob, shown in its MB window ([0..3] 1st pilot, [4..7] co-pilot)
baro_mb    = create_dataref("hs125/ind/baro_mb", "array[8]")
baro_p     = find_dataref("sim/cockpit2/gauges/actuators/barometer_setting_in_hg_pilot")
baro_c     = find_dataref("sim/cockpit2/gauges/actuators/barometer_setting_in_hg_copilot")
local INHG_MB = 33.8639
local function mb_of(inhg) return math.floor(inhg * INHG_MB + 0.5) end
local function baro_step(copilot, d)
    return function(phase)
        if phase ~= 0 then return end
        if copilot then
            baro_c = math.max(800, math.min(1100, mb_of(baro_c) + d)) / INHG_MB
        else
            baro_p = math.max(800, math.min(1100, mb_of(baro_p) + d)) / INHG_MB
        end
    end
end
create_command("hs125/alt/baro_up_p", "1st pilot's altimeter: pressure setting up 1 mb", baro_step(false, 1))
create_command("hs125/alt/baro_dn_p", "1st pilot's altimeter: pressure setting down 1 mb", baro_step(false, -1))
create_command("hs125/alt/baro_up_c", "Co-pilot's altimeter: pressure setting up 1 mb", baro_step(true, 1))
create_command("hs125/alt/baro_dn_c", "Co-pilot's altimeter: pressure setting down 1 mb", baro_step(true, -1))
hgu_off    = create_dataref("hs125/ind/hgu_off", "number")
fast_erect = create_dataref("hs125/ind/fast_erect", "number")   -- knob held
ts_turn    = create_dataref("hs125/ind/ts_turn", "number")
ts_off     = create_dataref("hs125/ind/ts_off", "number")
accel      = create_dataref("hs125/ind/accel", "array[3]")      -- now, maximum, minimum
clock      = create_dataref("hs125/ind/clock", "array[4]")      -- hour, minute, ET second, ET minute (deg)
stby_hdg   = create_dataref("hs125/ind/stby_hdg", "number")

local SYNC_RATE = 10        -- deg/s with a pushbutton held (PN: not less than 9)
local SLAVE_RATE = 2 / 60   -- deg/s slaving once synchronised (EST)
local DG_WANDER = 4 / 3600  -- deg/s of random gyro wander in DG, besides earth rate (EST)
local ERECT, FAST_ERECT = 12 / 60, 2.0     -- deg/s (EST)

local function clamp(v, lo, hi) if v < lo then return lo elseif v > hi then return hi else return v end end
local function wrap180(a) return (a + 180) % 360 - 180 end
local function toward(v, goal, step)
    if v < goal then return math.min(goal, v + step) else return math.max(goal, v - step) end
end

local ind, last_mag, wander = 0, 0, 0
local comp_was_on = false
local sync_l, sync_r = false, false
local ep, er, hgu_on_t, hgu_was_on = 0, 0, 0, false
local et_state, et_t = 0, 0          -- 0 waiting, 1 running, 2 stopped
local stby = 0

local function rnd(lo, hi) return lo + (hi - lo) * math.random() end

create_command("hs125/comp/sync_l", "Compass synchronisation L (hold): heading increases",
    function(phase) sync_l = phase ~= 2 end)
create_command("hs125/comp/sync_r", "Compass synchronisation R (hold): heading decreases",
    function(phase) sync_r = phase ~= 2 end)
create_command("hs125/hgu/fast_erect", "Horizon gyro fast-erection knob (hold)",
    function(phase) fast_erect = (phase ~= 2) and 1 or 0 end)
create_command("hs125/accel/reset", "Accelerometer PUSH TO SET",
    function(phase) if phase == 0 then accel[1] = accel[0]; accel[2] = accel[0] end end)
create_command("hs125/clock/et", "Elapsed-time knob: start / stop / return",
    function(phase)
        if phase ~= 0 then return end
        if et_state == 0 then et_state, et_t = 1, 0 elseif et_state == 1 then et_state = 2 else et_state, et_t = 0, 0 end
    end)

function before_physics()
    local dt = SIM_PERIOD
    if dt <= 0 then return end
    local dc = bus_volts[0] > 18
    local ac = dc and (sw_inv1 == 1 or sw_inv2 == 1)

    -- the 1st pilot's altimeter drums (the counter-pointer altimeter)
    local alt = math.max(0, alt_ft)
    alt_drum[0] = math.floor(alt / 10000) % 10
    alt_drum[1] = math.floor(alt / 1000) % 10
    alt_drum[2] = math.floor(alt / 100) % 10
    for k, v in ipairs({baro_p, baro_c}) do
        local mb = mb_of(v)
        for i = 0, 3 do
            baro_mb[(k - 1) * 4 + i] = math.floor(mb / 10 ^ (3 - i)) % 10
        end
    end

    -- POWER LOSS indicators (PN Pt I Ch 4, Pt V Fig C item 33): pressure-differential gauges, a pitot
    -- head in each engine's propelling nozzle against static pressure, so each reads its own
    -- engine's jet-pipe pressure, rising steeply with RPM; a power loss shows when the two read
    -- differently with the engines set for the same power.  Pneumatic: no electrical supply needed
    for e = 0, 1 do
        local f = math.max(0, n1_pct[e] - 20) / 80
        local p = 10 * f * f
        power_loss[e] = power_loss[e] + (p - power_loss[e]) * math.min(1, dt * 3)
    end

    -- compass system: the gyro carries the heading through turns; SLAVED pulls it slowly to
    -- magnetic north, DG lets it wander; the pushbuttons drive it at 10 deg/s
    local comp_on = ac and sw_comp == 1
    local dmag = wrap180(psi_mag - last_mag)
    last_mag = psi_mag
    if comp_on then
        if not comp_was_on then ind = (psi_mag + rnd(-60, 60)) % 360; wander = rnd(-1, 1) * DG_WANDER end
        ind = ind + dmag
        local err = wrap180(psi_mag - ind)
        if sw_slaved == 1 then
            ind = ind + clamp(err, -SLAVE_RATE * dt, SLAVE_RATE * dt)
            local drive = (sync_l and 1 or (sync_r and -1 or 0)) * SYNC_RATE * dt
            -- drive ceases automatically when alignment is achieved (PN 14(h))
            if math.abs(err) < 0.05 then drive = 0
            elseif drive * err > 0 then drive = clamp(drive, -math.abs(err), math.abs(err)) end
            ind = ind + drive
            comp_sync = clamp(err / 10, -1, 1)
        else
            local earth = 15 / 3600 * math.sin(math.rad(lat))
            ind = ind + (earth + wander) * dt + (sync_l and 1 or (sync_r and -1 or 0)) * SYNC_RATE * dt
            comp_sync = 0
        end
        ind = ind % 360
        dg_flag = (sw_slaved == 0) and 1 or 0
        mode_ind = (fcs == 0) and 1 or 2
    else
        comp_sync = 0
        dg_flag = 0
        mode_ind = 0
    end
    comp_was_on = comp_on
    comp_hdg = (ind + ((fcs == 0) and wrap180(psi_true - psi_mag) or 0)) % 360

    -- horizon gyro unit: tumbled at switch-on, erects slowly or, after 40 s, fast on the knob
    local hgu = ac and sw_horizon == 1
    if hgu then
        if not hgu_was_on then
            local sp, sr = (math.random() < 0.5) and -1 or 1, (math.random() < 0.5) and -1 or 1
            ep, er, hgu_on_t = sp * rnd(5, 20), sr * rnd(10, 40), 0
        end
        hgu_on_t = hgu_on_t + dt
        local rate = (fast_erect == 1 and hgu_on_t > 40) and FAST_ERECT or ERECT
        ep = toward(ep, 0, rate * dt); er = toward(er, 0, rate * dt)
        hgu_pitch = clamp(theta + ep, -40, 40)
        hgu_roll = phi + er
        hgu_off = 0
    else
        hgu_off = 1
    end
    hgu_was_on = hgu

    -- turn-and-slip
    local ts = dc and sw_ts == 1
    ts_turn = ts and turn_rate or toward(ts_turn, 0, 5 * dt)
    ts_off = ts and 0 or 1

    -- accelerometer (mechanical)
    accel[0] = g_nrml
    accel[1] = math.max(accel[1], g_nrml)
    accel[2] = math.min(accel[2], g_nrml)

    -- elapsed-time clock: hour and minute hands keep local time; the centre second hand and
    -- the small 15-minute dial run only with the elapsed-time mechanism
    local h = (local_sec / 3600) % 12
    clock[0] = h * 30
    clock[1] = (local_sec / 60 % 60) * 6
    if et_state == 1 then et_t = et_t + dt end
    clock[2] = (et_t % 60) * 6
    clock[3] = (et_t / 60 % 15) * 24

    -- standby compass: magnetic heading, swinging and settling (EST damping)
    stby = stby + wrap180(psi_mag - stby) * math.min(1, 0.6 * dt)
    stby_hdg = stby % 360
end

function flight_start()
    local on = (bus_volts[0] > 18) and 1 or 0
    sw_comp, sw_horizon, sw_ts, sw_slaved = on, on, on, 1
    ind, last_mag, stby = psi_mag, psi_mag, psi_mag
    comp_was_on = on == 1                                        -- loaded running: synchronised
    hgu_was_on, ep, er, hgu_on_t = comp_was_on, 0, 0, 60
    accel[0], accel[1], accel[2] = 1, 1, 1
    et_state, et_t = 0, 0
end
