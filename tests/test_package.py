"""Mod package (docs/specs/package.md, PKG): modDesc.xml, shipped files, hooks, the numbers in the docs."""
import xml.etree.ElementTree as ET

from harness import ROOT, SCRIPTS, check, l10n_texts, new_game, stream, test
import harness

MODDESC = ET.parse(ROOT / "modDesc.xml").getroot()


@test
def moddesc_basics():
    check(MODDESC.findtext("title/en") == "Production Boost", "PKG-001 the English title is Production Boost")
    check(MODDESC.findtext("iconFilename") == "icon_ProductionBoost.dds", "PKG-001 the icon")
    check(MODDESC.find("multiplayer").get("supported") == "true", "PKG-001 multiplayer is supported")
    files = [f.get("filename") for f in MODDESC.find("extraSourceFiles")]
    check(files == SCRIPTS, f"PKG-001 the three scripts, in order: {files}")


@test
def the_heading_text_in_the_docs():
    heading = l10n_texts().get("pb_heading")
    check(heading == "PRODUCTION LINE BOOST %", f"PKG-002 pb_heading is PRODUCTION LINE BOOST % in English: {heading}")
    docs = {"README.md": (ROOT / "README.md").read_text(encoding="utf-8"),
            "PATCH_NOTES.md": (ROOT / "PATCH_NOTES.md").read_text(encoding="utf-8"),
            "description en": MODDESC.findtext("description/en")}
    for name, text in docs.items():
        check(f'"{heading}"' in text, f"PKG-002 {name} names the heading as the game shows it")


@test
def the_heading_in_german():
    texts = {t.get("name"): t for t in MODDESC.find("l10n")}
    german = texts["pb_heading"].findtext("de")
    check(german == "PRODUKTIONSLINIEN-BOOST %", f"PKG-005 pb_heading has the German text PRODUKTIONSLINIEN-BOOST %: {german}")
    description = MODDESC.findtext("description/de")
    check(f'"{german}"' in description and '"PRODUCTION LINE BOOST %"' not in description,
          "PKG-005 the German description names the German heading")


@test
def the_multipliers_in_the_docs():
    game = new_game()
    mults = [f"{m}x" for m in game.ev("ProductionBoost.MULTIPLIERS").values()]
    check(mults == ["1x", "2x", "5x", "10x"], f"PKG-003 the code's multipliers: {mults}")
    listed = ", ".join(mults[:-1])
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    check(f"{listed} or {mults[-1]}" in readme, "PKG-003 the README names 1x, 2x, 5x or 10x")
    check(f"{listed} or {mults[-1]}" in MODDESC.findtext("description/en"), "PKG-003 the English description too")
    check(f"{listed} oder {mults[-1]}" in MODDESC.findtext("description/de"), "PKG-003 and the German one")
    boosted = " / ".join(mults[1:])
    check(boosted in MODDESC.findtext("description/en") and boosted in MODDESC.findtext("description/de"),
          "PKG-003 both descriptions explain 2x / 5x / 10x")


@test
def every_loaded_file_ships():
    for rel in SCRIPTS + [MODDESC.findtext("iconFilename")]:
        check((ROOT / rel).is_file(), f"PKG-004 {rel} ships with the mod")


