# Mod package (PKG)
What the mod ships and how its scripts hook into the game: modDesc.xml, the shipped files, the hooks the scripts
put on the game's classes when they load, and the numbers the docs state.

## modDesc
- **PKG-001** modDesc.xml has the English title "Production Boost", the icon `icon_ProductionBoost.dds`, supports
  multiplayer and loads `scripts/ProductionBoost.lua`, `scripts/ProductionBoostEvent.lua` and
  `scripts/ProductionBoostMenu.lua`, in that order.
- **PKG-002** The l10n text `pb_heading` is `PRODUCTION LINE BOOST %` in English, and the README, the patch notes and
  the English description name it that way.
- **PKG-003** The README and the English and German descriptions name the multipliers the code has: 1x, 2x, 5x and
  10x.
- **PKG-004** Every file the mod loads ships with it: the three scripts and the icon.
- **PKG-005** The l10n text `pb_heading` has a German text, `PRODUKTIONSLINIEN-BOOST %`, and the German description
  names it that way.

## Hooks
- **PKG-010** Loading the scripts registers the mod's update with the game, logs `[ProductionBoost] loaded
  (multipliers 1x/2x/5x/10x per production line)`, and hooks the game so its own code still runs: the boosts go
  after a production point's own network data (write and read), before its own savegame loading, after the career
  save, and after the mission start.
- **PKG-011** The Production Chains menu is hooked after its draw, around its mouse handling and before its opening,
  and the log says `[ProductionBoost] hooked the Production Chains menu`. Without that menu class the log warns
  `[ProductionBoost] InGameMenuProductionFrame not found, boost boxes will not be shown` and the rest of the mod
  still loads.
- **PKG-012** `ProductionBoostEvent` is a network event class registered under the name `ProductionBoostEvent`.
