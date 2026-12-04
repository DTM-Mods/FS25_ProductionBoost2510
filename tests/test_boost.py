"""Production line boost (docs/specs/boost.md, BOOST): multipliers, the six values, other mods' values."""
from harness import check, near, new_game, test

ORIGINAL = {"cyclesPerMonth": 24, "cyclesPerHour": 1, "cyclesPerMinute": 24 / 1440,
            "costsPerActiveMonth": 120, "costsPerActiveHour": 5, "costsPerActiveMinute": 120 / 1440}


def game_with_line():
    game = new_game()
    game.run('P = newPoint(); A = newLine(P, "carton", "Carton Roll"); B = newLine(P, "paper", "Paper Roll")')
    return game


def scaled(f):
    return {k: v * f for k, v in ORIGINAL.items()}


def same(got, want):
    return all(near(got[k], want[k]) for k in want)


@test
def the_multipliers():
    game = game_with_line()
    check(list(game.ev("ProductionBoost.MULTIPLIERS").values()) == [1, 2, 5, 10], "BOOST-001 the multipliers are 1, 2, 5, 10")
    for m in (1, 2, 5, 10):
        check(game.ev(f"ProductionBoost.isValidMultiplier({m})") is True, f"BOOST-001 {m} is a multiplier")
    for bad in ("3", "0", "1.5", "nil", "20", "-1"):
        check(game.ev(f"ProductionBoost.isValidMultiplier({bad})") is False, f"BOOST-001 {bad} is no multiplier")
        check(game.setm("P", "carton", bad) is False, f"BOOST-001 setting {bad} counts as not made")
        check(same(game.fields("A"), ORIGINAL) and game.mult("A") == 1, f"BOOST-001 setting {bad} changes nothing")
        check(game.ev("A.pbBase") is None, f"BOOST-001 setting {bad} doesn't even remember originals")
    game.setm("P", "carton", 5)
    game.setm("P", "carton", 3)
    check(game.mult("A") == 5 and same(game.fields("A"), scaled(5)), "BOOST-001 a refused value keeps the line at 5x")


@test
def default_and_nil():
    game = game_with_line()
    check(game.mult("A") == 1, "BOOST-002 a line never set is at 1x")
    check(game.ev("ProductionBoost.getMultiplier(nil)") == 1, "BOOST-002 the multiplier of no line is 1")
    check(game.ev("ProductionBoost.apply(nil, 2)") is False, "BOOST-003 a boost on no line is refused")
    check(game.ev("next(ProductionBoost.boosted)") is None, "BOOST-003 ... and changes nothing")


@test
def the_six_values_are_multiplied():
    game = game_with_line()
    for m in (2, 5, 10, 1):
        check(game.setm("P", "carton", m) is True, f"BOOST-010 setting {m}x is made")
        got = game.fields("A")
        check(same(got, scaled(m)), f"BOOST-010 the six values are the originals times {m}: {got}")
        check(game.mult("A") == m, f"BOOST-010 the line is at {m}x")
    game.setm("P", "carton", 10)
    check(game.ev("A.inputs[1].amount") == 3 and game.ev("A.outputs[1].amount") == 2
          and game.ev("#A.inputs") == 1 and game.ev("#A.outputs") == 1,
          "BOOST-010 the recipe per cycle (inputs and outputs) stays the same")
    check(game.ev("A.id") == "carton" and game.ev("A.name") == "Carton Roll", "BOOST-010 id and name stay")
    check(same(game.fields("B"), ORIGINAL), "BOOST-010 the other line of the point is not boosted")


@test
def later_boosts_start_from_the_originals():
    game = game_with_line()
    game.setm("P", "carton", 2)
    game.setm("P", "carton", 5)
    check(same(game.fields("A"), scaled(5)), "BOOST-011 2x then 5x gives 5 times the original, not 10")
    game.setm("P", "carton", 10)
    game.setm("P", "carton", 2)
    check(same(game.fields("A"), scaled(2)), "BOOST-011 10x then 2x gives 2 times the original")
    game.setm("P", "carton", 1)
    check(same(game.fields("A"), ORIGINAL), "BOOST-011 back to 1x gives the original values back")
    game.setm("P", "carton", 5)
    game.setm("P", "carton", 5)
    check(same(game.fields("A"), scaled(5)), "BOOST-011 the same boost twice changes nothing")


@test
def missing_values_are_left_alone():
    game = game_with_line()
    game.run('A.cyclesPerHour = nil; A.costsPerActiveMinute = "x"')
    check(game.setm("P", "carton", 5) is True, "BOOST-012 the boost is still made")
    check(game.ev("A.cyclesPerHour") is None and game.ev("A.costsPerActiveMinute") == "x",
          "BOOST-012 a missing value and one that is not a number are left alone")
    got = game.fields("A")
    for k in ("cyclesPerMonth", "cyclesPerMinute", "costsPerActiveMonth", "costsPerActiveHour"):
        check(near(got[k], ORIGINAL[k] * 5), f"BOOST-012 {k} is still boosted")


