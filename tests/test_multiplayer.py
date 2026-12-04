"""Multiplayer (docs/specs/multiplayer.md, MP): who may change the boost, the change event, joining players."""
import harness
from harness import check, near, new_game, stream, test

# the same points and lines on server and client get the same network ids (created in the same order)
WORLD = """
newFarm(1, {[11] = true}); newFarm(2, {[22] = true})
P = newPoint({farmId = 1}); A = newLine(P, "a"); B = newLine(P, "b"); C = newLine(P, "c")
Q = newPoint({farmId = 2}); D = newLine(Q, "d")
"""


def machine(server=True, multiplayer=True, farm=1, user=11):
    game = new_game(server=server, multiplayer=multiplayer)
    game.run(WORLD)
    game.run(f"g_currentMission.farmId = {farm}; g_currentMission.playerUserId = {user}")
    return game


def can_edit(game, point="P"):
    return game.ev(f"ProductionBoost.localPlayerCanEdit({point})")


@test
def single_player_may_always_change():
    game = machine(multiplayer=False, farm=2, user=99)
    check(can_edit(game, "P") is True, "MP-001 single player: always allowed, whatever the farm and user")
    game.run("g_currentMission.missionDynamicInfo = nil")
    check(can_edit(game, "P") is True, "MP-001 no multiplayer mission info: allowed")
    check(game.ev("ProductionBoost.connectionCanEdit(P, newConnection(false, nil))") is True,
          "MP-001 single player: a change by connection is allowed too")


@test
def multiplayer_needs_the_farm_manager_of_the_owning_farm():
    game = machine()
    check(can_edit(game, "P") is True, "MP-002 the manager of the owning farm, in that farm, may change it")
    check(can_edit(game, "Q") is False, "MP-002 not on another farm's production")
    game.run("g_currentMission.playerUserId = 12")
    check(can_edit(game, "P") is False, "MP-002 a farm member who is not its manager may not")
    game.run("g_currentMission.playerUserId = 22")
    check(can_edit(game, "Q") is False, "MP-002 the manager of farm 2 while in farm 1 may not change farm 2's production")
    game.run("g_currentMission.farmId = 2")
    check(can_edit(game, "Q") is True, "MP-002 ... but may once in farm 2")
    check(can_edit(game, "P") is False, "MP-002 and then not farm 1's")


@test
def no_farm_no_user_no_change():
    game = machine()
    check(game.ev("ProductionBoost.isFarmManager(nil, 11)") is False, "MP-003 no farm: not allowed")
    check(game.ev("ProductionBoost.isFarmManager(FarmManager.SPECTATOR_FARM_ID, 11)") is False,
          "MP-003 the spectator farm: not allowed")
    game.run("farms[0] = {isUserFarmManager = function() return true end}")
    check(game.ev("ProductionBoost.isFarmManager(0, 11)") is False, "MP-003 the spectator farm even with a manager")
    check(game.ev("ProductionBoost.isFarmManager(1, nil)") is False, "MP-003 no user id: not allowed")
    check(game.ev("ProductionBoost.isFarmManager(7, 11)") is False, "MP-003 a farm that doesn't exist: not allowed")
    check(game.ev("ProductionBoost.isFarmManager(1, 11)") is True, "MP-003 (the real manager is allowed)")
    check(game.ev("ProductionBoost.localPlayerCanEdit(nil)") is False, "MP-003 no production point: not allowed")
    game.run("P.farmId = nil; g_currentMission.farmId = nil")
    check(can_edit(game, "P") is False, "MP-003 a production without a farm: not allowed")
    game.run("P.farmId = 1; g_currentMission.farmId = 1; g_currentMission = nil")
    check(game.ev("ProductionBoost.localPlayerCanEdit(P)") is False, "MP-003 no mission: not allowed")
    server = machine()
    check(server.ev("ProductionBoost.connectionCanEdit(nil, newConnection(false, newUser(11)))") is False,
          "MP-003 the server's check: no production point is refused without an error")
    server.run("g_currentMission = nil")
    check(server.ev("ProductionBoost.connectionCanEdit(P, newConnection(false, newUser(11)))") is False,
          "MP-003 the server's check: no mission is refused without an error")


@test
def a_click_on_the_server():
    game = machine()
    game.run('ProductionBoost.requestChange(P, "a", 5)')
    check(game.mult("A") == 5, "MP-010 a click on the server sets the boost right away")
    check(game.ev("#broadcasts") == 1, "MP-010 and sends one event to every client")
    ev = "broadcasts[1]"
    check(game.ev(f"getmetatable({ev}).__index == ProductionBoostEvent") and game.ev(f"{ev}.productionPoint == P")
          and game.ev(f"{ev}.productionId") == "a" and game.ev(f"{ev}.mult") == 5,
          "MP-010 the event carries the point, the line id and the multiplier")
    game.run('ProductionBoost.requestChange(P, "a", 3)')
    check(game.ev("#broadcasts") == 1 and game.mult("A") == 5, "MP-010 a change that isn't made sends nothing")
    game.run('ProductionBoost.requestChange(P, "zzz", 2)')
    check(game.ev("#broadcasts") == 1, "MP-010 an unknown line sends nothing")
    game.run('ProductionBoost.requestChange(P, "a", 5)')
    check(game.ev("#broadcasts") == 2 and game.ev("broadcasts[2].mult") == 5 and game.mult("A") == 5,
          "MP-010 the multiplier the line already has is a change made too: it is sent again")
    game.run('ProductionBoost.requestChange(Q, "d", 2)')
    check(game.mult("D") == 1 and game.ev("#broadcasts") == 2,
          "MP-010 a click by a player who may not change it does nothing and sends nothing")


