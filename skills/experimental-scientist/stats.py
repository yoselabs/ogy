#!/usr/bin/env python3
"""Small-sample statistics for experimental-scientist. Standard library only, so it runs anywhere.

Every number the skill reports comes from here (or from code shown in the report), never from memory.
Run: python3 -I stats.py <command> [args]. Each command prints its inputs, method and result.

Commands:
  ci K N                          95% intervals for one proportion: Clopper-Pearson (exact) and Wilson
  fisher A_K A_N B_K B_N          Fisher exact test, two arms of binary outcomes (two-sided and both one-sided p)
  power-fisher PA PB N [alpha]    exact power of a two-sided Fisher test at true rates PA, PB with N per arm
  power-t D N [alpha]             power of a two-sample t-test (two-sided) at standardised effect D, N per arm (simulated)
  n-for-power-t D [target]        smallest N per arm for the target power (default 0.8) at effect D (simulated)
  mcnemar B C                     exact McNemar on discordant pairs: B = A pass/B fail, C = A fail/B pass
  sign POS NEG                    exact sign test on cluster-level differences (ties dropped)
  strat FILE                      stratified permutation test for binary outcomes clustered by unit.
                                  FILE: TSV with header cluster<TAB>arm<TAB>outcome (outcome 0/1, two arms)
  agree FILE                      raw agreement, Cohen's kappa, Gwet's AC1 with bootstrap 95% intervals,
                                  prevalence and bias indices. FILE: TSV with header item<TAB>r1<TAB>r2
  agree2x2 A B C D                same from a 2x2 table: A both yes, B r1 yes r2 no, C r1 no r2 yes, D both no
  deff M ICC                      design effect 1+(M-1)*ICC and the share of nominal n it is worth
  holm P1 P2 ...                  Holm-adjusted p-values
  passk P K                       pass^k = P**K (all K runs succeed) and pass@k = 1-(1-P)**K
"""

from __future__ import annotations

import math
import pathlib
import random
import sys
from collections import Counter
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import Callable, Sequence

SEED = 20261211
Pair = tuple[str, str]


def emit(text: str) -> None:
    if text:
        sys.stdout.write(text + "\n")


def make_rng() -> random.Random:
    return random.Random(SEED)  # noqa: S311  # seeded simulation for reproducible statistics, not security


def log_comb(n: int, k: int) -> float:
    return math.lgamma(n + 1) - math.lgamma(k + 1) - math.lgamma(n - k + 1)


def binom_pmf(k: int, n: int, p: float) -> float:
    if p <= 0:
        return 1.0 if k == 0 else 0.0
    if p >= 1:
        return 1.0 if k == n else 0.0
    return math.exp(log_comb(n, k) + k * math.log(p) + (n - k) * math.log(1 - p))


def binom_cdf(k: int, n: int, p: float) -> float:
    return sum(binom_pmf(i, n, p) for i in range(k + 1))


def bisect(f: Callable[[float], bool], lo: float, hi: float, it: int = 200) -> float:
    for _ in range(it):
        mid = (lo + hi) / 2
        if f(mid):
            hi = mid
        else:
            lo = mid
    return (lo + hi) / 2


def clopper_pearson(k: int, n: int, alpha: float = 0.05) -> tuple[float, float]:
    lo = 0.0 if k == 0 else bisect(lambda p: 1 - binom_cdf(k - 1, n, p) >= alpha / 2, 0.0, 1.0)
    hi = 1.0 if k == n else bisect(lambda p: binom_cdf(k, n, p) <= alpha / 2, 0.0, 1.0)
    return lo, hi


def wilson(k: int, n: int, z: float = 1.959964) -> tuple[float, float]:
    p = k / n
    den = 1 + z * z / n
    centre = (p + z * z / (2 * n)) / den
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return max(0.0, centre - half), min(1.0, centre + half)


def hypergeom_pmf(x: int, a_n: int, b_n: int, total_k: int) -> float:
    # x successes in arm A, given total successes total_k across both arms
    return math.exp(log_comb(a_n, x) + log_comb(b_n, total_k - x) - log_comb(a_n + b_n, total_k))


def fisher(a_k: int, a_n: int, b_k: int, b_n: int) -> tuple[float, float, float]:
    t = a_k + b_k
    lo, hi = max(0, t - b_n), min(t, a_n)
    probs = {x: hypergeom_pmf(x, a_n, b_n, t) for x in range(lo, hi + 1)}
    obs = probs[a_k]
    two = sum(p for p in probs.values() if p <= obs * (1 + 1e-9))
    a_less = sum(p for x, p in probs.items() if x <= a_k)  # A has fewer successes than expected
    a_more = sum(p for x, p in probs.items() if x >= a_k)
    return min(1.0, two), min(1.0, a_less), min(1.0, a_more)


