"""Totals restricted to the regression subnet (Section 4.8 and Supplementary Sections S7.4 and S8.4).

The flow weights of the article divide each declared export value by the source's world total in the chapter and
year (equation (7)); the input files carry that total through the REST row. The weights of equation (8) divide by
the source's exports to the eighteen member states of R alone. The script
  - compares the within-corridor variation of the two weights (deviation from the corridor mean over 2016-2025),
    by chapter and over all chapters;
  - estimates the 306 models of equation (10) with the weights of equation (8) on both sides, with the attribute
    edge values, the corridor effect and the corridor-clustered standard errors of estimation.do, and tests the
    coefficient of the regressor chapter by MRQAP with the permutations of mrqap.py (same generator and seed);
  - recomputes with 100,000 permutations every test whose exact 95 per cent Monte Carlo interval from 10,000 draws
    contains 0.05, as mrqap_precision.py does;
  - computes the positions of layer_positions.py from the significant coefficients of both constructions.
The unrestricted computation must reproduce the coefficients and the MRQAP p values of
../5_estimation/results/mrqap.csv; the script stops otherwise.

Reads ../3_inputs/networks/, ../5_estimation/results/unit_roots.csv and ../5_estimation/results/mrqap.csv (steps 3,
5 and 6 of the README, run first). Writes boundary_comparison.txt, boundary_comparison_chapters.csv and
boundary_comparison_models.csv. Requires numpy and scipy; about two minutes."""
import csv, itertools, math, os
import numpy as np
from scipy import stats
from scipy.cluster.hierarchy import fcluster, linkage
from scipy.spatial.distance import squareform

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
NET = os.path.join(ROOT, "3_inputs", "networks"); RES = os.path.join(ROOT, "5_estimation", "results")
R = "BE BG DE DK EE ES FR GR HR HU IT LT LV PL PT RO SE SI".split()
HS = "41 42 43 50 51 52 53 54 56 57 58 59 60 61 62 63 64 65".split()
FIN = {"42", "57", "61", "62", "63", "64", "65"}           # finished goods
Y = list(range(2016, 2026)); T = len(Y)
ALPHA, NPERM, NLONG, SEED, BLOCK = 0.05, 10000, 100000, 20260927, 1000
E = [(i, j) for i in R for j in R if i != j]; G = len(E); N = G * T
pos = {c: n for n, c in enumerate(R)}

# ------------------------------------------------------------------ the two weights
WX, WR, factor, share = {}, {}, {}, {}                    # exact (equation (7)) and restricted (equation (8))
for k in HS:
    tot, obs, v, rest = {}, {}, {}, {}
    for r in csv.DictReader(open(os.path.join(NET, f"export_{k}.csv"), encoding="utf-8")):
        t, i, j, a = int(r["year"]), r["source"], r["target"], float(r["source_value"])
        tot[(i, t)] = tot.get((i, t), 0.0) + a
        if j == "REST": rest[(i, t)] = a
        else: v[(i, j, t)] = a; obs[(i, t)] = obs.get((i, t), 0.0) + a
    WX[k] = np.array([[v[(i, j, t)] / tot[(i, t)] if tot[(i, t)] > 0 else 0.0 for t in Y] for i, j in E])
    WR[k] = np.array([[v[(i, j, t)] / obs[(i, t)] if obs.get((i, t), 0.0) > 0 else 0.0 for t in Y] for i, j in E])
    for i in R:
        for t in Y:
            if tot[(i, t)] > 0: share[(k, i, t)] = rest[(i, t)] / tot[(i, t)]
            if obs.get((i, t), 0.0) > 0: factor[(k, i, t)] = tot[(i, t)] / obs[(i, t)]
assert all(x >= 0 for x in share.values())

out = []
say = lambda s="": out.append(s)
say("Totals restricted to the regression subnet: flow weights with the source's world total (equation (7)) and with")
say("the source's exports to the eighteen member states of R alone (equation (8)); 18 chapters, 306 corridors, 2016-2025.")
say()
ranges, nodef = [], []
for k in HS:
    for i in R:
        f = [factor.get((k, i, t)) for t in Y]
        if None in f: nodef.append((k, i, [t for t in Y if (k, i, t) not in factor]))
        g = [x for x in f if x is not None]
        ranges.append(max(g) / min(g))
