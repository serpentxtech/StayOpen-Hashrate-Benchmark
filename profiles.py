"""Per-board limits and telemetry sources.

The benchmark used to carry one board's numbers as module constants: core
voltage in millivolts between 1000 and 1400, an input rail expected to sit near
5 V, forty watts because of the barrel jack. Every one of those is wrong on a
Hammer BC01, and the input-voltage check is wrong in a way that ends the run --
a BC01 reports about 14900 mV, lands outside the window on every sample, and
fails each combination with INPUT_VOLTAGE_OUT_OF_RANGE before it measures
anything.

So the numbers live here instead, one entry per board, and the tool reads them
rather than knowing them.

Two boards differ in more than limits:

*Where the error rate comes from.* AxeOS reports `errorPercentage` directly, a
rolling figure the firmware maintains. Stay Open reports lifetime counters
(`hwErrorCount`, `noncesFound`) and leaves the arithmetic to the caller, which
is better for this purpose: a benchmark wants the rate over one combination's
window, and a difference between two reads gives exactly that. A rolling
average would have to guess at a window, and after a bad combination it stays
polluted for as long as its memory lasts.

*What limits power.* A Bitaxe on a barrel jack is limited by heat. A BC01 draws
through a USB-PD contract negotiated at boot, so the ceiling is what the adapter
agreed to supply. Passing it is a brownout, not a warm chip, and the response is
the same as for heat: lower the frequency, do not add voltage.
"""

# Voltage units differ per board, and the difference matters: an increment of 20
# is a sensible step in millivolts and crosses a BC01's entire legal range twice.
PROFILES = {
    "bitaxe": {
        "label": "Bitaxe (BM1370 / Gamma and similar)",
        "voltage_unit": "mV",
        "voltage_min": 1000,
        "voltage_max": 1400,
        "voltage_step": 20,
        "voltage_default": 1150,
        "frequency_min": 400,
        "frequency_max": 1200,
        "frequency_step": 25,
        "frequency_default": 500,
        # 5 V rail, reported in millivolts
        "input_voltage_min": 4800,
        "input_voltage_max": 5500,
        "max_power": 40,          # barrel jack
        "max_temp": 66,
        "max_vr_temp": 86,
        "error_source": "rolling",   # firmware reports errorPercentage
        "auth": False,
        "power_limit_source": "fixed",
        "benchmark_time": 600,
    },
    "bc01": {
        "label": "Hammer BC01 (single BM1370, USB-PD)",
        # Hundredths of a volt for ONE ASIC domain. The firmware clamps outside
        # 100-130 silently, so a step sized for millivolts would benchmark the
        # same clamped setting over and over.
        "voltage_unit": "cV",
        "voltage_min": 100,
        "voltage_max": 130,
        "voltage_step": 1,
        "voltage_default": 120,
        "frequency_min": 400,
        "frequency_max": 800,
        "frequency_step": 25,
        "frequency_default": 750,
        # 15 V PD contract, reported in millivolts. The window is wide because
        # the sink can legitimately negotiate 9 V if the adapter cannot hold 15.
        "input_voltage_min": 8000,
        "input_voltage_max": 16000,
        "max_power": 30,          # overridden from the negotiated contract
        "max_temp": 62,           # firmware cuts the hashboard at 71
        "max_vr_temp": 86,
        "error_source": "counters",  # hwErrorCount / noncesFound deltas
        "auth": True,
        "power_limit_source": "pd_contract",
        # Longer than the Bitaxe default on purpose. The gate divides by nonces
        # the chip returned, and a BC01 returns roughly thirteen a minute, so a
        # ten-minute window holds about 130 results -- enough to place a rate
        # near a 3.5% ceiling only to within a point or so. Twenty minutes
        # roughly halves that uncertainty. errors.resolution_warning() reports
        # when a window was too short to resolve the ceiling regardless.
        "benchmark_time": 1200,
    },
    "bc04": {
        "label": "Hammer BC04 (four BM1370 in series, barrel jack)",
        # Hundredths of a volt, like the BC01 -- but of the whole series string,
        # not one domain. 460 is 4.60 V across four ASICs, about 1.15 V each. So
        # the numbers look four times a BC01's and mean the same thing, and a
        # step has to be four times as large to move a domain by the same amount:
        # 4 here is the BC01's 1.
        "voltage_unit": "cV",
        "voltage_min": 400,       # 1.00 V per domain
        "voltage_max": 480,       # 1.20 V per domain; parse_config clamps here
        "voltage_step": 4,        # 0.01 V per domain
        "voltage_default": 460,
        "frequency_min": 400,
        "frequency_max": 800,
        "frequency_step": 25,
        "frequency_default": 640,
        # 12 V barrel jack, reported in millivolts. Measured 12.30 V idle and
        # 12.125 V under 85 W, so the window is the supply's tolerance rather
        # than a negotiation range.
        "input_voltage_min": 10500,
        "input_voltage_max": 13500,
        # Not read from the device. VCORE_get_max_power() returns a hardcoded
        # 1.2*40 on every board, so a BC04 reports a 48 W ceiling while drawing
        # 77 W -- treating that as a limit fails every combination before it is
        # measured. This figure is derived instead: 640 MHz at 460 draws 77 W,
        # and the vendor's own top setting of 750/470 works out near 94 W, so
        # 110 leaves headroom above anything the board ships with. It is not a
        # supply nameplate. Lower it with --max-power if yours is smaller.
        "max_power": 110,
        "max_temp": 62,           # firmware cuts the hashboard at 71
        "max_vr_temp": 86,
        "error_source": "counters",  # hwErrorCount / noncesFound deltas
        "auth": True,
        "power_limit_source": "fixed",
        # Ten minutes is plenty here, unlike on a BC01. Four ASICs return about
        # 280 results a minute against a BC01's thirteen, so this window holds
        # roughly 2800 -- enough to place the error rate against a 3.5% ceiling
        # to a few tenths of a point.
        "benchmark_time": 600,
    },
}

