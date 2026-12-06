-- Navigation radio (PN Part I Chapter 14), the pilots' side of it:
--
--   VOR/ILS (ARI 23118)  NAV controller with its VOL-OFF switch (concentric with the fine knob)
--   ADF (ARI 5877)       two receivers; bearings on the RMS/RMI only.  On the real aircraft the
--                        ADF controllers are at the student navigators' stations; here they are
--                        on the pedestal so a pilot can tune them
--   RMS                  radio magnetic selector on the 1st pilot's panel: RMI pointers, the
--                        VOR/ADF 1 and ADF 2 facility switches, and the VOR course window
--   26 VOLT ADF/VOR-ON   roof panel; with No 1 inverter, the AC for the bearing pointers
--   Marker               MARKER switch HI-OFF-LO, AIRWAYS / MIDDLE / OUTER lights, press to test
--   IFF Mk 10 (SIF)      IFF-OFF master switch and IFF controller on the co-pilot's side console,
--                        worked through X-Plane's transponder: NORM with MODE 3 in replies on
--                        Mode A with the code set on the coder; EMERG squawks 7700; I/P idents
--
--   Station box (PN Pt I Ch 13 para 3), 1st pilot's, on the port wall: facility push-switches
--                        UHF, VHF, HF, ADF 1, MKR, VOR, ADF 2 and IC, each with its volume, and
--                        the TRANSMITTERS selector OFF / UHF / VHF / HF.  They drive X-Plane's
--                        audio panel: VHF is COM 1, VOR is NAV 1 (Morse idents), ADF 1 and 2, and
--                        MKR the marker tones; UHF, HF and IC have nothing to talk to here
--   Morse idents         X-Plane plays none with an FMOD aircraft, so they are keyed here and
--                        sounded by the FMOD bank: the VOR/ILS ident from NAV 1, and for each ADF
--                        the nearest NDB on its frequency, looked up in X-Plane's earth_nav.dat
--
--   UHF (ARI 18124/1, PN Pt I Ch 13 paras 5-8) through X-Plane's COM 2, since X-Plane's ATC is
--                        on VHF only (the user's choice): function OFF / T/R / T/R+G / ADF (ADF
--                        inoperative, as the PN says) with a 30 s warm-up; CHAN 1-18 are presets,
--                        each holding a VHF frequency for COM 2 (uhf_channels.txt in the aircraft
--                        folder; retuning COM 2 in X-Plane while on a preset stores the new
--                        frequency in it); G tunes 121.5; M shows the MANUAL UHF frequency
--                        (225.0-399.9) on the four knobs and leaves COM 2 silent.  The station
--                        box's UHF push-switch and TRANSMITTERS UHF select COM 2
--
-- Decca, Doppler, the GPI and the air search radar belong to the navigators' station and are
-- not modelled; the HF controller is drawn but not worked.

