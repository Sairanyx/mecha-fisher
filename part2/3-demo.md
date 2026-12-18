# Person 3: Phone, testing and pitch

**Your job:** get the alert on a phone, test it fairly, and present it.

**What we built:** a tilt switch on the rod tip notices tugs, and a water probe checks for water. **There is no accelerometer**, so don't say we measure angle, force or acceleration.

## 1. Get the alert on your phone (0–15 min)

1. Put the laptop and phone on the same Wi-Fi or hotspot.
2. In the `part2` folder on the laptop:

   ```bash
   python3 run.py --sim --lan
   ```
3. Find the laptop's address: `ip -4 addr` on Eduard's laptop, `ipconfig` on Windows.
4. On the phone, open `http://THAT-ADDRESS:8000/phone`.
5. Tap **Enable sound** and turn the volume up. A fake bite comes after about 9 seconds.

Keep the page open, because there are no background notifications. Phone can't connect? Use a phone hotspot, or just show the laptop.

On the laptop, open http://127.0.0.1:8000 for the big dashboard. That's the one to show the audience.

## 2. Help with the movements (15–50 min)

- Put a bright marker on the line so the audience can see it move.
- Practise the same **two quick tugs** each time.
- If Eduard trains the ML model, do the movements he calls out.

## 3. Test it (50–90 min)

Motor **off**. Mix the order and don't tell Eduard what's next. Wait 6 seconds between tries.

| Movement | Tries | Alerts | Goal |
|---|---:|---:|---|
| Two quick tugs | 10 | | 8 or more |
| Slow rocking | 5 | | 0 |
| Light shaking | 5 | | 0 |
| Moving the handle | 5 | | 0 |
| Probe dry, then tug | 2 | | 0 |
| Unplug USB | 1 | | Page says OFFLINE |

**Use the motor on stage only if every goal is met and Person 1 agrees.** Otherwise show the alert only.

## 4. Before you go on (90–105 min)

- [ ] The laptop says **USB live** and the phone says **USB • LIVE**, not simulation
- [ ] Sound enabled again (needed after every reload)
- [ ] Laptop faces the audience
- [ ] No hook on the line
- [ ] Only Person 1 touches the button

## 5. The pitch: 75 seconds, practise twice

| Time | Who | Say and do |
|---|---|---|
| 0–15 s | Person 3 | "Imagine watching your fishing rod from a warm shelter on a frozen lake. Mecha-Fisher tells your phone when the rod needs a look." |
| 15–30 s | Person 1 | Dip the probe. "One sensor knows it's in water. The other notices when the rod tip tips." |
| 30–45 s | Eduard | Rock the line slowly: no alert. "Slow movement is ignored. We look for quick, repeated tugs." |
| 45–60 s | Person 1 | Tug twice. The alert sounds. Missed it? Wait, then try once more. |
| 60–75 s | Person 3 | Show the time on the phone. "That's a possible bite. Next: a tension sensor, cold-weather tests and a long-range radio." |

## Be honest with the judges

- Say **"possible bite"**, not "fish caught".
- Say the tugs were made by us, not by fish.
- If you show the simulator, say so.
- Give your real numbers: "__ of 10 tugs found, __ false alarms in 15."
