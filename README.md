# maze-branding

The **Maze Linux visual identity**, extracted from the ISO's `airootfs` overlay
into a pacman package.

## What's inside

| Path | Contents |
| ---- | -------- |
| `usr/share/plymouth/themes/maze/` | Plymouth boot-splash theme |
| `usr/share/sddm/themes/maze-oled/` | SDDM OLED login theme |
| `usr/share/wallpapers/Maze*` | Wallpaper set: stills, animated GIFs and `(live)` video loops for Maze Wallpaper |
| `usr/share/pixmaps/maze-logo.png`, `maze-simple-logo.png` | Shared logos used by the Maze GUI apps and `.desktop` icons |
| `usr/share/pixmaps/maze-user-avatar.png` | Default user avatar (frosted glass); the installer copies it to each new account |
| `usr/share/plasma/avatars/Maze *.png` | Maze avatars offered in System Settings > Users: Frosted Glass, Chrome Tile, Neon, Isometric |
| `usr/share/maze/maze-avatar-migrate`, `maze-branding.install` | On upgrade, swaps an OLD Maze default avatar for the current one (AccountsService icon and `~/.face.icon`); a picture the user chose is never touched |
| `usr/share/maze/fastfetch-logo.txt` | Fastfetch ASCII logo |
| `etc/sddm.conf.d/20-maze-theme.conf` | Selects the SDDM OLED theme |

`maze-tools` depends on this package for the shared `maze-*-logo.png` files (they
used to be duplicated; they now live here to avoid a file conflict).

## OLED stills

`Maze-Prism`, `Maze-Flow`, `Maze-Trace`, `Maze-Field`, `Maze-Signal` and
`Maze-Dawn` are procedural 2560×1440 stills on a true-black (0,0,0)
background. They need no Blender: the mark is rebuilt as vector geometry from
`design/wallpapers/blender/mark.json` and every effect is driven by its exact
signed distance field.

```sh
cd design/wallpapers/oled
python3 oled.py out --scale 0.5          # quick half-size previews
python3 oled.py out [name ...]           # final 2560x1440 renders
```

## Colour stills

Not every desktop is OLED-black. These are 2560×1440 stills in colour, most
of them light: `Maze-Papercut`, `Maze-Bauhaus`, `Maze-Riso`, `Maze-Forest`,
`Maze-Isomark` (`gen_v8.py`) and `Maze-Clay`, `Maze-Terrazzo`, `Maze-Facet`,
`Maze-Seigaiha`, `Maze-Lake`, `Maze-Strata` (`gen_v9.py`). The mark is drawn
from the rectangles of `design/maze-linux/maze-linux-mark.svg`, so it stays
sharp at any size.

```sh
cd design/wallpapers
python3 gen_v8.py <out> [name ...]   # papercut bauhaus riso forest isomark
python3 gen_v9.py <out> [name ...]   # clay terrazzo facet seigaiha lake strata
```

## Live wallpapers

The `(live)` packages (`Maze-Pulse`, `Maze-Rain`, `Maze-Orbit`, `Maze-Scan`,
`Maze-Depth`, `Maze-Wave`, `Maze-Dust-Live`, `Maze-Neon`,
`Maze-Caustics`, `Maze-Weave`, `Maze-Radar`) are seamless 1920×1080 H.264
loops. Video is decoded by the GPU and paused by the plugin whenever a window
covers the desktop, so it is the lightest way to animate the wallpaper. They
are generated, not hand-made:

```sh
cd design/wallpapers/live
python3 live2d.py ../adaylar-live          # review stills + contact sheet
python3 render_live.py [name ...]          # videos -> maze-branding/usr/share/wallpapers
```

Dust also ships as a still: `Maze-Dust` ("Maze Dust") is a 2560×1440 PNG of
the same design (`python3 live2d.py <out> dust`), and its video lives in
`Maze-Dust-Live`.

## Boot splash animations

`maze` (the default) shows the static logo. Eighteen variants play an animation
in its place, on the same true-black screen:

* `maze-draw`, `maze-breathe`, `maze-shine`, `maze-trace`, `maze-stack`,
  `maze-bar`, `maze-type`, `maze-silver`: drawn as SVG (`svg_designs.py`); all but
  draw also set MAZE LINUX.
  * `maze-trace`: light runs along the walls of the mark.
  * `maze-stack`: the mark opens from its centre, MAZE over LINUX rises beneath.
  * `maze-bar`: a soft glint crosses the mark; the hairline progress bar below it
    is Plymouth's own (`design/plymouth/extra/maze-bar/`), so it shows real progress.
  * `maze-type`: the wordmark alone; it fades in once, then stays and breathes softly.
  * `maze-silver`: a silver mark with a band of light sliding through it.
