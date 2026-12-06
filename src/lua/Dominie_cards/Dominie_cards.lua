-- HS125 Dominie T1: the flight reference cards on the clipboard by the 1st pilot's left thigh (the
-- user; src/dominie/kneecards.py).  hs125/card/next and /prev turn the cards (the card's right and
-- left halves), /stow puts the board away or brings it back.  The speeds strip at each card's
-- foot is pencilled in for the actual weight, with VR and V2 for take-off flap 15 (the Pilot's
-- Notes' recommended setting; card 10 prints the flap 0 speeds too): the tables of card 10
-- (tools/checklists.py; PN Pt I and the manual's 7.3, 7.11 and en-route climb), interpolated.

NPAGES = 13            -- the number of pages (cover and cards): set by build.py from src/cards/fields.json

page_dr   = create_dataref("hs125/card/page", "number")
stowed_dr = create_dataref("hs125/card/stowed", "number")
digits    = create_dataref("hs125/card/digits", "array[28]")

m_total   = find_dataref("sim/flightmodel/weight/m_total")

-- (the tables are local: XLua wraps a global table so that ipairs and # see nothing in it)
-- the strip's fields, in the order of tools/checklists.py STRIP_ROWS: name, digits
local FIELDS = {{"weight", 5}, {"flap", 2}, {"vr", 3}, {"v2", 3}, {"app", 3}, {"tgt", 3}, {"max", 3},
          {"cl2", 3}, {"cl1", 3}}
local BLANK = 10        -- a digit with no glyph

-- card 10's tables: weight lb, then the speeds (kt IAS)
local TAKEOFF = {   -- VR 15, V2 15, VR 0, V2 0
    {14000, 100, 105, 99, 103}, {15000, 100, 105, 102, 107}, {16000, 101, 105, 106, 110},
    {17000, 104, 108, 109, 114}, {18000, 106, 111, 112, 117}, {19000, 109, 114, 116, 121},
    {20000, 112, 117, 119, 124}, {20500, 114, 118, 120, 126}}
local APPROACH = {  -- approach, target threshold, maximum threshold (flaps LANDING)
    {13000, 105, 95, 110}, {14000, 108, 98, 113}, {15000, 112, 102, 117}, {16000, 115, 105, 120},
    {17000, 118, 108, 123}, {17500, 120, 110, 125}, {19000, 125, 115, 129}, {20500, 129, 119, 133}}
local CLIMB = {     -- en-route climb, best gradient: two engines, one engine
    {13000, 145, 136}, {15000, 155, 145}, {17000, 164, 155}, {19000, 174, 164}, {20000, 179, 169}}

function card_fields() return FIELDS end      -- (for tools/test_cards.py)

function lookup(tab, w, col)
    -- linear in weight between the table's rows, held at its ends
    if w <= tab[1][1] then return tab[1][col] end
    for i = 2, #tab do
        if w <= tab[i][1] then
            local a, b = tab[i - 1], tab[i]
            return a[col] + (b[col] - a[col]) * (w - a[1]) / (b[1] - a[1])
        end
    end
    return tab[#tab][col]
end

function speeds(w_lb, flap15)
    -- flap15 is false only for the flap 0 column (tools/test_cards.py); the strip uses 15
    if flap15 == nil then flap15 = true end
    local c = flap15 and 0 or 2
    return {weight = math.floor(w_lb / 100 + 0.5) * 100, flap = flap15 and 15 or 0,
            vr = lookup(TAKEOFF, w_lb, 2 + c), v2 = lookup(TAKEOFF, w_lb, 3 + c),
            app = lookup(APPROACH, w_lb, 2), tgt = lookup(APPROACH, w_lb, 3), max = lookup(APPROACH, w_lb, 4),
            cl2 = lookup(CLIMB, w_lb, 2), cl1 = lookup(CLIMB, w_lb, 3)}
end

local function write(values)
    local i = 0
    for _, f in ipairs(FIELDS) do
        local name, n = f[1], f[2]
        local v = math.floor(values[name] + 0.5)
        local s = tostring(v)
        local pad = n - #s
        for k = 1, n do
            if k <= pad then
                digits[i] = BLANK                          -- no leading zeros, as written by hand
            else
                digits[i] = tonumber(s:sub(k - pad, k - pad))
            end
            i = i + 1
        end
    end
end

create_command("hs125/card/next", "Flight reference cards: next card",
    function(phase) if phase == 0 then page_dr = math.min(NPAGES - 1, page_dr + 1) end end)
create_command("hs125/card/prev", "Flight reference cards: previous card",
    function(phase) if phase == 0 then page_dr = math.max(0, page_dr - 1) end end)
create_command("hs125/card/stow", "Flight reference cards: stow or take out",
    function(phase) if phase == 0 then stowed_dr = 1 - stowed_dr end end)

function after_physics()
    write(speeds(m_total * 2.20462))
end

function flight_start()
    page_dr = 0
    stowed_dr = 0
    write(speeds(m_total * 2.20462))
end