say(f"Share of a source's world exports outside R: median {100 * np.median(list(share.values())):.1f} per cent over "
    f"{len(share)} source-chapter-years. Factor 1/(1 - share): median {np.median(list(factor.values())):.2f}; largest over "
    f"smallest factor of a source-chapter series, median {np.median(ranges):.2f}, above 3 in {sum(x > 3 for x in ranges)} of {len(ranges)} series.")
for k, i, ts in nodef:
    say(f"  no exports to R: chapter {k}, source {i}, {', '.join(map(str, ts))} (restricted weights zero, factor not defined)")

# ------------------------------------------------------------------ within-corridor variation
dev = lambda M: M - M.mean(axis=1, keepdims=True)
rows, AF, AO = [], [], []
for k in HS:
    f, o = dev(WX[k]), dev(WR[k]); keep = WX[k].sum(axis=1) > 0
    ff, oo = f[keep].ravel(), o[keep].ravel(); nz = np.abs(ff) > 0
    cc = [np.corrcoef(f[g], o[g])[0, 1] for g in np.where(keep)[0] if f[g].std() > 0 and o[g].std() > 0]
    med = float(np.median([factor[(k, i, t)] for i in R for t in Y if (k, i, t) in factor]))
    rows.append([k, med, float(np.corrcoef(ff, oo)[0, 1]), float(np.mean(np.sign(ff[nz]) != np.sign(oo[nz]))),
                 int(sum(c < 0.5 for c in cc)), int(sum(c < 0 for c in cc)), len(cc)])
    AF.append(ff); AO.append(oo)
AF, AO = np.concatenate(AF), np.concatenate(AO); nz = np.abs(AF) > 0
pooled = float(np.corrcoef(AF, AO)[0, 1]); opp = float(np.mean(np.sign(AF[nz]) != np.sign(AO[nz])))
with open(os.path.join(HERE, "boundary_comparison_chapters.csv"), "w", newline="", encoding="utf-8") as fh:
    w = csv.writer(fh); w.writerow(["hs", "median_factor", "corr_within", "share_other_side_of_mean", "corridors_corr_below_0.5",
                                    "corridors_corr_negative", "corridors"])
    for r_ in rows: w.writerow([r_[0]] + [repr(x) if isinstance(x, float) else x for x in r_[1:]])
say()
say("Within-corridor variation (deviation of a weight from its corridor mean over the ten years), equation (8) against equation (7):")
say(f"  correlation over all chapters {pooled:.3f}; by chapter from {min(r_[2] for r_ in rows):.3f} (chapter "
    f"{min(rows, key=lambda r_: r_[2])[0]}) to {max(r_[2] for r_ in rows):.3f} (chapter {max(rows, key=lambda r_: r_[2])[0]})")
say(f"  corridor-years with a deviation where the two weights lie on opposite sides of the corridor mean: {100 * opp:.1f} per cent")
say(f"  corridor series with a correlation below 0.5: {sum(r_[4] for r_ in rows)} of {sum(r_[6] for r_ in rows)}; negative: {sum(r_[5] for r_ in rows)}")

# ------------------------------------------------------------------ the 306 models (estimation.do, mrqap.py, mrqap_precision.py)
ur = {r["variable"]: float(r["p_fisher_pp"]) for r in csv.DictReader(open(os.path.join(RES, "unit_roots.csv"), encoding="utf-8"))}


def attribute(name, change):
    a = {}
    for r in csv.DictReader(open(os.path.join(NET, f"attr_{name}.csv"), encoding="utf-8")):
        a[(r["source"], r["target"], int(r["year"]))] = math.log(float(r["target_value"]) / float(r["source_value"]))
    return np.array([[a[(i, j, t)] - (a[(i, j, t - 1)] if change else 0.0) for t in Y] for i, j in E])


within = lambda M: (M - M.mean(axis=1, keepdims=True)).ravel()
C = np.column_stack([within(attribute(a, ur[f"attr_{a}"] >= ALPHA)) for a in ("prod", "fin", "elec")])
K = 1 + C.shape[1]; CF = (N - 1) / (N - K - 1) * G / (G - 1)
Cp = np.linalg.pinv(C)
partial = lambda v: v - (v @ Cp.T) @ C.T                  # attribute edge values partialled out (Frisch-Waugh-Lovell)


