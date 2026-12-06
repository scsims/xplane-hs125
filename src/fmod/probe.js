// Probe FMOD Studio's object model.  Run by tools/build_sound.py --probe on a scratch copy.
function p(s) { studio.system.print("PROBE " + s); }
function tryit(label, f) { try { p(label + " -> " + f()); } catch (e) { p(label + " !! " + e); } }
tryit("SpatialiserEffect", function () { return studio.project.model.SpatialiserEffect.document(); });
tryit("EventAutomatableProperties", function () { return studio.project.model.EventAutomatableProperties.document(); });