@test
def a_click_on_a_client():
    game = machine(server=False)
    game.run('ProductionBoost.requestChange(P, "b", 10)')
    check(game.mult("B") == 1, "MP-011 a click on a client sets nothing locally")
    check(game.ev("#serverConnection.sent") == 1 and game.ev("serverConnection.sent[1].mult") == 10
          and game.ev("serverConnection.sent[1].productionId") == "b"
          and game.ev("serverConnection.sent[1].productionPoint == P"), "MP-011 it sends the event to the server")
    game.run('ProductionBoost.requestChange(Q, "d", 10)')
    check(game.ev("#serverConnection.sent") == 1, "MP-011 a client who may not change it sends nothing")


def transfer(sender, event_expr, receiver, connection_expr, sid=7):
    harness.STREAMS.pop(sid, None)
    sender.run(f"{event_expr}:writeStream({sid}, nil)")
    written = stream(sid)
    receiver.run(f"local e = ProductionBoostEvent.emptyNew(); e:readStream({sid}, {connection_expr})")
    return written


@test
def the_event_stream():
    client = machine(server=False)
    server = machine()
    written = transfer(client, 'ProductionBoostEvent.new(P, "c", 2)', server, "newConnection(false, newUser(11))")
    check(written == [("node", 1), ("string", "c"), ("uint8", 2)],
          f"MP-012 written as point (node object), line id (string), multiplier (UInt8): {written}")
    check(server.mult("C") == 2 and server.ev("#broadcasts") == 1,
          "MP-012 the server reads it in the same order and sets the line")


@test
def the_server_checks_the_sender():
    server = machine()
    client = machine(server=False)
    transfer(client, 'ProductionBoostEvent.new(P, "a", 5)', server, "newConnection(false, newUser(12))")
    check(server.mult("A") == 1 and server.ev("#broadcasts") == 0,
          "MP-013 a change from a player who is not the manager changes nothing and sends nothing")
    check(server.logged("INFO: [ProductionBoost] refused a change from a player who is not the farm manager") is not None,
          "MP-013 and is logged")
    transfer(client, 'ProductionBoostEvent.new(P, "a", 5)', server, "newConnection(false, nil)")
    check(server.mult("A") == 1 and server.ev("#broadcasts") == 0, "MP-013 an unknown player is refused")
    transfer(client, 'ProductionBoostEvent.new(Q, "d", 5)', server, "newConnection(false, newUser(11))")
    check(server.mult("D") == 1, "MP-013 the manager of farm 1 can't change farm 2's production")
    transfer(client, 'ProductionBoostEvent.new(Q, "d", 5)', server, "newConnection(false, newUser(22))")
    check(server.mult("D") == 5 and server.ev("#broadcasts") == 1, "MP-013 farm 2's manager can")
    sp = machine(multiplayer=False)
    transfer(client, 'ProductionBoostEvent.new(Q, "d", 2)', sp, "newConnection(false, nil)")
    check(sp.mult("D") == 2, "MP-013 in single player always accepted")


@test
def the_sender_must_still_be_in_the_owning_farm():
    server = machine()
    client = machine(server=False)
    # farm 1's manager (11) switched to farm 2; farm 1 still lists 11 as its manager
    server.run("joinFarm(11, 2)")
    check(server.ev("farms[1]:isUserFarmManager(11)") is True, "MP-017 (setup) farm 1 still lists the player as manager")
    transfer(client, 'ProductionBoostEvent.new(P, "a", 5)', server, "newConnection(false, newUser(11))")
    check(server.mult("A") == 1 and server.ev("#broadcasts") == 0,
          "MP-017 a manager who switched to another farm can't change the old farm's production")
    check(server.logged("INFO: [ProductionBoost] refused a change from a player who is not the farm manager") is not None,
          "MP-017 refused like in MP-013, with the log line")
    server.run("joinFarm(11, nil)")
    transfer(client, 'ProductionBoostEvent.new(P, "a", 5)', server, "newConnection(false, newUser(11))")
    check(server.mult("A") == 1, "MP-017 a player in no farm is refused")
    server.run("joinFarm(11, 1)")
    transfer(client, 'ProductionBoostEvent.new(P, "a", 5)', server, "newConnection(false, newUser(11))")
    check(server.mult("A") == 5 and server.ev("#broadcasts") == 1, "MP-017 back in farm 1 the change is accepted")