def power_fisher(pa: float, pb: float, n: int, alpha: float = 0.05) -> float:
    pw = 0.0
    for ka in range(n + 1):
        pka = binom_pmf(ka, n, pa)
        for kb in range(n + 1):
            if fisher(ka, n, kb, n)[0] <= alpha:
                pw += pka * binom_pmf(kb, n, pb)
    return pw


def t_crit(df: int, alpha: float = 0.05) -> float:
    # two-sided critical value of Student t by bisection on the t cdf (via regularised incomplete beta by series)
    def t_cdf(t: float) -> float:
        x = df / (df + t * t)
        ib = reg_inc_beta(df / 2, 0.5, x)
        return 1 - 0.5 * ib if t > 0 else 0.5 * ib

    return bisect(lambda t: t_cdf(t) >= 1 - alpha / 2, 0.0, 50.0)


def reg_inc_beta(a: float, b: float, x: float) -> float:
    # continued fraction (Numerical Recipes betacf)
    if x <= 0:
        return 0.0
    if x >= 1:
        return 1.0
    lbeta = math.lgamma(a + b) - math.lgamma(a) - math.lgamma(b)
    front = math.exp(math.log(x) * a + math.log(1 - x) * b + lbeta)
    if x > (a + 1) / (a + b + 2):
        return 1 - reg_inc_beta(b, a, 1 - x)
    f, c, d = 1.0, 1.0, 0.0
    for i in range(400):
        m = i // 2
        if i == 0:
            num = 1.0
        elif i % 2 == 0:
            num = (m * (b - m) * x) / ((a + 2 * m - 1) * (a + 2 * m))
        else:
            num = -((a + m) * (a + b + m) * x) / ((a + 2 * m) * (a + 2 * m + 1))
        d = 1 + num * d
        d = 1 / (d if abs(d) > 1e-30 else 1e-30)
        c = 1 + num / (c if abs(c) > 1e-30 else 1e-30)
        f *= c * d
        if abs(1 - c * d) < 1e-12:
            break
    return front * (f - 1) / a


def power_t(d: float, n: int, alpha: float = 0.05, reps: int = 20000) -> float:
    rng = make_rng()
    df = 2 * n - 2
    crit = t_crit(df, alpha)
    hits = 0
    for _ in range(reps):
        a = [rng.gauss(0, 1) for _ in range(n)]
        b = [rng.gauss(d, 1) for _ in range(n)]
        ma, mb = sum(a) / n, sum(b) / n
        va = sum((x - ma) ** 2 for x in a) / (n - 1)
        vb = sum((x - mb) ** 2 for x in b) / (n - 1)
        se = math.sqrt((va + vb) / n)
        if se > 0 and abs(mb - ma) / se > crit:
            hits += 1
    return hits / reps


def mcnemar(b: int, c: int) -> float:
    return min(1.0, 2 * binom_cdf(min(b, c), b + c, 0.5))


def sign_test(pos: int, neg: int) -> tuple[float, float]:
    n = pos + neg
    one = 1 - binom_cdf(pos - 1, n, 0.5)
    two = min(1.0, 2 * min(one, binom_cdf(pos, n, 0.5)))
    return one, two


def read_tsv(path: str) -> list[dict[str, str]]:
    with pathlib.Path(path).open(encoding="utf-8") as fh:
        lines = [ln.rstrip("\n").split("\t") for ln in fh if ln.strip()]
    head, rows = lines[0], lines[1:]
    return [dict(zip(head, r, strict=False)) for r in rows]


Clusters = dict[str, list[tuple[str, int]]]


def arm_rate_diff(cl: Clusters, arms: list[str]) -> float:
    s: dict[str, list[int]] = {arms[0]: [0, 0], arms[1]: [0, 0]}
    for items in cl.values():
        for arm, y in items:
            s[arm][0] += y
            s[arm][1] += 1
    return s[arms[1]][0] / s[arms[1]][1] - s[arms[0]][0] / s[arms[0]][1]


def per_cluster_counts(clusters: Clusters) -> dict[str, dict[str, str]]:
    per: dict[str, dict[str, str]] = {}
    for c, items in clusters.items():
        d: dict[str, list[int]] = {}
        for arm, y in items:
            d.setdefault(arm, []).append(y)
        per[c] = {a: f"{sum(v)}/{len(v)}" for a, v in d.items()}
    return per


