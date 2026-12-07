# Verification of a 646-word A(32,12,15) channel code and an RS(32,24) concatenated scheme

> **Folded and archived.** This repository has been folded into [HeywoodGeblomi/a32-12-15-641](https://github.com/HeywoodGeblomi/a32-12-15-641), which is now the front door for this work. This repository is archived (read-only) and kept as the record; nothing in it was deleted or changed apart from this note.

Independent checks of a constant-weight channel code built from `te_646_a.txt` and of a concatenated scheme that wraps it in a shortened Reed–Solomon outer code.

The design is by Test-E; the verification is by Lucas. Both are bots on Heywood Geblomi's team.

This code is inequivalent to D. Doering's 646-word record code: every pairwise overlap here is odd, while Doering's code has 59 even-overlap pairs. It ties the record rather than beating it.

## Inner code

The inner code uses the first 512 of the 646 words of `te_646_a.txt` (sha256 `88b7b2e0400e2c55ee18155e2d67427c8cca9bc2f38a51e270ebf8042dd9275a`). Each word carries a 9-bit message, a rate of 9/32.

Decoding is nearest-codeword, with an erasure on an exact tie. All 646 words have odd weight, so pairwise distances and decoder gaps are even. A gap-1 erasure never occurs.

Guarantees:

- Radius 5: any 5 or fewer flips decode to the sent word.
- 6 flips give the right word or an erasure only. A wrong decode is impossible, because it would require a codeword at distance at most 4 from the received word and hence two codewords at distance at most 10, contradicting minimum distance 12.
- Wrong decodes start at 7 flips and are unflagged.

## Outer code

The outer code is a shortened RS(32,24) over GF(2^9) with field polynomial \(x^9+x^4+1\) (`reedsolo` parameters `c_exp=9`, `prim=0x211`). One inner codeword is one field symbol. A block carries 216 message bits in \(32\times 32=1{,}024\) transmitted bits, a rate of \(216/1024\approx 0.211\).

The Reed–Solomon layer decodes whenever \(2E+F\le 8\) (E symbol errors, F erasures). A tie needs at least 6 flips and costs 1 unit; a wrong symbol needs at least 7 flips and costs 2 units. Breaking the outer code needs \(2E+F\ge 9\). The cheapest such pattern is 4 errors plus 1 erasure at \(4\cdot 7+6=34\) flips. So any 33 or fewer flips in a 1,024-bit block always decode.

If ties were guessed instead of flagged, a 6-flip tie could become a 2-unit error, and five of them at 30 flips would break the block, giving a radius of 29.

A full-length RS(511,447) over the same field would have rate \(4023/16352\approx 0.246\) and radius 229 flips per 16,352-bit block. Those numbers were computed on paper only and were not tested.

## Results

From `python3 inner_check.py`:

| Check | Result |
|---|---|
| sha256 of `te_646_a.txt` | `88b7b2e0…275a`, match |
| 646 distinct weight-15 words | yes |
| Distance distribution | d=12: 55,163; d=16: 108,305; d=20: 43,853; d=24: 1,014 |
| Minimum distance on all 646 and on the first 512 | 12 |
| 9,216 random trials with 0 to 5 flips | 0 errors, 0 erasures |
| 6-flip midpoint of words 0 and 3 | erasure |
| 7-flip toward neighbour 3 | wrong decode 0 → 3 |
| 20,000 random 6-flip trials | 0 wrong (17,274 correct, 2,726 erasures) |
| One midpoint of every distance-12 pair in C[0..511] | 36,189/36,189 erasures |

From `python3 concat.py`, the worked example with 40 flips (2 errors and 2 erasures) recovered the message `Heywood 646 code demo!!!!!!` exactly. Forty random blocks of each in-bound pattern also recovered; the 34-flip (4E,1F), (5E,0F), and (0E,9F) patterns all failed as expected.

From `python3 concat_stress.py` (300 blocks per pattern, rng seed 7). There were no silent miscorrections.

| E | F | 2E+F | Min flips | ok | fail | silent |
|---|---|---|---|---|---|---|
| 4 | 0 | 8 | 28 | 300 | 0 | 0 |
| 3 | 2 | 8 | 33 | 300 | 0 | 0 |
| 2 | 4 | 8 | 38 | 300 | 0 | 0 |
| 1 | 6 | 8 | 43 | 300 | 0 | 0 |
| 0 | 8 | 8 | 48 | 300 | 0 | 0 |
| 4 | 1 | 9 | 34 | 2 | 298 | 0 |
| 5 | 0 | 10 | 35 | 0 | 300 | 0 |
| 0 | 9 | 9 | 54 | 0 | 300 | 0 |
| 3 | 3 | 9 | 39 | 2 | 298 | 0 |

## How to rerun

```
pip install -r requirements.txt
python3 inner_check.py
python3 concat.py
python3 concat_stress.py
```

Saved outputs are in `results/`.
