// Build the Dominie's FMOD events from dominie_spec.json (written by tools/build_sound.py from
// src/dominie/sounds.py), into a fresh copy of X-Plane's starter project, then save.
// Run with:  fmodstudiocl -script dominie_sounds.js "X-Plane Template.fspro"
//
// Object names were checked against FMOD Studio 2.02.35 with src/fmod/probe.js.

function log(s) { studio.system.print("DOMINIE " + s); }
function fail(s) { studio.system.print("DOMINIE Error: " + s); throw new Error(s); }

// tools/build_sound.py puts "var spec = {...};" (the sound table) in front of this script
if (typeof spec === "undefined") fail("no sound table: run this through tools/build_sound.py");

var bank = studio.project.lookup("bank:/Master Bank");
if (!bank) fail("no Master Bank");

// ------------------------------------------------------------------ helpers
var folders = {};
function eventFolder(path) {
    // path like "engines/exterior": make "engines" under the master event folder
    var parts = path.split("/");
    parts.pop();
    var parent = studio.project.workspace.masterEventFolder;
    var sofar = "";
    parts.forEach(function (name) {
        sofar += "/" + name;
        if (!folders[sofar]) {
            var fo = studio.project.create("EventFolder");
            fo.name = name;
            fo.folder = parent;
            folders[sofar] = fo;
        }
        parent = folders[sofar];
    });
    return parent;
}

var audioCache = {};
function audio(name) {
    if (!audioCache[name]) {
        var a = studio.project.importAudioFile(spec.audio_dir + "\\" + name + ".wav");
        if (!a) fail("could not import " + name + ".wav");
        audioCache[name] = a;
    }
    return audioCache[name];
}

function curve(sound, property, parameterPreset, points) {
    if (!points || !points.length) return;
    var automator = sound.addAutomator(property);
    var c = automator.addAutomationCurve(parameterPreset);
    points.forEach(function (pt) { c.addAutomationPoint(pt[0], pt[1]); });
}

var presets = {};
function parameterOn(ev, p) {
    if (!presets[p[0]]) {
        var proxy = ev.addGameParameter({ name: p[0], type: studio.project.parameterType.User,
                                          min: p[1], max: p[2] });
        presets[p[0]] = proxy.preset;
        return proxy;
    }
    var proxy = studio.project.create("ParameterProxy");
    proxy.preset = presets[p[0]];
    ev.relationships.parameters.add(proxy);
    return proxy;
}

// ------------------------------------------------------------------ events
spec.events.forEach(function (e) {
    var name = e.path.split("/").pop();
    var ev = studio.project.workspace.addEvent(name, e.spatial);
    ev.folder = eventFolder(e.path);
    var bus = studio.project.lookup(e.bus);
    if (!bus) fail("no bus " + e.bus);
    ev.mixerInput.output = bus;
    ev.relationships.banks.add(bank);

    var sheet = null, preset = null, lo = 0, hi = 0;
    if (e.param) {
        // X-Plane drives a parameter named after a dataref ("/" as ".", "[#]" for the index)
        // one preset per dataref, shared by every event that uses it: a second preset of the
        // same name would be renamed "(2)" and X-Plane would no longer drive it
        sheet = parameterOn(ev, e.param);
        preset = sheet.preset;
        lo = e.param[1]; hi = e.param[2];
    }
    var longest = 0;
    e.tracks.forEach(function (t, i) {
        var len = spec.lengths[t.audio];
        longest = Math.max(longest, len);
        var track = ev.addGroupTrack(t.audio);
        var s;
        if (sheet) {
            // across the whole parameter range: plays for as long as the event runs
            s = track.addSound(sheet, "SingleSound", lo, hi - lo);
            s.looping = true;
        } else {
            s = track.addSound(ev.timeline, "SingleSound", 0, len);
            s.looping = e.loop;
        }
        s.audioFile = audio(t.audio);
        // the gain goes on the track's fader: the sound's own volume is replaced by its curve
        // wherever that is automated
        track.mixerGroup.volume = t.gain;
        if (t.release > 0) {
            // hold full level, then fade over the release time when the event is stopped
            var m = s.addModulator("ADSRModulator", "volume");
            m.initialValue = 0; m.attackTime = 0; m.peakValue = 0; m.holdTime = 0;
            m.decayTime = 0; m.sustainValue = 0; m.releaseTime = t.release; m.finalValue = -80;
        }
        if (preset) {
            curve(s, "pitch", preset, t.pitch);
            curve(s, "volume", preset, t.volume);
        }
    });
    if (!sheet && e.loop) {
        // keep the timeline going round the loop for as long as the event plays
        ev.markerTracks[0].addRegion(0, longest, "loop", studio.project.regionLoopMode.Looping);
    }
    if (e.spatial) {
        // distance falloff: FMOD 2.02 takes the range from the event (the spatialiser's own
        // values apply only with its overrideRange set)
        ev.automatableProperties.minimumDistance = e.min_dist;
        ev.automatableProperties.maximumDistance = e.max_dist;
        ev.masterTrack.mixerGroup.effectChain.effects.forEach(function (fx) {
            if (fx.entity === "SpatialiserEffect") fx.distanceRolloffType = e.rolloff;
        });
    }
    // inside / outside: the event's level, and for outside sounds a muffling filter, follow the
    // camera's inside ratio
    var inside = parameterOn(ev, spec.inside).preset;
    var mg = ev.masterTrack.mixerGroup;
    if (e.outside_db !== e.inside_db) {
        var vc = mg.addAutomator("volume").addAutomationCurve(inside);
        vc.addAutomationPoint(0, e.outside_db);
        if (e.outside_db < -40) vc.addAutomationPoint(0.3, -20);     // in quickly once inside
        vc.addAutomationPoint(1, e.inside_db);
    }
    if (e.inside_cutoff) {
        var lp = mg.effectChain.addEffect("LowpassSimpleEffect");
        var cc = lp.addAutomator("cutoff").addAutomationCurve(inside);
        cc.addAutomationPoint(0, 22000); cc.addAutomationPoint(0.5, 3000); cc.addAutomationPoint(1, e.inside_cutoff);
    }
    if (e.polyphonic) {
        try { ev.automatableProperties.maxVoices = 4; } catch (err) { log("maxVoices not set: " + err); }
    }
    log("event:/" + e.path + (e.spatial ? " (3D)" : "") + " on " + e.bus);
});