----------------------------------------------------------------------- datarefs
bus_volts   = find_dataref("sim/cockpit2/electrical/bus_volts")
sw_inv1     = find_dataref("hs125/sw/inv1")
sw_inv2     = find_dataref("hs125/sw/inv2")
ac26        = find_dataref("hs125/ap/ac26")            -- the roof 26 VOLT switch (auto-pilot script)
nav1_power  = find_dataref("sim/cockpit2/radios/actuators/nav1_power")
adf1_power  = find_dataref("sim/cockpit2/radios/actuators/adf1_power")
adf2_power  = find_dataref("sim/cockpit2/radios/actuators/adf2_power")
adf2_freq   = find_dataref("sim/cockpit2/radios/actuators/adf2_frequency_hz")
nav1_rel    = find_dataref("sim/cockpit2/radios/indicators/nav1_relative_bearing_deg")
adf1_rel    = find_dataref("sim/cockpit2/radios/indicators/adf1_relative_bearing_deg")
adf2_rel    = find_dataref("sim/cockpit2/radios/indicators/adf2_relative_bearing_deg")
nav1_signal = find_dataref("sim/cockpit2/radios/indicators/nav1_display_vertical")
sel_com1    = find_dataref("sim/cockpit2/radios/actuators/audio_selection_com1")
sel_nav1    = find_dataref("sim/cockpit2/radios/actuators/audio_selection_nav1")
sel_adf1    = find_dataref("sim/cockpit2/radios/actuators/audio_selection_adf1")
sel_adf2    = find_dataref("sim/cockpit2/radios/actuators/audio_selection_adf2")
vol_com1    = find_dataref("sim/cockpit2/radios/actuators/audio_volume_com1")
vol_nav1    = find_dataref("sim/cockpit2/radios/actuators/audio_volume_nav1")
vol_adf1    = find_dataref("sim/cockpit2/radios/actuators/audio_volume_adf1")
vol_adf2    = find_dataref("sim/cockpit2/radios/actuators/audio_volume_adf2")
vol_mark    = find_dataref("sim/cockpit2/radios/actuators/audio_volume_mark")
com_tx      = find_dataref("sim/cockpit2/radios/actuators/audio_com_selection_man")
com1_power  = find_dataref("sim/cockpit2/radios/actuators/com1_power")
com2_power  = find_dataref("sim/cockpit2/radios/actuators/com2_power")
com2_freq   = find_dataref("sim/cockpit2/radios/actuators/com2_frequency_hz_833")
sel_com2    = find_dataref("sim/cockpit2/radios/actuators/audio_selection_com2")
vol_com2    = find_dataref("sim/cockpit2/radios/actuators/audio_volume_com2")
panel_lts   = find_dataref("hs125/sw/panel_lights")
nav1_id     = find_dataref("sim/cockpit2/radios/indicators/nav1_nav_id")
adf1_freq   = find_dataref("sim/cockpit2/radios/actuators/adf1_frequency_hz")
lat         = find_dataref("sim/flightmodel/position/latitude")
lon         = find_dataref("sim/flightmodel/position/longitude")
marker_sens = find_dataref("sim/cockpit2/radios/actuators/marker_sens")
marker_audio = find_dataref("sim/cockpit2/radios/actuators/audio_marker_enabled")
mk_outer    = find_dataref("sim/cockpit2/radios/indicators/outer_marker_lit")
mk_middle   = find_dataref("sim/cockpit2/radios/indicators/middle_marker_lit")
mk_inner    = find_dataref("sim/cockpit2/radios/indicators/inner_marker_lit")
xpdr_mode   = find_dataref("sim/cockpit2/radios/actuators/transponder_mode")
xpdr_code   = find_dataref("sim/cockpit2/radios/actuators/transponder_code")

