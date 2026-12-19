# Data

The simulated demo clips are in git. Recordings from the rig stay on your own machine.

| Folder | What goes in it | In git |
|---|---|---|
| `real/` | Clips recorded from the dashboard: `bite_*.csv`, `idle_*.csv` | No |
| `simulated/` | Made by `laptop/simulate.py`, not recorded: `wind_*.csv`, `wave_*.csv` | Yes |

Each file is one 2-second clip: 100 rows of `tilt,flips,moving,water,wet,armed`.
