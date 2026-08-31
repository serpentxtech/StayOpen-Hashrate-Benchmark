# Stay Open Hashrate Benchmark

Finds the voltage and frequency a miner actually runs best at — judged on
hardware error rate first, efficiency second, and raw hashrate last.

Works on Bitaxe-family boards and on Hammer BC01 miners running
[Stay Open firmware](https://github.com/SerpentXSF/StayOpen-Miner-Firmware).

```bash
python stayopen_benchmark.py 192.168.1.50                      # Bitaxe, autodetected
python stayopen_benchmark.py 192.168.1.50 --password YOURPASS  # BC01
```

The board is detected from the device. `--board bc01` or `--board bitaxe`
overrides it.

## Why error rate first

The obvious way to tune a miner is to try settings and keep the fastest. That
picks badly. An aggressive undervolt can look excellent on hashrate and on J/TH
while the chip is throwing away a tenth of its work as hardware errors — the
hashrate figure is a rolling estimate, and it does not know the difference.

So each combination is measured for its error rate, anything above a ceiling is
discarded no matter how fast it looked, and the winner is the most efficient
setting that stayed under it.

## What differs between boards

Everything below is in `profiles.py`, one entry per board.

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
Against the Bitaxe window of 4800–5500 every sample lands out of range, and
after eight consecutive the combination aborts with
`INPUT_VOLTAGE_OUT_OF_RANGE` — every time, before anything is measured.

**Voltage units differ.** BC01 core voltage is hundredths of a volt for one ASIC
domain, and the firmware clamps outside 100–130 silently. A step of 20 crosses
the entire legal range and would benchmark the same clamped setting repeatedly.

**Power is a contract, not a budget.** A BC01 draws through a USB-PD contract
negotiated at boot. Exceeding it browns the board out rather than heating it, so
the ceiling is read from the device and held below with headroom.

**The error rate is computed, not read.** Stay Open reports lifetime counters
rather than a rolling percentage, and the difference between two reads gives the
rate over exactly the window being measured. That is the better arrangement: a
rolling average has to pick a window in firmware, and after a bad combination it
carries those failures into the next one's measurement.

## A caution about small denominators

The BC01 error gate divides by nonces the chip returned, and it returns roughly
thirteen a minute. A ten-minute window holds about 130 results, which places a
rate near a 3.5% ceiling only to within a point or so.

That is why the BC01 window defaults to twenty minutes, and why the tool reports
when a window was too short to resolve the ceiling instead of stating a
confident verdict it cannot support:

```
only 40 results in the window; the error rate is uncertain to about
+/-2.9% against a 3.5% ceiling -- lengthen the window
```

## Modes

| Situation | Mode | What it does |
|---|---|---|
| Fresh miner, want the best setting | `--mode grid` (default) | Full sweep |
| Unstable, throwing errors | `--mode refine` | Walks voltage up until errors clear, then back down for efficiency |
| Healthy, want lower power | `--mode efficiency` | Holds frequency, lowers voltage while errors stay clear |
| Just want to know how it is | `--check` | Read-only, changes nothing |

`--dry-run` prints the plan and exits without touching the device.

## Requirements

```bash
pip install -r requirements.txt
```

The password can go in `MINER_API_PASSWORD` instead of on the command line.

## Tests

```bash
python -m pytest tests/
```

The decision logic is pure and covered — no hardware needed.

## Credit and licence

GPL-3.0. Descends from
[mrv777/Bitaxe-Hashrate-Benchmark](https://github.com/mrv777/Bitaxe-Hashrate-Benchmark)
via an error-aware fork; the full chain and what each layer contributed is in
[PROVENANCE.md](PROVENANCE.md). The statistics and decision logic are from that
fork and are unchanged here — what this repository adds is where the numbers
come from.
