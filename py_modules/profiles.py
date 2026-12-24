import glob, json, os
import decky

FILE = os.path.join(decky.DECKY_PLUGIN_SETTINGS_DIR, "profiles.json")
TEMPS = [40, 50, 58, 66, 72, 78, 85, 92]
FANS = {"quiet": [0, 10, 20, 30, 40, 55, 80, 100],
        "cool": [20, 30, 45, 55, 70, 85, 100, 100],
        "full": [100] * 8}
# minimum fan percent per point, so a custom curve cannot cook the device
FLOOR = [0, 0, 0, 0, 30, 45, 70, 100]
MODES = {"silent": ["low-power", "quiet"], "performance": ["balanced"],
         "turbo": ["performance"], "manual": ["custom", "performance"]}
BUTTONS = ("m1", "m2")

def load():
    try:
        with open(FILE) as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}

def save(data):
    os.makedirs(os.path.dirname(FILE), exist_ok=True)
    with open(FILE + ".tmp", "w") as f:
        json.dump(data, f)
    os.replace(FILE + ".tmp", FILE)

def fan_dir():
    for hw in glob.glob("/sys/class/hwmon/hwmon*"):
        try:
            with open(f"{hw}/name") as f:
                if f.read().strip() == "asus_custom_fan_curve":
                    return hw
        except OSError:
            pass
    return None

def set_fan(curve, write):
    hw = fan_dir()
    if not hw:
        return curve == "default"
    ok = True
    for n in (1, 2):
        enable = f"{hw}/pwm{n}_enable"
        if not os.path.exists(enable):
            continue
        if curve == "default":
            ok = write(enable, 2) and ok
            continue
        for i, (temp, pct) in enumerate(zip(TEMPS, FANS[curve]), 1):
            pwm = max(pct, FLOOR[i - 1]) * 255 // 100
            ok = write(f"{hw}/pwm{n}_auto_point{i}_temp", temp) and ok
            ok = write(f"{hw}/pwm{n}_auto_point{i}_pwm", pwm) and ok
        ok = write(enable, 1) and ok
    return ok