@test
def values_changed_by_someone_else_become_the_original():
    game = game_with_line()
    game.setm("P", "carton", 2)
    # another mod writes its own (unboosted) value: 100 cycles is the new 1x original
    game.run("A.cyclesPerMonth = 100")
    game.setm("P", "carton", 5)
    check(near(game.field("A", "cyclesPerMonth"), 500), "BOOST-015 a changed value itself is the new 1x original (100 x 5)")
    check(near(game.ev("A.pbBase.cyclesPerMonth"), 100), "BOOST-015 the remembered original is 100")
    check(near(game.field("A", "costsPerActiveMonth"), 600), "BOOST-015 unchanged values keep their original")
    # a change inside the tolerance (a millionth) keeps the remembered original
    game.run("A.costsPerActiveMonth = 600 * (1 + 0.5e-6)")
    game.setm("P", "carton", 10)
    check(near(game.field("A", "costsPerActiveMonth"), 1200), "BOOST-015 within a millionth the original stays 120")
    game.run("A.costsPerActiveMonth = 1200 * (1 + 3e-6)")
    game.setm("P", "carton", 1)
    check(near(game.field("A", "costsPerActiveMonth"), 1200 * (1 + 3e-6), 1e-12),
          "BOOST-015 three millionths off is a change: the value itself is the new original")
    # on a line at 1x a changed value is simply the new original
    game.run("A.cyclesPerHour = 7")
    game.setm("P", "carton", 2)
    check(near(game.field("A", "cyclesPerHour"), 14), "BOOST-015 at 1x the changed value itself is the new original")


@test
def the_boost_and_the_check_agree_on_other_mods_values():
    # the spec's example: 24 cycles at 2x (48), another mod sets 24 again, then the player picks 10x
    game = new_game()
    game.run('P = newPoint(); A = newLine(P, "cartonRoll", "Carton Roll", 24, 120)')
    game.setm("P", "cartonRoll", 2)
    game.run("A.cyclesPerMonth = 24")
    game.setm("P", "cartonRoll", 10)
    check(near(game.field("A", "cyclesPerMonth"), 240), "BOOST-015 the line runs 240 cycles at 10x, not 120")
    # the same value, found by the check instead, gives the same result
    other = new_game()
    other.run('P = newPoint(); A = newLine(P, "cartonRoll", "Carton Roll", 24, 120)')
    other.setm("P", "cartonRoll", 2)
    other.run("A.cyclesPerMonth = 24")
    other.update(2000)
    other.setm("P", "cartonRoll", 10)
    check(near(other.field("A", "cyclesPerMonth"), 240), "BOOST-015 the same rule as the 2-second check (BOOST-020)")
    # a mod that writes a value at 10x: the next same-boost apply (e.g. at the mission start) keeps it boosted
    game.run("A.cyclesPerMonth = 30")
    game.setm("P", "cartonRoll", 10)
    check(near(game.field("A", "cyclesPerMonth"), 300), "BOOST-015 setting 10x again on a written 30 gives 300")


@test
def values_below_1_have_a_fixed_tolerance():
    game = game_with_line()
    base = 24 / 1440   # cycles per minute, below 1
    game.setm("P", "carton", 2)
    # 0.5e-6 off is 15 millionths of 0.033, but less than 0.000001: still the remembered original
    game.run(f"A.cyclesPerMinute = {2 * base} + 0.5e-6")
    game.setm("P", "carton", 5)
    check(near(game.field("A", "cyclesPerMinute"), 5 * base, 1e-12),
          "BOOST-015 a value below 1 that is less than 0.000001 off keeps the remembered original")
    game.run(f"A.cyclesPerMinute = {5 * base} + 3e-6")
    game.setm("P", "carton", 1)
    check(near(game.field("A", "cyclesPerMinute"), 5 * base + 3e-6, 1e-12),
          "BOOST-015 a value below 1 that is more than 0.000001 off is a change: the value itself is the new original")


@test
def the_patch_notes_example():
    game = new_game()
    game.run('P = newPoint(); A = newLine(P, "cartonRoll", "Carton Roll", 24, 120)')
    game.setm("P", "cartonRoll", 10)
    check(near(game.field("A", "cyclesPerMonth"), 240) and near(game.field("A", "costsPerActiveMonth"), 1200),
          "BOOST-014 24 cycles and $120 a month become 240 cycles and $1,200 at 10x")


