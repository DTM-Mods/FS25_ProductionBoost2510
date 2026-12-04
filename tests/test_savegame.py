"""Savegame (docs/specs/savegame.md, SAVE): productionBoost.xml, saving and loading."""
from harness import SAVEGAME_DIR, Files, check, new_game, test

PATH = SAVEGAME_DIR + "/productionBoost.xml"

WORLD = """
P = newPoint({uniqueId = "pl1"}); A = newLine(P, "a"); B = newLine(P, "b"); C = newLine(P, "c")
Q = newPoint(); D = newLine(Q, "d")
R = newPoint(); R.owningPlaceable = {}; E = newLine(R, "e")
"""


def save(game):
    game.run("FSCareerMissionInfo.saveToXMLFile(g_currentMission.missionInfo)")


def boosted_world(**kw):
    game = new_game(**kw)
    game.run(WORLD)
    for point, line, m in (("P", "a", 5), ("P", "c", 10), ("Q", "d", 2), ("R", "e", 5)):
        game.setm(point, line, m)
    return game


def saved_file(lines):
    body = ""
    for line in lines:
        attrs = " ".join('%s="%s"' % (k, v) for k, v in line.items())
        body += "<line %s/>" % attrs
    return "<productionBoost>%s</productionBoost>" % body


@test
def saving_writes_the_boosted_lines():
    game = boosted_world()
    save(game)
    got = game.files.save_lines(PATH)
    check(got is not None, "SAVE-001 the server writes productionBoost.xml in the savegame folder")
    root, lines = got
    check(root == "productionBoost", "SAVE-001 the root is productionBoost")
    check(lines == [{"placeable": "pl1", "production": "a", "multiplier": "5"},
                    {"placeable": "pl1", "production": "c", "multiplier": "10"}],
          f"SAVE-001 one line per boosted line with placeable, production and a whole-number multiplier: {lines}")
    check(game.ev("called('career.save')") == 1, "SAVE-001 (the game's own save still runs)")


@test
def what_is_not_saved():
    game = boosted_world()
    save(game)
    _, lines = game.files.save_lines(PATH)
    check(all(line["production"] != "b" for line in lines), "SAVE-002 a line at 1x is not saved")
    check(all(line["production"] not in ("d", "e") for line in lines),
          "SAVE-002 points without a placeable, or whose placeable has no unique id, are not saved")
    client = boosted_world(server=False)
    save(client)
    check(client.files.save_lines(PATH) is None, "SAVE-002 a client writes nothing")
    game = boosted_world()
    game.run("FSCareerMissionInfo.saveToXMLFile({})")
    check(game.files.vfs == {}, "SAVE-002 a mission info without a savegame folder writes nothing")
    game.run("ProductionBoost.saveToXMLFile(nil)")
    check(game.files.vfs == {}, "SAVE-002 no mission info writes nothing")


@test
def every_save_writes_the_whole_file():
    game = boosted_world()
    save(game)
    game.setm("P", "a", 1)
    save(game)
    _, lines = game.files.save_lines(PATH)
    check(lines == [{"placeable": "pl1", "production": "c", "multiplier": "10"}],
          f"SAVE-003 a line set back to 1x is gone from the file: {lines}")
    game.setm("P", "c", 1)
    save(game)
    check(game.files.save_lines(PATH) == ("productionBoost", []), "SAVE-003 all at 1x: an empty file")


@test
def a_file_that_cannot_be_created():
    game = boosted_world()
    game.files.fail_create = True
    save(game)
    check(game.logged("WARNING: [ProductionBoost] could not write productionBoost.xml") is not None,
          "SAVE-004 the log warns that the file could not be written")
    check(game.files.vfs == {} and game.ev("called('career.save')") == 1,
          "SAVE-004 nothing else happens (the game's own save still runs)")


def loading_game(lines, server=True, extra=""):
    files = Files()
    files.vfs[PATH] = saved_file(lines)
    game = new_game(server=server, files=files)
    game.run(WORLD + extra)
    return game


@test
def boosts_are_set_before_the_stock_loads():
    game = loading_game([{"placeable": "pl1", "production": "a", "multiplier": "5"}])
    game.run("P.savedStock = {[1] = 4000, [2] = 1800}; P:loadFromXMLFile(1, 'key')")
    check(game.mult("A") == 5, "SAVE-010 the saved boost is set when the point loads")
    check(game.ev("P.storage.fillLevels[1]") == 4000 and game.ev("P.storage.fillLevels[2]") == 1800,
          "SAVE-010 the storage is already big, so boosted stock is not cut back to the normal capacity")
    check(game.ev("called('pp.loadFromXMLFile')") == 1, "SAVE-010 (the game's own loading still runs)")


@test
def the_file_is_read_once_on_the_server():
    lines = [{"placeable": "pl1", "production": "a", "multiplier": "2"}]
    client = loading_game(lines, server=False)
    client.run("P:loadFromXMLFile(1, 'key')")
    check(client.mult("A") == 1 and client.files.loads == 0, "SAVE-011 a client doesn't read the file")
    game = loading_game(lines)
    game.run("P:loadFromXMLFile(1, 'key'); Q:loadFromXMLFile(1, 'key')")
    check(game.files.loads == 1, "SAVE-011 the file is read only once until the mission has started")
    game.files.vfs[PATH] = saved_file([{"placeable": "pl1", "production": "a", "multiplier": "10"}])
    game.run("P:loadFromXMLFile(1, 'key')")
    check(game.mult("A") == 2, "SAVE-011 (a second point load uses what was read the first time)")
    game.run("Mission00.onStartMission(g_currentMission)")
    game.run("P:loadFromXMLFile(1, 'key')")
    check(game.files.loads == 2 and game.mult("A") == 10, "SAVE-011 after the mission start it is read again")
    nofile = new_game()
    nofile.run(WORLD + "P:loadFromXMLFile(1, 'key'); Mission00.onStartMission(g_currentMission)")
    check(nofile.files.loads == 0 and nofile.mult("A") == 1, "SAVE-011 no file: nothing is read and nothing set")
    nodir = loading_game(lines)
    nodir.run("g_currentMission.missionInfo = {}; P:loadFromXMLFile(1, 'key')")
    check(nodir.files.loads == 0 and nodir.mult("A") == 1, "SAVE-011 no savegame folder: nothing is read")


