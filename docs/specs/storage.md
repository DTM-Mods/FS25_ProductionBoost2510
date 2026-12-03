# Production storage (STORAGE)
All lines of a production point share one storage for incoming and outgoing goods. Its capacities grow with the
boost; with several lines it follows the highest boost set on any of them.

## Capacity
- **STORAGE-001** Whenever a line's boost is set, its production point's storage capacity (`capacity`) and every
  capacity per fill type (`capacities`) become their original value times the highest multiplier of the point's
  lines (one line at 5x and the rest at 1x gives 5x storage).
- **STORAGE-002** When the highest multiplier drops, the capacities drop with it, down to the originals at 1x.
- **STORAGE-003** A storage that was never boosted is not touched while all its lines are at 1x.
- **STORAGE-004** If something else changed a capacity since the last boost (it differs from the remembered original
  times the storage's multiplier by more than a millionth; below 1, by more than 0.000001, as in BOOST-013), the
  current value divided by that multiplier becomes the new original. This holds for the total capacity and for each
  fill type's capacity.
- **STORAGE-005** Lowering the boost never removes stock: fill levels above the new capacity stay as they are.
- **STORAGE-006** A production point without a storage, or whose storage capacity is not a number, is left alone
  without an error.
