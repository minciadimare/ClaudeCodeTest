# Fief placement sketch — saved state (temporary)

Working snapshot of the nobility placement on Edric's kingdom. Not canon: the bible is the source of truth.

- `fiefs-current.jpg` — current layout: 10 margraviates, 24 marquisates (Q20 is now palatinate H),
  archduchies AD/AD2, duchies D1–D5, 6 palatinates (island, C1, M, L, N, H at ~10,000 km² each),
  royal demesne round the capital, crown grants strip, 115 crown counties (c1–c115), 20 reserve blocks.
- `fiefs-test-absorbed.jpg` — TEST ONLY: crown keeps only the demesne, the grants strip, the 6
  palatinates and counties c73, c90, c91, c92, c93, c102, c112, c113; every other crown county and all
  reserve blocks are absorbed by neighbouring great lords (margraves' size weighted x4).
  Result (dry land): crown 8.93%, archdukes 7.15%, dukes 18.47%, margraves 22.57%, marquesses 42.88%.
- `fief-sketch-state.tar.gz` — scripts and inputs to regenerate both maps.

Restore: extract into a scratch folder, set `S` in `marches.py` to that folder's `scratchpad` path,
then `python3 dots.py` (current layout) and `python3 absorb2.py 4 && python3 rend_ab.py` (test).

## Layout 2 (current)
Renamed by the author: E4 → **E1**, Q24 → **M17**, Q25 → **M18** (older files keep the old codes).
- `fiefs-layout2.jpg` — island archduchy, island marquisates M17/M18 (Q24/Q25 in older files), 5 palatinates, 7 border margraviates (~25%),
  3 duchies (E, N, C), crown lands round the capital (moved to the bay's north shore) with 6 crown
  counties CC1–CC6, palatinates PC1–PC5, and 16 mainland marquisates M1–M16 (all numbered north to
  south, west to east).
  No land is left unassigned.
- `fiefs2.py` — builds it (needs `dots.py` and inputs from the tarball; the region-map base image
  must be re-rendered from `kid-vec3.json`, which has the capital moved).

## Counties under the great lords
- `counties-layout.jpg` — 188 counties (pale cells, tagged **C1–C188**, numbered north to south and west
  to east across the whole kingdom) inside the great fiefs; the lord's own land (with
  the baronies still to draw and the baronet/knight land) is the darker colour.
- `counties.py` — builds it from `fiefs2.npz` (run after `fiefs2.py`); `counties.npz` holds the result
  (`CTY` county number per pixel; `info` rows: id, number within the fief, km², target km², border pixels).
- Method: each fief is tiled into county-sized cells; counties take the cells farthest from the lord's
  seat (border lords: farthest from the active border), then regrow to their target size, each in its own
  metric for shape variety (about 55% ordinary, 25% stretched 2–4× along a random direction, 20% lobed and
  irregular, following their own coarse noise); slivers and
  islets too small for a whole county are skipped. Border lords may put 1 county on the active border
  (2 for S2, S3, E1, Duke E) and keep most of the border themselves (85–96% as drawn).
- Duchy counties are drawn 12% larger and all other counties 2.9% smaller (same total county land);
  counties keep their places and their numbers (`county_numbers.json` fixes C1–C188). A county shut in
  by its neighbours gets a head start and the growth is redone, so none ends up more than 5% short.

## Baronies under the great lords
- `baronies-layout.jpg` — counties (pale) and 615 baronies (mid tint) inside the great fiefs;
  `baronies-tags.jpg` (2x) carries the tags C1–C188 and B1–B615 (baronies numbered north to south,
  west to east). `baronies.npz`: `BAR` barony number per pixel; `info` rows: number, number within the
  fief, km², pixels on the active border; `names` the great lord; `kinds` slice/main.
- `baronies.py` — run after `counties.py`. Slices of a lord's own land cut off from the rest by its
  counties are filled entirely with baronies (one per ~400 km²); the rest of each lord's quota is taken
  from barony-sized cells of the lord's main land, in loose clusters of 1–4 (mostly 2–4; cluster starts
  spread by farthest-point picks with jitter, then grown into neighbouring cells), kept 15 px (30 km) from the seat
  and, for border lords, 10 px (20 km) clear of the active border.
- Barony numbers are fixed by `barony_numbers.json` (great lord | number within the fief → B number), so a
  redraw keeps B1–B615 where they are.

## Atlas map (final)
- `build_fief_map.py` — builds the Atlas Desk map "Edric's kingdom – fiefs" (id `mmy0wd3ryo6up`): the kingdom
  region map's land, paint and objects (link ids stripped) plus one filled shape per great fief, crown land,
  crown county, palatinate, county and barony, their tags and a Legend note. Run from the scratch folder that
  holds `counties.py`, `counties.npz`, `baronies.npz` and `fiefs2.npz`; it writes `fief-vec.json` and `fief-link.json`.
  Render: `docs/maps/edric-kingdom-fiefs.jpg`.
