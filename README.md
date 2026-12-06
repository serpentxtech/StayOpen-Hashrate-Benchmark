# Stay Open Hashrate Benchmark

Finds the voltage and frequency a miner actually runs best at — judged on
hardware error rate and delivered hashrate, not on the headline number.

Works on Bitaxe-family boards and on Hammer **BC01** and **BC04** miners
running [Stay Open firmware](https://gitlab.com/decentralized-mining/StayOpen-Miner-Firmware).

```bash
pip install -r requirements.txt

# Bitaxe (board detected automatically)
python stayopen_benchmark.py 192.168.1.50

# Hammer BC01 on Stay Open firmware
python stayopen_benchmark.py 192.168.1.50 --password YOURPASS --mode efficiency --voltage-step 2 --soak 20

# Hammer BC04 (the profile's own step and window are already right for it)
python stayopen_benchmark.py 192.168.1.50 --password YOURPASS --mode efficiency --soak 20
```

---

## Measured on a BC01

One unit, Stay Open firmware, 750 MHz held fixed, 20-minute window per setting,
20-minute soak on the winner. **Two independent sweeps.** This is one chip —
treat it as a starting point, not a specification.

| Core voltage | Power | J/TH at rated | Chip | VR | HW errors |
|---|---|---|---|---|---|
| 120 cV (stock) | **24.8 W** | 16.2 | 56.0 °C | 64.0 °C | 0.00% |
| 118 cV | 23.6 W | 15.4 | 54.5 °C | 62.6 °C | 0.00% |
| 116 cV | 22.6 W | 14.8 | 54.4 °C | 62.4 °C | 0.00% |
| **114 cV** | **21.1 W** | **13.8** | 51.1 °C | 58.9 °C | 0.00% |
| 112 cV — rejected | 19.9 W | — | 48.9 °C | 56.1 °C | 0.00% |

**114 cV took this unit from 24.8 W to 21.1 W — a 15% cut — at the same
frequency and no hardware errors.** The 20-minute soak on the winner delivered
**1548 GH/s, 101% of what the frequency should give**, at 53 °C with a 61 °C
regulator.

### Why the table quotes power, not hashrate

The two inputs to J/TH are not equally trustworthy, and it took two sweeps to
see it.

**Power is measured, and it repeats.** Two independent runs agreed to within
0.3 W at every single setting.

**Hashrate is not measured, it is estimated** from shares found, so it carries
real statistical noise. The same two runs disagreed by up to 5% on the same
setting, and one 20-minute window reported 103% of what the frequency can
physically produce.

Dividing by that estimate imports the noise into J/TH: stock measured 16.60 in
one run and 15.75 in the other, a spread of 0.85 J/TH from nothing but
share-finding luck. Dividing by what the frequency *should* deliver removes it
entirely — and is meaningful precisely when the setting was shown to deliver
that, which is what the hashrate-tolerance gate establishes.

So the tool prints both, and only offers the rated figure for settings that
pass:

```
Efficiency: 14.31 J/TH
  at rated hashrate: 13.79 J/TH (21.1 W / 1530 GH/s)
```

Quote the rated figure when comparing settings. Quote the measured one when you
want to know what a specific window actually did.

## Measured on a BC04

One unit, Stay Open firmware, 640 MHz held fixed, 10-minute window per setting,
20-minute soak on the winner. Again one chip, and again a starting point rather
than a specification.

| Core voltage | Power | J/TH measured | J/TH at rated | Hashrate | HW errors |
|---|---|---|---|---|---|
| 460 cV (start) | **77.1 W** | 14.52 | 14.77 | 5312 GH/s (102%) | 0.00% |
| 456 cV | 75.9 W | 14.26 | 14.53 | 5322 GH/s (102%) | 0.00% |
| 452 cV | 74.1 W | 14.64 | 14.18 | 5060 GH/s (97%) | 0.00% |
| **448 cV** | **71.6 W** | **14.01** | **13.70** | 5107 GH/s (98%) | 0.00% |
| 444 cV | 70.2 W | 14.23 | 13.43 | 4931 GH/s (94%) | 0.00% |
| 440 cV — rejected | ~68 W | — | — | 4618 GH/s (**88%**) | 0.00% |

The 20-minute soak on 448 cV held **5081 GH/s, 97% of what the frequency should
give**, at 51 °C with a 56 °C regulator and no hardware errors.

**Be honest about the size of this win.** Power falls 77.1 W to 71.6 W, about
7%, but delivered hashrate falls from 102% of rated to 97% — so the real-world
figure, measured J/TH, improves 14.52 to 14.01, about 3.5%. The rated column
shows 7.2% because it divides by a hashrate the setting did not quite deliver.

That is a much smaller prize than the BC01's, and the reason is not a defect in
either: **a BC04 ships closer to its efficiency optimum than a BC01 does.** The
BC01 gave up 15% of its power for nothing at all; there is no equivalent free
lunch here.

### The trap this board shares with the BC01

Look at the 440 cV row. The chip lost **11.6% of its hashrate at a 0.00%
hardware error rate**, and there is no J/TH figure offered for it at all.

That is the whole argument for gating on hashrate as well as errors. An
aggressive undervolt does not necessarily make a chip produce *bad* work — it
can simply make it produce *less*, and every hardware-error check will call
that perfectly healthy. Selecting on error rate alone picks 440 cV and reports
a chip in excellent health that quietly throws away an eighth of its output.

## Why error rate before hashrate

The obvious way to tune is to try settings and keep the fastest. That picks
badly. An aggressive undervolt can look excellent on hashrate and J/TH while the
chip throws away a tenth of its work as hardware errors — and the hashrate
figure is a rolling estimate that does not know the difference.

So each combination is measured for its error rate, anything above a ceiling is
discarded no matter how fast it looked, and the winner is the most efficient
setting that stayed under it **and** delivered the hashrate its frequency
implies.

## What differs between boards

All of it lives in `profiles.py`, one entry per board.

| | Bitaxe | Hammer BC01 | Hammer BC04 |
|---|---|---|---|
| Core voltage | 1000–1400 mV, step 20 | **100–130 cV**, step 1 | **400–480 cV**, step 4 |
| ASIC domains | 1 | 1 | **4 in series** |
| Input rail | ~5 V | **~15 V**, USB-PD | **~12 V**, barrel jack |
| Power ceiling | 40 W, barrel jack | **negotiated PD contract** | **110 W, fixed** |
| Chip temp cap | 66 °C | 62 °C | 62 °C |
| Error rate from | `errorPercentage` | `hwErrorCount` / `noncesFound` | same counters |
| Authentication | none | required | required |
| Default window | 10 min | **20 min** | **10 min** |

Five of those are not preferences.

**The input rail ends the run if it is wrong.** A BC01 reports about 14900 mV.
Against a 4800–5500 window every sample lands out of range and each combination
aborts with `INPUT_VOLTAGE_OUT_OF_RANGE` before measuring anything.

**Voltage units differ.** BC01 core voltage is hundredths of a volt for one ASIC
domain — 120 means 1.20 V — and the firmware clamps outside 100–130 silently. A
step of 20 crosses the whole legal range.

**And the same unit can mean a different quantity.** A BC04 also reports
hundredths of a volt, but of four ASICs in series rather than one domain: 460 is
4.60 V, about 1.15 V each. The numbers look four times a BC01's and mean the
same thing, so moving one domain by 0.01 V means moving the string by 0.04 —
which is why the BC04 step is 4 where the BC01's is 1. A step of 1 there
measures four settings that are practically the same.

**A reported ceiling can be a constant.** The BC04 has no PD contract, and its
firmware's `VCORE_get_max_power()` returns a hardcoded `1.2*40` on every board —
so a BC04 reports a 48 W ceiling while drawing 77 W. Believing it fails every
combination on power before anything is measured. The BC04 profile therefore
carries a fixed ceiling derived from measurement, not read from the device. It
is not a supply nameplate; lower it with `--max-power` if yours is smaller.

**Power is a contract, not a budget.** A BC01 draws through a USB-PD contract
negotiated at boot. Exceeding it browns the board out rather than heating it, so
the ceiling is read from the device and held below with headroom.

**The error rate is computed, not read.** Stay Open reports lifetime counters, so
the difference between two reads gives the rate over exactly the window being
measured. A rolling average has to pick a window in firmware, and after a bad
combination it carries those failures into the next one's measurement.

## A caution about small denominators

The BC01 error gate divides by nonces the chip returned, and it returns roughly
thirteen a minute. A ten-minute window holds about 130 results, which places a
rate near a 3.5% ceiling only to within about a point.

That is why the BC01 window defaults to twenty minutes, and why the tool says
when a window was too short rather than stating a verdict it cannot support:

```
only 40 results in the window; the error rate is uncertain to about
+/-2.9% against a 3.5% ceiling -- lengthen the window
```

A BC04 does not have this problem. Four ASICs return about **280 results a
minute**, so a ten-minute window holds roughly 2800 and places the rate to a
few tenths of a point rather than to a point or so.

The hashrate estimate improves too, but less than that suggests, and it is
worth being precise about how much. A single `--check` measured 5214 GH/s
against 5222 expected — 99.8%, with measured and rated efficiency agreeing to
0.03 J/TH, where two BC01 runs differed by 0.85. But across a sweep the
residual noise is still enough to invert two neighbouring settings: 452cV
measured 5060 GH/s and 448cV measured 5107, which is voltage going down and
hashrate going up. That is not physical.

So the caution below stands on this board as well. The measured J/TH column
from that run reads 14.52, 14.26, 14.64, 14.01, 14.23 — up and down — while
the rated column falls cleanly at 14.77, 14.53, 14.18, 13.70, 13.43. Quote the
rated figure when comparing settings, on either board.

## Modes

| Situation | Mode | What it does |
|---|---|---|
| Healthy miner, want lower power | `--mode efficiency` | Holds frequency, lowers voltage while errors stay clear and hashrate holds |
| Fresh miner, want the best setting | `--mode grid` (default) | Full sweep |
| Unstable, throwing errors | `--mode refine` | Walks voltage up until errors clear, then back down for efficiency |
| Just want to know how it is | `--check` | Read-only, changes nothing |

`--dry-run` prints the plan and exits without touching the device.
`--soak N` watches the winning setting for N minutes at steady state and reports
temperature, error rate and hashrate — worth doing before trusting any result.

Ctrl+C at any point restores the best setting found so far, or the one you
started on.

## Requirements

```bash
pip install -r requirements.txt
```

`--password` can be replaced by the `MINER_API_PASSWORD` environment variable,
which keeps it out of shell history.

## Tests

```bash
python -m pytest tests/
```

126 tests over the decision logic. No hardware needed.

## Risk

This applies voltages and frequencies to your hardware and restarts it
repeatedly. Safeguards are in place — thermal ceilings, a power ceiling, read-back
verification, restore on exit — but running hardware away from its shipped
settings is your decision and your risk. The defaults only ever lower voltage
from where you started.

## Credit and licence

GPL-3.0. Descends from
[mrv777/Bitaxe-Hashrate-Benchmark](https://github.com/mrv777/Bitaxe-Hashrate-Benchmark)
via an error-aware fork. The full chain and what each layer contributed is in
[PROVENANCE.md](PROVENANCE.md) — the statistics and decision logic come from that
fork and are largely unchanged; what this repository adds is where the numbers
come from and which boards it can read them off.
