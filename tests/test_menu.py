"""Production Chains menu (docs/specs/menu.md, MENU): the boost block, its clicks and the refresh after a change."""
from harness import check, l10n_texts, near, new_game, test

ASPECT = 16 / 9
GREEN = (0.65, 0.78, 0.18, 1)
GREEN_DIM = (0.40, 0.45, 0.25, 1)
BOX_OFF = (0.27, 0.27, 0.27, 1)
WHITE = (0.92, 0.92, 0.92, 1)
GRAY = (0.55, 0.55, 0.55, 1)
TICK = (0.08, 0.08, 0.08, 1)


def menu_game(multiplayer=False, farm=1, user=11, frame_opts="nil", line_name="Carton Roll"):
    game = new_game(multiplayer=multiplayer)
    game.run(f'newFarm(1, {{[11] = true}}); P = newPoint({{farmId = 1}}); A = newLine(P, "a", {line_name!r}); '
             f'B = newLine(P, "b", "Paper Roll"); g_currentMission.farmId = {farm}; g_currentMission.playerUserId = {user}; '
             f'F = newFrame(P, A, {frame_opts})')
    return game


def draw(game):
    game.run("clearDrawn(); F:draw()")


def color(item, keys=("r", "g", "b", "a")):
    return tuple(round(item[k], 6) for k in keys)


def text_color(t):
    c = t["color"]
    return tuple(round(c[i], 6) for i in (1, 2, 3, 4))


def layout(T=0.02, heading_x=0.32, heading_y=0.4, heading_h=0.02, clip_x1=0.3):
    """Where the spec (MENU-004) puts everything, worked out independently of the mod's code."""
    mid = heading_y + heading_h / 2
    box_h = 1.48 * T
    box_w = box_h / ASPECT
    label = 1.33 * T
    widths = [box_w + 0.52 * T / ASPECT + len(s) * label * 0.5 / ASPECT for s in ("1x", "2x", "5x", "10x")]
    total = sum(widths) + 3 * 2.2 * T / ASPECT
    center_x = heading_x + 18.4 * T / ASPECT
    x = max(clip_x1, center_x - total / 2)
    boxes = []
    for w in widths:
        boxes.append(x)
        x += w + 2.2 * T / ASPECT
    return {"title_y": mid + 5.1 * T, "title_size": 1.1 * T, "center_x": center_x, "box_y": mid + 2.7 * T,
            "box_h": box_h, "box_w": box_w, "label": label, "boxes": boxes, "widths": widths,
            "label_dx": box_w + 0.52 * T / ASPECT, "border": 0.12 * T}


def edge_rects(game, L=None):
    """The four box outlines (the first rect of each box: full box size)."""
    L = L or layout()
    return [r for r in game.rects() if near(r["h"], L["box_h"]) and near(r["w"], L["box_w"])]


@test
def heading_and_four_boxes():
    game = menu_game()
    draw(game)
    texts = game.texts()
    heading = l10n_texts()["pb_heading"]
    check(heading == "PRODUCTION LINE BOOST %", "MENU-001 the l10n heading is PRODUCTION LINE BOOST %")
    check([t["str"] for t in texts] == [heading, "1x", "2x", "5x", "10x"],
          f"MENU-001 the heading, then the boxes 1x, 2x, 5x, 10x: {[t['str'] for t in texts]}")
    xs = [t["x"] for t in texts[1:]]
    check(xs == sorted(xs) and len(set(xs)) == 4, "MENU-001 the boxes go left to right")
    check(len(edge_rects(game)) == 4, "MENU-001 four boxes are drawn")


