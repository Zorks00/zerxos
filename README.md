<p align="center">
  <img src="./assets/readme/hero.svg" width="100%" alt="ZerxOS: a joystick-driven menu OS for an Arduino UNO starter kit, shown on a 16×2 LCD with the main menu open on the Laptop section">
</p>

ZerxOS turns an Arduino UNO starter kit into a small menu-driven system: a 16×2 LCD and an XY joystick control lights, a motor, a servo, sensors and small apps. Over USB, a Python bridge lets the same menu control your Linux laptop (Spotify, volume, microphone, shortcuts) and shows your laptop's battery and Claude Code's status and remaining usage on the LCD.

<p align="center">
  <img src="./assets/readme/screens.svg" width="100%" alt="Six ZerxOS LCD screens: boot splash, main menu, Spotify control, Claude Code status with remaining usage, laptop battery and CPU status, and the emergency-stop screen">
</p>

> The on-device UI is in English by default. Switch to Turkish in **Settings → Language**; the choice is saved to EEPROM and the laptop bridge follows it. The screens above are rendered from the exact strings the firmware prints.

## What it does

| Menu | What you get |
|---|---|
| **Lights** | RGB LED: red, green, blue, white, colour cycle, off |
| **Motor** | DC motor on/off and speed in 10 % steps, through a BC337 transistor |
| **Servo** | Angle in 10° steps, or an automatic sweep |
| **Sensors** | Live distance (HC-SR04), temperature (NTC), light (LDR) and sound |
| **Apps** | Parking sensor, thermostat fan, night light, alarm, reaction game |
| **Settings** | Backlight, buzzer, idle timeout, language (English / Turkish) — saved to EEPROM |
| **Laptop** | Music, sound & mic, shortcuts, laptop status, Claude Code |

Controls: push the joystick up/down to move, click to select, push left (or hold 1 s) to go back. **Hold 3 s for an emergency stop** that switches off the motor, LED and buzzer.

## How it works

<p align="center">
  <img src="./assets/readme/architecture.svg" width="100%" alt="The Arduino UNO runs the ZerxOS firmware and talks over USB serial to bridge.py on a Linux laptop, which controls Spotify, volume, shortcuts, Claude Code status and local notifications">
</p>

The firmware ([`firmware/zerxos`](firmware/zerxos)) never blocks: all timing uses `millis()`, so the menu and the emergency stop always respond. The board and laptop exchange short ASCII lines (`\n`-terminated, max 64 bytes) at 115200 baud — for example `EVT:MEDIA:NEXT`, `EVT:ESTOP`, or `SENS:DIST=…` from the board, and `PING`, `CMD:STATUS:WORKING|DONE|WAITING`, `CMD:TOAST:<l1>|<l2>`, `CMD:RGB:…`, `CMD:MOTOR:<0-100>`, or `CMD:SERVO:<0-180>` from the laptop.

The bridge ([`tools/bridge.py`](tools/bridge.py)) uses only the Python standard library. The board can trigger only a fixed list of laptop actions; it cannot run arbitrary commands.

## Getting started

### 1. Hardware

Unplug USB before wiring. Feed the breadboard's red (`+`) and blue (`−`) rails from the Arduino's `5V` and `GND` pins, and bridge the left and right rails together at the bottom.

<p align="center">
  <img src="./assets/readme/wiring.svg" width="100%" alt="Three-panel hardware wiring map: Arduino UNO R3 pinout in true physical header order, direct plug-in modules, and upright breadboard layout">
</p>

| Part | Arduino pins | Power & breadboard hookup |
|---|---|---|
| **16×2 I2C LCD** (`0x27`) | `SDA → A4`, `SCL → A5` | `VCC → +5V`, `GND → −` (direct female-to-male jumpers) |
| **XY Joystick** | `VRy → A2`, `VRx → A3`, `SW → D8` | `+5V → +5V`, `GND → −` (hold knob up, 5 pins facing you) |
| **RGB LED** *(common anode)* | `R → ~D3`, `G → ~D5`, `B → ~D11` | Legs in `c44–c47` (`c45` longest `+` leg → `+5V`); **3× 330 Ω** across `e↔f` (`44, 46, 47`), wires at `h44, h46, h47` |
| **Active buzzer** | `+ → ~D10` | `+` long leg `c50` (`a50 → ~D10`), `−` short leg `c53` (`a53 → −`) |
| **SG90 servo** | `Orange → ~D9` | `Red → +5V`, `Brown → −` |
| **DC motor + BC337** *(untested)* | `Base → ~D6` *(via 1 KΩ)* | BC337 `C/B/E` in `c10–c12` (flat face left); **1 KΩ** `e11↔f11` (`h11 → ~D6`); `a12 → −`; motor between `a10` and `+5V` |
| **NTC 10K** *(untested)* | `Midpoint → A0` | NTC `c20–c23` (`a20 → +5V`), **10 KΩ** `d23–d27` (`a27 → −`), wire `a23 → A0` |
| **LDR** *(untested)* | `Midpoint → A1` | LDR `c30–c33` (`a30 → +5V`), **10 KΩ** `d33–d37` (`a37 → −`), wire `a33 → A1` |
| **HC-SR04** *(untested)* | `Trig → D12`, `Echo → D13` | `VCC → +5V`, `GND → −` |
| **Sound sensor** *(untested)* | `DO → D4` | `VCC → +5V`, `GND → −` (leave `AO` open; `D2` reserved for optional IR receiver) |

