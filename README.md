# espanso font-awesome

An [espanso](https://espanso.org) package that replaces Font Awesome icon names
with the actual glyph characters. Type `:fa-camera:` and get .

Covers every icon in **Font Awesome Free 7.3.1** (1992 icons, 2606 triggers
including aliases): 1422 solid icons, 169 icons with a regular variant, and
570 brands-only icons.

## Usage

```text
:fa-camera:      →   (U+F030)
:fa-github:      →   (U+F09B)
:fa-save:        →   (U+F0C7, "save" is an alias of floppy-disk)
```

Aliases are included, so most historical (Font Awesome 4/5 era) names such as
`:fa-camera-alt:`, `:fa-save:`, or `:fa-rss:` also work. Brand icons are
reachable directly as `:fa-github:`, `:fa-google:`, and so on — no separate
`fab-` prefix is needed, because a glyph's codepoint is identical across the
solid, regular, and brands fonts.

## Requirements

The replacement characters live in Font Awesome's Private Use Area. They only
render if the application that receives them uses a Font Awesome font (either
via CSS `font-family: "Font Awesome 7 Free"` or because the font is installed
system-wide). Without a Font Awesome font, you will see empty boxes or nothing
at all.

Because Private Use Area codepoints cannot be typed, every match is generated
with `force_clipboard: true`, which makes espanso insert the glyph through the
clipboard instead of simulating keypresses.

## Troubleshooting

### Expansion pastes the previous clipboard content

On Wayland (e.g. Hyprland, GNOME Wayland, Sway), espanso cannot type arbitrary
Unicode characters, so clipboard-backed expansions simulate a paste shortcut
and then restore your previous clipboard content. If the paste races that
copy/restore, the target application reads the old clipboard selection and
inserts it instead of the glyph. The log then shows entries such as:

```
[ERROR] text injector (event) reported an error: missing vkey mapping for char ``
```

`force_clipboard: true` (baked into every match here) prevents the failed
keypress attempt. If you still get the old clipboard content pasted, increase
the paste delays in `~/.config/espanso/config/default.yml`:

```yaml
pre_paste_delay: 500          # default 300
restore_clipboard_delay: 1000 # default 300
```

As a last resort, `preserve_clipboard: false` removes the restore step entirely
(at the cost of leaving the glyph on your clipboard after each expansion).

### Expanding into terminals

Terminals usually paste with `Ctrl+Shift+V`, not `Ctrl+V`. On Wayland setups
where espanso cannot detect the active application (it needs `kdotool` or
`wlrctl`), the built-in terminal patches do not apply, so nothing is pasted.
Fix it with an app-specific configuration:

```yaml
# ~/.config/espanso/config/<app>.yml
filter_class: foot  # your terminal's class
paste_shortcut: CTRL+SHIFT+V
```

## Install

Copy or symlink this directory into your espanso packages directory:

```bash
ln -s ~/Projects/espanso-fa ~/.config/espanso/match/packages/font-awesome
```

Or zip it (excluding dev files) and run `espanso package install <path-to-zip>`.

## Regenerating

The matches are generated from Font Awesome's official metadata and verified
against the fonts installed at `/usr/share/fonts/WOFF2/`:

```bash
uv run generate.py
```

The script caches `icons.json` in `.cache/`; delete it to pull the latest
metadata from the `7.x` branch. Every emitted codepoint is checked against the
cmap of the installed solid, regular, and brands fonts, and name collisions
are reported in `.cache/report.json`.

## Files

- `package.yml` — the espanso matches (generated, do not edit by hand)
- `_manifest.yml` — espanso package metadata
- `generate.py` — generator
