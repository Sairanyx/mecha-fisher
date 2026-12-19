"""Generate simulated wind and wave clips to augment the collected data.

Usage:
  python laptop/simulate.py [--count 40] [--seed 7]

wave: slow swell (0.3-0.9 Hz). A large swell can tip the switch for 0.4-1.2 s.
wind: fast ripples (2-5 Hz). A strong gust can tip the switch for 0.3-1.0 s.

Ripple size is based on collected clips of slow rocking. A tug is much shorter, usually 20-40 ms.
"""

import argparse
import csv
import math
import random
from pathlib import Path


def clip(kind, rng):
    """Return one 2-second clip of the given kind, in the format used by learn.py."""
    level = rng.uniform(370, 490)
    if kind == "wave":
        freq, size, tips = rng.uniform(0.3, 0.9), rng.uniform(2, 8), rng.random() < 0.4
        hold = rng.uniform(0.4, 1.2)
    else:
        freq, size, tips = rng.uniform(2, 5), rng.uniform(1, 5), rng.random() < 0.3
        hold = rng.uniform(0.3, 1.0)
    phase, start = rng.uniform(0, 2 * math.pi), rng.uniform(-0.3, 1.6)
    gust = rng.uniform(0.3, 0.8)  # gusts rise and fade
    rows, last = [], None
    for i in range(100):  # 2 s at 50 Hz
        t = i / 50
        envelope = 1 if kind == "wave" else 0.5 + 0.5 * math.sin(2 * math.pi * gust * t + phase)
        water = level + size * envelope * math.sin(2 * math.pi * freq * t + phase) + rng.gauss(0, 0.6)
        tilt = 0 if tips and start <= t < start + hold else 1  # 1 = at rest
        flips = int(last is not None and tilt != last)
        rows.append((tilt, flips, 0, round(water), 1, 0))
        last = tilt
    return rows


def main():
    """Write the clips to data/simulated."""
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--count", type=int, default=40, help="clips of each kind")
    p.add_argument("--seed", type=int, default=7)
    p.add_argument("--out", type=Path, default=Path(__file__).resolve().parent.parent / "data/simulated")
    a = p.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    rng = random.Random(a.seed)
    for kind in ("wave", "wind"):
        for n in range(a.count):
            with (a.out / f"{kind}_{n:03}.csv").open("w", newline="") as f:
                csv.writer(f).writerows(clip(kind, rng))
    print(f"Wrote {a.count} wave and {a.count} wind clips to {a.out}.")


if __name__ == "__main__":
    main()