@test
def the_game_is_hooked_and_its_own_code_still_runs():
    # the game's own functions record what the mod had done when they ran
    setup = """
        local load = ProductionPoint.loadFromXMLFile
        ProductionPoint.loadFromXMLFile = function(self, ...) self.multAtGameLoad = self.productions[1].pbMultiplier; return load(self, ...) end
        FSCareerMissionInfo.saveToXMLFile = function(self) careerFileAtGameSave = fileExists("/savegame1/productionBoost.xml") end
        Mission00.onStartMission = function(self) multAtGameStart = A ~= nil and A.pbMultiplier or "none" end
    """
    files = harness.Files()
    files.vfs["/savegame1/productionBoost.xml"] = '<productionBoost><line placeable="u" production="a" multiplier="5"/></productionBoost>'
    game = new_game(setup=setup, files=files)
    check(game.ev("listeners[1] == ProductionBoost") and game.ev("type(ProductionBoost.update)") == "function",
          "PKG-010 the mod's update is registered with the game")
    check(game.logged("INFO: [ProductionBoost] loaded (multipliers 1x/2x/5x/10x per production line)") is not None,
          "PKG-010 the load line is logged")
    game.run('P = newPoint({uniqueId = "u"}); A = newLine(P, "a"); P:loadFromXMLFile(1, "k")')
    check(game.ev("P.multAtGameLoad") == 5, "PKG-010 the boosts are set before the point's own savegame loading")
    check(game.ev("called('pp.loadFromXMLFile')") == 1, "PKG-010 and the point's own loading still runs")
    game.run("A.pbMultiplier = nil; ProductionBoost.savedLines = nil; Mission00.onStartMission(g_currentMission)")
    check(game.ev("multAtGameStart") == "none" and game.mult("A") == 5,
          "PKG-010 the mod's mission start runs after the game's own")
    files.vfs.pop("/savegame1/productionBoost.xml")
    game.run("FSCareerMissionInfo.saveToXMLFile(g_currentMission.missionInfo)")
    check(game.ev("careerFileAtGameSave") is False and files.save_lines() is not None,
          "PKG-010 the boosts are saved after the career save")
    harness.STREAMS.pop(3, None)
    game.run("P:writeStream(3, newConnection(false))")
    written = stream(3)
    check(written[0] == ("string", "game data") and written[1] == ("uint16", 1),
          "PKG-010 the boosts are written after the point's own network data")
    client = new_game(server=False)
    client.run('P = newPoint(); A = newLine(P, "a")')
    harness.STREAMS[3] = written
    client.run("P:readStream(3, newConnection(true))")
    check(client.ev("P.gameData") == "game data" and client.mult("A") == 5,
          "PKG-010 and read after it, the point's own reading still runs")


@test
def the_menu_is_hooked():
    setup = """
        InGameMenuProductionFrame.draw = function(self) textsAtGameDraw = #texts end
        InGameMenuProductionFrame.onFrameOpen = function(self) loggedAtGameOpen = ProductionBoostMenu.loggedNoAnchor end
    """
    game = new_game(setup=setup)
    check(game.logged("INFO: [ProductionBoost] hooked the Production Chains menu") is not None, "PKG-011 the hook is logged")
    game.run('P = newPoint(); A = newLine(P, "a", "Carton Roll"); F = newFrame(P, A); clearDrawn(); F:draw()')
    check(game.ev("textsAtGameDraw") == 0 and game.ev("#texts") == 5, "PKG-011 the block is drawn after the menu's own draw")
    game.run("ProductionBoostMenu.loggedNoAnchor = true; F:onFrameOpen()")
    check(game.ev("loggedAtGameOpen") is False, "PKG-011 the mod's part runs before the menu's own opening")
    check(game.ev("F:mouseEvent(0.01, 0.01, true, false, 1, false)") == "menu handled" and game.ev("#menuClicks") == 1,
          "PKG-011 the mouse handling goes around the menu's own, which still gets other clicks")
    game.run("clearDrawn(); F:draw(); hit = ProductionBoostMenu.hitAreas[2]")
    check(game.ev("F:mouseEvent((hit.x1 + hit.x2) / 2, (hit.y1 + hit.y2) / 2, true, false, 1, false)") is True
          and game.ev("#menuClicks") == 1 and game.mult("A") == 2,
          "PKG-011 through the hooked mouse handling a click on a box is the mod's, the menu's own doesn't get it")
    bare = new_game(setup="InGameMenuProductionFrame = nil")
    check(bare.logged("WARNING: [ProductionBoost] InGameMenuProductionFrame not found, boost boxes will not be shown")
          is not None, "PKG-011 without the menu class the log warns")
    bare.run('P = newPoint(); A = newLine(P, "a")')
    check(bare.setm("P", "a", 5) is True and bare.mult("A") == 5, "PKG-011 and the rest of the mod still works")


@test
def the_event_class():
    game = new_game()
    check(game.ev("eventClasses.ProductionBoostEvent == ProductionBoostEvent"),
          "PKG-012 ProductionBoostEvent is registered under its name")
    check(game.ev("getmetatable(ProductionBoostEvent).__index == Event"), "PKG-012 it is an Event")
    check(game.ev("getmetatable(ProductionBoostEvent.emptyNew()).__index == ProductionBoostEvent"),
          "PKG-012 an empty event is a ProductionBoostEvent")
