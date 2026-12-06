-- Flight-test recorder.  Writes one line to X-Plane's Log.txt every second on the take-off and
-- landing roll and every 5 seconds in the air, plus a tagged line whenever the
-- hs125/test/mark command is used (bind it to a key, press it at each test point).
-- Lines start "HS125 fdr" so they can be pulled out of the log afterwards.

ias        = find_dataref("sim/flightmodel/position/indicated_airspeed")
mach       = find_dataref("sim/flightmodel/misc/machno")
alt        = find_dataref("sim/cockpit2/gauges/indicators/altitude_ft_pilot")
vsi        = find_dataref("sim/cockpit2/gauges/indicators/vvi_fpm_pilot")
pitch      = find_dataref("sim/flightmodel/position/theta")
roll       = find_dataref("sim/flightmodel/position/phi")
aoa        = find_dataref("sim/flightmodel/position/alpha")
mass       = find_dataref("sim/flightmodel/weight/m_total")
fuel       = find_dataref("sim/flightmodel/weight/m_fuel_total")
trim       = find_dataref("sim/flightmodel/controls/elv_trim")
yoke       = find_dataref("sim/cockpit2/controls/yoke_pitch_ratio")
flap       = find_dataref("sim/flightmodel2/wing/flap1_deg")
gear       = find_dataref("sim/flightmodel2/gear/deploy_ratio")
brake      = find_dataref("sim/cockpit2/controls/speedbrake_ratio")
tas        = find_dataref("sim/flightmodel/position/true_airspeed")
gs         = find_dataref("sim/flightmodel/position/groundspeed")
gload      = find_dataref("sim/flightmodel/forces/g_nrml")
stall      = find_dataref("sim/cockpit2/annunciators/stall_warning")
oat_c      = find_dataref("sim/cockpit2/temperature/outside_air_temp_degc")
ground     = find_dataref("sim/flightmodel/failures/onground_any")
rpm        = find_dataref("sim/cockpit2/engine/indicators/N1_percent")
ff         = find_dataref("sim/cockpit2/engine/indicators/fuel_flow_kg_sec")
lever      = find_dataref("sim/cockpit2/engine/actuators/throttle_ratio")
jpt        = find_dataref("hs125/ind/jpt")
yoke_roll  = find_dataref("sim/cockpit2/controls/yoke_roll_ratio")
yoke_yaw   = find_dataref("sim/cockpit2/controls/yoke_heading_ratio")
ail_trim   = find_dataref("sim/cockpit2/controls/aileron_trim")
beta       = find_dataref("sim/flightmodel/position/beta")
roll_rate  = find_dataref("sim/flightmodel/position/P")
heading    = find_dataref("sim/flightmodel/position/psi")
tank_kg    = find_dataref("sim/flightmodel/weight/m_fuel")
auto_phase = find_dataref("hs125/auto/phase")
auto_fast  = find_dataref("hs125/auto/fast")
-- forces, so drag and thrust can be told apart (newtons)
thrust_n   = find_dataref("sim/flightmodel/engine/POINT_thrust")
drag_n     = find_dataref("sim/flightmodel/forces/drag_path_axis")
cd_all     = find_dataref("sim/flightmodel/misc/cd_overall")
thrust_k   = find_dataref("hs125/eng/thrust_k")     -- systems script's altitude thrust factor
gear_rel   = find_dataref("hs125/aero/gear_relief_n")  -- systems script's gear drag relief, N

local KG_LB, MS_KT, N_LB = 2.20462, 1.943844, 0.224809
local next_t, clock, marks = 0, 0, 0

local function record(tag)
    print(string.format("HS125 fdr %s t=%.0f gnd=%d ias=%.0f mach=%.3f alt=%.0f vs=%.0f tas=%.0f gs=%.0f "
        .. "pitch=%.1f roll=%.0f aoa=%.1f g=%.2f stall=%d wt=%.0f fuel=%.0f flap=%.0f gear=%.2f abrk=%.2f "
        .. "trim=%.3f yoke=%.2f oat=%.0f rpm=%.1f/%.1f lever=%.2f/%.2f fflb=%.0f/%.0f jpt=%.0f/%.0f "
        .. "ail=%.3f rud=%.3f ailtrim=%.3f beta=%.1f p=%.1f hdg=%.0f tanks=%.0f/%.0f auto=%d "
        .. "thrlb=%.0f/%.0f draglb=%.0f cd=%.4f",
        tag, clock, ground, ias, mach, alt, vsi, tas * MS_KT, gs * MS_KT, pitch, roll, aoa, gload, stall,
        mass * KG_LB, fuel * KG_LB, flap[0], gear[1], brake, trim, yoke, oat_c, rpm[0], rpm[1],
        lever[0], lever[1], ff[0] * KG_LB * 3600 * thrust_k, ff[1] * KG_LB * 3600 * thrust_k, jpt[0], jpt[1],
        yoke_roll, yoke_yaw, ail_trim, beta, roll_rate, heading, tank_kg[0] * KG_LB, tank_kg[1] * KG_LB,
        auto_phase, thrust_n[0] * N_LB * thrust_k, thrust_n[1] * N_LB * thrust_k, (drag_n - gear_rel) * N_LB, cd_all))
end

function cmd_mark(phase, duration)
    if phase == 0 then
        marks = marks + 1
        record("MARK" .. marks)
    end
end
create_command("hs125/test/mark", "Flight test: record a marked data point", cmd_mark)

function after_physics()
    clock = clock + SIM_PERIOD
    local airborne = ground == 0
    local rolling = ground == 1 and ias > 30
    if (airborne or rolling) and clock >= next_t then
        next_t = clock + ((rolling or auto_fast == 1) and 1 or 5)
        record(airborne and "air" or "roll")
    end
end