@test
def the_block_is_placed_by_the_recipe_heading():
    game = menu_game()
    draw(game)
    L = layout()
    texts = game.texts()
    h = texts[0]
    check(near(h["x"], L["center_x"]) and near(h["y"], L["title_y"]) and near(h["size"], L["title_size"]),
          f"MENU-004 the heading: 1.1 T high, 5.1 T above the recipe heading's middle, centered on the block: {h}")
    check(h["bold"] is True and h["align"] == 1 and h["valign"] == 1, "MENU-004 the heading is bold and centered")
    edges = edge_rects(game)
    for i, (r, t) in enumerate(zip(edges, texts[1:])):
        check(near(r["x"], L["boxes"][i]) and near(r["y"], L["box_y"] - L["box_h"] / 2),
              f"MENU-004 box {i + 1}: middle 2.7 T above the recipe heading's middle, 2.2 T between groups: {r}")
        check(near(r["w"], L["box_w"]) and near(r["h"], L["box_h"]), "MENU-004 the boxes are 1.48 T high, as wide on screen")
        check(near(t["x"], L["boxes"][i] + L["label_dx"]) and near(t["y"], L["box_y"]) and near(t["size"], L["label"]),
              f"MENU-004 label {t['str']}: 1.33 T high, 0.52 T right of its box: {t}")
        check(t["align"] == 0 and t["bold"] is True, "MENU-004 the labels are bold and left aligned")
    # the block's middle is 18.4 T right of the recipe heading's left edge
    left, right = L["boxes"][0], L["boxes"][3] + L["widths"][3]
    check(near((left + right) / 2, L["center_x"]), "MENU-004 the block is centered 18.4 T right of the recipe heading")
    game = menu_game(frame_opts="{headingPos = {0.2, 0.4}}")
    draw(game)
    L = layout(heading_x=0.2)
    check(L["center_x"] - (right - left) / 2 < 0.3 and near(edge_rects(game)[0]["x"], 0.3),
          "MENU-004 the left edge is never left of the visible area")
    game = menu_game(frame_opts="{T = 0.03}")
    draw(game)
    L = layout(T=0.03)
    edges = edge_rects(game, L)
    check(near(game.texts()[0]["size"], 1.1 * 0.03) and len(edges) == 4 and near(edges[0]["x"], L["boxes"][0])
          and near(edges[0]["y"], L["box_y"] - L["box_h"] / 2), "MENU-004 everything scales with the recipe heading's text size")


@test
def finding_the_recipe_heading():
    # decoys before the real heading: invisible, no text size, no colon, the name alone
    game = menu_game(frame_opts="{headingPos = {0.36, 0.3}}")
    game.run("""
        local first = newElement({pos = {0, 0}, size = {1, 1}})
        first.parent = F; table.insert(F.elements, 1, first)
        newElement({parent = first, text = "RECIPE: CARTON ROLL", textSize = 0.02, pos = {0.31, 0.5}, visible = false})
        newElement({parent = first, text = "RECIPE: CARTON ROLL", pos = {0.31, 0.5}})
        newElement({parent = first, text = "Recipe Carton Roll", textSize = 0.02, pos = {0.31, 0.5}})
        local deep = newElement({parent = first})
        newElement({parent = deep, text = "carton roll:", textSize = 0.02, pos = {0.31, 0.5}})
    """)
    draw(game)
    check(len(game.texts()) == 5 and near(game.texts()[0]["x"], layout(heading_x=0.36)["center_x"]),
          "MENU-002 invisible texts, texts without a size or a colon, and texts not ending with the name are skipped")
    game.run("""
        local deep = newElement({parent = F.elements[1].elements[4]})
        newElement({parent = deep, text = "Recipe: carton roll", textSize = 0.02, pos = {0.31, 0.3}, size = {0.2, 0.02}})
    """)
    draw(game)
    check(near(game.texts()[0]["x"], layout(heading_x=0.31)["center_x"]),
          "MENU-002 the first match depth first wins, in any case")
    game = menu_game(line_name="Mix: A")
    game.run('F.heading.text = "MIX: A"')
    draw(game)
    check(game.texts() == [], "MENU-002 a text that is only the name (not longer) is no recipe heading")
    game.run('F.heading.text = "RECIPE: MIX: A"')
    draw(game)
    check(len(game.texts()) == 5, "MENU-002 (with the recipe in front it is)")
    for name in ('""', "nil"):
        game = menu_game()
        game.run(f"A.name = {name}")
        draw(game)
        check(game.texts() == [] and game.rects() == [], f"MENU-002 a line without a name ({name}) gets no block")