@test
def accepted_changes_are_sent_only_when_made():
    server = machine()
    client = machine(server=False)
    transfer(client, 'ProductionBoostEvent.new(P, "b", 10)', server, "newConnection(false, newUser(11))")
    check(server.mult("B") == 10 and server.ev("#broadcasts") == 1, "MP-014 an accepted change is set and sent")
    b = "broadcasts[1]"
    check(server.ev(f"{b}.productionPoint == P") and server.ev(f"{b}.productionId") == "b" and server.ev(f"{b}.mult") == 10,
          "MP-014 the event sent on carries the same change")
    transfer(client, 'ProductionBoostEvent.new(P, "zzz", 10)', server, "newConnection(false, newUser(11))")
    check(server.ev("#broadcasts") == 1, "MP-014 an unknown line id sends nothing")
    transfer(client, 'ProductionBoostEvent.new(P, "b", 3)', server, "newConnection(false, newUser(11))")
    check(server.ev("#broadcasts") == 1 and server.mult("B") == 10, "MP-014 a multiplier that isn't 1/2/5/10 sends nothing")
    transfer(client, 'ProductionBoostEvent.new(P, "b", 10)', server, "newConnection(false, newUser(11))")
    check(server.ev("#broadcasts") == 2 and server.ev("broadcasts[2].mult") == 10,
          "MP-014 the multiplier the line already has is made and sent again")


@test
def the_client_takes_the_servers_change():
    server = machine()
    client = machine(server=False, farm=2, user=99)
    transfer(server, 'ProductionBoostEvent.new(P, "a", 5)', client, "newConnection(true)")
    check(client.mult("A") == 5, "MP-015 a client sets the server's change without a permission check")
    check(near(client.field("A", "cyclesPerMonth"), 120) and client.ev("P.storage.capacity") == 5000,
          "MP-015 values and storage follow on the client")
    check(client.ev("#serverConnection.sent") == 0, "MP-015 and sends nothing back")


@test
def unknown_points_are_ignored():
    server = machine()
    client = machine(server=False)
    client.run("ghost = newPoint(); netObjects[ghost.netId] = nil")
    transfer(client, 'ProductionBoostEvent.new(ghost, "a", 5)', server, "newConnection(false, newUser(11))")
    check(server.ev("#broadcasts") == 0 and server.mult("A") == 1, "MP-016 an event with an unknown point is ignored")
    server.run('ProductionBoostEvent.new(nil, "a", 2):run(newConnection(true))')
    check(server.mult("A") == 1, "MP-016 a nil point on a client is ignored too")


@test
def joining_players_get_the_boosts():
    server = machine()
    client = machine(server=False)
    server.run('newLine(P, nil, "no id"); ProductionBoost.setLineMultiplier(P, "a", 5); '
               'ProductionBoost.setLineMultiplier(P, "c", 10); ProductionBoost.setLineMultiplier(P, "b", 2); '
               'ProductionBoost.setLineMultiplier(P, "b", 1); P.productions[4].pbMultiplier = 2')
    harness.STREAMS.pop(9, None)
    server.run("P:writeStream(9, newConnection(false))")
    written = stream(9)
    check(written == [("string", "game data"), ("uint16", 2), ("string", "a"), ("uint8", 5), ("string", "c"), ("uint8", 10)],
          f"MP-020 after the point's own data: count (UInt16), then id (string) and multiplier (UInt8) per boosted line; "
          f"lines at 1x and without id are not sent: {written}")
    client.run("P:readStream(9, newConnection(true))")
    check(client.mult("A") == 5 and client.mult("C") == 10 and client.mult("B") == 1,
          "MP-021 the joining client sets each line's boost")
    check(client.ev("P.storage.capacity") == 10000, "MP-021 and so the storage (10x)")
    check(stream(9) == [], "MP-021 everything written is read")


@test
def joining_skips_unknown_lines():
    server = machine()
    client = machine(server=False)
    # a line only the server has (a mod production the client lacks), sent before a line both know
    server.run('X = newLine(P, "extra"); table.remove(P.productions); table.insert(P.productions, 1, X); '
               'ProductionBoost.setLineMultiplier(P, "extra", 2); ProductionBoost.setLineMultiplier(P, "c", 5)')
    harness.STREAMS.pop(9, None)
    server.run("P:writeStream(9, newConnection(false))")
    check(stream(9)[2:4] == [("string", "extra"), ("uint8", 2)], "MP-021 (the unknown line is sent first)")
    client.run("P:readStream(9, newConnection(true))")
    check(client.mult("C") == 5, "MP-021 a line id the client doesn't know is skipped, the lines after it arrive")
    check(stream(9) == [], "MP-021 the unknown line is read past")


@test
def nothing_in_the_other_direction():
    client = machine(server=False)
    server = machine()
    client.run('ProductionBoost.apply(A, 5)')
    harness.STREAMS.pop(9, None)
    client.run("P:writeStream(9, newConnection(true))")
    check(stream(9) == [("string", "game data")], "MP-022 a client writing to the server adds nothing")
    harness.STREAMS[9] = [("string", "game data"), ("uint16", 1), ("string", "a"), ("uint8", 5)]
    server.run("P:readStream(9, newConnection(false))")
    check(server.mult("A") == 1 and len(stream(9)) == 3, "MP-022 the server reading from a client reads nothing more")
