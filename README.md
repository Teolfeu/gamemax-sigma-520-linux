# GameMax Sigma 520 Linux

Community Linux support for the **GameMax Sigma 520 Digital** CPU cooler display.

This project updates the cooler's built-in screen with the current CPU temperature on Linux using the HID device exposed by the cooler.

## Status

Tested working on:
- Cooler: **GameMax Sigma 520 Digital**
- Linux: CachyOS / Arch-based Linux
- Display HID device: `5131:2007`

The cooler may also expose a separate `320f:5055` **RDR Fusion** interface. On the tested system, that was **not** the actual numeric display interface.

## Features

- Reads CPU temperature via `psutil`
- Prefers package-level CPU sensors such as:
  - `k10temp:Tctl` on AMD
  - `coretemp:Package id 0` on Intel
- Writes temperature to the cooler display through `hidapi`
- Retries automatically if the HID device is temporarily unavailable
- Includes example `udev` rule and `systemd --user` service
- Includes a one-command installer

## Quick install

```bash
git clone https://github.com/Teolfeu/gamemax-sigma-520-linux.git
cd gamemax-sigma-520-linux
./install.sh
```

Then verify:

```bash
systemctl --user status gamemax-sigma-display.service
journalctl --user -u gamemax-sigma-display.service -n 20 --no-pager
```

## How it works

The updater script:
1. discovers the best CPU temperature sensor available
2. opens the cooler HID device
3. sends a minimal payload containing the rounded temperature
4. repeats every 2 seconds

Primary tested payload for `5131:2007`:

```text
[0x00, 0x01, temp, 0, 0, 0, 0, 0]
```

## Repository layout

```text
bin/gamemax-sigma-display.py        Python updater
systemd/gamemax-sigma-display.service   user service template
udev/99-gamemax-sigma-display.rules     udev permissions rule
install.sh                              installer
```

## Manual install

### 1. Install Python dependencies

On Arch/CachyOS:

```bash
sudo pacman -S python-psutil python-hidapi
```

On Debian/Ubuntu:

```bash
sudo apt install python3-psutil python3-hidapi
```

If your distro package names differ, install equivalent `psutil` and `hidapi` Python packages.

### 2. Install the script

```bash
mkdir -p ~/.local/bin
install -m 0755 bin/gamemax-sigma-display.py ~/.local/bin/gamemax-sigma-display.py
```

### 3. Install udev rule

```bash
sudo install -m 0644 udev/99-gamemax-sigma-display.rules /etc/udev/rules.d/99-gamemax-sigma-display.rules
sudo udevadm control --reload-rules
sudo udevadm trigger
```

### 4. Install the user service

```bash
mkdir -p ~/.config/systemd/user
install -m 0644 systemd/gamemax-sigma-display.service ~/.config/systemd/user/gamemax-sigma-display.service
systemctl --user daemon-reload
systemctl --user enable --now gamemax-sigma-display.service
```

Optional but recommended for boot without interactive login:

```bash
sudo loginctl enable-linger "$USER"
```

## Troubleshooting

### `open failed`

Usually means permissions on `/dev/hidraw*` are still too restrictive.

Check:

```bash
stat /dev/hidraw*
lsusb | grep -E '5131:2007|320f:5055'
```

### Service is enabled but not running after boot

Check whether linger is enabled:

```bash
loginctl show-user "$USER" -p Linger
```

### Display does not update

Run a one-shot test:

```bash
python ~/.local/bin/gamemax-sigma-display.py --once
```

If that succeeds, the Linux side is writing to the device correctly.

## Contributing

Issues and pull requests are welcome, especially from people with:
- other Sigma / GameMax digital coolers
- different Linux distros
- alternate HID payload findings
- suspend/resume or unplug/replug fixes

Please include:
- distro + kernel
- `lsusb` output for the cooler
- `hid.enumerate()` details if possible
- whether your display device is `5131:2007`, `320f:5055`, or something else

## License

MIT
