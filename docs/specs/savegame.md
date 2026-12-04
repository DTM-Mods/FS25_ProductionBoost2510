# Savegame (SAVE)
The boosts are saved with the savegame in `productionBoost.xml`, matched by the placeable's unique id and the
line id, and put back before the production loads its stock.

## Saving
- **SAVE-001** When the server saves the career savegame, it writes `productionBoost.xml` in the savegame folder:
  root `productionBoost`, one `line` per line not at 1x with the attributes `placeable` (the placeable's unique
  id), `production` (the line id) and `multiplier` (a whole number).
- **SAVE-002** Lines at 1x are not saved, and neither are production points without a placeable unique id. A
  client, or a mission info without a savegame folder, writes nothing.
- **SAVE-003** Every save writes the whole file again: a line set back to 1x is gone from it.
- **SAVE-004** When the file can't be created the log warns `[ProductionBoost] could not write productionBoost.xml`
  and nothing else happens.

## Loading
- **SAVE-010** Before a production point loads its own savegame data (its stock), the saved boosts of its lines are
  set, so the storage is already big and boosted stock is not cut back to the normal capacity.
- **SAVE-011** The file is read only on the server, only when it exists, and only once until the mission has
  started. Entries without a `placeable` or `production` attribute are skipped; an entry without a multiplier
  means 1x; an entry with a multiplier that isn't 1, 2, 5 or 10 leaves the line at 1x.
- **SAVE-012** Entries whose placeable or line no longer exists are skipped without an error; the others still load.
- **SAVE-013** Lines that are not in the file start at 1x.
- **SAVE-020** When the mission starts, every saved entry is set again on its line (found by placeable unique id and
  line id), the file's contents are forgotten, and the log says `loaded <n> boosted line(s) from the savegame (<m>
  no longer found)`, where m counts the entries whose placeable or line no longer exists. Nothing is logged when the
  file had no entries.
- **SAVE-021** An entry whose line exists but whose multiplier isn't 1, 2, 5 or 10 is not counted as no longer
  found (SAVE-020): the line stays at 1x (SAVE-011) and the log line then ends with `, <k> with a multiplier that
  isn't 1, 2, 5 or 10)` instead of `)`, where k counts those entries.