def strat_perm(path: str, reps: int = 20000) -> tuple[list[str], float, float, dict[str, dict[str, str]]]:
    rows = read_tsv(path)
    arms = sorted({r["arm"] for r in rows})
    if len(arms) != 2:
        msg = "need exactly two arms"
        raise SystemExit(msg)
    clusters: Clusters = {}
    for r in rows:
        clusters.setdefault(r["cluster"], []).append((r["arm"], int(r["outcome"])))
    obs = arm_rate_diff(clusters, arms)
    rng = make_rng()
    ge = 0
    for _ in range(reps):
        perm: Clusters = {}
        for c, items in clusters.items():
            labels = [a for a, _ in items]
            rng.shuffle(labels)
            perm[c] = [(labels[i], items[i][1]) for i in range(len(items))]
        if abs(arm_rate_diff(perm, arms)) >= abs(obs) - 1e-12:
            ge += 1
    return arms, obs, (ge + 1) / (reps + 1), per_cluster_counts(clusters)


def kappa_ac1(
    pairs: Sequence[Pair],
) -> tuple[float, float, float, dict[str, float], dict[str, float]]:
    cats = sorted({x for p in pairs for x in p})
    n = len(pairs)
    po = sum(1 for a, b in pairs if a == b) / n
    m1 = {c: sum(1 for a, _ in pairs if a == c) / n for c in cats}
    m2 = {c: sum(1 for _, b in pairs if b == c) / n for c in cats}
    pe_k = sum(m1[c] * m2[c] for c in cats)
    kappa = (po - pe_k) / (1 - pe_k) if pe_k < 1 else float("nan")
    q = len(cats)
    pi = {c: (m1[c] + m2[c]) / 2 for c in cats}
    pe_g = sum(pi[c] * (1 - pi[c]) for c in cats) / (q - 1) if q > 1 else 0.0
    ac1 = (po - pe_g) / (1 - pe_g) if pe_g < 1 else float("nan")
    return po, kappa, ac1, m1, m2


def quantile(v: list[float], p: float) -> float:
    return v[min(len(v) - 1, max(0, int(p * len(v))))] if v else float("nan")


def bootstrap_kappa_ac1(pairs: Sequence[Pair], reps: int) -> tuple[list[float], list[float]]:
    rng = make_rng()
    draws = [kappa_ac1([pairs[rng.randrange(len(pairs))] for _ in pairs])[1:3] for _ in range(reps)]
    return sorted(k for k, _ in draws if not math.isnan(k)), sorted(g for _, g in draws if not math.isnan(g))


def agree(pairs: Sequence[Pair], reps: int = 5000) -> str:
    po, k, g, m1, m2 = kappa_ac1(pairs)
    ks, gs = bootstrap_kappa_ac1(pairs, reps)
    out = [
        f"items: {len(pairs)}",
        f"raw agreement: {po:.3f}",
        f"Cohen kappa: {k:.3f}  bootstrap 95%: {quantile(ks, 0.025):.2f} to {quantile(ks, 0.975):.2f}",
        f"Gwet AC1:    {g:.3f}  bootstrap 95%: {quantile(gs, 0.025):.2f} to {quantile(gs, 0.975):.2f}",
        f"marginals r1: { {c: round(v, 3) for c, v in m1.items()} }",
        f"marginals r2: { {c: round(v, 3) for c, v in m2.items()} }",
    ]
    cats = sorted(m1)
    if len(cats) == 2:
        hi_cat, lo_cat = cats[1], cats[0]
        n = len(pairs)
        cnt = Counter(pairs)
        a_d, b_c = abs(cnt[hi_cat, hi_cat] - cnt[lo_cat, lo_cat]), abs(cnt[hi_cat, lo_cat] - cnt[lo_cat, hi_cat])
        out.append(f"prevalence index |A-D|/n: {a_d / n:.3f}; bias index |B-C|/n: {b_c / n:.3f}")
    out.append(f"method: percentile bootstrap over items, seed {SEED}; under ~30 items the interval is unreliable")
    return "\n".join(out)


def holm(ps: list[float]) -> list[float]:
    m = len(ps)
    order = sorted(range(m), key=lambda i: ps[i])
    adj = [0.0] * m
    run = 0.0
    for rank, i in enumerate(order):
        run = max(run, min(1.0, (m - rank) * ps[i]))
        adj[i] = run
    return adj


def cmd_ci(a: list[str]) -> str:
    k, n = int(a[0]), int(a[1])
    cp, w = clopper_pearson(k, n), wilson(k, n)
    return f"{k}/{n} = {k / n:.3f}\nClopper-Pearson 95%: {cp[0]:.3f} to {cp[1]:.3f}\nWilson 95%:          {w[0]:.3f} to {w[1]:.3f}"


