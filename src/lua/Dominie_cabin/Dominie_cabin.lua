-- Dominie T1: the main cabin and vestibule (src/dominie/cabin.py).
--   * the plug-type entry door (PN Pt I Chap 8 para 1): moves inward, then slides up and over;
--     opened and shut on the ground only (it is a pressure door), the ladder hooked on while open
--   * cabin lighting (Pt I Chap 8 para 8(c)): main controls at the student navigators' station
--     (Fig. J: 7 CENTRE TABLE LAMP, 8 CABIN LIGHTS dimmer, 9 PANEL LIGHTS dimmer, 24 TABLE LAMP
--     dimmers), standby lighting from the CABIN STANDBY switch on the cockpit roof panel
--   * view positions at each seat in the cabin (commands hs125/view/...)
-- Lamps and their spill lights are instrument_brightness_ratio[9..14] (cabin.CAB_LIGHTS).

local function rw() end    -- a write handler makes a dataref writable (as Dominie_panel)

door_ratio  = create_dataref("hs125/door/ratio", "number")
cab_dim     = create_dataref("hs125/cab/cabin_dim", "number", rw)
panel_dim   = create_dataref("hs125/cab/panel_dim", "number", rw)
table_dim   = create_dataref("hs125/cab/table_dim", "array[2]", rw)
centre_lamp = create_dataref("hs125/cab/centre_lamp", "number", rw)
-- sliding curtains (cabin.curtain_table): 0 the flight deck's doorway, 1 the main cabin's, 2-14 the
-- windows; curtain_set is what a click asks for (1 open), curtain where each has slid to
curtain     = create_dataref("hs125/cab/curtain", "array[16]")
curtain_set = create_dataref("hs125/cab/curtain_set", "array[16]", rw)
N_CURTAINS  = 15
CURTAIN_TIME = 1.2      -- s, drawn to open

bus_volts   = find_dataref("sim/cockpit2/electrical/bus_volts")
inst_bright = find_dataref("sim/cockpit2/switches/instrument_brightness_ratio")
on_ground   = find_dataref("sim/flightmodel/failures/onground_any")
groundspeed = find_dataref("sim/flightmodel/position/groundspeed")
head_x      = find_dataref("sim/graphics/view/pilots_head_x")
head_y      = find_dataref("sim/graphics/view/pilots_head_y")
head_z      = find_dataref("sim/graphics/view/pilots_head_z")
head_psi    = find_dataref("sim/graphics/view/pilots_head_psi")
head_the    = find_dataref("sim/graphics/view/pilots_head_the")

-- the cockpit switches this reads belong to the panel and systems scripts: found once they exist
cab_stby, battery = nil, nil

DOOR_TIME = 5.0         -- s, shut to open
door_target = 0

function cmd_door(phase, duration)
    if phase ~= 0 then return end
    if door_target == 0 then
        if on_ground == 1 and groundspeed < 0.5 then door_target = 1 end
    else
        door_target = 0
    end
end
create_command("hs125/door/toggle", "Entry door: open / shut (on the ground)", cmd_door)
create_command("hs125/door/open", "Entry door: open (on the ground)",
    function(phase) if phase == 0 and on_ground == 1 and groundspeed < 0.5 then door_target = 1 end end)
create_command("hs125/door/shut", "Entry door: shut", function(phase) if phase == 0 then door_target = 0 end end)

-- views, feet in the aircraft's axes (x right, y up, z aft), heading (180 = facing aft), pitch;
-- seat positions as cabin.py
FT = 0.3048
local PILOT_EYE = { -1.15, 1.85, 9.1 }      -- spec.PILOT_EYE
local VIEWS = {            -- (local: a global table is wrapped by XLua, and pairs sees nothing in it)
    pilot         = { -1.15, 1.85, 9.1, 0, -12 },
    vestibule     = { 0.4, 1.4, 12.4, 180, -8 },
    supernumerary = { -1.45, 1.7, 16.75, 180, -8 },
    instructor    = { -1.45, 1.7, 21.25, 180, -8 },
    sextant       = { 0.0, 1.95, 23.45, 0, 0 },
    student1      = { -1.3, 1.7, 26.1, 180, -18 },
    student2      = { 1.3, 1.7, 26.1, 180, -18 },
}
view_origin = nil       -- pilots_head of the default eye, minus the eye: the datum's offset

function set_view(v)
    if view_origin == nil then return end
    head_x = view_origin[1] + v[1] * FT
    head_y = view_origin[2] + v[2] * FT
    head_z = view_origin[3] + v[3] * FT
    head_psi, head_the = v[4], v[5]
end
for name, v in pairs(VIEWS) do
    create_command("hs125/view/" .. name, "View: " .. name .. "'s seat",
                   function(phase, duration) if phase == 0 then set_view(v) end end)
end

function flight_start()
    door_target = (on_ground == 1 and groundspeed < 0.5 and bus_volts[0] < 1) and 1 or 0
    door_ratio = door_target
    cab_dim, panel_dim, table_dim[0], table_dim[1], centre_lamp = 0.8, 0.7, 0.6, 0.6, 0
    for i = 0, N_CURTAINS - 1 do
        curtain_set[i] = (i == 0) and 0 or 1         -- the flight deck's curtain drawn, the rest open
        curtain[i] = curtain_set[i]
    end
    view_origin = { head_x - PILOT_EYE[1] * FT, head_y - PILOT_EYE[2] * FT, head_z - PILOT_EYE[3] * FT }
end

function after_physics()
    if cab_stby == nil then
        cab_stby = find_dataref("hs125/sw/cabin_stby")
        battery = find_dataref("hs125/sw/battery")
    end
    local dt = SIM_PERIOD
    -- the door
    if door_ratio < door_target then
        door_ratio = math.min(door_target, door_ratio + dt / DOOR_TIME)
    elseif door_ratio > door_target then
        door_ratio = math.max(door_target, door_ratio - dt / DOOR_TIME)
    end
    -- the curtains
    for i = 0, N_CURTAINS - 1 do
        local goal = (curtain_set[i] > 0.5) and 1 or 0
        if curtain[i] < goal then
            curtain[i] = math.min(goal, curtain[i] + dt / CURTAIN_TIME)
        elseif curtain[i] > goal then
            curtain[i] = math.max(goal, curtain[i] - dt / CURTAIN_TIME)
        end
    end
    -- the lamps: the main cabin lights, the console's panel lighting, the two anglepoise table
    -- lamps and the centre table lamp off the busbar; standby lighting off the battery
    local p = (bus_volts[0] > 18) and 1 or 0
    inst_bright[9] = p * cab_dim
    inst_bright[10] = p * panel_dim
    inst_bright[11] = p * table_dim[0]
    inst_bright[12] = p * table_dim[1]
    inst_bright[13] = p * centre_lamp
    local stby = (cab_stby == 1 and battery == 1) and 1 or 0
    inst_bright[14] = (p == 1 and cab_dim > 0.05) and 0 or 0.35 * stby
end