local function rw() end
rad_nav_pwr  = create_dataref("hs125/rad/nav_pwr", "number", rw)      -- VOR/ILS VOL-OFF
rad_adf1_pwr = create_dataref("hs125/rad/adf1_pwr", "number", rw)
rad_adf2_pwr = create_dataref("hs125/rad/adf2_pwr", "number", rw)
rad_rms1     = create_dataref("hs125/rad/rms_single", "number", rw)   -- single pointer: 0 VOR, 1 ADF 1
rad_rms2     = create_dataref("hs125/rad/rms_double", "number", rw)   -- double pointer: 0 off, 1 ADF 2
rad_marker   = create_dataref("hs125/rad/marker", "number", rw)       -- 0 LO, 1 OFF, 2 HI
iff_master   = create_dataref("hs125/iff/master", "number", rw)       -- IFF-OFF switch, 1 = IFF
iff_left     = create_dataref("hs125/iff/left", "number", rw)         -- 0 OFF, 1 STD BY, 2 NORM
iff_right    = create_dataref("hs125/iff/right", "number", rw)        -- 0 OUT, 1 MODE 2, 2 EMERG
iff_mode3    = create_dataref("hs125/iff/mode3", "number", rw)        -- MODE 3 - OUT, 1 = MODE 3
iff_ip       = create_dataref("hs125/iff/ip", "number")               -- I/P switch held
iff_code     = create_dataref("hs125/iff/code", "array[4]", rw)       -- coder: Mode 3 code digits, 0-7
rad_ptr1     = create_dataref("hs125/rad/rmi_single", "number")       -- pointer angles, relative
rad_ptr2     = create_dataref("hs125/rad/rmi_double", "number")
lt_mkr       = create_dataref("hs125/lt/marker", "array[3]")          -- AIRWAYS, MIDDLE, OUTER
-- station box: facility order UHF, VHF, HF, ADF 1, MKR, VOR, ADF 2, IC
aud_sel      = create_dataref("hs125/audio/sel", "array[8]", rw)       -- push-switch in (selected)
aud_vol      = create_dataref("hs125/audio/vol", "array[8]", rw)       -- its volume, 0..1
aud_lit      = create_dataref("hs125/audio/lit", "array[8]")           -- selected and illuminated
aud_tx       = create_dataref("hs125/audio/tx", "number", rw)          -- TRANSMITTERS 0 OFF, 1 UHF, 2 VHF, 3 HF
snd_mkr      = create_dataref("hs125/snd/marker_aud", "array[3]")      -- marker tone sounding (FMOD bank)
snd_mkr_vol  = create_dataref("hs125/snd/mkr_vol", "number")
snd_ident_on = create_dataref("hs125/snd/ident_on", "array[3]")       -- NAV 1, ADF 1, ADF 2: ident audible
snd_ident    = create_dataref("hs125/snd/ident_lvl", "array[3]")      -- keyed tone level, 0..1
ident_text   = create_dataref("hs125/rad/ndb_id", "array[2]")         -- (debug) NDB found: 1 = yes
mkr_test     = create_dataref("hs125/rad/marker_test", "number")
digits2      = create_dataref("hs125/radio/digits2", "array[8]")      -- ADF 2 counter, IFF code
uhf_mode     = create_dataref("hs125/uhf/mode", "number", rw)          -- 0 OFF, 1 T/R, 2 T/R+G, 3 ADF
rad_ic       = create_dataref("hs125/rad/ic", "number", rw)            -- radio switch panel I/C master
lt_vert_gyro = create_dataref("hs125/lt/vert_gyro", "number")          -- VERT GYRO light
vg_held      = create_dataref("hs125/rad/vg_held", "number")           -- the button held (animation)
ac26_vg      = find_dataref("hs125/ap/ac26")                            -- 26 V AC (roof)
uhf_chan     = create_dataref("hs125/uhf/chan", "number", rw)          -- 1-18 presets, 19 G, 20 M
uhf_man      = create_dataref("hs125/uhf/manual", "array[4]", rw)      -- MANUAL: 2-3, 0-9, 0-9, 0-9 (x.x MHz)
uhf_vol      = create_dataref("hs125/uhf/vol", "number", rw)           -- 0..1
uhf_ready    = create_dataref("hs125/uhf/ready", "number")             -- warmed up and on
digits3      = create_dataref("hs125/radio/digits3", "array[4]")      -- the MANUAL frequency windows

local function clamp(v, lo, hi) if v < lo then return lo elseif v > hi then return hi else return v end end
local function wrap180(a) return (a + 180) % 360 - 180 end
local function b(x) if x then return 1 else return 0 end end