def tstat(X, y):
    """coefficient and corridor-clustered t of x in the regression of y on x, for each row x of X (both partialled)"""
    X3 = X.reshape(-1, G, T); Bg = (X3 ** 2).sum(axis=2); ssx = Bg.sum(axis=1)
    Ag = (X3 * y.reshape(G, T)).sum(axis=2); beta = Ag.sum(axis=1) / ssx
    S = (Ag - beta[:, None] * Bg) / ssx[:, None]
    return beta, beta / np.sqrt(CF * (S ** 2).sum(axis=1))


interval = lambda k, m: (float(stats.beta.ppf(0.025, k, m - k + 1)) if k > 0 else 0.0, float(stats.beta.ppf(0.975, k + 1, m - k)) if k < m else 1.0)
rng = np.random.default_rng(SEED)
perm = np.array([rng.permutation(len(R)) for _ in range(NLONG)])       # the first NPERM draws are those of mrqap.py
src = np.array([pos[i] for i, _ in E]); dst = np.array([pos[j] for _, j in E])
lookup = np.full((len(R), len(R)), -1, dtype=np.int32); lookup[src, dst] = np.arange(G)
maps = lookup[perm[:, src], perm[:, dst]]
MODELS = [(a, b) for b in HS for a in HS if a != b]


def screen(Wd):
    """coefficient, MRQAP p from 10,000 draws and reported MRQAP p (100,000 draws where the Monte Carlo interval of the
    first contains 0.05) of every model; number of tests recomputed"""
    Wp = {k: partial(within(Wd[k])) for k in HS}; res = {}; near = 0
    for b in HS:
        ys = [a for a in HS if a != b]; EX = Wp[b].reshape(G, T)
        obs = {a: tstat(Wp[b][None, :], Wp[a]) for a in ys}
        hits = dict.fromkeys(ys, 0)

        def count(c0, which):
            X3 = partial(EX[maps[c0:c0 + BLOCK]].reshape(-1, N)).reshape(-1, G, T); Bg = (X3 ** 2).sum(axis=2); ssx = Bg.sum(axis=1)
            for a in which:
                Ag = np.einsum("qgt,gt->qg", X3, Wp[a].reshape(G, T)); beta = Ag.sum(axis=1) / ssx
                S = (Ag - beta[:, None] * Bg) / ssx[:, None]
                hits[a] += int((np.abs(beta / np.sqrt(CF * (S ** 2).sum(axis=1))) >= abs(obs[a][1][0])).sum())

        for c0 in range(0, NPERM, BLOCK): count(c0, ys)
        p10 = {a: (hits[a] + 1) / (NPERM + 1) for a in ys}
        close = [a for a in ys if interval(hits[a], NPERM)[0] <= ALPHA <= interval(hits[a], NPERM)[1]]
        for c0 in range(NPERM, NLONG, BLOCK):
            if close: count(c0, close)
        near += len(close)
        for a in ys:
            res[(a, b)] = (float(obs[a][0][0]), p10[a], (hits[a] + 1) / (NLONG + 1) if a in close else p10[a])
    return res, near


exact, near_x = screen(WX)
ref = {(r["y_sector"], r["x_sector"]): r for r in csv.DictReader(open(os.path.join(RES, "mrqap.csv"), encoding="utf-8"))}
db = max(abs(exact[m][0] - float(ref[m]["b_x"])) for m in MODELS); dp = max(abs(exact[m][1] - float(ref[m]["p_mrqap"])) for m in MODELS)
assert db < 1e-9 and dp < 0.5 / (1 + NPERM), ("results/mrqap.csv is not reproduced", db, dp)
restr, near_r = screen(WR)
sx = {m for m in MODELS if exact[m][2] < ALPHA}; sr = {m for m in MODELS if restr[m][2] < ALPHA}
with open(os.path.join(HERE, "boundary_comparison_models.csv"), "w", newline="", encoding="utf-8") as fh:
    w = csv.writer(fh); w.writerow(["y_sector", "x_sector", "b_exact", "p_mrqap_exact", "b_restricted", "p_mrqap_restricted"])
    for m in MODELS: w.writerow([m[0], m[1], repr(exact[m][0]), repr(exact[m][2]), repr(restr[m][0]), repr(restr[m][2])])
rel = [abs(restr[m][0] / exact[m][0] - 1) for m in sx]
bx = np.array([exact[m][0] for m in MODELS]); br = np.array([restr[m][0] for m in MODELS])
fmt = lambda ms: " ".join(f"({a},{b})" for a, b in sorted(ms)) or "none"
say()
say(f"The 306 models of equation (10), MRQAP at 5 per cent ({NPERM} permutations, {NLONG} where the Monte Carlo interval contains 0.05; "
    f"seed {SEED}); results/mrqap.csv reproduced (largest difference of a coefficient {db:.1e}, of a p value {dp:.1e}).")