For step-by-step wiring with drawings, download and open the wiring guide in a browser: [`docs/connection-guide.html`](docs/connection-guide.html) (English) or [`docs/baglanti-rehberi.html`](docs/baglanti-rehberi.html) (Turkish). GitHub shows these files as source code, so open them locally.

### 2. Flash the firmware

Install [arduino-cli](https://github.com/arduino/arduino-cli/releases) from a pinned release archive and verify its SHA-256:

```bash
V=1.6.0; U=https://github.com/arduino/arduino-cli/releases/download/v$V
curl -fsSLO "$U/arduino-cli_${V}_Linux_64bit.tar.gz"
echo "321ee249f44c78053234fec0f36101092bc6021bf24939e15e0cc2449c5ed250  arduino-cli_${V}_Linux_64bit.tar.gz" | sha256sum -c -
tar xzf "arduino-cli_${V}_Linux_64bit.tar.gz" arduino-cli && install -Dm755 arduino-cli ~/.local/bin/arduino-cli
```

Then install the AVR core and libraries, compile, and upload:

```bash
arduino-cli core install arduino:avr
arduino-cli lib install "LiquidCrystal I2C" "Servo"
arduino-cli compile --fqbn arduino:avr:uno firmware/zerxos
arduino-cli upload -p /dev/ttyUSB0 --fqbn arduino:avr:uno firmware/zerxos
```

Your user must be in the `dialout` group to use the serial port. The LCD's I2C address is `0x27` in [`config.h`](firmware/zerxos/config.h); [`tools/i2c_scan`](tools/i2c_scan) finds yours.

### 3. Run the laptop bridge (optional)

```bash
python3 tools/bridge.py --selftest
python3 tools/bridge.py
```

For daily use, install the laptop scripts outside the repository, so an AI agent editing this project cannot change code that hooks and the service run automatically. Re-run this after you review changes to `tools/`:

```bash
install -Dm755 -t ~/.local/libexec/zerxos tools/bridge.py tools/zerxos_send.py tools/claude_statusline.py
```

The bridge finds the board by its CH340 USB ID and reconnects when it is unplugged. To start it with your desktop session, create `~/.config/systemd/user/zerxos-bridge.service`:

```ini
[Unit]
Description=ZerxOS laptop bridge
After=graphical-session.target
PartOf=graphical-session.target

[Service]
ExecStart=/usr/bin/python3 -u %h/.local/libexec/zerxos/bridge.py
Restart=always
RestartSec=3

[Install]
WantedBy=graphical-session.target
```

```bash
systemctl --user enable --now zerxos-bridge
```

Tested on Fedora with GNOME (Wayland) and PipeWire. Laptop actions use `dbus-send` (Spotify via MPRIS), `wpctl`, `notify-send`, `loginctl`, `busctl`, `flameshot` and `ptyxis`.

### 4. Claude Code status light (optional)

Add these hooks to your Claude Code settings so the LED turns blue while Claude works, green when it finishes and yellow when it waits for you:

```json
{
  "hooks": {
    "UserPromptSubmit": [{"hooks": [{"type": "command", "command": "python3 ~/.local/libexec/zerxos/zerxos_send.py STATUS:WORKING"}]}],
    "Stop": [{"hooks": [{"type": "command", "command": "python3 ~/.local/libexec/zerxos/zerxos_send.py STATUS:DONE"}]}],
    "Notification": [
      {"matcher": "permission_prompt", "hooks": [{"type": "command", "command": "python3 ~/.local/libexec/zerxos/zerxos_send.py STATUS:WAITING"}]},
      {"matcher": "idle_prompt", "hooks": [{"type": "command", "command": "python3 ~/.local/libexec/zerxos/zerxos_send.py STATUS:WAITING"}]}
    ]
  },
  "statusLine": {"type": "command", "command": "python3 ~/.local/libexec/zerxos/claude_statusline.py"}
}
```

The status line script stores Claude Code's remaining 5-hour and weekly usage so the LCD can show it. Usage data is only provided to the status line on Pro, Max and Ultra plans.

## Safety

- Drive the motor only through the BC337 transistor, never straight from a pin. The kit has no flyback diode, so motor power is capped in [`config.h`](firmware/zerxos/config.h).
- The emergency stop stays latched until you click on the board, even across a reset; commands from the laptop cannot move the motor, LED, buzzer or servo in the meantime.
- While the board sleeps after the idle timeout, the laptop cannot start the motor.
- If the laptop link drops, a motor started from the laptop stops within 10 seconds. After the idle timeout the screen turns off and the outputs switch off, unless an app such as the thermostat or night light is running.
- Never connect the 9 V battery to the 5 V rail or the motor.

## Status

Tested on hardware: LCD, joystick, RGB LED, buzzer, servo and every laptop action. Not yet tested on hardware: motor, HC-SR04, LDR, NTC and sound sensor; their menus are implemented. The IR remote is wired in the plan but not implemented.

## License

Released under the [MIT License](LICENSE).
