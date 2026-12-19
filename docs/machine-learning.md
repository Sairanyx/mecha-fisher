# Machine learning

The detector is a Random Forest with 100 trees. It suits small datasets, trains in about a second and shows which inputs matter.

## Data

Each clip is 2 seconds at 50 Hz: `tilt,flips,moving,water,wet,armed`.

| Class | Clips | Source | Use |
|---|---:|---|---|
| idle | 20 | Collected on the rig | Training |
| bite | 20 | Collected on the rig | Training (11 of 20) |
| rock | 5 | Collected on the rig | Extra test, not trained on |
| wave | 40 | Simulated | Training |
| wind | 40 | Simulated | Training |

Nine bite clips are excluded because the tilt switch did not react to the tug. With them included, an early model learned water ripples instead of tugs and gave false alarms.

The simulated clips come from [`simulate.py`](../laptop/simulate.py). Ripple size is based on the collected rocking clips. How long wind and waves tip the switch is an assumption.

## Features

| Feature | Importance |
|---|---:|
| Variation of the water level | 56% |
| Most flips within 0.2 s | 15% |
| Flips in the clip | 8% |
| Share of time at tilt 1 | 7% |
| Mean gap between flips | 7% |
| Longest time without a flip | 5% |
| Variation of the gaps | 2% |

## Results

Five-fold cross-validation. Rows are the true class, columns the prediction.

| | idle | bite | wave | wind |
|---|---:|---:|---:|---:|
| **idle** (collected) | 17 | 0 | 0 | 3 |
| **bite** (collected) | 0 | **11** | 0 | 0 |
| **wave** (simulated) | 0 | 0 | 32 | 8 |
| **wind** (simulated) | 4 | 0 | 2 | 34 |

Of the 5 rocking clips, 4 were classified as wave and 1 as idle. Confusing idle, wind and wave is harmless, because only a bite triggers the motor. With 11 bites the test is small, and real weather may be harder than the simulation.

## Retraining

Record at least 5 idle and 5 bite clips under **Model results and recording** on the dashboard, then run:

```bash
.venv/bin/python laptop/simulate.py            # wind and wave clips
.venv/bin/python laptop/learn.py               # cross-validate, train, save
.venv/bin/python laptop/learn.py --real-only   # without simulated clips
.venv/bin/python tests/test_fake_board.py      # end-to-end test, also needs a rock clip
```

Restart `bridge.py` to load the new model.