say(f"  significant with equation (7): {len(sx)}; with equation (8): {len(sr)}; with both: {len(sx & sr)}; only with (7): {len(sx - sr)}; "
    f"only with (8): {len(sr - sx)}; tests recomputed with {NLONG} permutations: {near_x} and {near_r}")
say(f"  only with equation (7), (dependent chapter, regressor chapter): {fmt(sx - sr)}")
say(f"  only with equation (8): {fmt(sr - sx)}")
say(f"  coefficients of the {len(sx)} models significant with equation (7): median relative change {100 * np.median(rel):.1f} per cent, "
    f"largest {100 * max(rel):.0f} per cent; above 10 per cent in {sum(x > 0.10 for x in rel)}, above 25 per cent in {sum(x > 0.25 for x in rel)}; "
    f"changes of sign {sum(np.sign(exact[m][0]) != np.sign(restr[m][0]) for m in sx)}")
say(f"  all 306 coefficients: correlation {np.corrcoef(bx, br)[0, 1]:.3f}, changes of sign {int((np.sign(bx) != np.sign(br)).sum())}")
say(f"  negative significant coefficients: with (7) {fmt(m for m in sx if exact[m][0] < 0)}; with (8) {fmt(m for m in sr if restr[m][0] < 0)}")

# ------------------------------------------------------------------ positions (layer_positions.py)
n = len(HS); ix = {c: i for i, c in enumerate(HS)}; OTH = [c for c in HS if c not in FIN]


def positions(sig, label):
    edge = {(b, a) for (a, b) in sig}                      # (b, a): the weight of chapter b is significant in the model of a
    before = {c: {x for (x, a) in edge if a == c} for c in HS}; after = {c: {a for (x, a) in edge if x == c} for c in HS}
    A = np.zeros((n, n), int)
    for (x, a) in edge: A[ix[x], ix[a]] = 1
    D = np.zeros((n, n))
    for i, j in itertools.combinations(range(n), 2):
        ks = [k for k in range(n) if k not in (i, j)]
        D[i, j] = D[j, i] = sum(abs(A[i, k] - A[j, k]) + abs(A[k, i] - A[k, j]) for k in ks)
    se = [f"{x}-{y}" for x, y in itertools.combinations(HS, 2) if before[x] - {y} == before[y] - {x} and after[x] - {y} == after[y] - {x}]
    stage = {frozenset(FIN), frozenset(OTH)}; same = []
    for method in ("average", "complete"):
        g = {}
        for c, l in zip(HS, fcluster(linkage(squareform(D), method=method), 2, criterion="maxclust")): g.setdefault(l, set()).add(c)
        same.append({frozenset(s) for s in g.values()} == stage)
    dens = lambda ys, xs: np.mean([A[ix[x], ix[y]] for y in ys for x in xs if x != y])
    fin = sorted(FIN, key=int)
    say(f"  {label}: structurally equivalent pairs: {', '.join(se) or 'none'}; distance of 61 and 63: {int(D[ix['61'], ix['63']])}; smallest distances: "
        + ", ".join(f"{HS[i]}-{HS[j]} {int(D[i, j])}" for d_, i, j in sorted((D[i, j], i, j) for i, j in itertools.combinations(range(n), 2))[:6]))
    say(f"      two positions equal finished goods against the other chapters, average and complete linkage: {same[0]} and {same[1]}; density of "
        f"significant coefficients: finished goods within {dens(fin, fin):.2f}, other chapters within {dens(OTH, OTH):.2f}, models of finished goods on "
        f"other chapters {dens(fin, OTH):.2f}, models of other chapters on finished goods {dens(OTH, fin):.2f}")


say()
say("Positions of the second network (layer_positions.py):")
positions(sx, "equation (7)"); positions(sr, "equation (8)")
for a, b in (("63", "61"), ("61", "63")):
    say(f"  model of chapter {a} on chapter {b}: coefficient {exact[(a, b)][0]:.3f} with equation (7), {restr[(a, b)][0]:.3f} with equation (8)")
open(os.path.join(HERE, "boundary_comparison.txt"), "w", encoding="utf-8").write("\n".join(out) + "\n")
print("\n".join(out))
