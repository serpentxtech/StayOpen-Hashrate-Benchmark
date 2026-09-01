# Stay Open Hashrate Benchmark

Finds the voltage and frequency a miner actually runs best at — judged on
hardware error rate and delivered hashrate, not on the headline number.

Works on Bitaxe-family boards and on Hammer BC01 miners running
[Stay Open firmware](https://github.com/SerpentXSF/StayOpen-Miner-Firmware).

```bash
pip install -r requirements.txt

# Bitaxe (board detected automatically)
python stayopen_benchmark.py 192.168.1.50

# Hammer BC01 on Stay Open firmware
python stayopen_benchmark.py 192.168.1.50 --password YOURPASS --mode efficiency --voltage-step 2 --soak 20
```

---

## Measured on a BC01

One unit, Stay Open firmware, 750 MHz held fixed, 20-minute window per setting,
20-minute soak on the winner. **This is one chip — treat it as a starting point,
not a specification.**

| Core voltage | Hashrate | Efficiency | Power | Chip | VR | HW errors |
|---|---|---|---|---|---|---|
| 120 cV (stock) | 1494 GH/s | 16.61 J/TH | **24.8 W** | 55.9 °C | 63.9 °C | 0.00% |
| 118 cV | 1501 GH/s | 15.70 J/TH | 23.6 W | 54.3 °C | 62.4 °C | 0.00% |
| 116 cV | 1483 GH/s | 15.30 J/TH | 22.7 W | 54.7 °C | 62.8 °C | 0.00% |
| **114 cV** | 1528 GH/s | **13.92 J/TH** | **21.3 W** | 52.0 °C | 59.9 °C | 0.00% |
| 112 cV — rejected | 1360 GH/s | 14.85 J/TH | 20.2 W | 50.4 °C | 58.2 °C | 0.00% |

**114 cV took power from 24.8 W to 21.3 W, a 14% cut**, and held it through a
20-minute soak at 53–54 °C with no errors.

Two honest notes on that table. The power figures are solid — power was
averaged with the warmup excluded throughout. The hashrate column was measured
before the warmup fix below and carries some contamination, so read the
efficiency column as approximately correct and the ranking as reliable rather
than the decimals as exact.

## The finding worth reading before you tune anything

**Every setting in that table reported 0.00% hardware errors — including the one
that was rejected.**

At 112 cV the chip lost 11% of its hashrate and produced no errors at all. It
did not fail loudly. It quietly stopped delivering, and an operator watching
only the error rate would have taken it as fine.

On this silicon an undervolt past the limit is a **silent hashrate loss, not an
error storm.** That is why every gate here checks delivered hashrate against
what the frequency should produce, why the soak measures hashrate as well as
temperature, and why "no errors" on its own is not evidence that a setting is
good.

---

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

| | Bitaxe | Hammer BC01 |
|---|---|---|
| Core voltage | 1000–1400 mV, step 20 | **100–130 cV**, step 1 |
| Input rail | ~5 V | **~15 V**, USB-PD |
| Power ceiling | 40 W, barrel jack | **negotiated PD contract** |
| Chip temp cap | 66 °C | 62 °C |
| Error rate from | `errorPercentage` | `hwErrorCount` / `noncesFound` |
| Authentication | none | required |
| Default window | 10 min | **20 min** |

Four of those are not preferences.

**The input rail ends the run if it is wrong.** A BC01 reports about 14900 mV.
Against a 4800–5500 window every sample lands out of range and each combination
aborts with `INPUT_VOLTAGE_OUT_OF_RANGE` before measuring anything.

**Voltage units differ.** BC01 core voltage is hundredths of a volt for one ASIC
domain — 120 means 1.20 V — and the firmware clamps outside 100–130 silently. A
step of 20 crosses the whole legal range.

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
