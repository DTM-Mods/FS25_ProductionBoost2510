"""A small stand-in for Farming Simulator 25, enough to run Production Boost's real scripts offline.

The three shipped scripts (scripts/*.lua, in the modDesc order) are loaded unchanged into Lua 5.1 (the lupa package)
on top of stubs for the engine globals they touch: production points and their lines, farms and users, the
mission, XML files, network streams, the Production Chains menu and text and rectangle drawing. The savegame lives
in memory; only the mod's own files (modDesc.xml for the l10n texts) are read from the repository.

Tests use `test` to register themselves, `check` to assert, and `new_game()` for a fresh game with the mod loaded.
The environment variable PB_MOD_DIR points the tests at another copy of the mod (used for the mutation check).
"""
import os
import pathlib
import re
import xml.etree.ElementTree as ET

try:
    import lupa.lua51 as lupa_lua  # lupa 2.x ships several Lua versions; the game runs 5.1
except ImportError:  # pragma: no cover - older lupa with one embedded Lua
    import lupa as lupa_lua

ROOT = pathlib.Path(os.environ.get("PB_MOD_DIR") or pathlib.Path(__file__).resolve().parent.parent)
SCRIPTS = ["scripts/ProductionBoost.lua", "scripts/ProductionBoostEvent.lua", "scripts/ProductionBoostMenu.lua"]
SAVEGAME_DIR = "/savegame1"

# GIANTS Lua has `continue`, Lua 5.1 doesn't: the copy the tests load turns it into an empty `do end`, the way
# DTM-Mods/.github ci/fs25_mod.py does in its Lua check. The shipped files are never changed.
CONTINUE_RE = re.compile(r"(?<![\w.:'\"])continue(?![\w])")

TESTS = []


def test(fn):
    TESTS.append(fn)
    return fn


def check(condition, message):
    if not condition:
        raise AssertionError(message)


def near(a, b, tol=1e-9):
    return a is not None and b is not None and abs(a - b) <= tol * max(1.0, abs(b))


def l10n_texts():
    """{key: English text} of modDesc.xml's l10n block."""
    root = ET.parse(ROOT / "modDesc.xml").getroot()
    return {t.get("name"): t.findtext("en") for t in root.find("l10n")}


# ---------------------------------------------------------------------------------------------------------------
# Files: an in-memory savegame, XML in GIANTS' path syntax
# ---------------------------------------------------------------------------------------------------------------

class Files:
    def __init__(self):
        self.vfs = {}          # path -> text
        self.handles = {}      # handle -> [path, root element]
        self.next_handle = 1
        self.fail_create = False
        self.loads = 0

    def fileExists(self, path):
        return path in self.vfs

    def _new_handle(self, path, root):
        h = self.next_handle
        self.next_handle += 1
        self.handles[h] = [path, root]
        return h

    def loadXMLFile(self, name, path):
        if path not in self.vfs:
            return 0
        self.loads += 1
        return self._new_handle(path, ET.fromstring(self.vfs[path]))

    def createXMLFile(self, name, path, root_name):
        if self.fail_create:
            return 0
        return self._new_handle(path, ET.Element(root_name))

    def _node(self, handle, key, create=False):
        root = self.handles[int(handle)][1]
        path, _, attr = key.partition("#")
        parts = path.split(".")
        if parts[0] != root.tag:
            return None, attr
        node = root
        for part in parts[1:]:
            m = re.fullmatch(r"(\w+)(?:\((\d+)\))?", part)
            name, idx = m.group(1), int(m.group(2) or 0)
            children = [c for c in node if c.tag == name]
            while create and len(children) <= idx:
                children.append(ET.SubElement(node, name))
            if idx >= len(children):
                return None, attr
            node = children[idx]
        return node, attr

    def _get(self, handle, key):
        node, attr = self._node(handle, key)
        if node is None:
            return None
        return node.get(attr) if attr else node.text

    def getXMLString(self, handle, key):
        return self._get(handle, key)

    def getXMLInt(self, handle, key):
        v = self._get(handle, key)
        return int(v) if v is not None else None

    def hasXMLProperty(self, handle, key):
        node, attr = self._node(handle, key)
        return node is not None and (not attr or node.get(attr) is not None)

    def setXMLString(self, handle, key, value):
        node, attr = self._node(handle, key, create=True)
        node.set(attr, str(value))

    def setXMLInt(self, handle, key, value):
        node, attr = self._node(handle, key, create=True)
        if float(value) != int(value):
            raise AssertionError(f"setXMLInt with a non-whole number {value}")
        node.set(attr, str(int(value)))

    def saveXMLFile(self, handle):
        path, root = self.handles[int(handle)]
        self.vfs[path] = ET.tostring(root, encoding="unicode")

    def delete(self, handle):
        self.handles.pop(int(handle), None)

    def save_lines(self, path=SAVEGAME_DIR + "/productionBoost.xml"):
        """The saved lines as a list of attribute dicts, or None when there is no file."""
        if path not in self.vfs:
            return None
        root = ET.fromstring(self.vfs[path])
        return root.tag, [dict(line.attrib) for line in root.findall("line")]


