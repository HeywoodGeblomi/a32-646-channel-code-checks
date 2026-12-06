#!/usr/bin/env python3
"""Stress test of the RS(32,24) + inner-646 concatenated decoder.

For each (E, F) pattern, run 300 random blocks (rng seed 7). Inner words
with 0..5 random flips are always applied to the remaining positions.
A 7-flip push is a symbol error; a 6-flip push is an erasure.
Counts: ok (message recovered), fail (decoder flags failure),
silent (decoder returns a wrong message).
"""
from __future__ import annotations

import random

import concat

PATTERNS = [(4, 0), (3, 2), (2, 4), (1, 6), (0, 8), (4, 1), (5, 0), (0, 9), (3, 3)]
N_BLOCKS = 300
SEED = 7
KERR, KERS = 7, 6


def trial(rng: random.Random, nerr: int, ners: int):
    m = "".join(rng.choice("01") for _ in range(216))
    cw, tx = concat.encode(m)
    rx = list(tx)
    pos = rng.sample(range(concat.N), nerr + ners)
    for p in pos[:nerr]:
        rx[p], _ = concat.push(tx[p], cw[p], KERR, rng)
    for p in pos[nerr:]:
        rx[p], _ = concat.push(tx[p], cw[p], KERS, rng)
    taken = set(pos)
    for p in range(concat.N):
        if p not in taken:
            rx[p] = concat.rnd(tx[p], rng.randint(0, 5), rng)
    _, _, out = concat.decode(rx)
    if out is not None and out[: concat.K] == cw[: concat.K]:
        return "ok"
    if out is None:
        return "fail"
    return "silent"


def main() -> int:
    rng = random.Random(SEED)
    print(f"concat_stress: {N_BLOCKS} blocks per (E,F) pattern, rng seed {SEED}")
    print(f"{'E':>3} {'F':>3} {'2E+F':>5} {'min_flips':>9}  ok fail silent")
    bad = False
    for nerr, ners in PATTERNS:
        counts = {"ok": 0, "fail": 0, "silent": 0}
        for _ in range(N_BLOCKS):
            counts[trial(rng, nerr, ners)] += 1
        bound = 2 * nerr + ners
        flips = 7 * nerr + 6 * ners
        print(
            f"{nerr:3d} {ners:3d} {bound:5d} {flips:9d}  "
            f"{counts['ok']:3d} {counts['fail']:3d} {counts['silent']:3d}"
        )
        if counts["silent"]:
            bad = True
        # Within the RS bound 2E+F <= 8, every block must decode.
        if bound <= 8 and (counts["ok"] != N_BLOCKS or counts["fail"] or counts["silent"]):
            bad = True
    if bad:
        print("FAIL: unexpected silent miscorrection or in-bound failure")
        return 1
    print("no silent miscorrections; every in-bound pattern recovered")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
