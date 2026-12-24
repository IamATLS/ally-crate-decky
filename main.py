import glob
import os
import decky
import profiles
import lighting
import asyncio

FW = "/sys/class/firmware-attributes/asus-armoury/attributes"
PROFILE = "/sys/firmware/acpi/platform_profile"
LIMITS = ("ppt_pl1_spl", "ppt_pl2_sppt", "ppt_pl3_fppt")

def read(path):
    try:
        with open(path) as f:
            return f.read().strip()
    except OSError:
        return None

def write(path, value):
    try:
        with open(path, "w") as f:
            f.write(str(value))
        return True
    except OSError as e:
        decky.logger.error(f"write {path}={value}: {e}")
        return False

def first(pattern):
    found = sorted(glob.glob(pattern))
    return found[0] if found else None

def num(path):
    value = read(path) if path else None
    return int(value) if value and value.lstrip("-").isdigit() else None

def battery(name):
    return first(f"/sys/class/power_supply/BAT*/{name}")

def tdp_range():
    base = f"{FW}/ppt_pl1_spl"
    return num(f"{base}/current_value"), num(f"{base}/min_value"), num(f"{base}/max_value")

def led_dir():
    for path in sorted(glob.glob("/sys/class/leds/*rgb*")):
        if "ally" in path or "joystick" in path:
            return path
    return None

def pad_dir():
    for path in sorted(glob.glob("/sys/bus/hid/devices/*:0B05:*")):
        if glob.glob(f"{path}/*vibration_intensity") or glob.glob(f"{path}/gamepad_mode"):
            return path
    return None

def stick_file(pad, side):
    return first(f"{pad}/axis_xy_{side}/deadzone") or first(f"{pad}/joystick_{side}/deadzone")

def apply_pad(pad):
    path = first(f"{pad}/apply_all")
    return write(path, 1) if path else True

def pad_state():
    pad = pad_dir()
    if not pad:
        return None
    vib = (read(first(f"{pad}/*vibration_intensity") or "") or "").split()
    zones = {}
    for side in ("left", "right"):
        values = (read(stick_file(pad, side) or "") or "").split()
        zones[side] = int(values[0]) if values else None
    modes = (read(f"{pad}/gamepad_mode_index") or "").split()
    return {
        "mode": read(f"{pad}/gamepad_mode"),
        "modes": modes or (["1", "2", "3"] if read(f"{pad}/gamepad_mode") else []),
        "vibration": int(vib[0]) if vib else None,
        "deadzone_left": zones["left"], "deadzone_right": zones["right"],
    }

