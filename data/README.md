# Data

Clips stay on your own machine: git ignores everything in this folder except this file.

| Folder | What goes in it |
|---|---|
| `real/` | Clips recorded from the dashboard: `bite_*.csv`, `idle_*.csv` |
| `simulated/` | Made by `laptop/simulate.py`, not recorded: `wind_*.csv`, `wave_*.csv` |

Each file is one 2-second clip: 100 rows of `tilt,flips,moving,water,wet,armed`.