----------------------------------------------------------------------- commands
uhf_warm, uhf_last_set, uhf_last_chan = 0, nil, nil
----------------------------------------------------------------------- UHF presets
local UHF_FILE = "uhf_channels.txt"
local UHF_GUARD = 121500                 -- kHz: G (X-Plane's COM radios are VHF)
local uhf_presets, uhf_names = {}, {}
-- (two frequencies from X-Plane 12's own data for Cambridge, the test pilot's preset airfield;
-- the rest unassigned, set by tuning COM 2 in X-Plane while on the channel)
local UHF_DEFAULT = { [1] = { 125905, "Cambridge Tower" }, [2] = { 120965, "Cambridge Approach" } }

local function uhf_path()
    local ok, src = pcall(function() return debug.getinfo(1, "S").source end)
    if ok and type(src) == "string" then
        local d = src:match("^@?(.-)[/\\]plugins[/\\]xlua[/\\]")
        if d and #d > 0 then return d .. "/" .. UHF_FILE end
    end
    return nil                          -- not in an aircraft folder (the offline tests): no file
end

local function uhf_save()
    local path = uhf_path()
    if not (io and io.open and path) then return end
    local ok, f = pcall(io.open, path, "w")
    if not ok or not f then return end
    f:write("# UHF preset channels: CHAN, the VHF frequency X-Plane's COM 2 tunes (MHz), a name.\n")
    f:write("# Edit with X-Plane closed, or select the channel in the cockpit and tune COM 2 in X-Plane:\n")
    f:write("# the channel keeps the new frequency.\n")
    for k = 1, 18 do
        f:write(string.format("%2d  %7.3f  %s\n", k, uhf_presets[k] / 1000, uhf_names[k] or ""))
    end
    f:close()
end

local function uhf_load()
    for k = 1, 18 do
        local d = UHF_DEFAULT[k]
        uhf_presets[k], uhf_names[k] = d and d[1] or UHF_GUARD, d and d[2] or "(unassigned)"
    end
    local found, path = false, uhf_path()
    if io and io.open and path then
        local ok, f = pcall(io.open, path, "r")
        if ok and f then
            found = true
            for line in f:lines() do
                local k, mhz, name = line:match("^%s*(%d+)%s+([%d%.]+)%s*(.-)%s*$")
                k, mhz = tonumber(k), tonumber(mhz)
                if k and mhz and k >= 1 and k <= 18 and mhz >= 118 and mhz < 137 then
                    uhf_presets[k] = math.floor(mhz * 1000 + 0.5)
                    uhf_names[k] = (name and #name > 0) and name or uhf_names[k]
                end
            end
            f:close()
        end
    end
    if not found then uhf_save() end
end
uhf_load()

local function step_cmd(get, set, lo, hi, d, wrap)
    return function(phase)
        if phase ~= 0 then return end
        local v = get() + d
        if wrap then
            if v > hi then v = lo elseif v < lo then v = hi end
        else
            v = clamp(v, lo, hi)
        end
        set(v)
    end
end
for _, d in ipairs({ { "cw", 1 }, { "ccw", -1 } }) do
    create_command("hs125/uhf/mode_" .. d[1], "UHF function switch " .. d[1],
        step_cmd(function() return uhf_mode end, function(v) uhf_mode = v end, 0, 3, d[2]))
    create_command("hs125/uhf/chan_" .. d[1], "UHF CHAN selector " .. d[1],
        step_cmd(function() return uhf_chan end, function(v) uhf_chan = v end, 1, 20, d[2], true))
    create_command("hs125/uhf/vol_" .. d[1], "UHF volume " .. d[1],
        step_cmd(function() return uhf_vol end, function(v) uhf_vol = v end, 0, 1, 0.1 * d[2]))
    for k = 0, 3 do
        local lo, hi = (k == 0) and 2 or 0, (k == 0) and 3 or 9
        create_command(string.format("hs125/uhf/man%d_%s", k + 1, d[1]), "UHF MANUAL frequency knob " .. (k + 1) .. " " .. d[1],
            step_cmd(function() return uhf_man[k] end, function(v) uhf_man[k] = v end, lo, hi, d[2], true))
    end
end

-- vertical reference gyro (PN Pt I Ch 14 para 2(e)(ii), Ch 7 para 4): with AC it erects slowly;
-- held, the VERT GYRO fast erection button lights the lamp, steady while erecting and flashing once
-- erect (EST: 3 minutes to erect, a fifth of that held)
local VG_ERECT = 180
local vg_t, vg_clk = 0, 0
create_command("hs125/rad/vg_erect", "VERT GYRO: fast erection (hold)",
    function(phase) vg_held = (phase ~= 2) and 1 or 0 end)

local function marker_step(d)
    return function(phase) if phase == 0 then rad_marker = clamp(rad_marker + d, 0, 2) end end
end
local function iff_step(which, d)
    return function(phase)
        if phase ~= 0 then return end
        if which == "left" then iff_left = clamp(iff_left + d, 0, 2)
        else iff_right = clamp(iff_right + d, 0, 2) end
    end
end
local function code_step(k, d)
    return function(phase) if phase == 0 then iff_code[k] = (iff_code[k] + d) % 8 end end
end
local ident_cmd = find_command("sim/transponder/transponder_ident")

local FACILITIES = { "uhf", "vhf", "hf", "adf1", "mkr", "vor", "adf2", "ic" }
for i, name in ipairs(FACILITIES) do
    create_command("hs125/audio/" .. name, "Station box: " .. name:upper() .. " facility switch (push in / out)",
        function(phase) if phase == 0 then aud_sel[i - 1] = 1 - aud_sel[i - 1] end end)
end
create_command("hs125/audio/tx_right", "TRANSMITTERS selector clockwise (OFF / UHF / VHF / HF)",
    function(phase) if phase == 0 then aud_tx = clamp(aud_tx + 1, 0, 3) end end)
create_command("hs125/audio/tx_left", "TRANSMITTERS selector anticlockwise",
    function(phase) if phase == 0 then aud_tx = clamp(aud_tx - 1, 0, 3) end end)
create_command("hs125/rad/marker_up", "MARKER switch towards HI", marker_step(1))
create_command("hs125/rad/marker_down", "MARKER switch towards LO", marker_step(-1))
create_command("hs125/rad/marker_test", "MARKER lights: press to test",
    function(phase) mkr_test = (phase ~= 2) and 1 or 0 end)
create_command("hs125/iff/left_cw", "IFF controller left switch clockwise", iff_step("left", 1))
create_command("hs125/iff/left_ccw", "IFF controller left switch anticlockwise", iff_step("left", -1))
create_command("hs125/iff/right_cw", "IFF controller right switch clockwise", iff_step("right", 1))
create_command("hs125/iff/right_ccw", "IFF controller right switch anticlockwise", iff_step("right", -1))
create_command("hs125/iff/ip", "IFF I/P (identification of position)", function(phase)
    iff_ip = (phase ~= 2) and 1 or 0
    if phase == 0 and xpdr_mode >= 2 then ident_cmd:once() end
end)
for k = 0, 3 do
    create_command("hs125/iff/code" .. (k + 1) .. "_up", "IFF coder: Mode 3 digit " .. (k + 1) .. " up", code_step(k, 1))
    create_command("hs125/iff/code" .. (k + 1) .. "_down", "IFF coder: Mode 3 digit " .. (k + 1) .. " down", code_step(k, -1))
end

----------------------------------------------------------------------- Morse idents
local MORSE = { A = ".-", B = "-...", C = "-.-.", D = "-..", E = ".", F = "..-.", G = "--.", H = "....",
    I = "..", J = ".---", K = "-.-", L = ".-..", M = "--", N = "-.", O = "---", P = ".--.", Q = "--.-",
    R = ".-.", S = "...", T = "-", U = "..-", V = "...-", W = ".--", X = "-..-", Y = "-.--", Z = "--..",
    ["0"] = "-----", ["1"] = ".----", ["2"] = "..---", ["3"] = "...--", ["4"] = "....-",
    ["5"] = ".....", ["6"] = "-....", ["7"] = "--...", ["8"] = "---..", ["9"] = "----." }
local DOT = 0.13                    -- s, about 9 words a minute (EST; navaid idents are slow)
-- s from one ident to the next: VOR/ILS, ADF 1, ADF 2 (EST).  The two NDBs differ so that, with
-- both selected, their idents drift apart instead of sounding together on the same 400 Hz
local REPEAT = { 10, 9, 11 }

-- on/off durations for one ident, starting with a tone
local function morse_times(id)
    local t = {}
    for ch in id:upper():gmatch("%w") do
        local code = MORSE[ch]
        if code then
            for sym in code:gmatch(".") do
                t[#t + 1] = (sym == "-") and 3 * DOT or DOT
                t[#t + 1] = DOT
            end
            t[#t] = 3 * DOT                                     -- between letters
        end
    end
    return t
end

local keyer = { {}, {}, {} }        -- per receiver: id, times, step, clock
local function key(k, id, dt)
    local s = keyer[k]
    if id ~= s.id then s.id = id; s.times = morse_times(id or ""); s.clock = 0; s.step = 1; s.left = s.times[1] end
    if not id or #s.times == 0 then return false end
    s.clock = s.clock + dt
    if s.clock >= REPEAT[k] then s.clock = 0; s.step = 1; s.left = s.times[1] end
    if s.step > #s.times then return false end
    s.left = s.left - dt
    while s.left <= 0 and s.step <= #s.times do
        s.step = s.step + 1
        if s.step <= #s.times then s.left = s.left + s.times[s.step] end
    end
    return s.step <= #s.times and s.step % 2 == 1                -- odd steps sound
end

-- the NAV 1 ident: a string in XLua, a byte array in the offline harness
local function nav_ident()
    local ok, id = pcall(function()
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
    if not ok or id == nil then return nil end
    id = id:gsub("%z.*", ""):gsub("%s+$", "")
    return (#id > 0) and id or nil
end

-- NDBs from X-Plane's navigation data, by frequency (kHz)
-- X-Plane's folder: XLua gives no path, and X-Plane's working folder need not be its own.
-- Try the script's chunk name (everything before "Aircraft"), then the root that build.py writes
-- when it installs (xplane_root.lua beside this script), then paths relative to the working folder
local function xplane_roots()
    local roots = {}
    local ok, src = pcall(function() return debug.getinfo(1, "S").source end)
    if ok and type(src) == "string" and #src < 1000 then
        local r = src:match("^@?(.-)[/\\][Aa]ircraft[/\\]")
        if r and #r > 0 then roots[#roots + 1] = r end
    end
    pcall(dofile, "xplane_root.lua")                     -- sets XPLANE_ROOT if the file is there
    -- (XLua's namespace answers unknown globals with a stand-in, so check the type, not truth)
    if type(XPLANE_ROOT) == "string" and #XPLANE_ROOT > 0 then roots[#roots + 1] = XPLANE_ROOT end
    roots[#roots + 1] = "."
    return roots
end
-- NDB_FILES may be set by the offline test harness; in X-Plane it is built here
local nav_files = {}
if type(NDB_FILES) == "table" and NDB_FILES[1] then
    for _, f in ipairs(NDB_FILES) do nav_files[#nav_files + 1] = f end
else
    for _, r in ipairs(xplane_roots()) do
        nav_files[#nav_files + 1] = r .. "/Custom Data/earth_nav.dat"
        nav_files[#nav_files + 1] = r .. "/Resources/default data/earth_nav.dat"
    end
end
local ndbs, ndb_count = {}, 0
local function load_ndbs()
    for _, path in ipairs(nav_files) do
        local ok, f = false, nil
        if io and io.open then ok, f = pcall(io.open, path, "r") end
        if ok and f then
            for line in f:lines() do
                local la, lo, fr, rng, id = line:match("^%s*2%s+(%S+)%s+(%S+)%s+%S+%s+(%d+)%s+(%d+)%s+%S+%s+(%S+)")
                if la then
                    fr = tonumber(fr)
                    ndbs[fr] = ndbs[fr] or {}
                    table.insert(ndbs[fr], { tonumber(la), tonumber(lo), tonumber(rng), id })
                    ndb_count = ndb_count + 1
                end
            end
            f:close()
            print(string.format("HS125 radio: %d NDBs from %s for the ADF idents", ndb_count, path))
            return
        end
    end
    print("HS125 radio: no earth_nav.dat found (tried " .. table.concat(nav_files, ", ") .. "); the ADFs will have no idents")
end
load_ndbs()

-- X-Plane's ADFs receive well beyond the beacons' listed ranges (LUT, listed 15 nm, gives a
-- bearing at Cambridge, 24 nm away), so the ident carries to twice the listed range (at least
-- 25 nm), fading from full at the listed range to a third at the limit
local ndb_found, ndb_gain, ndb_check = { nil, nil }, { 0, 0 }, 0
local function nearest_ndb(freq)
    local best, bd, gain = nil, 1e9, 0
    for _, n in ipairs(ndbs[math.floor(freq + 0.5)] or {}) do
        local dlat = (n[1] - lat) * 60
        local dlon = (n[2] - lon) * 60 * math.cos(math.rad(lat))
        local d = math.sqrt(dlat * dlat + dlon * dlon)
        local limit = math.max(2 * n[3], 25)
        if d < limit and d < bd then
            best, bd = n[4], d
            gain = (d <= n[3]) and 1 or (1 - 0.67 * (d - n[3]) / (limit - n[3]))
        end
    end
    return best, gain
end

----------------------------------------------------------------------- the loop
local ptr = { 90, 90 }
local function slew(i, goal, dt)
    -- synchro pointers turn at a finite rate, the short way round
    local d = wrap180(goal - ptr[i])
    ptr[i] = (ptr[i] + clamp(d, -90 * dt, 90 * dt)) % 360
end

function before_physics()
    local dt = SIM_PERIOD
    if dt <= 0 then return end
    local dc = bus_volts[0] > 18
    local ac1 = dc and sw_inv1 == 1
    local ac2 = dc and sw_inv2 == 1
    local bearings = ac1 and ac26 == 1           -- 26 VOLT ADF/VOR-ON (PN Ch 14 para 4(c))

    -- receivers
    nav1_power = b(dc and rad_nav_pwr == 1)
    adf1_power = (ac1 and rad_adf1_pwr == 1) and 2 or 0
    adf2_power = (ac1 and rad_adf2_pwr == 1) and 2 or 0

    -- RMI: the pointers park at 90 degrees without power or a station
    local g1, g2 = 90, 90
    if bearings then
        if rad_rms1 == 0 then
            if nav1_power == 1 and nav1_signal == 1 then g1 = nav1_rel end
        elseif adf1_power > 0 then
            g1 = adf1_rel
        end
        if rad_rms2 == 1 and adf2_power > 0 then g2 = adf2_rel end
    end
    slew(1, g1, dt); slew(2, g2, dt)
    rad_ptr1, rad_ptr2 = ptr[1], ptr[2]

    -- marker: HI / LO sensitivity, lights and audio; press-to-test lights all three
    local mk_on = dc and rad_marker ~= 1
    marker_sens = (rad_marker == 0) and 1 or 0
    -- vertical gyro: erecting with AC from No 1 inverter and the 26 V switch
    local vg_ac = dc and sw_inv1 == 1 and ac26_vg == 1
    if vg_ac then vg_t = math.min(VG_ERECT, vg_t + dt * ((vg_held == 1) and 5 or 1)) else vg_t = 0 end
    local erect = vg_t >= VG_ERECT
    vg_clk = vg_clk + dt
    lt_vert_gyro = b(dc and vg_held == 1 and (not erect or (vg_ac and (vg_clk % 0.6) < 0.3)))
    -- station box (PN Pt I Ch 13 paras 2-3): what the 1st pilot hears through the amplifier; the
    -- radio switch panel's I/C master must be on before any audio is heard
    local function heard(i) return dc and rad_ic == 1 and aud_sel[i] == 1 end
    sel_com1 = b(heard(1)); vol_com1 = aud_vol[1]
    vol_nav1 = aud_vol[5]; vol_adf1 = aud_vol[3]; vol_adf2 = aud_vol[6]
    marker_audio = b(mk_on and heard(4))
    vol_mark = aud_vol[4]
    snd_mkr_vol = aud_vol[4]
    -- UHF through COM 2: on after its warm-up; a preset tunes its VHF frequency, G 121.5, M silent
    if dc and uhf_mode ~= 0 then uhf_warm = uhf_warm + dt else uhf_warm = 0 end
    local uhf_on = dc and (uhf_mode == 1 or uhf_mode == 2) and uhf_warm >= 30 and uhf_chan ~= 20
    uhf_ready = b(uhf_on)
    if uhf_on then
        local want = (uhf_chan == 19) and UHF_GUARD or uhf_presets[uhf_chan]
        if uhf_chan <= 18 and uhf_last_chan == uhf_chan and uhf_last_set ~= nil and com2_freq ~= uhf_last_set
                and com2_freq >= 118000 and com2_freq < 137000 then
            -- COM 2 retuned from X-Plane (its radios or ATC window): the preset takes it
            uhf_presets[uhf_chan] = com2_freq
            want = com2_freq
            uhf_save()
        end
        com2_freq = want
        uhf_last_set, uhf_last_chan = want, uhf_chan
    else
        uhf_last_set, uhf_last_chan = nil, nil
    end
    com2_power = b(uhf_on)
    -- the station box's UHF push-switch, or TRANSMITTERS at UHF (received whatever the push-switch)
    sel_com2 = b(uhf_on and (heard(0) or (dc and aud_tx == 1)))
    vol_com2 = aud_vol[0] * uhf_vol
    for k = 0, 3 do digits3[k] = uhf_man[k] end
    -- TRANSMITTERS: VHF is COM 1, UHF COM 2 (X-Plane: 6 COM 1, 7 COM 2); HF has nothing behind it
    com_tx = (aud_tx == 2) and 6 or ((aud_tx == 1 and uhf_on) and 7 or 0)
    for i = 0, 7 do aud_lit[i] = b(dc and aud_sel[i] == 1 and panel_lts == 1) end
    -- Morse idents (X-Plane's own are silent with an FMOD aircraft, so its NAV and ADF audio
    -- stay deselected): NAV 1's ident, and the nearest NDB on each ADF frequency
    sel_nav1 = 0; sel_adf1 = 0; sel_adf2 = 0
    ndb_check = ndb_check - dt
    if ndb_check <= 0 then
        ndb_check = 2
        for k, f in ipairs({ adf1_freq, adf2_freq }) do
            local powered = ((k == 1) and adf1_power or adf2_power) > 0
            if powered then ndb_found[k], ndb_gain[k] = nearest_ndb(f) else ndb_found[k], ndb_gain[k] = nil, 0 end
        end
        ident_text[0] = b(ndb_found[1] ~= nil); ident_text[1] = b(ndb_found[2] ~= nil)
    end
    local ids = { (nav1_power == 1) and nav_ident() or nil, ndb_found[1], ndb_found[2] }
    local box = { 5, 3, 6 }                                            -- VOR, ADF 1, ADF 2 push-switches
    for k = 1, 3 do
        local on = ids[k] ~= nil and heard(box[k])
        snd_ident_on[k - 1] = b(on)
        local tone = key(k, ids[k], dt)
        local gain = (k == 1) and 1 or ndb_gain[k - 1]
        snd_ident[k - 1] = (on and tone) and aud_vol[box[k]] * gain or 0
    end
    local test = dc and mkr_test == 1
    lt_mkr[0] = b(test or (mk_on and mk_inner == 1))
    lt_mkr[1] = b(test or (mk_on and mk_middle == 1))
    lt_mkr[2] = b(test or (mk_on and mk_outer == 1))
    -- the marker tones (FMOD bank) sound with a marker received and MKR selected; the test
    -- button lights the lamps only
    snd_mkr[0] = b(mk_on and heard(4) and mk_inner == 1)
    snd_mkr[1] = b(mk_on and heard(4) and mk_middle == 1)
    snd_mkr[2] = b(mk_on and heard(4) and mk_outer == 1)

    -- IFF through the transponder (No 2 inverter, PN Ch 14 para 7(b))
    local code = iff_code[0] * 1000 + iff_code[1] * 100 + iff_code[2] * 10 + iff_code[3]
    if not (ac2 and iff_master == 1) or iff_left == 0 then
        xpdr_mode = 0
    elseif iff_left == 1 then
        xpdr_mode = 1
    elseif iff_right == 2 then
        xpdr_mode = 2; code = 7700
    else
        xpdr_mode = (iff_mode3 == 1) and 2 or 1
    end
    xpdr_code = code

    -- counters: ADF 2 frequency, IFF Mode 3 code
    local f = math.floor(adf2_freq + 0.5)
    for i = 3, 0, -1 do digits2[i] = f % 10; f = math.floor(f / 10) end
    for i = 0, 3 do digits2[4 + i] = iff_code[i] end
end

function flight_start()
    local on = b(bus_volts[0] > 18)
    rad_nav_pwr, rad_adf1_pwr, rad_adf2_pwr = on, on, on
    rad_rms1, rad_rms2, rad_marker = 0, 1, 1
    iff_master, iff_left, iff_right, iff_mode3 = on, on, 0, on
    -- start from whatever code X-Plane has, as far as it is octal
    local c = xpdr_code
    for i = 3, 0, -1 do iff_code[i] = (c % 10) % 8; c = math.floor(c / 10) end
    mkr_test, iff_ip = 0, 0
    -- station box: VHF, VOR and MKR selected, everything at about two-thirds volume, transmit VHF
    for i = 0, 7 do aud_sel[i] = 0; aud_vol[i] = 0.7 end
    aud_sel[1], aud_sel[4], aud_sel[5] = 1, 1, 1
    aud_tx = 2
    com1_power = on
    rad_ic = on
    vg_t = (on == 1) and VG_ERECT or 0
    -- UHF: on and warmed up if loaded running, on preset 1; MANUAL set to 243.0 (the guard)
    uhf_mode, uhf_chan, uhf_vol = on, 1, 0.7
    uhf_warm = (on == 1) and 30 or 0
    uhf_man[0], uhf_man[1], uhf_man[2], uhf_man[3] = 2, 4, 3, 0
    uhf_last_set, uhf_last_chan = nil, nil
end
