# Specs

What Production Boost must do, as numbered requirements. The offline tests in `tests/` name the IDs they check
(`python tests/run_all.py`); `spec_coverage.py` lists the requirements no test covers (DTM-Mods/.github,
`ci/README.md`, section "Specs"), and the CI build runs it with `spec-check: strict`.

New work starts here: change the spec first, then the code and the tests. A requirement that is dropped is
struck through and stays (`~~**BOOST-012**~~ Retired in 1.2.0.0, replaced by BOOST-031.`); its number is never
used again.

| File | Area | IDs |
|------|------|-----|
| [boost.md](boost.md) | The boost of a production line: multipliers, the values it multiplies, other mods' values | `BOOST-` |
| [storage.md](storage.md) | The production's storage capacity, following the highest boost | `STORAGE-` |
| [multiplayer.md](multiplayer.md) | Who may change the boost, the change event, the data a joining player gets | `MP-` |
| [savegame.md](savegame.md) | `productionBoost.xml` in the savegame: saving and loading | `SAVE-` |
| [menu.md](menu.md) | The check boxes in the Production Chains menu: drawing, clicks, refresh | `MENU-` |
| [package.md](package.md) | modDesc, shipped files, the hooks on the game's classes, numbers in the docs | `PKG-` |

Tags at the end of a requirement: `[manual]` only checkable in the game (no test needed), `[todo]` planned, not built.

Written in American English, like everything the player reads (color, center, gray; cover crop, not `catch crop`):
the spec check reports British spellings and terms.
