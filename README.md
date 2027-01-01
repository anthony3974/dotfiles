# Dotfiles

Personal config for Fedora or Arch Linux + i3. This is a normal git repo at `~/dotfiles`; the
places each program expects its config are **symlinks into this repo**, so editing
either path edits the tracked file.

## Layout

| Repo path | Linked from | Purpose |
|---|---|---|
| `bash/bashrc` | `~/.bashrc` | shared shell config, aliases, prompt |
| `i3/config` | `~/.config/i3/config` | shared i3 config |
| `i3/conf.d/` | `~/.config/i3/conf.d` | extra i3 includes (e.g. `i3bar.conf`) |
| `i3/hosts/desktop.conf`, `laptop.conf` | `~/.config/i3/local.conf` | per-machine i3 override (pick one) |
| `i3blocks/` | `~/.config/i3blocks` | i3bar config, plus scripts polybar also uses (`netip`, `weekday`) |
| `polybar/` | `~/.config/polybar` | status bar, with a click calendar; started by `i3/config`, show/hide with `polybar-toggle` |
| `rofi/config.rasi` | `~/.config/rofi/config.rasi` | app launcher (`$mod+space`) matching and sorting |
| `dolphin/dolphinrc` | `~/.config/dolphinrc` | Dolphin file manager settings |
| `dolphin/dolphinui.rc` | `~/.local/share/kxmlgui5/dolphin/dolphinui.rc` | Dolphin toolbar buttons |
| `dolphin/ArcDarkThunar.colors` | `~/.local/share/color-schemes/ArcDarkThunar.colors` | Dolphin colors (Arc Dark, like Thunar) |
| `xmodmap/Xmodmap` | `~/.Xmodmap` | X keyboard remapping |
| `bin/` | `~/.local/bin` | personal scripts, on `PATH` |
| `docs/asus-numberpad-setup.md` | not linked | how to set up the touchpad number pad on the ASUS laptop (TP3402VA) |

`i3/config` ends by starting polybar and including `local.conf`; the
`conf.d/i3bar.conf` include is commented out.
`~/.bash_profile` (not tracked) puts `~/.local/bin` on `PATH`, so everything in
`bin/` runs as a command (`res-4k-165`, `toggle-display`, `nightlight`, `volume_osd`,
`ytm`, `tray`, `ai`, ...).

### Not tracked (see `.gitignore`)

- Secrets/tokens/keys, `*.bak`, `*.old`, `*.swp`, etc.
- `i3/hosts`-style `local.conf` (it is just a symlink to a host file)
- Large binaries: `bin/agy`, `bin/llm`
- Machine-specific symlinks in `bin/` such as `claude` (points at a versioned
  install under `~/.local/share/claude`) and `display` (points at a `res-*` script)

---

## Setup & Installation (Fresh Machine)

### 1. Clone the repository

```bash
git clone git@github.com:anthony3974/dotfiles.git ~/dotfiles
```

### 2. Configure Bash

```bash
# Back up existing config
mv ~/.bashrc ~/.bashrc.bak 2>/dev/null || true

# Symlink shared bashrc
ln -sf ~/dotfiles/bash/bashrc ~/.bashrc

# Optional local overrides file
touch ~/.bashrc.local
```

Make sure `~/.bash_profile` contains:

```bash
export PATH="$HOME/.local/bin:$PATH"
[[ -f ~/.bashrc ]] && . ~/.bashrc
```

### 3. Link scripts

```bash
# If ~/.local/bin already exists, move its contents into ~/dotfiles/bin first
mkdir -p ~/.local
ln -sfn ~/dotfiles/bin ~/.local/bin
```

### 4. Configure i3

```bash
# Prepare directories & backup
mkdir -p ~/.config/i3
mv ~/.config/i3/config ~/.config/i3/config.bak 2>/dev/null || true

# Symlink shared configs
ln -sf ~/dotfiles/i3/config ~/.config/i3/config
ln -sfn ~/dotfiles/i3/conf.d ~/.config/i3/conf.d

# Symlink host-specific override (run ONE depending on the machine):
# Desktop:
ln -sf ~/dotfiles/i3/hosts/desktop.conf ~/.config/i3/local.conf

# Laptop:
# ln -sf ~/dotfiles/i3/hosts/laptop.conf ~/.config/i3/local.conf
```