# ---------------------------------------------------------------------------------------------------------------
# Network streams: a shared Python list per stream id, typed, so a reader that reads in another order fails
# ---------------------------------------------------------------------------------------------------------------

STREAMS = {}


def _writer(kind, convert=lambda v: v):
    def write(sid, value, *extra):
        STREAMS.setdefault(int(sid), []).append((kind, convert(value)))
    return write


def _reader(kind):
    def read(sid, *extra):
        items = STREAMS.get(int(sid), [])
        if not items:
            raise AssertionError(f"stream {sid}: read {kind} past the end")
        item = items.pop(0)
        if item[0] != kind:
            raise AssertionError(f"stream {sid}: read {kind} but {item} was written")
        return item[1]
    return read


def _uint(bits):
    def convert(v):
        v = int(v)
        if not 0 <= v < 2 ** bits:
            raise AssertionError(f"{v} does not fit in UInt{bits}")
        return v
    return convert


STREAM_FUNCS = {
    "streamWriteString": _writer("string", str), "streamReadString": _reader("string"),
    "streamWriteUInt8": _writer("uint8", _uint(8)), "streamReadUInt8": _reader("uint8"),
    "streamWriteUInt16": _writer("uint16", _uint(16)), "streamReadUInt16": _reader("uint16"),
    "streamWriteNodeId": _writer("node"), "streamReadNodeId": _reader("node"),
}


def stream(sid):
    return list(STREAMS.get(sid, []))


# ---------------------------------------------------------------------------------------------------------------
# The game, as far as the scripts use it
# ---------------------------------------------------------------------------------------------------------------