@test
def no_recipe_heading():
    game = menu_game()
    game.run('F.heading.text = "RECIPE: SOMETHING ELSE"')
    draw(game)
    draw(game)
    check(game.texts() == [] and game.rects() == [], "MENU-003 without a recipe heading nothing is drawn")
    msg = "INFO: [ProductionBoost] could not find the recipe heading for 'Carton Roll'; boost boxes not shown"
    check(sum(1 for l in game.logs() if l == msg) == 1, f"MENU-003 logged once: {game.logs()}")
    game.run("F:onFrameOpen()")
    draw(game)
    check(sum(1 for l in game.logs() if l == msg) == 2, "MENU-003 once per opening of the menu")


@test
def only_inside_the_visible_panel():
    cases = [("{panelPos = {0.3, 0.45}}", False, "MENU-005 boxes reaching below the visible part: not drawn"),
             ("{panelSize = {0.5, 0.42}}", False, "MENU-005 heading reaching above the visible part: not drawn"),
             ("{panelPos = {0.3, 0.449}}", True, "MENU-005 just inside at the bottom: drawn"),
             ("{panelSize = {0.5, 0.424}}", True, "MENU-005 just inside at the top: drawn")]
    for opts, drawn, msg in cases:
        game = menu_game(frame_opts=opts)
        draw(game)
        check((len(game.texts()) == 5) == drawn and (game.ev("#ProductionBoostMenu.hitAreas") == 4) == drawn, msg)
    game = menu_game(frame_opts="{panelSize = {0.3, 0.8}}")
    draw(game)
    right = max(r["x"] + r["w"] for r in game.rects())
    check(len(game.texts()) == 5 and right > 0.6,
          f"MENU-005 a block reaching past the right edge of the visible part is still drawn (right edge {right})")
    game = menu_game()
    game.run("F.root.clipping = true; F.root.absSize = {1, 0.5}")
    draw(game)
    check(game.texts() == [], "MENU-005 every clipping parent counts, not only the nearest")
    game = menu_game()
    game.run("F.root.absSize = {1, 0.3}")
    draw(game)
    check(len(game.texts()) == 5, "MENU-005 parents that don't clip don't count")


@test
def nothing_without_a_selected_line():
    for setup, msg in (("F.getSelectedProduction = nil", "no selected-line lookup"),
                       ("F.productsList = nil", "no product list"),
                       ("F.selected = {nil, P}", "no line selected"),
                       ("F.selected = {A, nil}", "no production point"),
                       ("F.selected = {{name = 'Carton Roll'}, P}", "a line without an id"),
                       ("F.selected = {'Carton Roll', P}", "a selection that is not a line")):
        game = menu_game()
        draw(game)
        check(game.ev("#ProductionBoostMenu.hitAreas") == 4, "MENU-006 (drawn with a selected line)")
        game.run(setup)
        draw(game)
        check(game.texts() == [] and game.rects() == [], f"MENU-006 {msg}: nothing drawn")
        check(game.ev("#ProductionBoostMenu.hitAreas") == 0, f"MENU-006 {msg}: the old click areas are gone")


@test
def box_colors():
    game = menu_game()
    game.setm("P", "a", 5)
    draw(game)
    L = layout()
    rects = game.rects()
    edges = edge_rects(game)
    check([color(r) for r in edges] == [GREEN] * 4, "MENU-007 every box has a green border")
    b = L["border"]
    inner = [r for r in rects if color(r) == BOX_OFF]
    check(len(inner) == 3 and all(near(r["w"], L["box_w"] - 2 * b / ASPECT) and near(r["h"], L["box_h"] - 2 * b)
                                  for r in inner), "MENU-007 three boxes are dark gray inside a 0.12 T border")
    check(sorted(round(r["x"], 9) for r in inner) == sorted(round(L["boxes"][i] + b / ASPECT, 9) for i in (0, 1, 3)),
          "MENU-007 the open boxes are 1x, 2x and 10x")
    ticks = [r for r in rects if color(r) == TICK]
    x5, y5 = L["boxes"][2], L["box_y"] - L["box_h"] / 2
    s = L["box_h"] * 0.13
    check(len(ticks) == 18 and all(x5 <= r["x"] and r["x"] + r["w"] <= x5 + L["box_w"] and y5 <= r["y"]
                                   and r["y"] + r["h"] <= y5 + L["box_h"] for r in ticks),
          f"MENU-007 the 5x box is filled green with a dark check mark of small squares inside it ({len(ticks)} squares)")
    check(all(near(r["h"], s) and near(r["w"], s / ASPECT) for r in ticks), "MENU-007 the check mark's squares are square on screen")
    check(len(rects) == 4 + 3 + 18, "MENU-007 nothing else is drawn")
    check(all(text_color(t) == WHITE for t in game.texts()), "MENU-007 heading and labels are white")