@test
def the_check_puts_the_boost_back():
    game = game_with_line()
    game.setm("P", "carton", 5)
    check(game.ev("ProductionBoost.CHECK_INTERVAL") == 2000, "BOOST-020 the check interval is 2,000 ms")
    game.run("A.cyclesPerMonth = 30; A.costsPerActiveHour = 6")   # another mod writes its own 1x values
    game.update(2000)
    check(near(game.field("A", "cyclesPerMonth"), 150) and near(game.field("A", "costsPerActiveHour"), 30),
          "BOOST-020 a value written over a boosted line is the new 1x original, boosted again")
    check(near(game.ev("A.pbBase.cyclesPerMonth"), 30), "BOOST-020 the written value is remembered as the original")
    check(near(game.field("A", "cyclesPerHour"), 5), "BOOST-020 values nobody touched stay as they were")
    game.run("A.cyclesPerHour = 5 * (1 + 0.5e-6)")
    game.update(2000)
    check(near(game.field("A", "cyclesPerHour"), 5 * (1 + 0.5e-6), 1e-15),
          "BOOST-020 a value within a millionth of the boosted value is left alone")
    game.setm("P", "carton", 1)
    game.setm("P", "carton", 2)
    check(near(game.field("A", "cyclesPerMonth"), 60), "BOOST-020 later boosts start from the new original")
    # values below 1 (per minute): 0.000001 is the tolerance
    base = 24 / 1440
    game.run(f"A.cyclesPerMinute = {2 * base} + 0.5e-6")
    game.update(2000)
    check(near(game.field("A", "cyclesPerMinute"), 2 * base + 0.5e-6, 1e-12),
          "BOOST-020 a value below 1 less than 0.000001 off the boosted value is left alone")
    game.run(f"A.cyclesPerMinute = {2 * base} + 3e-6")
    game.update(2000)
    check(near(game.field("A", "cyclesPerMinute"), (2 * base + 3e-6) * 2, 1e-12),
          "BOOST-020 a value below 1 more than 0.000001 off is the new original, boosted again")


@test
def the_check_runs_every_two_seconds():
    game = game_with_line()
    game.setm("P", "carton", 2)
    game.run("A.cyclesPerMonth = 30")
    game.update(1999)
    check(game.field("A", "cyclesPerMonth") == 30, "BOOST-021 before 2,000 ms nothing is checked")
    game.update(1)
    check(near(game.field("A", "cyclesPerMonth"), 60), "BOOST-021 once 2,000 ms have added up the check runs")
    check(game.ev("ProductionBoost.checkTimer") == 0, "BOOST-021 the count starts from zero again")
    game.update(2500)
    check(game.ev("ProductionBoost.checkTimer") == 0, "BOOST-021 after a long frame it starts from zero too")
    game.run("A.cyclesPerMonth = 40")
    game.update(1500)
    check(game.field("A", "cyclesPerMonth") == 40, "BOOST-021 nothing is carried over from the long frame")
    game.update(500)
    check(near(game.field("A", "cyclesPerMonth"), 80), "BOOST-021 the next check comes 2,000 ms later")


@test
def lines_at_1x_are_not_checked():
    game = game_with_line()
    game.setm("P", "carton", 2)
    game.setm("P", "carton", 1)
    game.run("A.cyclesPerMonth = 33")
    game.update(2000)
    check(game.field("A", "cyclesPerMonth") == 33, "BOOST-024 a line set back to 1x keeps what another mod writes")
    check(game.ev("ProductionBoost.boosted[A]") is None, "BOOST-024 a line at 1x is off the list of boosted lines")
    game.setm("P", "carton", 5)
    game.run('A.cyclesPerHour = "fast"; A.pbBase.costsPerActiveHour = nil; A.costsPerActiveHour = 99')
    game.update(2000)
    check(game.field("A", "cyclesPerHour") == "fast", "BOOST-024 a value that is not a number is skipped")
    check(game.field("A", "costsPerActiveHour") == 99, "BOOST-024 a value without a remembered original is skipped")
    game.run("P.storage.capacity = 1234")
    game.update(2000)
    check(near(game.ev("P.storage.capacity"), 1234 * 5), "BOOST-024 the storage of a checked line is checked too")


@test
def removed_lines_drop_out():
    game = new_game()
    game.run("""
        do
            local p = newPoint({unlisted = true})
            p.storage = nil
            netObjects[p.netId] = nil
            newLine(p, "a")
            ProductionBoost.setLineMultiplier(p, "a", 5)
        end
        keep = newPoint({unlisted = true}); newLine(keep, "b"); ProductionBoost.setLineMultiplier(keep, "b", 2)
    """)
    check(game.ev("(function() local n = 0 for _ in pairs(ProductionBoost.boosted) do n = n + 1 end return n end)()") == 2,
          "BOOST-023 both boosted lines are on the list")
    game.run('collectgarbage("collect"); collectgarbage("collect")')
    left = game.ev("(function() local t = {} for p in pairs(ProductionBoost.boosted) do t[#t + 1] = p.id end return t end)()")
    check(list(left.values()) == ["b"], f"BOOST-023 the removed line dropped out, the other stays: {list(left.values())}")
