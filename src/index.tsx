import { useEffect, useState } from "react";
import { DropdownItem, Field, Router, PanelSection, PanelSectionRow, SliderField, staticClasses } from "@decky/ui";
import { callable, definePlugin, toaster } from "@decky/api";
import { FaTachometerAlt } from "react-icons/fa";
import { Extras, Pad } from "./Extras";

type State = {
  profile: string | null; profiles: string[];
  tdp: number | null; tdp_min: number | null; tdp_max: number | null;
  charge_limit: number | null; battery: number | null; temp: number | null; fan: number | null;
  pad: Pad | null; rgb: boolean;
};

const getState = callable<[], State>("get_state");
type Profile = { mode: string; fan: string; tdp: number | null };
const getProfile = callable<[key: string], Profile>("get_profile");
const updateProfile = callable<[key: string, changes: Partial<Profile>], boolean>("update_profile");
const applyProfile = callable<[key: string], boolean>("apply_profile");
const getButtons = callable<[], Record<string, string>>("get_buttons");
const setButton = callable<[button: string, action: string], boolean>("set_button");
const setChargeLimit = callable<[percent: number], boolean>("set_charge_limit");

const gameKey = () => String(Router.MainRunningApp?.appid ?? "global");
const gameName = () => Router.MainRunningApp?.display_name ?? "All games";
const options = (map: Record<string, string>) => Object.entries(map).map(([data, label]) => ({ data, label }));
const MODES = { silent: "Silent", performance: "Performance", turbo: "Turbo", manual: "Manual" };
const FANS = { default: "Firmware default", quiet: "Quiet", cool: "Cool", full: "Full speed" };
const ACTIONS = { kb_m1: "M1", kb_m2: "M2", pad_a: "A", pad_b: "B", pad_x: "X", pad_y: "Y",
  pad_ls: "Left stick click", pad_rs: "Right stick click", media_screenshot: "Screenshot",
  media_show_keyboard: "Show keyboard" };

const report = (ok: boolean) => {
  if (!ok) toaster.toast({ title: "Ally Crate", body: "The device rejected that change" });
};

function Content() {
  const [s, setS] = useState<State>();
  const [profile, setP] = useState<Profile>();
  const [buttons, setButtons] = useState<Record<string, string>>({});
  const refresh = () => {
    getState().then(setS).catch(() => report(false));
    getProfile(gameKey()).then(setP);
  };
  const change = (c: Partial<Profile>) => updateProfile(gameKey(), c).then(report).then(refresh);
  useEffect(() => {
    refresh();
    getButtons().then(setButtons);
    const id = setInterval(refresh, 2000);
    return () => clearInterval(id);
  }, []);
  if (!s || !profile) return <PanelSection><PanelSectionRow>Loading…</PanelSectionRow></PanelSection>;

  return (
    <>
      <PanelSection title="Status">
        <PanelSectionRow><Field label="CPU temperature">{s.temp != null ? `${s.temp} °C` : "n/a"}</Field></PanelSectionRow>
        <PanelSectionRow><Field label="Fan">{s.fan != null ? `${s.fan} RPM` : "n/a"}</Field></PanelSectionRow>
        <PanelSectionRow><Field label="Battery">{s.battery != null ? `${s.battery}%` : "n/a"}</Field></PanelSectionRow>
      </PanelSection>

      <PanelSection title={`Profile: ${gameName()}`}>
        <PanelSectionRow>
          <DropdownItem label="Operating mode" selectedOption={profile.mode} rgOptions={options(MODES)}
            onChange={(o) => change({ mode: o.data })} />
        </PanelSectionRow>
        {profile.mode === "manual" && s.tdp_min != null && s.tdp_max != null && (
          <PanelSectionRow>
            <SliderField label="TDP (watts)" value={profile.tdp ?? s.tdp ?? s.tdp_min} min={s.tdp_min} max={s.tdp_max}
              step={1} showValue onChange={(tdp) => { setP({ ...profile, tdp }); change({ tdp }); }} />
          </PanelSectionRow>
        )}
        <PanelSectionRow>
          <DropdownItem label="Fan curve" selectedOption={profile.fan} rgOptions={options(FANS)}
            onChange={(o) => change({ fan: o.data })} />
        </PanelSectionRow>
      </PanelSection>

      {Object.keys(buttons).length > 0 && (
        <PanelSection title="Back buttons">
          {Object.entries(buttons).map(([name, action]) => (
            <PanelSectionRow key={name}>
              <DropdownItem label={name.toUpperCase()} selectedOption={action} rgOptions={options(ACTIONS)}
                onChange={(o) => setButton(name, o.data).then(report).then(() => getButtons().then(setButtons))} />
            </PanelSectionRow>
          ))}
        </PanelSection>
      )}

      <PanelSection title="Battery">
        {s.charge_limit != null && (
          <PanelSectionRow>
            <SliderField label="Charge limit (%)" value={s.charge_limit} min={60} max={100} step={5} showValue
              onChange={(v) => { setS({ ...s, charge_limit: v }); setChargeLimit(v).then(report); }} />
          </PanelSectionRow>
        )}
      </PanelSection>

      <Extras rgb={s.rgb} pad={s.pad} report={report} refresh={refresh} />
    </>
  );
}

export default definePlugin(() => {
  // runs while the panel is closed, so profiles follow the running game
  let last = "";
  const watch = setInterval(() => {
    const key = gameKey();
    if (key !== last) { last = key; applyProfile(key).then(report); }
  }, 3000);
  return {
    name: "Ally Crate",
    titleView: <div className={staticClasses.Title}>Ally Crate</div>,
    content: <Content />,
    icon: <FaTachometerAlt />,
    onDismount: () => clearInterval(watch),
  };
});
