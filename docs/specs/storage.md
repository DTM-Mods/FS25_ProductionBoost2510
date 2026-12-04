# Production storage (STORAGE)
All lines of a production point share one storage for incoming and outgoing goods. Its capacities grow with the
boost; with several lines it follows the highest boost set on any of them.

## Capacity
- **STORAGE-001** Whenever a line's boost is set, its production point's storage capacity (`capacity`) and every
  capacity per fill type (`capacities`) become their original value times the highest multiplier of the point's
  lines (one line at 5x and the rest at 1x gives 5x storage).
- **STORAGE-002** When the highest multiplier drops, the capacities drop with it, down to the originals at 1x.
- **STORAGE-003** A storage that was never boosted is not touched while all its lines are at 1x.
- ~~**STORAGE-004**~~ Retired in 1.1.0.4, replaced by STORAGE-007: a changed capacity divided by the storage's
  multiplier became the new original, while other mods write their own unboosted capacities.
- **STORAGE-005** Lowering the boost never removes stock: fill levels above the new capacity stay as they are.
- **STORAGE-006** A production point without a storage, or whose storage capacity is not a number, is left alone
  without an error.
- **STORAGE-007** If something else changed a capacity since the last boost (it differs from the remembered original
  times the storage's multiplier by more than a millionth; below 1, by more than 0.000001, as in BOOST-015), the
  current value itself becomes the new 1x original, and the boost is put on top of it. This holds for the total
  capacity and for each fill type's capacity; a capacity within the tolerance keeps its remembered original.

## The 2-second check
- **STORAGE-008** The 2-second check (BOOST-020) also checks the storage of every production point that has a line
  not at 1x, once per point and check: a capacity another mod wrote over the boosted one becomes the new 1x original
  under the rule of STORAGE-007, and the capacity is set back to that original times the highest multiplier of the
  point's lines. Capacities that are still as the mod set them stay unchanged.