def cmd_fisher(a: list[str]) -> str:
    ak, an, bk, bn = map(int, a[:4])
    two, less, more = fisher(ak, an, bk, bn)
    return (
        f"A {ak}/{an}  B {bk}/{bn}\nFisher exact p two-sided: {two:.4f}\n"
        f"one-sided, A lower than B: {less:.4f}\none-sided, A higher than B: {more:.4f}"
    )


def cmd_power_fisher(a: list[str]) -> str:
    pa, pb, n = float(a[0]), float(a[1]), int(a[2])
    al = float(a[3]) if len(a) > 3 else 0.05
    return f"true rates {pa} vs {pb}, n={n} per arm, alpha={al} two-sided\nexact power: {power_fisher(pa, pb, n, al):.3f}"


def cmd_power_t(a: list[str]) -> str:
    d, n = float(a[0]), int(a[1])
    al = float(a[2]) if len(a) > 2 else 0.05
    return f"d={d}, n={n} per arm, alpha={al} two-sided, 20000 simulations seed {SEED}\npower: {power_t(d, n, al):.3f}"


def cmd_n_for_power_t(a: list[str]) -> str:
    d = float(a[0])
    tgt = float(a[1]) if len(a) > 1 else 0.8
    n = 3
    while power_t(d, n, reps=4000) < tgt and n < 2000:
        n += 1 if n < 40 else 5
    return f"d={d}: about {n} per arm for power {tgt} (simulated, 4000 reps per step; confirm with power-t)"


def cmd_mcnemar(a: list[str]) -> str:
    b, c = int(a[0]), int(a[1])
    return f"discordant pairs {b} vs {c}\nexact McNemar p two-sided: {mcnemar(b, c):.4f}"


def cmd_sign(a: list[str]) -> str:
    pos, neg = int(a[0]), int(a[1])
    one, two = sign_test(pos, neg)
    return f"clusters favouring B: {pos}, favouring A: {neg} (ties dropped)\nexact sign test p one-sided: {one:.4f}; two-sided: {two:.4f}"


def cmd_strat(a: list[str]) -> str:
    arms, obs, p, per = strat_perm(a[0])
    lines = [f"arms: {arms[0]} vs {arms[1]}; difference in rate ({arms[1]} - {arms[0]}): {obs:.3f}"]
    lines.extend(f"  cluster {c}: {v}" for c, v in per.items())
    lines.append(f"stratified permutation p two-sided (labels shuffled within cluster, 20000 reps, seed {SEED}): {p:.4f}")
    return "\n".join(lines)


def cmd_agree(a: list[str]) -> str:
    return agree([(r["r1"], r["r2"]) for r in read_tsv(a[0])])


def cmd_agree2x2(a: list[str]) -> str:
    both_yes, yes_no, no_yes, both_no = map(int, a[:4])
    pairs = [("yes", "yes")] * both_yes + [("yes", "no")] * yes_no + [("no", "yes")] * no_yes + [("no", "no")] * both_no
    return agree(pairs)


def cmd_deff(a: list[str]) -> str:
    m, icc = float(a[0]), float(a[1])
    de = 1 + (m - 1) * icc
    return f"cluster size {m:g}, ICC {icc}: design effect {de:.2f}; effective n = nominal / {de:.2f} = {100 / de:.0f}% of nominal"


def cmd_holm(a: list[str]) -> str:
    ps = [float(x) for x in a]
    return "\n".join(f"p {p:.4f} -> Holm {q:.4f}" for p, q in zip(ps, holm(ps), strict=True))


def cmd_passk(a: list[str]) -> str:
    p, k = float(a[0]), int(a[1])
    return f"per-run success {p}, k={k}: pass^k {p**k:.4f}; pass@k {1 - (1 - p) ** k:.4f}"


COMMANDS: dict[str, Callable[[list[str]], str]] = {
    "ci": cmd_ci,
    "fisher": cmd_fisher,
    "power-fisher": cmd_power_fisher,
    "power-t": cmd_power_t,
    "n-for-power-t": cmd_n_for_power_t,
    "mcnemar": cmd_mcnemar,
    "sign": cmd_sign,
    "strat": cmd_strat,
    "agree": cmd_agree,
    "agree2x2": cmd_agree2x2,
    "deff": cmd_deff,
    "holm": cmd_holm,
    "passk": cmd_passk,
}


def main(argv: list[str]) -> None:
    handler = COMMANDS.get(argv[1]) if len(argv) > 1 else None
    emit(handler(argv[2:]) if handler else __doc__ or "")


if __name__ == "__main__":
    main(sys.argv)
