# Part 3: Build & demo (Person 3)

**Your job:** build the fishing rig from recycled materials, then prepare and lead the demo.

## What it looks like

![The rig, side view](img/rig-side.svg)
- The **motor** winds the line up and down (jigging).
- When a fish bites, the motor turns **backward**, the popsicle arm knocks the paperclip away,
  and the rubber band snaps the rod up. That's the hook-set.

---

![Armed vs hook-set](img/hookset.svg)

## Table layout (top view)
```
 ┌────────────────────────── table ──────────────────────────┐
 │                                                           │
 │  [laptop]   [Arduino + breadboard]      [rig base]  (bowl)│
 │              ▲                            ▲          ▲    │
 │              └──── ≥ 30 cm from water ────┘   rod tip over│
 │                                               the bowl    │
 └───────────────────────────────────────────────────────────┘
          judges stand here → they see the rod snap up
```

## Step 1: Collect materials (10 min)
- [ ] Cardboard sheet, about 30×20 cm (the base)
- [ ] A stick or ruler (the rod), about 25–30 cm
- [ ] A pencil (the pivot) and 2 small pieces of cardboard (the brackets)
- [ ] A thin plastic ruler or a strip cut from a bottle (the flexible tip)
- [ ] 2–3 rubber bands
- [ ] A paperclip (the latch)
- [ ] A popsicle stick (the arm on the motor)
- [ ] A bottle cap (the spool)
- [ ] String about 50 cm, and a nut or coin (the lure)
- [ ] Tape, hot glue (ask the organisers)
- [ ] A bowl of water

## Step 2: Base and rod (15 min)
1. Tape the cardboard base on the table **next to the bowl**.
2. Make 2 small cardboard brackets with a hole in each, and glue them on the base.
3. Push the pencil through the brackets and the rod (or tape the rod onto the pencil), so the rod **can tilt**.
4. The **tip** of the rod should stick out over the bowl.

## Step 3: Spring and latch (15 min)
1. Hook a rubber band from the **back** of the rod down to the base, so the tip wants to snap **up**.
2. Bend a paperclip into a hook and fix it so it **holds the rod down** against the rubber band.
3. Test by hand: pull the paperclip away and the rod should jump up. Push it back to re-arm.

## Step 4: Motor, spool and arm (15 min, motor from Person 1)
1. Hot-glue the motor to the base near the paperclip.
2. Glue the **bottle cap** on the motor shaft (the spool).
3. Glue the **popsicle stick** across the cap, like a clock hand.
4. Position it so that when the shaft turns **backward** a quarter turn, the stick knocks the paperclip away.
   Forward turning must move the stick **away** from the paperclip.
   - Turn it by hand gently first to check.

## Step 5: Line and flexible tip (10 min)
1. Tape the thin plastic ruler or bottle strip to the rod tip, so it sticks out and **bends easily**.
2. Person 1 tapes the **tilt sensor** at the very end of the flexible tip.
3. Tie the string to the spool, run it **over the tip**, and let it hang into the water.
4. Tie the nut or coin on the end as the lure.

## Step 6: Water sensor (5 min, with Person 1)
- Clip or tape the water sensor to the bowl rim.
- Only the **bottom 1–2 cm** goes in the water. **The pins at the top must stay dry.**

→ **Checkpoint 1:05:** a full test with Person 2. Press the knob, the rig jigs, two quick tugs on the line, and the latch trips.

## Step 7: Fix the mechanics (1:05–1:40)
- The latch doesn't trip? Tell Person 2 to change `HOOKSET_STEPS` (more turn), or move the arm closer.
- False bites while jigging? Make the flexible tip **stiffer** (shorter or thicker).
- Real tugs aren't detected? Make the tip **softer**.
- If you're doing the AI part: help Person 2 by making the movements (rocking, blowing, tugging) while they record.

## Example: test the latch by hand first
1. Push the rod down and hook the paperclip over it. It should stay down by itself.
2. Turn the motor shaft **backward** a quarter turn by hand (gently).
3. ✅ The arm knocks the clip and the rod jumps up.
   ❌ It doesn't? Move the motor closer to the clip, or make the arm longer.
4. Turn it **forward** by hand: the arm must move **away** from the clip.

## Step 8: The demo (practise twice from 1:40)

**Before going on stage:**
- [ ] Latch re-armed (rod down)
- [ ] Line in the water, sensor in the water
- [ ] Laptop charged, code running
- [ ] Wires taped down

**The 60-second script:**
1. **0:00** "Ice fishing means hours of moving your line up and down in the freezing cold. Mecha-Fisher does it for you."
2. **0:10** Lift the water sensor out and press the knob: nothing happens. "No water, no jigging. It protects the line." Put it back.
3. **0:20** Press the knob: it jigs. Turn the knob: "You can change the speed live."
4. **0:30** Gently rock the rod or blow on it: nothing happens. "Wind and waves are ignored."
5. **0:40** Two sharp tugs on the line: the LED flashes, the latch trips, and **the rod snaps up**. "Fish on!"
6. **0:50** "It runs entirely on a €20 board, with no internet, which matters on a frozen lake."

**After the demo:** hold the knob for 2 seconds to reset, and re-arm the latch by hand.

## Questions judges might ask
| Question | Answer |
|---|---|
| How does it know it's not the motor? | It ignores the sensor while the motor moves and only listens during the pauses. |
| How does it tell a bite from a wave? | A wave wobbles the tip once and lets go. A bite is two quick tugs, or a pull that holds for more than 1.2 s. |
| Why a rubber band? | The small motor is too weak to lift a fish. It only releases the latch, and the band does the work. |
| What's next? | A waterproof case, a stronger motor, and a phone notification when a fish bites. |
| What broke? | Be honest. There's a Best Failure prize! |