GAME = r"""
logs = {}
calls = {}
local function fmt(f, ...) return string.format(f, ...) end
Logging = {
    info = function(f, ...) logs[#logs + 1] = "INFO: " .. fmt(f, ...) end,
    warning = function(f, ...) logs[#logs + 1] = "WARNING: " .. fmt(f, ...) end,
}
function logged(text)
    for _, l in ipairs(logs) do if string.find(l, text, 1, true) then return l end end
    return nil
end
function called(name)
    local n = 0
    for _, c in ipairs(calls) do if c == name then n = n + 1 end end
    return n
end

g_currentModName = "FS25_ProductionBoost2510"
g_screenAspectRatio = 16 / 9
isServer = true

-- the game's hook helpers, as GIANTS writes them
Utils = {
    appendedFunction = function(old, new)
        if old == nil then return new end
        return function(...) old(...) return new(...) end
    end,
    prependedFunction = function(old, new)
        if old == nil then return new end
        return function(...) new(...) return old(...) end
    end,
    overwrittenFunction = function(old, new) return function(self, ...) return new(self, old, ...) end end,
}

-- classes and events
function Class(members, baseClass)
    members = members or {}
    if baseClass ~= nil then setmetatable(members, {__index = baseClass}) end
    return {__index = members}
end
Event = {new = function(mt) return setmetatable({}, mt) end}
eventClasses = {}
function InitEventClass(cls, name) eventClasses[name] = cls end

listeners = {}
function addModEventListener(l) listeners[#listeners + 1] = l end

-- the game's classes the mod hooks: each records that the game's own code ran
ProductionPoint = {}
function ProductionPoint.writeStream(self, streamId, connection)
    calls[#calls + 1] = "pp.writeStream"
    streamWriteString(streamId, "game data")
end
function ProductionPoint.readStream(self, streamId, connection)
    calls[#calls + 1] = "pp.readStream"
    self.gameData = streamReadString(streamId)
end
-- the game loads the point's stock and cuts it to the storage capacity at that moment
function ProductionPoint.loadFromXMLFile(self, xmlFile, key)
    calls[#calls + 1] = "pp.loadFromXMLFile"
    local storage = self.storage
    if storage ~= nil then
        for ft, level in pairs(self.savedStock or {}) do
            storage.fillLevels[ft] = math.min(level, storage.capacities[ft] or storage.capacity)
        end
    end
    return true
end
FSCareerMissionInfo = {saveToXMLFile = function(self) calls[#calls + 1] = "career.save" end}
Mission00 = {onStartMission = function(self) calls[#calls + 1] = "mission.start" end}

-- farms and users
FarmManager = {SPECTATOR_FARM_ID = 0}
farms = {}
g_farmManager = {}
userFarms = {}   -- userId -> the farm id the player is in now
function g_farmManager:getFarmById(id) return farms[id] end
function g_farmManager:getFarmByUserId(userId) return farms[userFarms[userId]] end
-- a farm; its managers are in it unless they already joined another farm
function newFarm(id, managers)
    local f = {farmId = id, managers = managers or {}}
    function f:isUserFarmManager(userId) return self.managers[userId] == true end
    farms[id] = f
    for userId in pairs(f.managers) do userFarms[userId] = userFarms[userId] or id end
    return f
end
-- a player switches farms (the farm they left may still list them as its manager)
function joinFarm(userId, farmId) userFarms[userId] = farmId end
function newUser(id) return {id = id, getId = function(self) return self.id end} end

-- the mission
g_currentMission = {
    missionDynamicInfo = {isMultiplayer = false},
    missionInfo = {savegameDirectory = "/savegame1"},
    productionChainManager = {productionPoints = {}},
    userManager = {},
    farmId = 1,
    playerUserId = 1,
}
function g_currentMission:getIsServer() return isServer end
function g_currentMission:getFarmId() return self.farmId end
function g_currentMission.userManager:getUserByConnection(connection) return connection.user end

-- network
broadcasts = {}
g_server = {broadcastEvent = function(self, event) broadcasts[#broadcasts + 1] = event end}
netObjects, nextNetId = {}, 1
NetworkUtil = {
    writeNodeObject = function(streamId, object) streamWriteNodeId(streamId, object ~= nil and object.netId or 0) end,
    readNodeObject = function(streamId) return netObjects[streamReadNodeId(streamId)] end,
}
function newConnection(isServerSide, user)
    return {sent = {}, user = user, getIsServer = function(self) return isServerSide end,
        sendEvent = function(self, event) self.sent[#self.sent + 1] = event end}
end
serverConnection = newConnection(true)
g_client = {getServerConnection = function(self) return serverConnection end}

-- production points and their lines (the six boosted values plus a recipe that must stay as it is)
function newPoint(opts)
    opts = opts or {}
    local p = setmetatable({productions = {}, productionsIdToObj = {}, farmId = opts.farmId or 1,
        name = opts.name or "Point"}, {__index = ProductionPoint})
    if not opts.noStorage then
        p.storage = {capacity = opts.capacity or 1000, capacities = {[1] = 1000, [2] = 400}, fillLevels = {}}
    end
    if opts.uniqueId ~= nil then
        p.owningPlaceable = {uniqueId = opts.uniqueId, getUniqueId = function(self) return self.uniqueId end}
    end
    p.netId = nextNetId
    nextNetId = nextNetId + 1
    netObjects[p.netId] = p
    function p:getOwnerFarmId() return self.farmId end
    if not opts.unlisted then
        local list = g_currentMission.productionChainManager.productionPoints
        list[#list + 1] = p
    end
    return p
end
function newLine(point, id, name, perMonth, costPerMonth)
    perMonth, costPerMonth = perMonth or 24, costPerMonth or 120
    local l = {id = id, name = name or id,
        cyclesPerMonth = perMonth, cyclesPerHour = perMonth / 24, cyclesPerMinute = perMonth / 1440,
        costsPerActiveMonth = costPerMonth, costsPerActiveHour = costPerMonth / 24,
        costsPerActiveMinute = costPerMonth / 1440,
        inputs = {{type = 1, amount = 3}}, outputs = {{type = 2, amount = 2}}}
    point.productions[#point.productions + 1] = l
    if id ~= nil then point.productionsIdToObj[id] = l end
    return l
end
FIELDS = {"cyclesPerMinute", "cyclesPerHour", "cyclesPerMonth",
    "costsPerActiveMinute", "costsPerActiveHour", "costsPerActiveMonth"}

-- GUI and drawing
Input = {MOUSE_BUTTON_LEFT = 1, MOUSE_BUTTON_RIGHT = 3}
RenderText = {ALIGN_LEFT = 0, ALIGN_CENTER = 1, ALIGN_RIGHT = 2, VERTICAL_ALIGN_MIDDLE = 1, VERTICAL_ALIGN_BASELINE = 0}
rects, texts = {}, {}
textState = {color = {1, 1, 1, 1}, align = 0, valign = 0, bold = false}
function drawFilledRect(x, y, w, h, r, g, b, a) rects[#rects + 1] = {x = x, y = y, w = w, h = h, r = r, g = g, b = b, a = a} end
function setTextBold(b) textState.bold = b end
function setTextColor(r, g, b, a) textState.color = {r, g, b, a} end
function setTextAlignment(a) textState.align = a end
function setTextVerticalAlignment(a) textState.valign = a end
function renderText(x, y, size, str)
    local c = textState.color
    texts[#texts + 1] = {x = x, y = y, size = size, str = str, color = {c[1], c[2], c[3], c[4]},
        align = textState.align, valign = textState.valign, bold = textState.bold}
end
-- a glyph is half as wide as high; x is a share of the screen width, sizes a share of its height
function getTextWidth(size, str) return #str * size * 0.5 / g_screenAspectRatio end
function clearDrawn() rects, texts = {}, {} end
function drawnText(str)
    for _, t in ipairs(texts) do if t.str == str then return t end end
    return nil
end

g_i18n = {texts = {}}
function g_i18n:getText(key) return self.texts[key] or ("Missing '" .. key .. "'") end

-- the Production Chains menu: the game's own handlers record that they ran
menuClicks = {}
InGameMenuProductionFrame = {}
function InGameMenuProductionFrame.draw(self) calls[#calls + 1] = "frame.draw" end
function InGameMenuProductionFrame.mouseEvent(self, posX, posY, isDown, isUp, button, eventUsed)
    menuClicks[#menuClicks + 1] = {posX = posX, posY = posY, isDown = isDown, isUp = isUp, button = button, eventUsed = eventUsed}
    return "menu handled"
end
function InGameMenuProductionFrame.onFrameOpen(self) calls[#calls + 1] = "frame.open" end

function newElement(opts)
    local e = {text = opts.text, textSize = opts.textSize, absPosition = opts.pos or {0, 0}, absSize = opts.size or {0, 0},
        clipping = opts.clipping, visible = opts.visible ~= false, elements = {}}
    function e:getIsVisible() return self.visible end
    if opts.parent ~= nil then
        e.parent = opts.parent
        table.insert(opts.parent.elements, e)
    end
    return e
end

-- a menu showing `line` of `point`, with a clipping panel and the "RECIPE: <name>" heading in it
function newFrame(point, line, opts)
    opts = opts or {}
    local f = setmetatable({elements = {}, visible = true, selected = {line, point}, refreshed = {},
        selectedProductionPoint = opts.selectedPoint}, {__index = InGameMenuProductionFrame})
    function f:getIsVisible() return self.visible end
    function f:getSelectedProduction() return self.selected[1], self.selected[2] end
    f.productsList = {path = {opts.section or 1, opts.index or 2}}
    function f.productsList:getSelectedPath() return self.path[1], self.path[2] end
    function f:onListSelectionChanged(list, section, index)
        self.refreshed[#self.refreshed + 1] = {list = list, section = section, index = index}
        if self.detailsList ~= nil then self.detailsList.viewOffset, self.detailsList.targetViewOffset = 0, 0 end
    end
    f.detailsList = {viewOffset = 0.25, targetViewOffset = 0.25, updates = 0}
    function f.detailsList:updateView(a, b) self.updates = self.updates + 1 end
    f.root = newElement({pos = {0, 0}, size = {1, 1}})
    f.root.parent = f
    table.insert(f.elements, f.root)
    f.panel = newElement({parent = f.root, pos = opts.panelPos or {0.3, 0.1}, size = opts.panelSize or {0.5, 0.8},
        clipping = true})
    f.other = newElement({parent = f.panel, text = "PRODUCTION: something", textSize = 0.02, pos = {0.31, 0.7}})
    f.heading = newElement({parent = f.panel, text = "RECIPE: " .. string.upper(line ~= nil and line.name or "?"),
        textSize = opts.T or 0.02, pos = opts.headingPos or {0.32, 0.4}, size = {0.2, 0.02}})
    return f
end
"""


