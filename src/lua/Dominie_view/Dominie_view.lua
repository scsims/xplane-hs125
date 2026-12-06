-- HS125 Dominie T1: the scan view (the user).  From the pilot's seat the flight instruments and
-- the windscreen don't fit in one view on a monitor, which is realistic, but without VR or head
-- tracking it means moving the view all the time.  hs125/view/scan_toggle (bind it to a key or
-- button) switches to a view pitched down with a wider field of view (SCAN), so the
-- instruments and the windscreen's lower half show together; pressed again it puts back the
-- view, eye and field of view as they were.  Only in the 3D cockpit; the field of view is put
-- back on leaving the scan view or the aircraft, so other aircraft keep the user's own setting.

view_type = find_dataref("sim/graphics/view/view_type")
head_x    = find_dataref("sim/graphics/view/pilots_head_x")
head_y    = find_dataref("sim/graphics/view/pilots_head_y")
head_z    = find_dataref("sim/graphics/view/pilots_head_z")
head_psi  = find_dataref("sim/graphics/view/pilots_head_psi")
head_the  = find_dataref("sim/graphics/view/pilots_head_the")
head_phi  = find_dataref("sim/graphics/view/pilots_head_phi")
fov       = find_dataref("sim/graphics/view/field_of_view_deg")

scan_on   = create_dataref("hs125/view/scan", "number")      -- 1 while the scan view is in use

local VIEW_3D_COCKPIT = 1026
-- the scan view itself: the view the user set up in X-Plane and asked for (read from the sim,
-- 2026-11-29): eye position (m from the CG reference), pitch (deg) and horizontal field of view
local SCAN = {x = -0.3505, y = 0.7668, z = -4.4615, psi = 0.0, the = -22.1, phi = 0.0, fov = 80.0}

local saved = nil

local function leave()
    if saved then
        head_x, head_y, head_z = saved.x, saved.y, saved.z
        head_psi, head_the, head_phi = saved.psi, saved.the, saved.phi
        fov = saved.fov
    end
    saved = nil
    scan_on = 0
end

local function enter()
    if view_type ~= VIEW_3D_COCKPIT then return end
    saved = {x = head_x, y = head_y, z = head_z, psi = head_psi, the = head_the, phi = head_phi, fov = fov}
    head_x, head_y, head_z = SCAN.x, SCAN.y, SCAN.z
    head_psi, head_the, head_phi = SCAN.psi, SCAN.the, SCAN.phi
    fov = SCAN.fov
    scan_on = 1
end

create_command("hs125/view/scan_toggle", "Scan view: instruments and windscreen together (toggle)",
    function(phase)
        if phase ~= 0 then return end
        if saved then leave() else enter() end
    end)

function after_physics()
    -- leaving the 3D cockpit (outside views, the map) ends the scan view, the field of view
    -- put back at once
    if saved and view_type ~= VIEW_3D_COCKPIT then
        fov = saved.fov
        saved = nil
        scan_on = 0
    end
end

function flight_start()
    if saved then fov = saved.fov end
    saved = nil
    scan_on = 0
end

function aircraft_unload()
    if saved then fov = saved.fov end
end