* `maze-inline`, `maze-bracket`, `maze-over`, `maze-flush`: typographic, with no
  progress bar. A short intro plays once, then the theme loops from its end
  (`LOOP_FROM` in `make_themes.py`). Inline, over and flush type MAZE LINUX out
  letter by letter and leave a blinking cursor; bracket fades `[ MAZE LINUX ]` in
  and lets the brackets breathe.
* `maze-chrome`, `maze-layers`, `maze-light`: rendered in Blender
  (`blender_anim.py`).
* `maze-flow`, `maze-radar`, `maze-echo`: 2D (`gen_v2.py`).

They share one `maze.script`, which loops `frame-NN.png` at 25 fps when a theme
ships them and shows `logo.png` when it does not. Frames are drawn for a
2560x1440 screen and scaled by the screen's size, so the mark matches the static
logo everywhere. Plymouth only copies the selected theme's own directory into
the initramfs, so each variant is a full copy of the default theme plus its
frames.

```sh
cd design/plymouth
python3 svg_designs.py adaylar-svg                               # draw, breathe, shine, trace, stack, bar, type, silver
python3 gen_v2.py adaylar                                        # flow, radar, echo
blender -b --factory-startup -P blender_anim.py -- krom adaylar  # also: katman, isik
python3 make_themes.py              # -> maze-branding/usr/share/plymouth/themes/maze-*
```

To see a theme without rebooting, `sh design/plymouth/preview.sh maze-trace`
plays it in a window (no root; the configured theme and the boot image are not
touched). With no argument it shows every installed Maze theme in turn.

Re-run `make_themes.py` after editing the default theme. To switch by hand:
`sudo plymouth-set-default-theme maze-trace && sudo maze-initramfs-rebuild`
(the splash lives inside the Unified Kernel Image).

## Installation

> **Part of Maze Linux.** Every Maze Linux system already has it (pulled in by `maze-meta`). It is built around Maze's own system layout, so installing it on another distribution is not supported.

### From the Maze repository

**On Maze Linux** the repository is already configured:

```bash
sudo pacman -S maze-branding
```

**On Arch Linux and Arch-based distributions**, add the repository once:

1. Import and trust the Maze signing key:

   ```bash
   curl -O https://mazerepo.berkkucukk.com.tr/packages/mazelinux.gpg
   gpg --show-keys --with-fingerprint mazelinux.gpg
   sudo pacman-key --add mazelinux.gpg
   sudo pacman-key --lsign-key 7C4D515A6B930CB04794CEF6147C8159B3E2EE5F
   ```

   The fingerprint `gpg` prints must be `7C4D 515A 6B93 0CB0 4794  CEF6 147C 8159 B3E2 EE5F`.

2. Add the repository to the end of `/etc/pacman.conf`:

   ```ini
   [mazelinux]
   SigLevel = Required DatabaseOptional
   Server = https://mazerepo.berkkucukk.com.tr/packages
   ```

3. Sync and install:

   ```bash
   sudo pacman -Syu maze-branding
   ```

Optionally install `mazelinux-keyring` as well; it keeps the signing key up to date through pacman.

Remove with `sudo pacman -Rns maze-branding`.

### Build from source

```bash
sudo pacman -S --needed base-devel git
git clone https://github.com/berk-kucuk/maze-branding.git
cd maze-branding
makepkg -si
```

## Layout & building

```
maze-branding/
├── PKGBUILD  build.sh  README.md
└── maze-branding/   # payload — verbatim mirror of the target filesystem
    ├── etc/sddm.conf.d/...
    └── usr/share/...
```

```sh
./build.sh
./build.sh --repo ../MazeLinux/localrepo
```

## Deliberately NOT shipped here

- **`/usr/lib/os-release`** — owned by the base `filesystem` package. Overriding
  the distro identity is done by the `0500-maze-os-release` build hook, not a
  package (a package owning that path would file-conflict with `filesystem`).
- **`10-maze-autologin.conf`** — live-medium only (auto-logs the live user in);
  never wanted on an installed system, so it stays ISO build glue.

## License

Copyright © 2026 Berk Küçük

Released under the GNU General Public License v3.0 — see [LICENSE](LICENSE).
