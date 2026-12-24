import asyncio, colorsys, math

EFFECTS = ("static", "dual", "gradient", "wave", "breathing", "cycle")
ANIMATED = ("wave", "breathing", "cycle")

def rgb(hue, sat=100):
    return tuple(round(v * 255) for v in colorsys.hsv_to_rgb((hue % 360) / 360, sat / 100, 1))

def mix(a, b, t):
    return tuple(round(x + (y - x) * t) for x, y in zip(a, b))

def frame(cfg, zones, t):
    a, b = rgb(cfg["hue1"], cfg["sat"]), rgb(cfg["hue2"], cfg["sat"])
    effect = cfg["effect"]
    if effect == "dual":  # first half of the zones = one stick
        return [a if i < zones / 2 else b for i in range(zones)] if zones > 1 else [a]
    if effect == "gradient":
        return [mix(a, b, i / max(1, zones - 1)) for i in range(zones)]
    if effect == "wave":
        return [mix(a, b, (math.sin(t * 2 - i * 2 * math.pi / zones) + 1) / 2) for i in range(zones)]
    if effect == "breathing":
        level = 0.1 + 0.9 * (math.sin(t * 2) + 1) / 2
        return [mix((0, 0, 0), a, level)] * zones
    if effect == "cycle":
        return [rgb(t * 60, cfg["sat"])] * zones
    return [a] * zones

async def run(cfg, index, write):
    """index = tokens of multi_index; write takes the multi_intensity string."""
    packed = "rgb" in index
    zones = len(index) if packed else 1
    t = 0.0
    while True:
        colors = frame(cfg, zones, t)
        if packed:
            values = [(r << 16) | (g << 8) | b for r, g, b in colors]
        else:
            named = dict(zip(("red", "green", "blue"), colors[0]))
            values = [named.get(c, 0) for c in index]
        if not write(" ".join(map(str, values))) or cfg["effect"] not in ANIMATED:
            return
        await asyncio.sleep(0.1)
        t += 0.1 * cfg["speed"] / 3
