"""Production storage (docs/specs/storage.md, STORAGE): capacity follows the highest boost of the point's lines."""
from harness import check, near, new_game, test


def game_with_point():
    game = new_game()
    game.run('P = newPoint(); A = newLine(P, "a"); B = newLine(P, "b"); C = newLine(P, "c")')
    return game


def caps(game):
    return (game.ev("P.storage.capacity"), game.ev("P.storage.capacities[1]"), game.ev("P.storage.capacities[2]"))


@test
def capacity_follows_the_highest_boost():
    game = game_with_point()
    game.setm("P", "a", 5)
    check(caps(game) == (5000, 5000, 2000), f"STORAGE-001 one line at 5x, the rest at 1x: 5x storage {caps(game)}")
    game.setm("P", "b", 2)
    check(caps(game) == (5000, 5000, 2000), "STORAGE-001 a lower boost on another line keeps the highest (5x)")
    game.setm("P", "c", 10)
    check(caps(game) == (10000, 10000, 4000), "STORAGE-001 a higher boost on another line raises it to 10x")


@test
def capacity_drops_with_the_highest_boost():
    game = game_with_point()
    game.setm("P", "a", 10)
    game.setm("P", "b", 2)
    game.setm("P", "a", 1)
    check(caps(game) == (2000, 2000, 800), f"STORAGE-002 the highest is now 2x: {caps(game)}")
    game.setm("P", "b", 1)
    check(caps(game) == (1000, 1000, 400), "STORAGE-002 all lines at 1x: the original capacities")
    check(game.ev("P.storage.pbMultiplier") == 1, "STORAGE-002 the storage is at 1x")


@test
def a_storage_never_boosted_is_not_touched():
    game = game_with_point()
    game.setm("P", "a", 1)
    check(game.ev("P.storage.pbBase") is None and game.ev("P.storage.pbMultiplier") is None,
          "STORAGE-003 all lines at 1x: the storage is not touched")
    game.run("P.storage.capacity = 777")
    game.setm("P", "b", 1)
    check(game.ev("P.storage.capacity") == 777, "STORAGE-003 a capacity someone else set stays while all are at 1x")


@test
def capacities_changed_by_someone_else_become_the_original():
    game = game_with_point()
    game.setm("P", "a", 2)
    game.run("P.storage.capacity = 3000; P.storage.capacities[2] = 1000; P.storage.capacities[3] = 50")
    game.setm("P", "a", 5)
    check(near(game.ev("P.storage.capacity"), 15000), "STORAGE-007 a changed capacity itself is the new original (3000 x 5)")
    check(near(game.ev("P.storage.capacities[2]"), 5000), "STORAGE-007 the same for a fill type's capacity (1000 x 5)")
    check(near(game.ev("P.storage.capacities[3]"), 250), "STORAGE-007 a new fill type's capacity is taken too (50 x 5)")
    check(near(game.ev("P.storage.capacities[1]"), 5000), "STORAGE-007 an unchanged capacity keeps its original")
    game.run("P.storage.capacity = 15000 * (1 + 3e-6)")
    game.setm("P", "a", 10)
    check(near(game.ev("P.storage.capacity"), 150000 * (1 + 3e-6), 1e-12),
          "STORAGE-007 three millionths off is a change: the value itself is the new original")
    game.run("P.storage.capacity = 150000 * (1 + 3e-6) * (1 + 0.5e-6)")
    game.setm("P", "a", 1)
    check(near(game.ev("P.storage.capacity"), 15000 * (1 + 3e-6), 1e-12), "STORAGE-007 within a millionth the original stays")
    game.run("P.storage.capacities[1] = 1200")
    game.setm("P", "a", 2)
    check(near(game.ev("P.storage.capacities[1]"), 2400), "STORAGE-007 at 1x a changed capacity itself is the original")