@test
def grayed_out_for_other_players():
    game = menu_game(multiplayer=True, user=12)
    draw(game)
    texts = game.texts()
    check([color(r) for r in edge_rects(game)] == [GREEN_DIM] * 4, "MENU-008 dim green borders for a non-manager")
    check([text_color(t) for t in texts[1:]] == [GRAY] * 4, "MENU-008 gray labels")
    check(text_color(texts[0]) == WHITE, "MENU-008 (the heading stays white)")
    check(len([r for r in game.rects() if color(r) == TICK]) == 18, "MENU-008 the current boost still shows its check mark")
    check(game.ev("#ProductionBoostMenu.hitAreas") == 0, "MENU-008 no click areas")


@test
def text_settings_are_put_back():
    game = menu_game()
    draw(game)
    state = game.ev("textState")
    check(state.bold is False and list(state.color.values()) == [1, 1, 1, 1] and state.align == 0 and state.valign == 0,
          "MENU-009 after drawing: not bold, white, left aligned, baseline")


def click(game, x, y, down=True, button=1, used=False):
    return game.ev(f"ProductionBoostMenu.mouseEvent(F, InGameMenuProductionFrame.mouseEvent, {x}, {y}, "
                   f"{'true' if down else 'false'}, {'false' if down else 'true'}, {button}, {'true' if used else 'false'})")


def click_through_hook(game, x, y):
    return game.ev(f"F:mouseEvent({x}, {y}, true, false, 1, false)")


@test
def clicking_a_box():
    game = menu_game()
    draw(game)
    L = layout()
    by = L["box_y"]
    r = click_through_hook(game, L["boxes"][2] + 0.001, by)
    check(r is True and game.mult("A") == 5, "MENU-020 a left click on the 5x box asks for 5x and is used up")
    check(game.ev("#menuClicks") == 0, "MENU-020 the menu doesn't get it")
    check(game.ev("#broadcasts") == 1, "MENU-020 the change goes through MP-010 (sent to every client)")
    label_end = L["boxes"][3] + L["widths"][3]
    r = click(game, label_end - 0.0005, by + L["box_h"] / 2 - 0.0005)
    check(r is True and game.mult("A") == 10, "MENU-020 a click on the end of the label counts, up to the box's top")
    r = click(game, L["boxes"][3] + 0.001, by)
    check(r is True and game.ev("#broadcasts") == 2, "MENU-020 a click on the current multiplier is used up but asks for nothing")
    game.run('P.productionsIdToObj.a = nil')
    before = game.ev("#broadcasts")
    r = click(game, L["boxes"][1] + 0.001, by)
    check(r is True and game.ev("#broadcasts") == before and game.ev("#menuClicks") == 0 and game.mult("A") == 10,
          "MENU-020 a click for a line the point no longer has is used up but asks for nothing")
    client = new_game(server=False)
    client.run('P = newPoint(); A = newLine(P, "a", "Carton Roll"); F = newFrame(P, A); clearDrawn(); F:draw()')
    click(client, L["boxes"][1] + 0.001, by)
    check(client.ev("#serverConnection.sent") == 1 and client.mult("A") == 1,
          "MENU-020 on a client the click asks the server (MP-011)")


