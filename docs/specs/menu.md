# Production Chains menu (MENU)
"PRODUCTION LINE BOOST %" and four check boxes, drawn in the Production Chains menu above the line's "RECIPE: ..."
heading. The menu's own layout can't be read, so the block is placed relative to that heading, in multiples of
its text size.

## Drawing
- **MENU-001** With a product line selected, the menu shows the heading `PRODUCTION LINE BOOST %` (l10n `pb_heading`)
  and four boxes labeled `1x`, `2x`, `5x` and `10x`, left to right.
- **MENU-002** The block is anchored to the recipe heading: the first visible text element with a text size (searching
  the menu's elements depth first) whose text has a colon and ends with the line's name in any case, and is longer
  than the name. A line without a name gets no block.
- **MENU-003** Without a recipe heading nothing is drawn, and the log says `could not find the recipe heading for
  '<name>'; boost boxes not shown` once per opening of the menu.
- **MENU-004** Sizes and places, with T the recipe heading's text size: the heading text is 1.1 T high, bold and
  centered, 5.1 T above the recipe heading's middle; the boxes are 1.48 T high (as wide as high on screen) with
  their middle 2.7 T above it; the labels are 1.33 T high, bold, left aligned, 0.52 T right of their box; the
  groups are 2.2 T apart; the block's middle is 18.4 T right of the recipe heading's left edge, and its left edge
  never left of the visible area.
- **MENU-005** The block is drawn only when it fits vertically into the visible part of the panel (the area every
  clipping parent leaves): not when the boxes reach below it or the heading (half its text size above its middle)
  above it. Only the left edge is checked sideways (MENU-004): a block reaching past the right edge is still drawn.
- **MENU-006** Nothing is drawn when the menu has no selected-line lookup or product list, or no line with an id
  and a production point is selected.
- **MENU-007** The line's current multiplier has a filled green box (0.65, 0.78, 0.18) with a dark check mark
  (0.08) made of small squares; the other boxes have a green border, 0.12 T wide, around dark gray (0.27). The
  heading and labels are white (0.92).
- **MENU-008** A player who may not change the boost (MP-002) sees the boxes grayed out: dim green borders
  (0.40, 0.45, 0.25) and gray labels (0.55).
- **MENU-009** After drawing, the text settings are put back: not bold, white (1, 1, 1, 1), left aligned, baseline.
- **MENU-010** The block's look and its place in the panel at different screen sizes and UI scales. [manual]

## Clicks
- **MENU-020** A left click (button down, not used by anything else, menu visible) on a box or its label (the box
  height, from the box's left edge to the end of its label) asks for that multiplier on the selected line
  (MP-010, MP-011) and is used up: the menu doesn't get it. A click on the multiplier the line already has, or on
  a line the production point no longer has, is used up too but asks for nothing.
- **MENU-021** Every other click goes to the menu's own handler unchanged, and so do all clicks of a player who may
  not change the boost: the boxes have no click areas then. The click areas are those of the last drawing.

## Refresh
- **MENU-030** After a boost change, if the menu is visible and shows that production point (or no point is
  selected), the menu's own "product selected" handler runs again for the selected product, so the cycles and costs
  per month show the new numbers, and the details list keeps its scroll position.
- **MENU-031** No refresh happens when the menu is not open or not visible, shows another production point, has no
  product list, no product selected or no "product selected" handler, or when the change was refused (an unknown line
  or a multiplier that isn't 1, 2, 5 or 10).
