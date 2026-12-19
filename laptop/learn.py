"""Train the bite detector: a Random Forest on 2-second clips of sensor data.

Usage:
  python laptop/learn.py              cross-validate, train and save model/rod.pkl
  python laptop/learn.py --real-only  leave out the simulated wind and wave clips

Clip format: 100 rows (50 Hz) of tilt,flips,moving,water,wet,armed
"""

import argparse
import json
import statistics as stats
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
REAL, SIMULATED, MODEL = ROOT / "data/real", ROOT / "data/simulated", ROOT / "model/rod.pkl"
FEATURES = (
    "flips in the clip",
    "mean gap between flips",
    "variation of those gaps",
    "longest time without a flip",
    "share of time at tilt 1",
    "most flips within 0.2 s",
    "variation of the water level",
)
FOLDS = 5


def parse(line):
    """Return one sample as a tuple, or None if the line is damaged."""
    try:
        row = tuple(map(int, line.strip().split(",")))
    except ValueError:
        return None
    ok = (
        len(row) == 6
        and row[0] in (0, 1)
        and row[1] >= 0
        and 0 <= row[3] <= 1023
        and row[4] in (0, 1)
        and row[5] in (0, 1)
    )
    return row if ok else None


def features(rows):
    """Return the model inputs for one clip, in the order of FEATURES."""
    t, e, _, w, *_ = zip(*rows)
    flips = [i for i, x in enumerate(e) if x]
    gaps = [j - i for i, j in zip(flips, flips[1:])] or [0]
    bounds = [0] + flips + [len(t)]
    return [
        sum(e),
        stats.mean(gaps),
        stats.pstdev(gaps),
        max(j - i for i, j in zip(bounds, bounds[1:])),
        stats.mean(t),
        max(sum(e[i : i + 10]) for i in range(len(e) - 9)),
        stats.pstdev(w),
    ]


def load(folder, label):
    """Return all clips with this label."""
    clips = []
    for path in sorted(folder.glob(label + "_*.csv")):
        rows = [parse(s) for s in path.read_text().splitlines()]
        if len(rows) != 100 or not all(rows):
            raise SystemExit(f"Damaged clip: {path}")
        clips.append(rows)
    return clips


def forest():
    """Return an untrained classifier."""
    from sklearn.ensemble import RandomForestClassifier

    return RandomForestClassifier(n_estimators=100, max_depth=8, class_weight="balanced", random_state=42)


def train(real_only=False, out=MODEL, real=REAL, simulated=SIMULATED):
    """Cross-validate, train on all clips, and save the model and its results."""
    import joblib

    bites = load(real, "bite")
    # The tilt switch missed bites without flips. Training on them would teach the model water ripples.
    good = [c for c in bites if any(row[1] for row in c)]
    data = {"idle": load(real, "idle"), "bite": good}
    if not real_only:
        data |= {"wave": load(simulated, "wave"), "wind": load(simulated, "wind")}
    for label, clips in data.items():
        if len(clips) < FOLDS:
            raise SystemExit(f"Need {FOLDS} or more good clips of each kind. {label} has {len(clips)}")
    x = {label: [features(c) for c in clips] for label, clips in data.items()}
    # k-fold cross-validation: every clip is predicted by a model that has not seen it
    table = {a: dict.fromkeys(x, 0) for a in x}
    for k in range(FOLDS):
        rows = [(f, label) for label, fs in x.items() for i, f in enumerate(fs) if i % FOLDS != k]
        clf = forest().fit(*map(list, zip(*rows)))
        for label, fs in x.items():
            for guess in clf.predict([f for i, f in enumerate(fs) if i % FOLDS == k]):
                table[label][str(guess)] += 1
    rows = [(f, label) for label, fs in x.items() for f in fs]
    clf = forest().fit(*map(list, zip(*rows)))
    rock = (
        [str(g) for g in clf.predict([features(c) for c in load(real, "rock")])] if load(real, "rock") else []
    )
    info = dict(
        labels=list(x),
        clips={k: len(v) for k, v in x.items()},
        simulated=[] if real_only else ["wave", "wind"],
        bites_without_flips=len(bites) - len(good),
        folds=FOLDS,
        confusion=table,
        real_rocking={g: rock.count(g) for g in sorted(set(rock))},
        importance=dict(zip(FEATURES, (round(float(v), 3) for v in clf.feature_importances_))),
    )
    out.parent.mkdir(exist_ok=True)
    joblib.dump(clf, out)
    out.with_name("results.json").write_text(json.dumps(info, indent=2) + "\n")
    return clf, info


def main():
    """Train from the command line and print the results."""
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--real-only", action="store_true")
    _, info = train(p.parse_args().real_only)
    print(f"Cross-validation, {FOLDS} folds. Rows: what it was. Columns: what the model said.")
    print(" " * 18 + "".join(f"{l:>7}" for l in info["labels"]))
    for label, row in info["confusion"].items():
        kind = "simulated" if label in info["simulated"] else "real"
        print(f"{label:>6} ({kind:<9})" + "".join(f"{row[l]:>7}" for l in info["labels"]))
    print("Real rocking clips, never used for training:", info["real_rocking"])
    print("Real bites left out because the sensor saw no flips:", info["bites_without_flips"])
    print("Saved", MODEL.relative_to(ROOT))


if __name__ == "__main__":
    main()
