# Multiplayer (MP)
Only the farm manager of the farm that owns a production can change its boost. The server applies every change
and sends it to all players; a player who joins gets the boosts with the production's own data.

## Who may change the boost
- **MP-001** In single player (no multiplayer mission info, or not a multiplayer game) the player can always change
  the boost.
- **MP-002** In multiplayer the local player can change it only when the production belongs to the farm the player
  is in and the player is that farm's manager.
- **MP-003** No farm (nil), the spectator farm, no user id, a farm that doesn't exist, no production point or no
  mission all mean: no change allowed. This holds both for the local player (MP-002) and for a change a client sends
  to the server (MP-013): the server's check refuses it without an error.

## A change
- **MP-010** A click on the server (single player or host) sets the boost right away and, when the change is made
  (a known line and a multiplier of 1, 2, 5 or 10, even the one the line already has), sends `ProductionBoostEvent`
  with the production point, the line id and the multiplier to every client. A click by a player who may not change
  the boost does nothing and sends nothing.
- **MP-011** A click on a client sets nothing locally: it sends the event to the server.
- **MP-012** The event is written as: the production point (node object), the line id (string), the multiplier
  (UInt8); it is read in the same order.
- **MP-013** On the server, an event from a client is accepted only when that player (looked up by the connection)
  is the manager of the farm that owns the production (always in single player); an unknown player is refused. A
  refused change changes nothing, sends nothing and logs `refused a change from a player who is not the farm
  manager`.
- **MP-014** An accepted change is set on the server and sent to every client, only when it was made: an unknown
  line id or a multiplier that isn't 1, 2, 5 or 10 sends nothing.
- **MP-015** On a client, an event from the server is set without a permission check.
- **MP-016** An event whose production point is unknown (nil) is ignored.
- **MP-017** In multiplayer the server accepts a change from a client only while that player is in the farm that
  owns the production (`g_farmManager:getFarmByUserId`): a farm manager who switched to another farm, or a player
  in no farm, is refused like in MP-013, even when the owning farm still lists the player as its manager.

## Joining players
- **MP-020** With a production point's own data the server writes, to a joining client, the number of its lines not
  at 1x (UInt16), then per line its id (string) and multiplier (UInt8). Lines at 1x and lines without an id are not
  sent.
- **MP-021** The joining client reads them and sets each line's boost (and so the storage, see STORAGE-001); a line
  id it doesn't know is skipped and the lines after it still arrive.
- **MP-022** Nothing is written or read in the other direction (a client writing to the server, the server reading
  from a client).