// X-Plane's starter project puts a fixed EQ on Exterior Processed (high-pass 75 Hz, low-pass 12 dB
// per octave at 1.3 kHz) that muffles every outside sound even with the camera outside.  Each
// outside event here muffles itself by the inside ratio instead, so bypass it.
var procBus = studio.project.lookup("bus:/Master/Exterior Processed");
procBus.effectChain.effects.forEach(function (fx) {
    if (fx.entity === "MultibandEqEffect") { fx.bypass = true; log("bypassed the template EQ on Exterior Processed"); }
});

// The cabin (the user: X-Plane's rain and thunder sounded the same inside as out).  X-Plane routes
// its own environment sounds (rain, wind, hail, thunder) through Exterior Processed / Environment
// and leaves muffling them to the aircraft: a snapshot on Exterior Processed, its intensity the
// camera's inside ratio (Laminar's "using FMOD with X-Plane"; the A330's /in_cockpit).  It turns
// the bus down and closes a low-pass on it, so our own outside sounds and X-Plane's alike are
// heard through the skin.
var cab = studio.project.create("Snapshot");
cab.name = "in_cockpit";
cab.folder = studio.project.workspace.mixer.snapshotList;
// Two muffles (the user: the weather was inaudible inside): our own outside sounds on Exterior
// Processed / Aircraft as tuned to the recordings, X-Plane's weather on Exterior Processed /
// Environment more lightly, so rain still patters on the skin
function muffle(path, db, cutoff) {
    var bus = studio.project.lookup(path);
    if (!bus) fail("no bus " + path);
    var lp = bus.effectChain.addEffect("LowpassSimpleEffect");
    lp.cutoff = 22000;
    var trk = studio.project.create("SnapshotTrack");
    trk.snapshot = cab;
    trk.mixerStrip = bus;
    [[bus, "volume", db], [lp, "cutoff", cutoff]].forEach(function (t) {
        var sp = studio.project.create("SnapshotProperty");
        sp.snapshot = cab;
        sp.automatableObject = t[0];
        sp.propertyName = t[1];
        sp.value = t[2];
    });
    log("snapshot:/in_cockpit on " + path + ": " + db + " dB, low-pass " + cutoff + " Hz");
}
muffle("bus:/Master/Exterior Processed/Aircraft", spec.cabin.db, spec.cabin.cutoff);
muffle("bus:/Master/Exterior Processed/Environment", spec.cabin.weather_db, spec.cabin.weather_cutoff);
var cabIn = parameterOn(cab, spec.inside).preset;
var ic = cab.automatableProperties.addAutomator("snapshotIntensity").addAutomationCurve(cabIn);
ic.addAutomationPoint(0, 0); ic.addAutomationPoint(0.5, 75); ic.addAutomationPoint(1, 100);
cab.relationships.banks.add(bank);

if (!studio.project.save()) fail("save failed");
log("saved " + studio.project.filepath);
