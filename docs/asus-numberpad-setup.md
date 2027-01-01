# ASUS NumberPad on Arch Linux (i3 / X11)

Setup notes for the touchpad NumberPad on this laptop. Installed 2026-11-21.

## The hardware

| Item | Value |
|---|---|
| Laptop | ASUS Vivobook S 14 Flip, **TP3402VA** (`Vivobook_ASUSLaptop TP3402VA_TP3402VA`) |
| Touchpad | ELAN **`ASUE140D:00 04F3:31BC`** (vendor `04F3`, product `31BC`), on i2c bus 0 |
| NumberPad layout | **`up5401ea`** |
| Desktop | i3 on X11, Arch Linux |

To check these again:
```bash
cat /sys/class/dmi/id/product_name                 # laptop model
grep -E '^N: Name=' /proc/bus/input/devices         # look for "...Touchpad" and "...Keyboard"
```
The touchpad shows up as three devices: Mouse, Touchpad and Keyboard. The "Keyboard" one is how the NumberPad is exposed.

## Finding the driver

The Linux kernel has no NumberPad support, so a community driver does the work. It's a Python program that reads touches and draws the keypad lighting.

- Repo: https://github.com/asus-linux-drivers/asus-numberpad-driver
- Layouts per model: `laptop_touchpad_numberpad_layouts.csv` in the repo. Search it for your model or touchpad ID:
  ```bash
  grep -i -E 'TP3402|31BC' laptop_touchpad_numberpad_layouts.csv
  ```
  For the TP3402VA, 25 owners reported using `up5401ea`. A few picked other layouts, but those are probably mistakes.
- Photos of each layout are in the repo README (`#up5401ea`).

### Why not the AUR package
`yay -Ss numberpad` lists `asus-numberpad-driver-<layout>-git`, built from the AUR package base `asus-numberpad-driver-git`. **Don't use it on this setup.** It installs the driver as a system service, but the driver needs your user's X session. It also writes placeholder text like `$DISPLAY` into the service file instead of real values and leaves out the udev permission rules. The official `install.sh` does these correctly.

## Installing

### 1. Get the source and turn off usage reporting
Without asking, the installer sends your laptop's hardware UUID, model and distro to Google Analytics. Empty those scripts before running it. The driver itself makes no network connections.

```bash
mkdir -p ~/src && cd ~/src
git clone https://github.com/asus-linux-drivers/asus-numberpad-driver.git
cd asus-numberpad-driver
for f in install_begin_send_anonymous_report.sh install_finished_send_anonymous_report.sh install_config_send_anonymous_report.sh; do
  printf '#!/usr/bin/env bash\n# telemetry disabled\n:\n' > "$f"
done
grep -rl 'G-R95' .     # should print nothing outside .git
```

### 2. Run the installer as yourself (not with sudo)
```bash
bash install.sh
```
It asks for your sudo password when it needs it. Answers used last time:

| Prompt | Answer |
|---|---|
| libinput CVE warning, continue? | y (see Notes) |
| Did NumberPad light up? (i2c-0 test) | y |
| Share DSDT table? | your choice (it fails anyway without `jq`) |
| Use layout `up5401ea`? | **y** |
| Replace `.` with `,`? | n |
| Co-activator key | 1 (None) |
| Install systemctl service? | **y** |
| External keyboard udev rule | y |
| Calculator toggle script | y (fails on i3, no harm) |
| Power supply idle udev rule | y |
| Reboot now? | n (apply the fixes below first) |

### What the installer sets up
| Item | Location |
|---|---|
| Driver code and its Python environment | `/usr/share/asus-numberpad-driver/` (`numberpad.py`, `layouts/`, `.env/`) |
| Config file (created on first run) | `/usr/share/asus-numberpad-driver/numberpad_dev` |
| User service | `~/.config/systemd/user/asus_numberpad_driver@.service` |
| udev rules | `/usr/lib/udev/rules.d/70-asus-numberpad-driver-hidraw.rules`, `99-asus-numberpad-driver-i2c-dev.rules`, `99-asus-numberpad-driver-uinput.rules`, `80-numberpad-power-supply.rules`, `90-numberpad-external-keyboard.rules` |
| Modules loaded at boot | `/etc/modules-load.d/i2c-dev-asus-numberpad-driver.conf`, `uinput-asus-numberpad-driver.conf` |
| Groups your user was added to | `input`, `i2c`, `uinput`, `numberpad` |
| Install log | `/var/log/asus-numberpad-driver/` |
| Packages it installed | `ibus`, `xorg-xinput`, `python-virtualenv`, `python-systemd`, `pkgconf` (+ deps) |

## After installing (needed on i3)

The installer gets two things wrong for i3, so you **must** fix them after every install.

**Problem:** the installer copies your current session's `XAUTHORITY` (for example `/run/user/1000/xauth_PMkYJF`) into the service file. That filename is random and changes every login, so after a reboot the driver fails with `X11 detected but not connected succesfully to the display :0`. It also starts the service at boot (`default.target`), before X is running.