@test
def other_clicks_go_to_the_menu():
    game = menu_game()
    draw(game)
    L = layout()
    x2, by = L["boxes"][1] + 0.001, L["box_y"]
    gap_x = L["boxes"][0] + L["widths"][0] + 0.001
    for args, msg in (((x2, by, True, 3, False), "a right click"),
                      ((x2, by, False, 1, False), "a button release"),
                      ((x2, by, True, 1, True), "a click already used"),
                      ((gap_x, by, True, 1, False), "a click between the groups"),
                      ((x2, by + L["box_h"] / 2 + 0.001, True, 1, False), "a click above the box"),
                      ((x2, by - L["box_h"] / 2 - 0.001, True, 1, False), "a click below the box")):
        before = game.ev("#menuClicks")
        r = click(game, *args[:2], down=args[2], button=args[3], used=args[4])
        last = game.ev("menuClicks[#menuClicks]")
        check(r == "menu handled" and game.ev("#menuClicks") == before + 1 and game.mult("A") == 1,
              f"MENU-021 {msg} goes to the menu's own handler")
        check((near(last.posX, args[0]) and near(last.posY, args[1]) and last.isDown == args[2] and last.isUp == (not args[2])
               and last.button == args[3] and last.eventUsed == args[4]), f"MENU-021 {msg} arrives unchanged")
    game.run("F.visible = false")
    check(click(game, x2, by) == "menu handled" and game.mult("A") == 1, "MENU-021 a click while the menu is hidden")
    game = menu_game(multiplayer=True, user=12)
    draw(game)
    check(click(game, x2, by) == "menu handled" and game.mult("A") == 1,
          "MENU-021 every click of a player who may not change the boost")
    game = menu_game()
    draw(game)
    game.run("F.selected = {nil, P}; F:draw()")
    check(click(game, x2, by) == "menu handled", "MENU-021 the click areas are those of the last drawing")


@test
def the_menu_refreshes_after_a_change():
    game = menu_game(frame_opts="{section = 2, index = 3}")
    draw(game)
    game.setm("P", "a", 5)
    check(game.ev("#F.refreshed") == 1, "MENU-030 the menu's product-selected handler runs again")
    check(game.ev("F.refreshed[1].list == F.productsList") and game.ev("F.refreshed[1].section") == 2
          and game.ev("F.refreshed[1].index") == 3, "MENU-030 for the selected product")
    check(game.ev("F.detailsList.viewOffset") == 0.25 and game.ev("F.detailsList.targetViewOffset") == 0.25
          and game.ev("F.detailsList.updates") == 1, "MENU-030 the details list keeps its scroll position")
    game.run("F.selectedProductionPoint = P")
    game.setm("P", "a", 2)
    check(game.ev("#F.refreshed") == 2, "MENU-030 also when the menu shows that point")
    game.run("F.detailsList = nil")
    game.setm("P", "a", 10)
    check(game.ev("#F.refreshed") == 3, "MENU-030 without a details list the handler still runs")


@test
def no_refresh_when_not_showing_it():
    game = menu_game()
    game.setm("P", "a", 5)
    check(game.ev("#F.refreshed") == 0, "MENU-031 a menu never drawn (not open) is not refreshed")
    draw(game)
    game.run("F.visible = false")
    game.setm("P", "a", 2)
    check(game.ev("#F.refreshed") == 0, "MENU-031 not when the menu is not visible")
    game.run("F.visible = true; Q = newPoint(); F.selectedProductionPoint = Q")
    game.setm("P", "a", 10)
    check(game.ev("#F.refreshed") == 0, "MENU-031 not when the menu shows another production point")
    game.run("F.selectedProductionPoint = nil; F.productsList.path = {nil, nil}")
    game.setm("P", "a", 5)
    check(game.ev("#F.refreshed") == 0 and game.ev("F.detailsList.updates") == 0,
          "MENU-031 not when no product is selected")
    game.run("F.productsList.path = {1, 1}")
    game.setm("P", "a", 1)
    check(game.ev("#F.refreshed") == 1, "MENU-031 (and again once a product is selected)")
    check(game.setm("P", "a", 3) is False and game.setm("P", "zzz", 5) is False and game.ev("#F.refreshed") == 1,
          "MENU-031 not when the change is refused (a multiplier that isn't 1/2/5/10, an unknown line)")
    game.run("F.productsList = nil")
    check(game.setm("P", "a", 5) is True and game.ev("#F.refreshed") == 1 and game.ev("F.detailsList.updates") == 1,
          "MENU-031 not when the menu has no product list")
    game.run("F.productsList = {path = {1, 1}, getSelectedPath = function(self) return 1, 1 end}")
    game.run("F.onListSelectionChanged = nil")
    check(game.setm("P", "a", 2) is True and game.ev("#F.refreshed") == 1 and game.ev("F.detailsList.updates") == 1,
          "MENU-031 not when the menu has no product-selected handler")
