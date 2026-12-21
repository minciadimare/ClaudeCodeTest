# Atlas Desk: cloud maps (guide for agents)

Atlas Desk (artifact `fab23240-4203-437a-8da5-f6576a1032d1`,
https://claude.ai/artifact/XxWRDH7yBpoTBQtgzrhLJU) is the territorial map editor for
the game. Every saved map is kept in the artifact's database, so the user (iPad and
Mac) and agents work on the same maps.

Agents use the `claude-artifacts` MCP tools: `db_list`, `db_get`, `db_write`,
`db_write_files`, `list_assets`, `read_asset`, `upload_asset`, `delete_asset`.

## Data layout

| Path | What |
|---|---|
| `maps/<id>` | one document per map (below) |
| `meta/catalog` | `stamps`: every stamp kind as `[kind, name]`; `fonts`: text fonts; `land`: land codes. Written by the app. |

### `maps/<id>`

```jsonc
{
  "id": "m...",            // must equal the document id
  "name": "Kingdom of X",
  "savedAt": 1797537000000, // ms since epoch. The newer savedAt wins: ALWAYS raise it when you change a map
  "w": 2400, "h": 1600,     // sheet size in pixels
  "scale": {"v": 10, "u": "km"},   // one grid square (50 px) = v u
  "wrap": false,            // whole-world map whose left and right edges meet
  "link": null,             // region maps: {"parent": "<id>", "z": zoom, "x0","y0","bw","bh": box on the parent, ...}
  "thumb": "data:image/jpeg;base64,...", // small picture for the Maps list ("" is fine)
  "by": "app" | "agent",
  "land":  "<asset id>",    // PNG, 8-bit grey, w x h: 0 sea, 1 land, 2 inland water
  "paint": "<asset id>",    // PNG, 8-bit RGBA, w x h: brush paint over the land
  "vec":   "<asset id>",    // JSON {stamps, lines, shapes, texts, notes}
  "preview": "<asset id>" | null, // JPEG of the whole map as drawn (look at this to see the map)
  "previewAt": 0,           // savedAt the preview was drawn for
  "landHash", "paintHash", "vecHash": "...", // the app's change detection; omit or set to "" when you write
  "deleted": true           // only on a deleted map (a tombstone)
}
```

A missing `land`, `paint` or `vec` reads as all sea, no paint, nothing placed.

Land code 2 (inland water) is drawn like land. It only looks like water where the `paint`
layer covers it with a water colour (for example RGBA `90,150,200,255`). Lakes therefore need
code 2 in `land` and water paint over the same pixels.

### `vec` contents (sheet pixel coordinates, origin top left)

- `stamps`: `{kind, x, y, size, rot, flipH, flipV, layer}` plus optional `tone`, `sy`. `kind`
  comes from `meta/catalog`. `size` is the stamp's width in sheet pixels, `rot` degrees.
- `texts`: `{text, x, y, font, bold, size, rot, layer, flipH, flipV, col, out:{on,col,a,w},
  shadow:{on,dist,soft,dark}, curve, spacing, lineH, align, opacity, blend, blur}`. `size` × 3 =
  font px. Copy an existing text's style when you can.
- `notes`: `{x, y, title, html}`. Lore notes pinned on the map. Allowed HTML: h1-h3, p, b, i, u, ul, ol, li, a, br.
- `lines`, `shapes`: roads, rivers, borders and areas. Their style fields are many. Copy them from
  a map the user drew rather than inventing them.

## Reading a map

1. `db_list` collection `maps` (skip `deleted`).
2. `read_asset` the `preview` to see it, and the `vec` JSON for the places.
3. For the raster, `read_asset` `land` / `paint` and decode with `tools/atlas_map.py`.

## Creating or editing a map

1. Build the files locally (`tools/atlas_map.py` makes blank maps, fills land polygons and
   draws a rough preview to check your work).
2. `upload_asset` the land PNG, paint PNG and vec JSON. Note each `opaque_id`.
3. Write the document with `db_write` (`set`; give `ifVersion` from your last read when it exists).
   Use a new id like `m<base36 time><4 random chars>` for a new map. Set `by: "agent"`,
   `savedAt` to now (ms), `preview: null`, `previewAt: 0`.
4. Delete the assets your write replaced (`delete_asset`), and only those.
5. The open app picks the change up live. The first time the user opens the map, the app draws
   the `preview` and `thumb`.

Rules:
- Never edit a map without raising `savedAt`, or the app ignores the change.
- If the user has unsaved changes on that map, their next save asks which version to keep. So
  tell the user what you changed.
- To delete a map, set the document to `{id, name, deleted: true, savedAt: now}` and delete its assets.
- Region maps: copy `link` from an existing region map and change it. The parent's region box
  is in parent sheet pixels.

## Checking a map before uploading

`node tools/atlas_render.js DIR OUT` loads `atlas-desk/index.html` (keep it in sync with the live
artifact) in headless Chromium with a mocked database, opens the map in `DIR`, and saves the app's
own full-map preview as `OUT-preview.jpg`. Use it to see stamps as the app draws them; a quick
PIL preview cannot.