@test
def bad_entries():
    game = loading_game([
        {"production": "a", "multiplier": "5"},
        {"placeable": "pl1", "multiplier": "5"},
        {"placeable": "pl1", "production": "b"},
        {"placeable": "pl1", "production": "c", "multiplier": "3"},
        {"placeable": "pl1", "production": "a", "multiplier": "2"},
    ], extra='ProductionBoost.setLineMultiplier(P, "b", 5)')
    game.run("P:loadFromXMLFile(1, 'key')")
    check(game.mult("A") == 2, "SAVE-011 entries without placeable or production are skipped; the good one loads")
    check(game.mult("B") == 1, "SAVE-011 an entry without a multiplier means 1x")
    check(game.mult("C") == 1, "SAVE-011 a multiplier that isn't 1, 2, 5 or 10 leaves the line at 1x")


@test
def entries_that_no_longer_exist():
    game = loading_game([
        {"placeable": "gone", "production": "a", "multiplier": "5"},
        {"placeable": "pl1", "production": "removed", "multiplier": "5"},
        {"placeable": "pl1", "production": "c", "multiplier": "5"},
    ])
    game.run("P:loadFromXMLFile(1, 'key'); Q:loadFromXMLFile(1, 'key')")
    check(game.mult("C") == 5 and game.mult("A") == 1, "SAVE-012 unknown placeables and lines are skipped, the others load")
    game.run("Mission00.onStartMission(g_currentMission)")
    check(game.mult("C") == 5, "SAVE-012 also at the mission start, without an error")


@test
def lines_not_in_the_file_start_at_1x():
    game = loading_game([{"placeable": "pl1", "production": "a", "multiplier": "10"}])
    game.run("P:loadFromXMLFile(1, 'key'); Mission00.onStartMission(g_currentMission)")
    check(game.mult("B") == 1 and game.mult("C") == 1 and game.mult("D") == 1,
          "SAVE-013 lines that are not in the file are at 1x")


@test
def the_mission_start_sets_every_entry_again():
    game = loading_game([
        {"placeable": "pl1", "production": "a", "multiplier": "5"},
        {"placeable": "pl1", "production": "c", "multiplier": "10"},
        {"placeable": "pl1", "production": "b"},
        {"placeable": "gone", "production": "a", "multiplier": "5"},
        {"placeable": "pl1", "production": "removed", "multiplier": "2"},
        {"placeable": "pl1", "production": "b", "multiplier": "7"},
    ])
    game.run("Mission00.onStartMission(g_currentMission)")
    check(game.mult("A") == 5 and game.mult("C") == 10, "SAVE-020 the mission start sets every saved entry")
    check(game.logged("INFO: [ProductionBoost] loaded 3 boosted line(s) from the savegame (2 no longer found, "
                      "1 with a multiplier that isn't 1, 2, 5 or 10)") is not None,
          f"SAVE-021 the entry with multiplier 7 is counted on its own, not as no longer found: {game.logs()}")
    check(game.mult("B") == 1, "SAVE-021 the line with multiplier 7 stays at 1x")
    check(game.ev("ProductionBoost.savedLines") is None, "SAVE-020 the file's contents are forgotten")
    check(game.ev("called('mission.start')") == 1, "SAVE-020 (the game's own mission start still runs)")
    plain = loading_game([
        {"placeable": "pl1", "production": "a", "multiplier": "5"},
        {"placeable": "gone", "production": "a", "multiplier": "5"},
        {"placeable": "pl1", "production": "removed", "multiplier": "2"},
    ])
    plain.run("Mission00.onStartMission(g_currentMission)")
    check(plain.logged("INFO: [ProductionBoost] loaded 1 boosted line(s) from the savegame (2 no longer found)")
          is not None,
          f"SAVE-020 the log counts the entries set and those whose placeable or line is gone: {plain.logs()}")
    gone7 = loading_game([{"placeable": "gone", "production": "a", "multiplier": "7"}])
    gone7.run("Mission00.onStartMission(g_currentMission)")
    check(gone7.logged("INFO: [ProductionBoost] loaded 0 boosted line(s) from the savegame (1 no longer found)")
          is not None,
          f"SAVE-021 only an entry whose line exists is counted for its multiplier: {gone7.logs()}")
    empty = loading_game([])
    empty.run("Mission00.onStartMission(g_currentMission)")
    check(not any("boosted line(s)" in l for l in empty.logs()), "SAVE-020 an empty file logs nothing")


@test
def a_saved_game_loads_back():
    game = boosted_world()
    save(game)
    files = Files()
    files.vfs = dict(game.files.vfs)
    again = new_game(files=files)
    again.run(WORLD + "for _, p in ipairs(g_currentMission.productionChainManager.productionPoints) do "
              "p:loadFromXMLFile(1, 'key') end; Mission00.onStartMission(g_currentMission)")
    check(again.mult("A") == 5 and again.mult("C") == 10 and again.mult("B") == 1,
          "SAVE-001 SAVE-010 what was saved is set again when the savegame loads")
    check(again.ev("P.storage.capacity") == 10000, "SAVE-010 with the storage at the highest boost")
