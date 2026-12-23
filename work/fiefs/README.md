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
