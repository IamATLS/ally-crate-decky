import { useEffect, useState } from "react";
import { DropdownItem, PanelSection, PanelSectionRow, SliderField } from "@decky/ui";
import { callable } from "@decky/api";

export type Pad = {
  mode: string | null; modes: string[]; vibration: number | null;
  deadzone_left: number | null; deadzone_right: number | null;
};

type Light = { effect: string; hue1: number; hue2: number; sat: number; speed: number; zones: number };
const getLight = callable<[], Light>("get_light");
const setLightCfg = callable<[changes: Partial<Light>], boolean>("set_light");
const setBrightness = callable<[percent: number], boolean>("set_brightness");
const setVibration = callable<[value: number], boolean>("set_vibration");
const setDeadzone = callable<[side: string, value: number], boolean>("set_deadzone");
const setPadMode = callable<[mode: string], boolean>("set_pad_mode");

const EFFECTS = { static: "Solid", dual: "Dual color", gradient: "Gradient", wave: "Wave",
  breathing: "Breathing", cycle: "Color cycle" };
const SLIDERS = [
  ["hue1", "Color 1 (hue)", 0, 355, 5], ["hue2", "Color 2 (hue)", 0, 355, 5],
  ["sat", "Saturation", 0, 100, 5], ["speed", "Speed", 1, 8, 1],
] as const;
const MODES: Record<string, string> = { "1": "Gamepad", "2": "WASD", "3": "Mouse" };

type Props = { rgb: boolean; pad: Pad | null; report: (ok: boolean) => void; refresh: () => void };

export function Extras({ rgb, pad, report, refresh }: Props) {
  const [cfg, setCfg] = useState<Light>();
  useEffect(() => { getLight().then(setCfg); }, []);
  const [light, setLight] = useState(100);
  const send = (job: Promise<boolean>) => job.then(report).then(refresh);

  return (
    <>
      <PanelSection title="Lighting">
        {!rgb && <PanelSectionRow>No RGB interface found on this system.</PanelSectionRow>}
        {rgb && cfg && (
          <>
            <PanelSectionRow>
              <DropdownItem label="Effect" selectedOption={cfg.effect}
                rgOptions={Object.entries(EFFECTS).map(([data, label]) => ({ data, label }))}
                onChange={(o) => { setCfg({ ...cfg, effect: o.data }); send(setLightCfg({ effect: o.data })); }} />
            </PanelSectionRow>
            {SLIDERS.filter(([key]) =>
              key === "hue2" ? ["dual", "gradient", "wave"].includes(cfg.effect)
              : key === "speed" ? ["wave", "breathing", "cycle"].includes(cfg.effect)
              : !(key === "hue1" && cfg.effect === "cycle")
            ).map(([key, label, min, max, step]) => (
              <PanelSectionRow key={key}>
                <SliderField label={label} value={cfg[key]} min={min} max={max} step={step} showValue
                  onChange={(v) => { setCfg({ ...cfg, [key]: v }); send(setLightCfg({ [key]: v })); }} />
              </PanelSectionRow>
            ))}
            {cfg.zones < 2 && <PanelSectionRow>This driver has one lighting zone, so both sticks show the same color.</PanelSectionRow>}
            <PanelSectionRow>
              <SliderField label="Brightness (%)" value={light} min={0} max={100} step={10} showValue
                onChange={(v) => { setLight(v); send(setBrightness(v)); }} />
            </PanelSectionRow>
          </>
        )}
      </PanelSection>

      <PanelSection title="Controller">
        {!pad && <PanelSectionRow>No controller settings found on this kernel.</PanelSectionRow>}
        {pad && pad.modes.length > 0 && (
          <PanelSectionRow>
            <DropdownItem label="Input mode" selectedOption={pad.mode}
              rgOptions={pad.modes.map((m) => ({ data: m, label: MODES[m] ?? m }))}
              onChange={(o) => send(setPadMode(o.data as string))} />
          </PanelSectionRow>
        )}
        {pad?.vibration != null && (
          <PanelSectionRow>
            <SliderField label="Vibration strength" value={pad.vibration} min={0} max={64} step={8} showValue
              onChange={(v) => send(setVibration(v))} />
          </PanelSectionRow>
        )}
        {(["left", "right"] as const).map((side) => {
          const value = pad?.[`deadzone_${side}`];
          return value != null && (
            <PanelSectionRow key={side}>
              <SliderField label={`${side === "left" ? "Left" : "Right"} stick deadzone`} value={value}
                min={0} max={40} step={2} showValue onChange={(v) => send(setDeadzone(side, v))} />
            </PanelSectionRow>
          );
        })}
      </PanelSection>
    </>
  );
}
