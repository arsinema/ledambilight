# LED Ambilight

[![CI](https://github.com/arsinema/ledambilight/actions/workflows/ci.yml/badge.svg)](https://github.com/arsinema/ledambilight/actions/workflows/ci.yml)
[![GitHub release](https://img.shields.io/github/v/release/arsinema/ledambilight)](https://github.com/arsinema/ledambilight/releases/latest)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
![Windows 10/11](https://img.shields.io/badge/Windows-10%20%2F%2011-0078D6)

**Ambient backlight for your monitor, driven by an addressable LED strip.** The app
reads the screen and streams its colors to the strip behind the monitor in real
time — every LED mirrors the part of the picture it is physically attached to.

[Русская версия](README.md) · [User guide (RU)](docs/USER_GUIDE.md) · [Changelog](CHANGELOG.md) · [Roadmap](ROADMAP.md)

![LED Ambilight 2.0 dashboard](docs/dashboard-2.0.png)

## What it is

LED Ambilight is a **Windows 10/11** desktop app written in Python + PyQt5. It
captures the screen, splits the frame into zones — one per LED — and sends each
zone's color to the strip, so movies, games and the desktop continue past the
edge of the monitor.

Everything runs locally: no accounts, no cloud, no telemetry. The only outbound
request is a version check against GitHub Releases, and only if update checking
is enabled.

| Mode | Device | Capability |
|---|---|---|
| **WLED (Wi-Fi)** | ESP32/ESP8266 running [WLED](https://kno.wled.ge) | per-LED color, UDP DRGB |
| **WLED (USB)** | same board over a cable | up to 490 LEDs, Adalight over COM |
| **ELK-BLEDOM (BLE)** | inexpensive Bluetooth controller | one color for the whole strip |

Mixed setups are supported too: a main strip plus extra WLED devices, including
ones attached to a second monitor.

## How it works

```
screen ──► frame capture ──► zone analysis ──► LED colors ──► strip
                                  ▲
                            strip layout
```

1. **Capture.** DXGI (fast) or Windows Graphics Capture (HDR, exclusive
   fullscreen). Frames are not copied wholesale — LEDs read pixels directly.
2. **Analyze.** The frame is downscaled, the HUD mask and letterbox bars are
   removed, and each LED samples its own small screen area.
3. **Color.** Channel calibration, brightness, gamma and along-the-strip
   smoothing — so the light does not flicker and the strip does not overload
   the power supply.
4. **Send.** WLED over UDP (DRGB), WLED over USB (Adalight), or a BLE command.

Control surfaces: the main window, the tray icon, a phone remote, MQTT/Home
Assistant, a Telegram bot, and global hotkeys.

## What you need

**Hardware**

| Item | Purpose | Note |
|---|---|---|
| Addressable strip (WS2812B, SK6812, etc.) | the backlight itself | usually 30–60 LEDs per meter |
| ESP32/ESP8266 with [WLED](https://kno.wled.ge) | drives the strip | flash it in a minute via `install.wled.me` |
| 5 V power supply | powers the strip | budget ~55 mA per LED: 90 LEDs ≈ 5 A; add 20–30 % headroom |
| Wi-Fi **2.4 GHz** | link to the board | ESP32 has no 5 GHz — the most common “board not found” cause |

A cheap BLE controller (ELK-BLEDOM) can replace WLED if a single color is enough,
or WLED can be connected over USB.

**Computer**

- Windows 10/11;
- Python 3.10+ — only when running from source; the `.exe` needs no Python;
- Bluetooth 4.0+ — only for ELK-BLEDOM;
- board and PC on the same network — for WLED over Wi-Fi.

## Quick start

1. **Download and run.** `LEDAmbilight-<version>-setup.exe` (per-user install, no
   admin rights), the portable zip, or the single exe — all from
   [Releases](https://github.com/arsinema/ledambilight/releases/latest).
   SmartScreen may warn because the build is unsigned: “More info” → “Run anyway”.
2. **Configure WLED.** In its web UI set the real LED count and keep Max power
   within what your power supply can deliver.
3. **Connect the app.** “Connection” → board IP and port `21324` →
   “Connect WLED (Wi-Fi)”. The app verifies the board through `/json/info` and
   shows its name, version and LED count.
4. **Build the layout** and verify it with a test sweep — see below.

> **The LED count in the app** is the length of your layout and must match how the
> strip is actually mounted. If the board is configured for 90 but only 87 LEDs are
> in use, set 87 and build an 87-point mapping — otherwise the tail (or the right
> edge) stays dark.

## Strip layout

You do not have to draw the strip by hand. There are three ways:

1. **Loop template.** “Strip configuration” → number of loops, start corner,
   direction, inset and gap → “Create layout”. Best for strips glued in rings,
   which is the most common setup.
2. **Layout by sweep.** The app lights LEDs one by one (0, 10, 20, …) and you
   click the diagram where you see the light. About ten clicks give an accurate
   path including direction and start.
3. **Manual placement.** “Place across the whole screen”: the monitor goes
   fullscreen without the taskbar, and you click where each LED is glued. Right
   click — menu, `Backspace` — remove, `Enter` — done, `B` — toggle the screenshot
   background.

![Fullscreen LED placement](docs/fullscreen-editor.png)

After any method, run the **test sweep**: LEDs light up in order, so you can check
that the physical order matches the drawing. If it runs the wrong way, use
“Reverse path”. “Skip first: N” keeps the beginning of the strip dark when it is
not used.

## Features

A detailed guide for every section is in [docs/USER_GUIDE.md](docs/USER_GUIDE.md)
(Russian) and in the built-in “Guide”.

**Picture and color**
- Capture profiles `desktop` / `movie` / `game`, switched by the active process.
- R/G/B calibration (gain + offset): red stays red, white stays white.
- Along-the-strip smoothing, linear-light averaging (gamma 2.2), adjustable sample
  size, gamma for HDR.
- HUD mask, letterbox cropping, auto-pause on static scenes; smart zones move the
  sampling away from minimaps and health bars in games.
- Current limiting — gently dims the frame when the estimated draw exceeds the
  power supply budget.

**Audio**
- Four modes: hybrid (screen + bass/treble), peak flashes, full visualizer, and a
  32-band spectrum analyzer.
- Source: system loopback or microphone/line input.
- Live VU meter, per-band sensitivity and gain.

**Scenes and automation**
- “Cinema / Game / Night / Bright day” presets; the last scene is restored on
  launch.
- Scene Composer: layers (screen, audio, effects, notifications, Spotify), blend
  modes, masks, transitions, live preview.
- Automation Studio: “when → if → then” rules over games, time, audio, Spotify,
  Telegram and Windows notifications.
- Day/night schedule, sunrise alarm, lamp mode, standby breathing.

**Integrations**
- Spotify Premium: current track, cover-art palette, play/pause/next.
- Telegram bot: `/status`, `/on`, `/off`, `/scene`, `/brightness`, notifications.
- MQTT / Home Assistant with automatic light-entity discovery.
- Phone remote: built-in web server at `http://<pc-ip>:8765`.
- Windows notifications as an automation trigger.

**UI and service**
- Light plus four dark themes, five accents, section search (`Ctrl+K`).
- Russian and English interface.
- Hotkeys: `Ctrl+Alt+L` start/stop, `Ctrl+Alt+↑/↓` brightness, `Ctrl+Alt+B`
  blackout, `Ctrl+Alt+D` diagnostics, `Ctrl+Q` quit.
- Connection diagnostics, one-ZIP support report, `.ledpreset` presets.
- Atomic config saving, auto-reconnect, in-app updates from GitHub.

## Troubleshooting

| Symptom | Likely cause | What to do |
|---|---|---|
| **Black frame** in a game or HDR | DXGI cannot see exclusive/HDR output | Switch the capture backend to `WGC` in “System” |
| **Board not found** | PC and board are on different networks, or 5 GHz | Make sure both are on the same 2.4 GHz network and use the IP from the WLED UI |
| **Strip flickers** | two app instances running | The second instance exits with a message — keep one |
| **Dark edge or tail** | app LED count exceeds the layout, or an old mapping | Set the real LED count, rebuild the mapping, verify with a sweep |
| **Dim on white** | WLED Max power is too low (often the 850 mA default) | Raise it to suit your PSU (e.g. 1600 mA for 5 V 2 A) |
| **Classic mode ignores audio** | the visualizer takes over the whole strip by design | Use the “Music 2.0” / “Game 2.0” compositions for screen + sound |
| **Yellow border around the screen** | the Windows Graphics Capture system frame | Not drawn by the app; some Windows versions do not allow hiding it |
| **Antivirus warning** | the exe is unsigned | The portable build is less suspicious; the build is reproducible from source |

## From source

```powershell
git clone https://github.com/arsinema/ledambilight.git
cd ledambilight
pip install -r requirements.txt
python main.py
```

Checks:

```powershell
python selftest.py     # 82 hardware-free checks
python -m pytest -q    # 93 unit tests
```

Build:

```powershell
pip install pyinstaller
python build_exe.py              # dist\LEDAmbilight.exe (single file)
python build_exe.py --portable   # dist\LEDAmbilight-<version>-portable.zip
python build_installer.py        # dist\installer\...-setup.exe, requires Inno Setup 6
```

`winsdk`, `qrcode` and `paho-mqtt` are optional, see
[requirements-optional.txt](requirements-optional.txt): the app works without them,
those features are simply disabled.

## Project structure

```
main.py                    — entry point: logging, High-DPI, single-instance guard
ledapp/config.py           — defaults and atomic config.json saving
ledapp/capture.py          — screen capture, zones, HUD, profile detection
ledapp/worker.py           — background thread: frames, audio, connections
ledapp/color_engine.py     — calibration, filters, smoothing, gamma
ledapp/strip_mapper.py     — layout: LED ↔ screen area
ledapp/scene_model.py      — Scene Composer compositions and layers
ledapp/scene_engine.py     — layer rendering, transitions, notifications
ledapp/automation.py       — “when → if → then” rules
ledapp/audio_engine.py     — audio capture, spectrum, beat
ledapp/wled_controller.py  — WLED: UDP DRGB + HTTP API
ledapp/wled_serial_controller.py — WLED over USB (Adalight)
ledapp/ble_controller.py   — ELK-BLEDOM over Bluetooth LE
ledapp/spotify_client.py   — OAuth PKCE, track, cover-art palette
ledapp/telegram_bot.py     — bot: commands and notifications
ledapp/mqtt_bridge.py      — MQTT / Home Assistant
ledapp/remote.py           — phone remote
ledapp/gui.py              — main window and settings sections
selftest.py                — hardware-free self-test
tests/                     — unit tests
tools/                     — helper scripts
docs/                      — user guide and screenshots
```

## Documentation

- [docs/USER_GUIDE.md](docs/USER_GUIDE.md) — how each section works (Russian).
- [CHANGELOG.md](CHANGELOG.md) — release history.
- [CODE_AUDIT_2.md](CODE_AUDIT_2.md) — logic audit report (2.0.2).
- [ROADMAP.md](ROADMAP.md) — plans.
- [RELEASING.md](RELEASING.md) — release process.

## License

[MIT](LICENSE). Icons are [Tabler Icons](https://tabler.io/icons) (MIT), see
`assets/icons/LICENSE`.
