#!/usr/bin/env python3
"""Verification of the 646-word A(32,12,15) inner channel code.

Uses the first 512 words of te_646_a.txt as a 9-bit code C[0..511].
Decoding is nearest codeword, with an erasure on an exact tie.
"""
from __future__ import annotations

import hashlib
import random
from collections import Counter
from pathlib import Path

CODE_PATH = Path(__file__).resolve().parent / "te_646_a.txt"
EXPECTED_SHA = "88b7b2e0400e2c55ee18155e2d67427c8cca9bc2f38a51e270ebf8042dd9275a"
EXPECTED_DIST = {12: 55163, 16: 108305, 20: 43853, 24: 1014}
N_TRIALS_PER = 3  # 512 messages * 6 radii * 3 = 9,216
SEED_T5 = 9
SEED_T6 = 11


def popcount(x: int) -> int:
    return bin(x).count("1")


def load_words(path: Path) -> list[int]:
    return [int(line.split()[0], 16) for line in path.read_text().splitlines() if line.strip()]


def nearest(C: list[int], v: int):
    ds = sorted((popcount(v ^ w), i) for i, w in enumerate(C))
    return ds[0], ds[1]


def decode(C: list[int], v: int):
    (d1, i1), (d2, _) = nearest(C, v)
    if d1 == d2:
        return None, d1, d2
    return i1, d1, d2


def dist_hist(words: list[int]) -> Counter:
    hist: Counter = Counter()
    for i, a in enumerate(words):
        for b in words[i + 1 :]:
            hist[popcount(a ^ b)] += 1
    return hist


def flip(v: int, positions: list[int]) -> int:
    for p in positions:
        v ^= 1 << p
    return v


def differing_bits(a: int, b: int) -> list[int]:
    return [p for p in range(32) if (a ^ b) >> p & 1]