### 5. Configure i3blocks

```bash
# Back up existing i3blocks directory
mv ~/.config/i3blocks ~/.config/i3blocks.bak 2>/dev/null || true

# Symlink full directory
ln -sfn ~/dotfiles/i3blocks ~/.config/i3blocks
```

### 6. Configure Rofi

```bash
# Back up existing Rofi config, if any
mkdir -p ~/.config/rofi
mv ~/.config/rofi/config.rasi ~/.config/rofi/config.rasi.bak 2>/dev/null || true

# Symlink shared config
ln -sf ~/dotfiles/rofi/config.rasi ~/.config/rofi/config.rasi
```

This file lives in `~/.config/rofi`, not in the i3 config. It limits drun matching to
app names and turns on sorting. Test with `rofi -show drun`, typing `steam` and
`mission center`.

### 7. Link polybar (the status bar)

Needs `polybar`, `playerctl`, `pactl` and GTK 3 for Python (on Arch: `polybar
playerctl libpulse gtk3 python-gobject`). On Fedora:

```bash
sudo dnf install polybar playerctl pulseaudio-utils gtk3 python3-gobject
```

Then:

```bash
ln -sfn ~/dotfiles/polybar ~/.config/polybar
```

`i3/config` starts it on every machine with `polybar-toggle start`. Do this step
before restarting i3, or there will be no bar. `polybar-toggle` hides or shows it.
Volume keys need no extra setup (polybar updates by itself).

Colors and modules in `polybar/` are shared by every machine. Per-machine
differences go in `polybar/hosts/<name>.sh`, where `<name>` is the i3 host file
`local.conf` links to (step 4). `laptop.sh` gives the laptop a smaller bar; a
machine with no matching file gets the full one.

To go back to i3bar: in `i3/config` comment out the `polybar-toggle start` line,
uncomment the `include ~/.config/i3/conf.d/i3bar.conf` line, run
`polybar-toggle stop`, then restart i3.

### 8. Configure Dolphin

Needs Dolphin, the Breeze style, Papirus icons and the Adwaita Sans font (on Arch:
`dolphin breeze papirus-icon-theme adwaita-fonts`). On Fedora:

```bash
sudo dnf install dolphin plasma-breeze-qt6 papirus-icon-theme adwaita-sans-fonts
```

Close Dolphin, then:

```bash
mkdir -p ~/.local/share/kxmlgui5/dolphin ~/.local/share/color-schemes

# Back up existing config
mv ~/.config/dolphinrc ~/.config/dolphinrc.bak 2>/dev/null || true
mv ~/.local/share/kxmlgui5/dolphin/dolphinui.rc ~/.local/share/kxmlgui5/dolphin/dolphinui.rc.bak 2>/dev/null || true

# Symlink shared config
ln -sf ~/dotfiles/dolphin/dolphinrc ~/.config/dolphinrc
ln -sf ~/dotfiles/dolphin/dolphinui.rc ~/.local/share/kxmlgui5/dolphin/dolphinui.rc
ln -sf ~/dotfiles/dolphin/ArcDarkThunar.colors ~/.local/share/color-schemes/ArcDarkThunar.colors
```

`bin/dolphin` is a wrapper that makes Dolphin use the GTK font. That font is set in
`~/.config/gtk-3.0/settings.ini` (not tracked): `gtk-font-name=Adwaita Sans 11`.
Changing settings inside Dolphin edits the tracked files, so commit them to sync.

### 9. Apply Changes

```bash
i3-msg restart
source ~/.bashrc
```

---

## Daily Workflow

### Push changes (from the active machine)

```bash
cd ~/dotfiles && git add -u && git commit -m "Update dotfiles" && git push
```

`git add -u` only stages files git already tracks. For a **new** script or config,
`git add` it first.

### Pull changes (on the other machine)

```bash
cd ~/dotfiles && git pull && i3-msg restart
```
