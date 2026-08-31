"""Turning what a board reports into an error rate for one setting.

Two firmwares answer the same question differently.

AxeOS maintains `errorPercentage` itself and reports a rolling figure. Read it
each sample, take a trimmed mean across the window, done -- which is what this
tool has always assumed.

Stay Open reports lifetime counters, `hwErrorCount` and `noncesFound`, and
leaves the arithmetic here. That is the better arrangement for a benchmark. A
rolling average has to pick a window in firmware, and whatever it picks is wrong
for somebody: too short and it swings, too long and it carries the previous
combination's failures into this one's measurement. Differences between two
reads give the rate over exactly the interval being measured, and nothing else.

A caution specific to the counters, and to the BC01 in particular. The
denominator is nonces the chip returned, not shares accepted by a pool, but it
is still small: a BC01 at 1.5 TH/s returns on the order of thirteen a minute. A
fifteen-second sample therefore holds about three, so a single sample's rate is
a coarse thing -- 0%, 25%, 33% -- and reading a gate off one is meaningless.

Both are produced for that reason. The rate over the whole window, taken from
first and last cumulative reads, has the largest denominator available and is
what the gate should use. The per-sample series exists so the variance
machinery can judge how settled the reading is, which is a question about
spread rather than about level.
"""


def _num(v):
    if isinstance(v, bool) or not isinstance(v, (int, float)):
        return None
    return v


def read_counters(info):
    """(hardware errors, nonces) as lifetime totals, or None if unreported."""
    if not isinstance(info, dict):
        return None
    errs = _num(info.get("hwErrorCount"))
    nonces = _num(info.get("noncesFound"))
    if errs is None or nonces is None:
        return None
    return (int(errs), int(nonces))


def read_rolling(info):
    """The firmware's own rolling error percentage, or None if unreported."""
    if not isinstance(info, dict):
        return None
    return _num(info.get("errorPercentage"))


def rate_from_delta(first, last):
    """Error rate in percent between two (errors, nonces) reads.

    None when nothing was produced in the interval -- a chip that returned
    neither a nonce nor an error has not been measured, and calling that zero
    errors would pass a setting that is simply dead.
    """
    if not first or not last:
        return None
    d_err = max(0, last[0] - first[0])
    d_nonce = max(0, last[1] - first[1])
    total = d_err + d_nonce
    if total <= 0:
        return None
    return 100.0 * d_err / total


def per_sample_series(counter_reads):
    """Per-interval rates from consecutive cumulative reads.

    Feeds the spread calculations only. Intervals that produced nothing are
    dropped rather than recorded as zero, so a stall reads as missing data
    instead of as a run of perfect samples.
    """
    out = []
    for a, b in zip(counter_reads, counter_reads[1:]):
        r = rate_from_delta(a, b)
        if r is not None:
            out.append(r)
    return out


def window_denominator(first, last):
    """How many results the window rate was computed over.

    Reported so a verdict can be read with its own precision in view: a 3.5%
    ceiling judged against forty results is a different statement from the same
    ceiling judged against four hundred.
    """
    if not first or not last:
        return 0
    return max(0, last[0] - first[0]) + max(0, last[1] - first[1])


def resolution_warning(denominator, ceiling):
    """A warning string when the window is too small to resolve the ceiling.

    With n results the standard error of a rate near the ceiling is roughly
    sqrt(p(1-p)/n). If that is a large fraction of the ceiling itself, the gate
    is deciding on noise, and the honest response is to say so and lengthen the
    window rather than report a confident verdict.
    """
    if denominator <= 0:
        return "no results in the window; the error rate is unmeasured"
    p = max(ceiling, 0.1) / 100.0
    se = (p * (1 - p) / denominator) ** 0.5 * 100.0
    if se > ceiling * 0.5:
        return ("only %d results in the window; the error rate is uncertain to "
                "about +/-%.1f%% against a %.1f%% ceiling -- lengthen the window"
                % (denominator, se, ceiling))
    return None
