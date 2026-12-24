# Ally Crate

A Decky Loader plugin for ROG Ally devices on SteamOS.

**Beta: not yet tested on real hardware.** It runs as root and changes power,
fan and controller settings. Use it at your own risk.

Unofficial project, not affiliated with or endorsed by ASUS or Valve.

## Features
- Silent, Performance, Turbo and Manual (TDP) modes, saved per game
- Fan curve presets and battery charge limit
- RGB colors and effects
- Vibration, deadzones, input mode and M1/M2 remapping

Controls depend on what your kernel exposes.

## Build
    npm install
    npm run build

## Install
Download the install ZIP from Releases, turn on Developer mode in Decky, then
choose Developer > Install plugin from ZIP.