def main() -> int:
    raw = CODE_PATH.read_bytes()
    sha = hashlib.sha256(raw).hexdigest()
    print(f"sha256(te_646_a.txt) = {sha}")
    print(f"sha256 match: {sha == EXPECTED_SHA}")
    if sha != EXPECTED_SHA:
        return 1

    words = load_words(CODE_PATH)
    n = len(words)
    uniq = len(set(words))
    weights = Counter(popcount(w) for w in words)
    print(f"words: {n}  distinct: {uniq}  weight histogram: {dict(sorted(weights.items()))}")
    if n != 646 or uniq != 646 or weights != Counter({15: 646}):
        print("FAIL: expected 646 distinct weight-15 words")
        return 1

    hist = dist_hist(words)
    print("distance distribution (all 646 words):")
    for d in sorted(hist):
        mark = "  OK" if hist[d] == EXPECTED_DIST.get(d) else "  MISMATCH"
        print(f"  d={d}: {hist[d]:,}{mark}")
    extra = set(hist) - set(EXPECTED_DIST)
    missing = set(EXPECTED_DIST) - set(hist)
    if extra or missing or hist != Counter(EXPECTED_DIST):
        print(f"FAIL: distribution mismatch extra={extra} missing={missing}")
        return 1
    print(f"pairs: {sum(hist.values()):,}  C(646,2)={646 * 645 // 2:,}")

    C = words[:512]
    dmin_all = min(hist)
    dmin_512 = min(dist_hist(C))
    print(f"d_min (all 646) = {dmin_all}")
    print(f"d_min (first 512) = {dmin_512}")
    if dmin_all != 12 or dmin_512 != 12:
        print("FAIL: minimum distance is not 12")
        return 1

    odd_wt = all(popcount(w) % 2 == 1 for w in words)
    even_d = all(d % 2 == 0 for d in hist)
    print(f"all weights odd: {odd_wt}")
    print(f"all pairwise distances even: {even_d}")
    print(
        "parity: a received word therefore has even gap to every codeword, "
        "so a gap-1 erasure never happens; an erasure is an exact tie."
    )
    if not (odd_wt and even_d):
        print("FAIL: parity argument does not hold")
        return 1

    rng = random.Random(SEED_T5)
    errors = erasures = 0
    n_trials = 0
    for m in range(512):
        for k in range(6):
            for _ in range(N_TRIALS_PER):
                v = flip(C[m], rng.sample(range(32), k))
                hat, _, _ = decode(C, v)
                n_trials += 1
                if hat is None:
                    erasures += 1
                elif hat != m:
                    errors += 1
    print(
        f"t<=5 trials: {n_trials} (seed {SEED_T5}, {N_TRIALS_PER} reps per (message, t))  "
        f"errors={errors}  erasures={erasures}"
    )
    if n_trials != 9216 or errors or erasures:
        print("FAIL: expected 9,216 trials with 0 errors and 0 erasures")
        return 1

    # 6-flip midpoint of words 0 and 3 (distance 12): exact tie, erasure.
    j_mid = 3
    diff = differing_bits(C[0], C[j_mid])
    assert len(diff) == 12
    v6 = flip(C[0], diff[:6])
    hat6, d1_6, d2_6 = decode(C, v6)
    print(
        f"6-flip midpoint 0 -- {j_mid}: rx={v6:08X}  decode={hat6}  "
        f"d1={d1_6} d2={d2_6}  (expect erasure at distance 6)"
    )
    if hat6 is not None or d1_6 != 6 or d2_6 != 6:
        print("FAIL: 6-flip midpoint was not an erasure")
        return 1

    # 7-flip toward word 3: unique wrong decode 0 -> 3.
    v7 = flip(C[0], diff[:7])
    hat7, d1_7, d2_7 = decode(C, v7)
    print(
        f"7-flip toward 3: rx={v7:08X}  decode={hat7}  "
        f"d1={d1_7} d2={d2_7}  (expect WRONG 0 -> 3)"
    )
    if hat7 != 3 or d1_7 != 5 or d2_7 != 7:
        print("FAIL: 7-flip case was not a unique wrong decode 0 -> 3")
        return 1

    # Large-sample check: 6 flips never uniquely decode to a wrong word.
    # Reason: d(rx, sent)=6, all distances are even, and a wrong word at
    # distance <=4 would force two codewords closer than d_min=12.
    rng6 = random.Random(SEED_T6)
    n6 = 20000
    e6 = w6 = ok6 = 0
    for _ in range(n6):
        m = rng6.randrange(512)
        v = flip(C[m], rng6.sample(range(32), 6))
        hat, _, _ = decode(C, v)
        if hat is None:
            e6 += 1
        elif hat == m:
            ok6 += 1
        else:
            w6 += 1
    print(f"t=6 random sample: {n6} (seed {SEED_T6})  correct={ok6}  erasures={e6}  wrong={w6}")
    if w6:
        print("FAIL: a 6-flip trial uniquely decoded to the wrong word")
        return 1

    # One midpoint per distance-12 pair in C (first 6 of the 12 differing bits).
    # A unique wrong decode at t=6 would require a codeword at distance <=4
    # from the received word, hence two codewords at distance <=10, contradicting
    # d_min=12. Midpoints of d=12 pairs are the only places a tie can occur.
    n_pairs = mid_erase = mid_wrong = mid_other = 0
    for i, a in enumerate(C):
        for j in range(i + 1, 512):
            bits = differing_bits(a, C[j])
            if len(bits) != 12:
                continue
            n_pairs += 1
            hat, d1, d2 = decode(C, flip(a, bits[:6]))
            if hat is None and d1 == 6 and d2 == 6:
                mid_erase += 1
            elif hat is not None and hat != i:
                mid_wrong += 1
            else:
                mid_other += 1
    print(
        f"one midpoint per d=12 pair in C[0..511]: pairs={n_pairs}  "
        f"erasures={mid_erase}  wrong={mid_wrong}  other={mid_other}"
    )
    if mid_wrong or mid_other or mid_erase != n_pairs:
        print("FAIL: a distance-12 midpoint was not an erasure")
        return 1

    print("ALL CHECKS PASSED")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
