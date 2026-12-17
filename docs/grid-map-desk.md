# Grid Map Desk: walkable tile maps (guide for agents)

Grid Map Desk (artifact `47f4544f-03fc-4c65-9de2-3b1b32479968`,
https://claude.ai/artifact/9tLwTSj6mUPuMk5SfGRyDZ) holds the tile-by-tile maps the player
walks around in, and the grids for great battles. The user edits them on iPad and Mac. Agents
read and write the same data with the `claude-artifacts` MCP tools: `db_list`, `db_get`,
`db_write`, `db_write_files`.

The territory these maps come from lives in Atlas Desk (see `docs/atlas-desk-cloud.md`).

## Data layout

| Path | What |
|---|---|
| `maps/<id>` | one document per map, all plain JSON (below) |
| `tilesets/<id>` | uploaded tilesets: `{id, name, asset, tile, solid:[indices], names:{index:name}}` |
| `meta/catalog` | built-in tiles (`ref`, `name`, `solid`, `layer`), object types with default props, map kinds, zone kinds. Written by the app. |

## `maps/<id>`

Every grid is an array of `h` strings of `w` characters, one character per tile, row 0 at the top.
A space means empty.

```jsonc
{
  "id": "g...",              // equals the document id; new ids: "g" + base36 time + 4 random chars
  "name": "Greenvale",
  "kind": "field" | "town" | "interior" | "dungeon" | "battle" | "world",
  "w": 40, "h": 30,          // in tiles, 4 to 256
  "tile": 32,                // tile size in pixels: 16, 24, 32, 48 or 64
  "savedAt": 1797543000000,  // ms. ALWAYS raise it when you write
  "by": "agent",             // "app" when the editor saved it

  "legend": {"g": "proto:grass", "w": "proto:water", "t": "proto:tree"},
                              // character -> tile ref "<tileset>:<key>". Built-in refs are in meta/catalog;
                              // uploaded tilesets use "<tilesetId>:<index>"
  "ground":   ["gggwww", ...],  // floor, water, walls, roofs
  "detail":   ["  t   ", ...],  // trees, props: drawn over ground, transparent tiles
  "overhead": ["      ", ...],  // drawn above the player (canopies, roof edges, arches)

  "collision": ["  #  .", ...], // " " from tiles (a tile marked solid blocks), "#" blocked, "." walkable even over a solid tile

  "zoneDefs": {"a": {"name": "Tall grass", "kind": "encounter", "color": "#e74c3c",
                     "rate": 8, "table": [{"enemy": "2 slimes", "weight": 3}], "notes": ""}},
  "zones":    ["  aa  ", ...],  // zone characters (a–z, 0–9) from zoneDefs; " " none
              // kinds: encounter (random battles; rate = % per step, "" = map default),
              //        deploy-ally / deploy-enemy (great-battle starting tiles), trigger, area

  "objects": [{"id": "o1", "type": "npc", "x": 5, "y": 12, "w": 1, "h": 1, "name": "Old Bram",
               "props": {"dialogue": "...", "sprite": "", "move": "still"}}],
              // types: spawn, npc, exit, chest, sign, event, enemy, save, unit. Props are strings.
              // exit: props.to = target map id, tx/ty = arrival tile, dir = facing
              // unit (great battles): team ally|enemy|neutral, class, level, ai

  "props": {"music": "", "notes": "", "encounterRate": 6},
  "atlas": {"map": "<Atlas Desk map id or name>"},
  "ref": {"asset": "<asset id>", "x": 0, "y": 0, "w": 40, "h": 30, "sx": 0, "sy": 0, "sw": 0, "sh": 0,
          "opacity": 0.5, "show": true, "top": false} | null
              // reference image to trace, covering tiles x,y,w,h; sx..sh crop the source image (0 = whole)
}
```

Keep legend characters to one UTF-16 unit (no emoji). Prefer readable letters (g grass, w water…).
Don't use `#` or `.` as tile characters: they mean blocked and walkable in `collision`, which
would confuse readers. A document must stay under 250 KB, which holds about 200×200 tiles.

## Workflow

1. `db_list` `maps` to see what exists. `db_get` `meta/catalog` for tile refs and object props.
2. Write the map as JSON in a local file and send it with `db_write_files` (op `set`; pass
   `ifVersion` from your last read when the map exists). Raise `savedAt`, set `by: "agent"`.
3. The open editor reloads it live. If the user has unsaved edits, they get a choice between
   their version and yours, so tell them what you changed.
4. To link two maps, give each an `exit` object whose `props.to` is the other map's id.

### Tracing an Atlas Desk region

To trace an Atlas Desk region, copy its `preview` asset from Atlas Desk
(`fab23240-4203-437a-8da5-f6576a1032d1`) into this artifact with `copy_asset`. Then set `ref.asset`
to the new id and use `sx, sy, sw, sh` to crop the part of the map this tile map covers.