class Plugin:
    async def get_state(self):
        tdp, low, high = tdp_range()
        temp = fan = None
        for hw in glob.glob("/sys/class/hwmon/hwmon*"):
            if read(f"{hw}/name") == "k10temp":
                temp = num(f"{hw}/temp1_input")
            fan = fan or num(f"{hw}/fan1_input")
        return {
            "profile": read(PROFILE),
            "profiles": (read(f"{PROFILE}_choices") or "").split(),
            "tdp": tdp, "tdp_min": low, "tdp_max": high,
            "charge_limit": num(battery("charge_control_end_threshold")),
            "battery": num(battery("capacity")),
            "temp": temp // 1000 if temp else None,
            "fan": fan,
            "pad": pad_state(),
            "rgb": led_dir() is not None,
        }

    async def set_profile(self, name: str):
        choices = (read(f"{PROFILE}_choices") or "").split()
        return name in choices and write(PROFILE, name)

    async def set_tdp(self, watts: int):
        _, low, high = tdp_range()
        if low is None or high is None:
            return False
        watts = max(low, min(high, int(watts)))
        ok = True
        for attr in LIMITS:
            base = f"{FW}/{attr}"
            lo, hi = num(f"{base}/min_value"), num(f"{base}/max_value")
            if lo is not None and hi is not None:
                ok = write(f"{base}/current_value", max(lo, min(hi, watts))) and ok
        return ok

    async def set_charge_limit(self, percent: int):
        path = battery("charge_control_end_threshold")
        return bool(path) and write(path, max(60, min(100, int(percent))))

    light_task = None

    def stop_light(self):
        if self.light_task:
            self.light_task.cancel()
            self.light_task = None

    async def get_light(self):
        led = led_dir()
        saved = profiles.load().get("_light") or {}
        cfg = {"effect": "static", "hue1": 0, "hue2": 240, "sat": 100, "speed": 3, **saved}
        cfg["zones"] = (read(f"{led}/multi_index") or "").split().count("rgb") if led else 0
        return cfg

    async def set_light(self, changes: dict):
        cfg = {**(await self.get_light()), **changes}
        led = led_dir()
        if not led or cfg["effect"] not in lighting.EFFECTS:
            return False
        data = profiles.load()
        data["_light"] = {k: v for k, v in cfg.items() if k != "zones"}
        profiles.save(data)
        self.stop_light()
        index = (read(f"{led}/multi_index") or "").split()
        if not index:
            return False
        self.light_task = asyncio.get_running_loop().create_task(
            lighting.run(cfg, index, lambda v: write(f"{led}/multi_intensity", v)))
        return True

    async def set_brightness(self, percent: int):
        led = led_dir()
        top = num(f"{led}/max_brightness") if led else None
        if top is None:
            return False
        return write(f"{led}/brightness", round(top * max(0, min(100, int(percent))) / 100))

    async def set_vibration(self, value: int):
        pad = pad_dir()
        path = first(f"{pad}/*vibration_intensity") if pad else None
        if not path:
            return False
        value = max(0, min(64, int(value)))
        return write(path, f"{value} {value}") and apply_pad(pad)

    async def set_deadzone(self, side: str, value: int):
        pad = pad_dir()
        if not pad or side not in ("left", "right"):
            return False
        path = stick_file(pad, side)
        parts = (read(path) or "").split() if path else []
        if len(parts) != 2:
            return False
        inner = max(0, min(40, int(value)))
        outer = max(inner, min(64, int(parts[1]) or 64))
        return write(path, f"{inner} {outer}") and apply_pad(pad)

    async def set_pad_mode(self, mode: str):
        pad = pad_dir()
        state = pad_state()
        if not state or mode not in state["modes"]:
            return False
        return write(f"{pad}/gamepad_mode", mode)

    async def get_profile(self, key: str):
        data = profiles.load()
        return data.get(key) or data.get("global") or {"mode": "performance", "fan": "default", "tdp": None}

    async def update_profile(self, key: str, changes: dict):
        data = profiles.load()
        data[key] = {**(await self.get_profile(key)), **changes}
        profiles.save(data)
        return await self.apply_profile(key)

    async def apply_profile(self, key: str):
        profile = await self.get_profile(key)
        choices = (read(f"{PROFILE}_choices") or "").split()
        name = next((n for n in profiles.MODES.get(profile["mode"], []) if n in choices), None)
        ok = bool(name) and await self.set_profile(name)
        if profile["mode"] == "manual" and profile.get("tdp"):
            ok = await self.set_tdp(profile["tdp"]) and ok
        # changing the platform profile resets fan curves, so apply them last
        return profiles.set_fan(profile["fan"], write) and ok

    async def get_buttons(self):
        pad = pad_dir()
        return {b: read(f"{pad}/btn_{b}/remap") for b in profiles.BUTTONS
                if pad and os.path.exists(f"{pad}/btn_{b}/remap")}

    async def set_button(self, button: str, action: str):
        pad = pad_dir()
        if not pad or button not in profiles.BUTTONS:
            return False
        return write(f"{pad}/btn_{button}/remap", action) and apply_pad(pad)

    async def _main(self):
        decky.logger.info("Ally Crate loaded")
        if profiles.load().get("_light"):
            await self.set_light({})

    async def _unload(self):
        self.stop_light()
        decky.logger.info("Ally Crate unloaded")