@test
def small_capacities_have_a_fixed_tolerance():
    game = new_game()
    game.run('P = newPoint({capacity = 0.04}); A = newLine(P, "a")')
    game.setm("P", "a", 2)
    game.run("P.storage.capacity = 0.08 + 0.5e-6")   # 6 millionths of 0.08, but less than 0.000001
    game.setm("P", "a", 5)
    check(near(game.ev("P.storage.capacity"), 0.2, 1e-12),
          "STORAGE-007 a capacity below 1 less than 0.000001 off keeps the remembered original")
    game.run("P.storage.capacity = 0.2 + 3e-6")
    game.setm("P", "a", 1)
    check(near(game.ev("P.storage.capacity"), 0.2 + 3e-6, 1e-12),
          "STORAGE-007 a capacity below 1 more than 0.000001 off is a change: the value itself is the new original")


@test
def the_check_puts_the_storage_boost_back():
    game = game_with_point()
    game.setm("P", "a", 5)
    game.setm("P", "b", 2)
    # another mod writes its own (1x) capacities over the boosted storage
    game.run("P.storage.capacity = 1500; P.storage.capacities[2] = 600")
    game.update(1999)
    check(game.ev("P.storage.capacity") == 1500, "STORAGE-008 nothing happens before the 2-second check")
    game.update(1)
    check(near(game.ev("P.storage.capacity"), 7500) and near(game.ev("P.storage.capacities[2]"), 3000),
          f"STORAGE-008 the check takes the written capacities as 1x and boosts them by the highest line (5x): {caps(game)}")
    check(near(game.ev("P.storage.pbBase.capacity"), 1500), "STORAGE-008 the written capacity is the new original")
    check(near(game.ev("P.storage.capacities[1]"), 5000), "STORAGE-008 a capacity nobody touched stays as it was")
    game.update(2000)
    check(near(game.ev("P.storage.capacity"), 7500) and near(game.ev("P.storage.capacities[2]"), 3000),
          "STORAGE-008 a later check leaves the boosted capacities as they are")
    # the storage of a point whose lines are all at 1x is not checked
    game.setm("P", "a", 1)
    game.setm("P", "b", 1)
    game.run("P.storage.capacity = 1700")
    game.update(2000)
    check(game.ev("P.storage.capacity") == 1700, "STORAGE-008 a point with every line at 1x is not checked")
    # several boosted lines on one point: checked once per check (2x stays 2x, not 4x)
    game.setm("P", "a", 2)
    game.setm("P", "b", 2)
    game.setm("P", "c", 2)
    game.run("""P.storage.capacity = 1000
        storageChecks = 0
        local apply = ProductionBoost.applyStorage
        ProductionBoost.applyStorage = function(point) storageChecks = storageChecks + 1 return apply(point) end""")
    game.update(2000)
    check(near(game.ev("P.storage.capacity"), 2000), "STORAGE-008 three boosted lines on one point: 1000 x 2")
    check(game.ev("storageChecks") == 1, "STORAGE-008 the point's storage is checked once per check, not per line")


@test
def lowering_never_removes_stock():
    game = game_with_point()
    game.setm("P", "a", 10)
    game.run("P.storage.fillLevels[1] = 8000; P.storage.fillLevels[2] = 3500")
    game.setm("P", "a", 1)
    check(game.ev("P.storage.fillLevels[1]") == 8000 and game.ev("P.storage.fillLevels[2]") == 3500,
          "STORAGE-005 stock above the new capacity stays")
    check(caps(game) == (1000, 1000, 400), "STORAGE-005 while the capacity is back to normal")


@test
def points_without_storage():
    game = new_game()
    game.run('N = newPoint({noStorage = true}); newLine(N, "a")')
    check(game.setm("N", "a", 5) is True, "STORAGE-006 a point without a storage: the line is still boosted")
    game.run('S = newPoint(); S.storage.capacity = "big"; newLine(S, "a")')
    check(game.setm("S", "a", 5) is True and game.ev("S.storage.capacity") == "big"
          and game.ev("S.storage.capacities[1]") == 1000, "STORAGE-006 a capacity that is not a number: storage left alone")
    game.run("ProductionBoost.applyStorage(nil)")
