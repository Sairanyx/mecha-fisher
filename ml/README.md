# Stage 2: Edge Impulse TinyML bite classifier

**Not part of the first build night.** This is the plan for the next version, once Stage 1 works reliably.

## 1. Setup
1. Create a free account at <https://edgeimpulse.com> and a project called `mecha-fisher`.
2. Install the CLI: `npm install -g edge-impulse-cli` (needs Node 18 or newer).

## 2. Stream data from the board
1. In `firmware/ice_jig/ice_jig.ino`, set `#define OUTPUT_MODE 1` and upload.
   The board now prints only CSV at 50 Hz: `tilt,edges,phase,water`
   - `tilt`: tilt switch state (0/1)
   - `edges`: tilt flips during the last 20 ms
   - `phase`: jig phase (0 idle, 1 lift, 2 pause top, 3 drop, 4 rest)
   - `water`: liquid sensor reading (0–1023)

   The knob and button still work, so you can start AUTO_JIG as normal.
2. Close every Serial Monitor, then run:
   ```bash
   edge-impulse-data-forwarder --frequency 50
   ```
   Log in, name the axes `tilt,edges,phase,water`, and choose the project.

## 3. Collect data (Data acquisition tab, 10 s samples)

| Label | How to record | Target |
|---|---|---|
| `NORMAL_JIG` | AUTO_JIG running, nobody touches anything | ~3 min |
| `WIND_OR_WAVE` | AUTO_JIG running, slowly rock the rod or bowl, blow or fan on it | ~3 min |
| `FISH_BITE` | AUTO_JIG running, sharp double tugs and steady pulls on the line | ~3 min (many bites) |

**Always record with the motor running**, so the model learns what the motor alone looks like.
Vary the jig speed (knob) while recording. Leave about 20% of the samples out for testing.

## 4. Impulse design
- Time series data: **window 2000 ms**, **stride 250 ms**, frequency **50 Hz**
- Processing block: **Spectral Analysis**, all 4 axes
- Learning block: **Classification**
- Train with the defaults. If accuracy is under 80%, record more `FISH_BITE` samples and retrain.
- RAM budget: the R4 Minima has 32 KB, so keep the default small dense network.

## 5. Deploy
1. On the Deployment page, choose **Arduino library**, **Quantized (int8)**, then Build, and download the zip.
2. Install it:
   ```bash
   arduino-cli config set library.enable_unsafe_install true
   arduino-cli lib install --zip-path ~/Downloads/ei-mecha-fisher-arduino-*.zip
   ```
3. In `ice_jig.ino`:
   - set `#define OUTPUT_MODE 0`
   - uncomment `#define USE_EI`
   - change `#include <ice_jig_inferencing.h>` to the header in the zip's `src/` folder
     (for example `<mecha-fisher_inferencing.h>`)
4. Compile and upload.

## 6. How it runs on the board
- Every 20 ms the four values go into a 2-second ring buffer.
- 4× per second (AUTO_JIG only) the buffer is classified with `run_classifier()`.
- A `FISH_BITE` score **> 0.80** fires the hook-set. With `USE_EI` on, the Stage 1 rules no longer fire on their own.
- Each inference takes a few milliseconds and can make the motor stutter slightly. That's harmless for slow jigging.

## Fallback
If the model misbehaves during the demo, comment out `USE_EI` and re-upload. The Stage 1 rules take over again.
