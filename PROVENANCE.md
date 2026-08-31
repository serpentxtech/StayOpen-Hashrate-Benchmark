# Provenance

This tool is the third link in a chain, and every link is GPL-3.0.

```
mrv777/Bitaxe-Hashrate-Benchmark
        the original: sweeps voltage and frequency, picks the highest hashrate
    |
    v
SerpentX/Bitaxe-Hashrate-Benchmark  (error-aware fork)
        adds hardware error-rate measurement and gates selection on it, plus
        refine / efficiency / check modes, adaptive windows, thermal margins
    |
    v
SerpentX/StayOpen-Hashrate-Benchmark  (this repository)
        adds board profiles, authentication, USB-PD power ceilings, and an
        error rate derived from counters for firmware that reports those
```

## What each layer contributed

**mrv777/Bitaxe-Hashrate-Benchmark** — the original tool and the approach: sweep
combinations, measure each over a stable window, restore the best. The sweep
structure, the CSV/JSON output and the restore-on-exit behaviour descend from it
directly.

**The error-aware fork** — the observation that highest hashrate is the wrong
thing to select on. An aggressive undervolt can look excellent on hashrate and
J/TH while the chip throws double-digit hardware errors, and the original picks
exactly that setting. The fork measures the error rate per combination, gates on
it, and selects the most efficient setting that stays under a ceiling. Almost
everything statistical here — trimmed means, the confidence band, the adaptive
window for noisy chips, the thermal margins, the cooling-limited verdict — comes
from that layer and is untouched.

**This repository** — makes it work on more than one board:

- Board limits and telemetry sources moved out to `profiles.py`.
- Authentication (`transport.py`) for firmware that requires it.
- Power ceiling taken from a negotiated USB-PD contract rather than assumed.
- Error rate derived from lifetime counters (`errors.py`) on firmware that
  reports counters instead of a rolling percentage.

The decision logic was not changed. What changed is where the numbers come from.

## Why it is a separate repository

The upstream fork targets one board and its assumptions are correct for it. This
one has to hold two boards' worth of assumptions at once and be honest about
which apply, which is a different shape of program. Keeping them apart means the
Bitaxe tool stays simple for people with Bitaxes.

## Licence

GPL-3.0, the same as both upstreams. The full text is in [LICENSE](LICENSE).
Changes made here are described above and marked in the source; anyone is free
to take them further under the same terms.
