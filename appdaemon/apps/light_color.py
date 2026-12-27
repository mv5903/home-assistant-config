"""Shared color math: which white the lights should be for the sun's height.

Not an app itself. Other apps import it.
Warm 2000 K when the sun is 6 degrees below the horizon, up to 5110 K at 20 degrees.
"""

from math import log

LOW_SUN, HIGH_SUN = -6, 20
WARMEST, COOLEST = 2000, 5110


def exact_kelvin(elevation):
    sun = max(LOW_SUN, min(HIGH_SUN, elevation))
    return WARMEST + (COOLEST - WARMEST) * (sun - LOW_SUN) / (HIGH_SUN - LOW_SUN)


def sun_kelvin(elevation):
    """Color temperature in kelvin for bulbs that support it."""
    return round(exact_kelvin(elevation))


def sun_rgbw(elevation):
    """The same white for RGBW strips, with the shared part moved to the white LED."""
    t = exact_kelvin(elevation) / 100  # always 20 to 51.1, so red is always full
    red = 255
    green = _byte(99.4708025861 * log(t) - 161.1195681661)
    blue = _byte(138.5177312231 * log(t - 10) - 305.0447927307) if t > 19 else 0
    white = min(red, green, blue)
    return [red - white, green - white, blue - white, white]


def _byte(value):
    return int(max(0, min(255, value)))


def sun_white(elevation, color_modes, has_effects):
    """light.turn_on settings for this light, or None if it cannot show white."""
    if "color_temp" in color_modes:
        data = {"color_temp_kelvin": sun_kelvin(elevation)}
    elif "rgbw" in color_modes or "rgb" in color_modes:
        data = {"rgbw_color": sun_rgbw(elevation)}
    else:
        return None
    if has_effects:
        data["effect"] = "Solid"
    return data