**Fix:**
```bash
U=~/.config/systemd/user/asus_numberpad_driver@.service
cp "$U" "$U.bak"
sed -i -e '/^Environment="DISPLAY=/d' -e '/^Environment="XAUTHORITY=/d' "$U"
systemctl --user disable asus_numberpad_driver@anthony.service
systemctl --user daemon-reload
```
Then add these lines to `~/.config/i3/config` (they're already there now):
```
# ASUS NumberPad driver (needs X session env, so start it from i3)
exec_always --no-startup-id systemctl --user restart asus_numberpad_driver@anthony.service
```
The driver then gets `DISPLAY` and `XAUTHORITY` from the systemd user environment, which your login fills in. Check it with `systemctl --user show-environment | grep -E 'DISPLAY|XAUTH'`.

**Then log out and back in, or reboot.** New group memberships only apply to new logins. Before that, the driver fails with `PermissionError: ... /dev/input/eventN`.

## Using it
- **Turn on/off:** hold the NumberPad icon in the top-right corner of the touchpad for about 1 second.
- **Brightness:** tap the top-left corner while it's on.
- **Settings:** edit `/usr/share/asus-numberpad-driver/numberpad_dev`. The driver reloads it on its own. Useful keys:
  - `activation_time`: how long to hold before it turns on
  - `brightness`: lighting brightness (now `0x48`)
  - `sys_numlock_enables_numpad`, `numpad_disables_sys_numlock`: whether it's linked to Num Lock
  - `idle_enabled`, `idle_time`, `idle_brightness`: dim when idle. On battery, a udev rule turns `idle_enabled` on.
  - `enabled_touchpad_pointer`: whether the pointer still moves while the keypad is on
- **Calculator corner:** sends `XF86Calculator`. On i3, bind it yourself, for example `bindsym XF86Calculator exec --no-startup-id gnome-calculator`.

## Debugging when it doesn't work

Work down this list from the top.

```bash
# 1. Is it running?
systemctl --user status asus_numberpad_driver@anthony --no-pager

# 2. What did it say?
journalctl --user -u asus_numberpad_driver@anthony -b --no-pager -n 40

# 3. After it crashes 20 times systemd stops retrying ("start-limit-hit"). Clear that and start again:
systemctl --user reset-failed asus_numberpad_driver@anthony
systemctl --user restart asus_numberpad_driver@anthony

# 4. Run it by hand to see the full error (the service hides stderr):
cd /usr/share/asus-numberpad-driver && ./.env/bin/python3 numberpad.py up5401ea /usr/share/asus-numberpad-driver/
```
A healthy start ends with `Detecting touchpad ... 04F3:31BC Touchpad`, `Set touchpad hidraw node /dev/hidraw3` and `Listening to keyboard events...`.

### Common errors

| What you see | Cause | Fix |
|---|---|---|
| `PermissionError: [Errno 13] ... /dev/input/eventN` | Group memberships not active in this login | `id -nG` must list `input i2c uinput`. Log out and back in. If they're missing, `sudo usermod -aG input,i2c,uinput,numberpad $USER` |
| `X11 detected but not connected succesfully to the display :0` | Old `XAUTHORITY` in the service file, or it started before X | Redo the post-install fix. Check `grep Environment ~/.config/systemd/user/asus_numberpad_driver@.service` has no `DISPLAY`/`XAUTHORITY` lines |
| `start-limit-hit` | It crashed 20 times in a row | Fix the error underneath, then step 3 |
| Service never starts after login | i3 line missing | `grep numberpad ~/.config/i3/config` |
| Starts fine but nothing lights up | Lighting can't be controlled | `ls -l /dev/hidraw* /dev/i2c-0` should show group `i2c`. `lsmod \| grep -E 'i2c_dev\|uinput'` should show both. The installer's i2c-0 light test (address 0x15) worked on this laptop |
| Lights up but types wrong keys | Wrong layout | Make sure the `ExecStart` line in the service file says `up5401ea` |
| Broke after a Python update (for example 3.14 → 3.15) | The driver's Python environment `.env` was built for the old Python | Run `install.sh` again (then redo the post-install fix) |
| Broke after a kernel update | Touchpad/i2c changes | Check `grep -E '^N: Name=' /proc/bus/input/devices` still lists `ASUE140D:00 04F3:31BC`. Check the repo's GitHub issues |

If you still can't fix it, open an issue on the GitHub repo. Include the output of step 4, `cat /proc/bus/input/devices` and your laptop model.

## Updating / uninstalling
```bash
cd ~/src/asus-numberpad-driver && git pull      # or clone again as in step 1
# (disable telemetry again, as in step 1)
bash install.sh       # update; then redo the post-install fix
bash uninstall.sh     # remove the driver, service, udev rules and groups
```
After uninstalling, also delete the `asus_numberpad_driver` line from `~/.config/i3/config`.

## Notes
- **libinput CVE-2026-50292:** the installer warns that being in the `uinput` group makes this libinput vulnerability worse. You had libinput 1.32.0 when installing. Keep the system up to date (`sudo pacman -Syu`) so you get the fix.
- The service file is named `asus_numberpad_driver@.service` and runs as the instance `@anthony`.
- Timeshift took a BTRFS snapshot before the package install (`2026-11-21_18-48-39`) if you ever need to roll back.