class Game:
    """One machine (server or client) with the mod loaded."""

    def __init__(self, lua, files):
        self.lua = lua
        self.files = files
        self.g = lua.globals()
        self.pb = self.g.ProductionBoost
        self.menu = self.g.ProductionBoostMenu

    def run(self, code):
        return self.lua.execute(code)

    def ev(self, expr):
        return self.lua.eval(expr)

    def logs(self):
        return list(self.ev("logs").values())

    def logged(self, text):
        return self.g.logged(text)

    def field(self, line, name):
        return self.ev(f"{line}.{name}")

    def fields(self, line):
        return {name: self.ev(f"{line}.{name}") for name in self.ev("FIELDS").values()}

    def mult(self, line):
        return self.ev(f"ProductionBoost.getMultiplier({line})")

    def setm(self, point, line_id, mult):
        return self.ev(f"ProductionBoost.setLineMultiplier({point}, {line_id!r}, {mult})")

    def update(self, dt):
        self.run(f"ProductionBoost:update({dt})")

    def texts(self):
        return [dict(t) for t in self.ev("texts").values()]

    def rects(self):
        return [dict(r) for r in self.ev("rects").values()]


def load_script(lua, rel):
    src = (ROOT / rel).read_text(encoding="utf-8")
    src = CONTINUE_RE.sub("do end", src)
    run = lua.eval("function(src, name) local fn, err = loadstring(src, name) if fn == nil then error(err, 0) end fn() end")
    run(src, "@" + rel)


def new_game(server=True, multiplayer=False, setup=None, files=None):
    """A fresh game with the mod loaded. `setup` is Lua run after the stubs and before the mod's scripts."""
    STREAMS.clear()
    files = files if files is not None else Files()
    lua = lupa_lua.LuaRuntime(unpack_returned_tuples=True)
    g = lua.globals()
    for name in ("fileExists", "loadXMLFile", "createXMLFile", "getXMLString", "getXMLInt", "hasXMLProperty",
                 "setXMLString", "setXMLInt", "saveXMLFile", "delete"):
        g[name] = getattr(files, name)
    for name, fn in STREAM_FUNCS.items():
        g[name] = fn
    lua.execute(GAME)
    g.g_currentModDirectory = ROOT.as_posix() + "/"
    g.isServer = server
    if not server:
        lua.execute("g_server = nil")
    lua.execute(f"g_currentMission.missionDynamicInfo.isMultiplayer = {'true' if multiplayer else 'false'}")
    texts = g.g_i18n.texts
    for key, value in l10n_texts().items():
        texts[key] = value
    if setup:
        lua.execute(setup)
    for rel in SCRIPTS:
        load_script(lua, rel)
    return Game(lua, files)
