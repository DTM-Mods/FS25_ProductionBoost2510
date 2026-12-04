# Production line boost (BOOST)
Every production line (a product of a production point) has its own boost: 1x, 2x, 5x or 10x. The boost multiplies
the line's cycles and running costs; the recipe per cycle stays the same, so materials used and product made per
month go up by the same factor.

## Multipliers
- **BOOST-001** The multipliers are 1, 2, 5 and 10, in that order. Any other value (3, 0, 1.5, nil) is refused:
  nothing on the line changes and the change counts as not made.
- **BOOST-002** A line that was never set is at 1x; asking the multiplier of no line (nil) also gives 1.
- **BOOST-003** Setting a boost on no line (nil) is refused and changes nothing.

## What the boost multiplies
- **BOOST-010** The boost sets six values of the line to their original value times the multiplier:
  `cyclesPerMinute`, `cyclesPerHour`, `cyclesPerMonth`, `costsPerActiveMinute`, `costsPerActiveHour` and
  `costsPerActiveMonth`. Every other value of the line (the recipe: inputs and outputs per cycle, its name and id)
  stays as it is.
- **BOOST-011** The original values are remembered the first time a boost is set, and every later boost starts
  from them: 2x then 5x gives 5 times the original (not 10 times), and going back to 1x gives the original values
  back.
- **BOOST-012** One of the six values that is missing or not a number is left alone; the others are still boosted.
- ~~**BOOST-013**~~ Retired in 1.1.0.4, replaced by BOOST-015: a changed value divided by the current multiplier
  became the new original, while the 2-second check (BOOST-020) takes the value itself, so the two disagreed on a
  value another mod wrote.
- **BOOST-014** The patch notes' example holds: a line with 24 cycles and $120 costs a month runs 240 cycles for
  $1,200 a month at 10x.
- **BOOST-015** If something else changed one of the six values since the last boost (it differs from the remembered
  original times the current multiplier by more than a millionth of the value; for values below 1, such as the cycles
  and costs per minute, by more than 0.000001), the current value itself becomes the line's new 1x original before
  the new boost is set: other mods (such as Factory Profit Calculator) write their own unboosted values. This is the
  same rule as the 2-second check (BOOST-020). A difference within that tolerance keeps the remembered original.
  Example: a line of 24 cycles a month at 2x (48) that another mod sets back to 24 runs 240 cycles when set to 10x.

## Other mods writing over a boosted line
- **BOOST-020** Every 2,000 ms of update time the mod checks every line that is not at 1x: a value of the six that is
  no longer its original times the multiplier (more than a millionth off; below 1, more than 0.000001 off, as in
  BOOST-015) is taken as the line's new 1x original, and the boost is put back on top of it (value = new original
  times the multiplier). This puts the boost back within 2 seconds when another mod (such as Factory Profit
  Calculator) sets a line's speed.
- **BOOST-021** The check runs only once 2,000 ms have added up since the last check, and then starts counting
  from zero again.
- ~~**BOOST-022**~~ Retired in 1.1.0.4, replaced by BOOST-024 and STORAGE-008: the check now puts the storage's
  boost back too.
- **BOOST-023** The list of boosted lines does not keep a line alive: a production that is removed from the game
  drops out of it.
- **BOOST-024** Lines at 1x are not checked: a line set back to 1x keeps whatever another mod writes on it. A value
  that is not a number, or one without a remembered original, is skipped by the check. The storage of the checked
  lines is checked as well (see STORAGE-008).