# Kept in the same shape as the board entries so a caller can treat an unknown
# board as a board rather than as a special case.
DEFAULT_PROFILE = "bitaxe"


def get(name):
    """Return a copy of a profile, so a caller adjusting one value at runtime
    (a negotiated power ceiling, say) cannot alter the table for everyone."""
    key = (name or DEFAULT_PROFILE).lower()
    if key not in PROFILES:
        raise KeyError("unknown board %r; known: %s"
                       % (name, ", ".join(sorted(PROFILES))))
    return dict(PROFILES[key])


def names():
    return sorted(PROFILES)


def detect(info):
    """Guess the board from a /api/system/info payload.

    Stay Open reports DeviceModel; AxeOS does not. Anything unrecognised falls
    back to the Bitaxe profile, which is what the tool assumed before profiles
    existed -- an unknown board behaves exactly as it used to rather than
    refusing to run.
    """
    if not isinstance(info, dict):
        return DEFAULT_PROFILE
    model = str(info.get("DeviceModel") or "").strip().lower()
    if model.startswith("bc01"):
        return "bc01"
    if model.startswith("bc04"):
        return "bc04"
    if model:
        # A Hammer board we have no measured limits for. Say so rather than
        # quietly applying another board's voltage range to it.
        return model
    return DEFAULT_PROFILE


def negotiated_power_limit(info, profile):
    """The power ceiling to enforce, in watts.

    On a PD board the adapter's contract is the real limit and the firmware
    reports it. Leave headroom: the reported figure is what the supply agreed
    to, and running a benchmark right at the contract is how a combination ends
    in a brownout rather than a measurement.
    """
    if profile.get("power_limit_source") != "pd_contract":
        return profile["max_power"]
    reported = info.get("maxPower") if isinstance(info, dict) else None
    if isinstance(reported, (int, float)) and reported > 0:
        return min(profile["max_power"], reported * 0.85)
    return profile["max_power"]
