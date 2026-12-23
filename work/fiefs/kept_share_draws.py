"""Share of land each great lord keeps in hand: one lognormal draw per lord.
Mean and spread are in percentage points; 'variance' as given by the user is read as the standard deviation."""
import numpy as np
SEED = 20261223
rng = np.random.default_rng(SEED)
def draw(mean, sd, n):
    s2 = np.log(1 + (sd / mean) ** 2)          # lognormal sigma^2 from the wanted mean and sd
    mu = np.log(mean) - s2 / 2
    return rng.lognormal(mu, np.sqrt(s2), n)
LORDS = [('Archduke (island)', 60, 8), ('Duke E', 60, 8), ('Duke N', 60, 8), ('Duke C', 60, 8)] + \
        [(m, 65, 8) for m in ('S1', 'S2', 'S3', 'S4', 'E1', 'N1', 'N2')] + \
        [('M17 (northern island)', 50, 12), ('M18 (western islands)', 50, 12)] + [(f'Marquess M{i}', 50, 12) for i in range(1, 17)]
AREA = {'Archduke (island)': 151296, 'Duke E': 140000, 'Duke N': 135212, 'Duke C': 131996, 'S1': 32024, 'S2': 106936,
        'S3': 104256, 'S4': 31112, 'E1': 117188, 'N1': 70916, 'N2': 91856, 'M17 (northern island)': 20280, 'M18 (western islands)': 19180}
out = []
draws = {name: float(draw(m, sd, 1)[0]) for name, m, sd in LORDS}
draws['Duke E'], draws['Duke N'] = draws['Duke N'], draws['Duke E']   # swapped by the author
for name, m, sd in LORDS:
    k = draws[name]; out.append((name, m, sd, k))
    a = AREA.get(name)
    print(f'{name:24s} mean {m}% sd {sd}: keeps {k:5.1f}%' + (f'  = {a * k / 100:9,.0f} of {a:,} km2; grants {a * (1 - k / 100):9,.0f}' if a else ''))
for grp, key in [('archduke+dukes', ('Arch', 'Duke')), ('margraves', ('S', 'E', 'N')), ('marquesses', ('Q', 'Marq'))]:
    v = [k for n, m, sd, k in out if n.startswith(key)]
    print(f'{grp}: n={len(v)}, sample mean {np.mean(v):.1f}%, range {min(v):.1f}-{max(v):.1f}%')
